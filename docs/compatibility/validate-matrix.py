#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Validate registry structure and evidence/promotion invariants; never executes fixtures."""
import argparse
import copy
import hashlib
import json
from collections import Counter
from pathlib import Path

try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError as exc:
    raise SystemExit("jsonschema is required; use a reviewed pre-provisioned environment, not a silent skip.") from exc

HERE = Path(__file__).resolve().parent

def require(condition, detail):
    if not condition:
        raise ValueError(detail)

def indexed(items, label):
    result = {item["id"]: item for item in items}
    require(len(result) == len(items), f"Duplicate {label} IDs")
    return result

def validate(matrix, schema):
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(matrix)
    rows = indexed(matrix["rows"], "row")
    sources = indexed(matrix["sources"], "source")
    evidence = indexed(matrix["evidence"], "evidence")
    enabled = matrix["target"]["support_promotion_enabled"]
    require(not enabled or (matrix["target"]["baseline_accepted"] and matrix["status"] == "reviewed"),
            "Promotion requires accepted baseline and reviewed matrix")
    for ev in evidence.values():
        require(set(ev["scope_ids"]) <= rows.keys(), f"{ev['id']}: unknown scope")
        if ev["kind"] == "not-run":
            require(ev["result"] == "not-run" and ev["observed"] is None and
                    ev["artifact_sha256"] is None, f"{ev['id']}: not-run cannot contain observed result")
        else:
            require(ev["result"] in {"pass", "fail"} and ev["observed"] is not None and
                    ev["case_id"] and ev["fixture_id"] and ev["artifact_sha256"],
                    f"{ev['id']}: measured record incomplete")
    for row in rows.values():
        key, status, basis = row["id"], row["status"], row["basis"]
        require(set(row["source_ids"]) <= sources.keys(), f"{key}: unknown source")
        ids = row["context_evidence_ids"] + row["reference_evidence_ids"] + row["target_evidence_ids"]
        require(set(ids) <= evidence.keys(), f"{key}: unknown evidence")
        require(len(set(ids)) == len(ids), f"{key}: context/reference/target evidence must be distinct")
        refs = [evidence[i] for i in row["reference_evidence_ids"]]
        targets = [evidence[i] for i in row["target_evidence_ids"]]

        def qualified(ev, env):
            return (ev["environment"] == env and ev["kind"] == "behavioral-test" and
                    ev["result"] in {"pass", "fail"} and ev["approved_baseline"] and ev["human_reviewed"] and
                    key in ev["scope_ids"] and ev["case_id"] in row["planned_tests"])

        require(all(qualified(ev, "windows-reference") and ev["authorization"] == "authorized"
                    for ev in refs), f"{key}: reference evidence must be authorized, reviewed Windows behavior")
        require(all(qualified(ev, "concordnt") for ev in targets),
                f"{key}: target evidence must be reviewed accepted-baseline ConcordNT behavior")
        require(len({ev["case_id"] for ev in refs}) == len(refs) and
                len({ev["case_id"] for ev in targets}) == len(targets),
                f"{key}: conflicting/duplicate case results; reconcile before publishing")
        # Compare each scoped PE case using the same fixture identity and executable bytes.
        # Report source_sha256 belongs to its own report; it need not match across environments.
        ref_by_case = {ev["case_id"]: ev for ev in refs}
        for target in targets:
            reference = ref_by_case.get(target["case_id"])
            require(reference is not None and
                    reference["fixture_id"] == target["fixture_id"] and
                    reference["artifact_sha256"] == target["artifact_sha256"],
                    f"{key}: paired fixture identity/executable digest mismatch for {target['case_id']}")
        ref_pass = {ev["case_id"] for ev in refs if ev["result"] == "pass"}
        t_pass = {ev["case_id"] for ev in targets if ev["result"] == "pass"}
        t_fail = {ev["case_id"] for ev in targets if ev["result"] == "fail"}
        require((t_pass | t_fail) <= ref_pass, f"{key}: target comparison lacks passing scoped reference")

        if row["kind"] == "vendor":
            require(row["vendor_approval"] in {"missing", "approved"}, f"{key}: missing vendor decision")
            if row["vendor_approval"] == "approved":
                ref = row["approval_public_ref"]
                require(ref in sources and sources[ref]["kind"] == "vendor-authorization" and
                        ref in row["source_ids"], f"{key}: no documented vendor authorization record")
                require(all(ev["authorization"] == "authorized" for ev in targets),
                        f"{key}: unauthorized vendor test")
            else:
                require(row["approval_public_ref"] is None and status == "vendor-blocked",
                        f"{key}: no vendor approval; must stay vendor-blocked")
        else:
            require(row["vendor_approval"] == "not-applicable" and row["approval_public_ref"] is None,
                    f"{key}: unexpected vendor approval")

        if status == "implemented":
            require(enabled and basis == "measured" and t_pass == set(row["planned_tests"]) and not t_fail,
                    f"{key}: implemented requires all planned cases passing on accepted candidate and reference")
        elif status == "partial":
            require(enabled and basis == "measured" and t_pass and
                    t_pass != set(row["planned_tests"]),
                    f"{key}: partial requires some paired verified successes, not complete coverage")
        elif status == "unsupported":
            if basis == "policy-excluded":
                require(row["kind"] == "policy" and not targets and not refs and
                        any(sources[x]["kind"] == "project-policy" for x in row["source_ids"]),
                        f"{key}: policy exclusion requires explicit documented policy")
            else:
                require(enabled and basis == "measured-incompatible" and t_fail and not t_pass and
                        t_fail == set(row["planned_tests"]),
                        f"{key}: incompatible requires paired failed measurements covering the scoped cases")
        elif status == "vendor-blocked":
            require(basis == "vendor-approval-missing" and row["kind"] == "vendor" and
                    row["vendor_approval"] == "missing" and not targets,
                    f"{key}: vendor-blocked is not a runtime measurement")
        elif status == "untested":
            require(basis in {"not-run", "insufficient-evidence"} and not targets,
                    f"{key}: untested cannot claim qualified target behavior")
    return Counter(row["status"] for row in rows.values())

def verify_a05(matrix, path):
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    report = json.loads(data)
    require(report["result"] == "PARTIAL_LOCAL_RESEARCH_ONLY", "Unexpected A05 report scope")
    require(report["reference_windows"] == report["concordnt_runtime"] == "NOT_RUN",
            "A05 is not an accepted Windows/ConcordNT reference")
    evidence = indexed(matrix["evidence"], "evidence")
    for index in range(1, 15):
        item = evidence[f"E{index:02d}"]
        require(item["source_sha256"] == digest, f"{item['id']}: A05 report checksum mismatch")
    builds = {build["id"]: build for build in report["builds"]}
    require(len(builds) == len(report["builds"]), "Duplicate A05 build IDs")
    for key, evidence_id, env in [("PE-format-only", "E01", "format-only-local"),
                                  ("ELF-console", "E09", "native-linux-experiment")]:
        build = builds[key]
        runs = build["runs"]
        require(len(runs) == 2 and {run["run"] for run in runs} == {1, 2},
                f"{evidence_id}: exactly two build runs required")
        first = runs[0]
        require(build["status"] == "PASS" and build["identical_bytes"] and
                all(run["sha256"] == first["sha256"] and run["header"] == first["header"] and
                    len(run["command_logs"]) == len(build["commands"]) and
                    all(log["exit"] == 0 for log in run["command_logs"]) for run in runs),
                f"{evidence_id}: A05 both build runs must agree and pass")
        item = evidence[evidence_id]
        require(item["kind"] == "format-check" and item["environment"] == env and
                item["result"] == "pass" and item["artifact_sha256"] == first["sha256"] and
                item["observed"] == first["header"],
                f"{evidence_id}: A05 header/build observation mismatch")
    elf_digest = builds["ELF-console"]["runs"][0]["sha256"]
    pass_cases = report["console_observations"]
    expected_cases = ["C01-hello", "C02-arguments", "C03-stdin-eof",
                      "C04-file-roundtrip", "C05-intentional-error", "C06-invalid-mode",
                      "C07-incomplete-args"]
    require([original["id"] for original in pass_cases] == expected_cases,
            "A05 must contain exactly C01-C07 in report order")
    for index, original in enumerate(pass_cases, 2):
        item = evidence[f"E{index:02d}"]
        require(original["target"] == "native-ELF" and original["status"] == "PASS" and
                item["environment"] == "native-linux-experiment" and item["result"] == "pass" and
                item["kind"] == "behavioral-test" and item["fixture_id"] == "console.c (native ELF)" and
                item["artifact_sha256"] == elf_digest and
                item["case_id"] == "A05-" + original["id"] and
                item["observed"] == {**original["observed"], "raw_stdout_hex": original["raw_stdout_hex"],
                                      "raw_stderr_hex": original["raw_stderr_hex"]},
                f"{item['id']}: A05 observation or ELF executable digest mismatch")
    require(report["pe_format_execution"] == "PROHIBITED_BY_FIXTURE_SCOPE", "Unexpected static fixture execution")
    require(all(builds[key]["status"] == "NOT_RUN" for key in ("PE-console", "PE-GUI", "ELF-GUI")),
            "Unexpected A05 standard PE/GUI build evidence")
    require(all(item["status"] == "NOT_RUN" for item in report["gui_observations"]),
            "Unexpected GUI execution evidence")
    print(f"A05 pinned report SHA-256 and {len(pass_cases)} console + 2 format observations: PASS")

def self_test(matrix, schema, a05_path=None):
    def reject(name, mutate, source=None, check=None):
        altered = copy.deepcopy(matrix if source is None else source)
        mutate(altered)
        try:
            (check or (lambda m: validate(m, schema)))(altered)
        except (ValueError, TypeError, KeyError):
            print(f"negative {name}: PASS (rejected)")
            return
        except Exception as exc:
            if exc.__class__.__name__ != "ValidationError":
                raise
            print(f"negative {name}: PASS (schema rejected)")
            return
        raise AssertionError(f"Negative case was accepted: {name}")

    reject("duplicate-row", lambda m: m["rows"].append(copy.deepcopy(m["rows"][0])))
    reject("unknown-source", lambda m: m["rows"][0]["source_ids"].append("S999"))
    reject("unknown-evidence", lambda m: m["rows"][0]["context_evidence_ids"].append("E999"))
    reject("promote-static-header", lambda m: m["rows"][0].update(status="implemented", basis="measured",
                                                                     target_evidence_ids=["E01"], context_evidence_ids=[]))
    reject("promote-ELF-as-ConcordNT", lambda m: m["rows"][0].update(status="partial", basis="measured",
                                                                         target_evidence_ids=["E02"]))
    reject("promote-unverified-stub", lambda m: m["rows"][0].update(status="implemented", basis="measured"))
    reject("unsupported-without-policy-or-measurement", lambda m: m["rows"][0].update(status="unsupported",
                                                                                         basis="policy-excluded"))
    reject("vendor-without-authorization", lambda m: m["rows"][-1].update(vendor_approval="approved"))
    reject("not-run-with-observed-result", lambda m: m["evidence"][-1].update(observed={"exit":0}))
    reject("invalid-error-domain", lambda m: m["rows"][0].update(error_domain="universal-error"))
    reject("premature-promotion-gate", lambda m: m["target"].update(support_promotion_enabled=True))

    # Positive and negative controls: independent synthetic PE metadata, in memory only.
    # Never inherit provenance or observations from the native ELF/static PE A05 records.
    synthetic = copy.deepcopy(matrix)
    synthetic["status"] = "reviewed"
    synthetic["target"].update(baseline_accepted=True, support_promotion_enabled=True)
    row = next(row for row in synthetic["rows"] if row["id"] == "CON-03")
    refs, targets = [], []
    for offset, case in enumerate(row["planned_tests"]):
        for env, index, report_digit, ids in [
                ("windows-reference", 91 + 2*offset, "1", refs),
                ("concordnt", 92 + 2*offset, "2", targets)]:
            ev = {"id": f"E{index}", "environment": env, "kind": "behavioral-test",
                  "result": "pass", "case_id": case, "fixture_id": "synthetic-pe-console.exe",
                  "url": f"https://example.invalid/synthetic-pe/{env}/{case}",
                  "revision": report_digit * 40, "source_sha256": report_digit * 64,
                  "artifact_sha256": "a" * 64, "approved_baseline": True, "human_reviewed": True,
                  "authorization": "authorized", "scope_ids": [row["id"]],
                  "observed": {"synthetic": True}, "notes": "SYNTHETIC VALIDATOR CONTROL, NOT REAL EVIDENCE"}
            synthetic["evidence"].append(ev)
            ids.append(ev["id"])
    row.update(status="implemented", basis="measured", reference_evidence_ids=refs, target_evidence_ids=targets)
    validate(synthetic, schema)
    print("synthetic positive implemented (matched PE, distinct report digests): PASS (in memory only)")

    def final_target(m):
        return indexed(m["evidence"], "evidence")[targets[-1]]

    reject("paired-C07-executable-digest-mismatch",
           lambda m: final_target(m).update(artifact_sha256="b" * 64), source=synthetic)
    reject("paired-C07-fixture-identity-mismatch",
           lambda m: final_target(m).update(fixture_id="different-synthetic.exe"), source=synthetic)
    final_target(synthetic).update(result="fail")
    row["status"] = "partial"
    validate(synthetic, schema)
    print("synthetic positive partial (matched failed PE pair): PASS (in memory only)")
    reject("paired-failed-C07-executable-digest-mismatch",
           lambda m: final_target(m).update(artifact_sha256="b" * 64), source=synthetic)
    if a05_path:
        static_digest = indexed(matrix["evidence"], "evidence")["E01"]["artifact_sha256"]
        reject("A05-E02-static-digest-mismatch",
               lambda m: indexed(m["evidence"], "evidence")["E02"].update(artifact_sha256=static_digest),
               check=lambda m: verify_a05(m, a05_path))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--a05-evidence", type=Path, help="Exact A05 pinned report retrieved separately")
    args = parser.parse_args()
    matrix = json.loads((HERE / "compatibility-matrix.json").read_text())
    schema = json.loads((HERE / "compatibility-matrix.schema.json").read_text())
    counts = validate(matrix, schema)
    print(f"schema + cross-reference validation: PASS ({len(matrix['rows'])} rows, "
          f"{len(matrix['sources'])} sources, {len(matrix['evidence'])} evidence records)")
    print("status counts: " + json.dumps(dict(sorted(counts.items())), sort_keys=True))
    if args.a05_evidence:
        verify_a05(matrix, args.a05_evidence)
    if args.self_test:
        self_test(matrix, schema, args.a05_evidence)

if __name__ == "__main__":
    main()

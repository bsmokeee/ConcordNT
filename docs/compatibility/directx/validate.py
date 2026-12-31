# SPDX-License-Identifier: MIT
"""Check the E12 snapshot and its evidence links. No network or fixture execution."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
# Canonicalized data, including case outcomes, evidence locations and prerequisites.
SNAPSHOT = "ff06ff621af75a3ddaf77b1a2ab7d355b3db2c9b5256ba5e7a9f047d2493987d"
OBSERVED = "c47dd3469aed7efa739e0503d6322d03dd29b2928cd011beedd03d88d2d85306"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "duplicate key")
    return dict(pairs)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(data):
    base = read(HERE.parent / "compatibility-matrix.json")
    link = data["a06"]
    require(base["matrix_version"] == link["matrix_version"] and link["promote"] is False,
            "changed A06 contract")
    rows = {r["id"]: r["status"] for r in base["rows"]}
    for key in link["rows"].values():
        require(rows.get(key) == "untested", "review A06 mapping")

    seen = set()
    for row in data["cases"]:
        key = tuple(row[k] for k in ("fixture", "api", "path", "feature"))
        require(key not in seen, "duplicate case")
        seen.add(key)
        require(row["fixture"] in data["fixtures"] and row["path"] in data["paths"],
                "unknown fixture or path")
        if row["fixture"] == "E12":
            require(row["status"] in ("reported", "unsupported"), "query promoted to exercise")
    require(all(r["status"] == "untested" for r in data["unverified"]), "untested promotion")

    # Check the pins before interpreting any evidence path in the snapshot.
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    require(sha(encoded) == SNAPSHOT, "unreviewed snapshot")
    for name, item in data["fixtures"].items():
        evidence = (ROOT / item["evidence"]).read_text(encoding="utf-8")
        require(item["archive_sha256"] + "  evidence.tar.gz" in evidence, name + " archive")
        if name == "E12":
            require(sha(evidence.encode()) == OBSERVED, "observation changed")
            for src in ("query.c", "run.sh"):
                payload = (ROOT / "tests/e12" / src).read_text(encoding="utf-8")
                require(sha(payload.encode()) + "  /lab/e12/" + src in evidence, src)
            for row in data["cases"]:
                if row["fixture"] == name:
                    require(row["actual"] in evidence.splitlines(), "unmatched query result")
                    if "raw" in row:
                        pair = f'{row["feature"]}={row["raw"]}'
                        require(pair in row["actual"].split(), "unmatched tier")


def negative_tests(original):
    def refuse(change, reason):
        data = copy.deepcopy(original)
        change(data)
        try:
            check(data)
        except ValueError as err:
            require(str(err) == reason, "unexpected rejection")
            return
        raise ValueError("accepted " + reason)

    refuse(lambda d: d["cases"].append(d["cases"][0]), "duplicate case")
    refuse(lambda d: d["environment"].update(wine="unknown"), "unreviewed snapshot")
    refuse(lambda d: d["fixtures"]["E07"].update(evidence="tests/e01/README.md"),
           "unreviewed snapshot")
    refuse(lambda d: d["cases"][-1].update(status="exercised"), "query promoted to exercise")
    refuse(lambda d: d["unverified"][0].update(status="exercised"), "untested promotion")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="also run five rejection controls")
    args = parser.parse_args()
    snapshot = read(HERE / "results.json")
    check(snapshot)
    if args.self_test:
        negative_tests(snapshot)
    print("E12 snapshot OK", len(snapshot["cases"]), "cases,", len(snapshot["unverified"]),
          "untested,", len(snapshot["vendor_blocked"]), "vendor-blocked")

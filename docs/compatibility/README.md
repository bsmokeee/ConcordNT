# A06 — NT/Win32 ABI compatibility and error-reporting registry

**Matrix 0.1.0-draft / schema 1.0.0 (2026-12-29). Independent research, not a release capability list.**

Relates to [#11](https://github.com/bsmokeee/ConcordNT/issues/11). The prerequisite [#10](https://github.com/bsmokeee/ConcordNT/issues/10) is open; [A05 PR #40](https://github.com/bsmokeee/ConcordNT/pull/40) is draft, based on a local research environment rather than a verified A03/A04 runtime. #5 / PR #37 is merged and closed as research; #8 and #10 remain open. This does not activate the matrix's approved runtime-baseline or promotion flags. This is owner-directed documentation/validation research only. No product runtime exists to validate here, no implementation or upstream dependency import is authorized, and no tested Windows API support is claimed. Leave #11 open for prerequisite acceptance and independent re-review under [#67](https://github.com/bsmokeee/ConcordNT/pull/67). The independent technical reviewer may be a person or a separate AI with disclosure; the existing measured-evidence and `human_reviewed` promotion gates are unchanged.

## Registry files

- [compatibility-matrix.json](compatibility-matrix.json) — versioned evidence-first starter register, 44 scoped rows, priorities, relevant issue IDs, representative interfaces, expected behavior, error-domain requirements, evidence links and planned checks.
- [compatibility-matrix.schema.json](compatibility-matrix.schema.json) — JSON Schema Draft 2020-12, version 1.0.0.
- [validate-matrix.py](validate-matrix.py) — schema and cross-reference checks; conservative evidence promotion invariants; optional in-memory self-test and A05 readback check. Does not execute any application or contact any service.
- [validation.log](validation.log) — actual offline validation output.

The register is deliberately bounded: 6 ABI, 25 Win32, 4 publicly documented NT, 4 integration, 1 architecture-policy and 4 vendor-dependent rows. These are **scoped behavior groups, not an inventory of all Windows API exports**. Interface names in a group are representative test targets, not claims that every listed function or flag is implemented. Split broad rows into smaller per-API/per-case records when concrete test scope is agreed. Keep stable IDs and link existing downstream issues instead of duplicating their implementation tasks. Integration, policy and vendor records are separate from core API coverage; never infer a percentage of Windows compatibility from the number of rows.

## Initial state

| Status | Count | Meaning |
|---|---:|---|
| implemented | 0 | All required bounded cases pass paired authorized reference and accepted candidate behavior; independently reviewed |
| partial | 0 | Some scoped cases pass paired reviewed reference/candidate tests; other required cases fail or remain unverified |
| untested | 39 | Expected or upstream-documented, or not enough qualifying evidence; not supported yet as a measured claim |
| unsupported | 1 | Current policy excludes arbitrary unreviewed Windows kernel driver execution; not a measured driver test |
| vendor-blocked | 4 | Vanguard, FACEIT, EAC and BattlEye have no recorded ConcordNT-specific written acceptance/authorized validation; this does not assert those vendors never support Linux elsewhere |

Priorities: 18 P0, 25 P1, 1 P2; not a promise of implementation order within blocked prerequisites. Initial target is same-architecture x86-64 PE32+ and a single Linux kernel; PE32/WOW64 is a future track. Automatic Wine/runtime integration, normal EXE/MSI installation and the original classic Control Panel are included as user-facing integration requirements, not ABI coverage. Native Linux drivers, genuine vendor cooperation, security boundaries and independent review remain non-negotiable.

### Evidence observed so far (separate from expectations)

A05 source: [immutable report at revision 1d75725d61d92ad5290baf3e3d39644f0d0bba8d](https://github.com/bsmokeee/ConcordNT/blob/1d75725d61d92ad5290baf3e3d39644f0d0bba8d/docs/experiments/a05-fixtures/evidence.json), SHA-256 `e2a91b2d437451e35dbfa6fab5324a8edb7d6f7c54665e2d6506537260970040`. Exact remote source text was verified against the local report previously generated in #10. The nine passing context records are seven native ELF console cases and two format/header checks (ELF and the static-only PE32+ probe). Five additional records explicitly mark required work not run. These records are not qualifying evidence for Windows API rows. The PE format probe must never be executed; it has no standard Windows console behavior. The seven native ELF cases check ordinary C library fixture behavior, not direct Win32 API semantics.

Licensed Windows behavior, standard PE console/GUI build and execution, GUI behavior, stock Wine comparison and ConcordNT execution all remain unverified. A05 context records use source revision, report SHA-256, applicable artifact hash and raw actual observations; the expected oracle and proposed candidate pins are separately linked in the source register. Windows APIs, errors and vendor readiness are predictions/requirements until measured. No new runtime tests were conducted in #11.

## Evidence promotion rules

Before any support promotion, accept #10 and its prerequisites, review the matrix and set the approved target/baseline fields through a separate reviewed update. Record actual runtime version/build, OS and architecture, accepted dependency/configuration digest, original fixture source and artifact identity, exact commands, environment, raw results, observed return and error domain, relevant output/state/cleanup, test scope, and explicit limitations in a reviewed public evidence artifact (redact sensitive information; never publish private vendor correspondence). The evidence record references that immutable artifact and its SHA-256; record an approved baseline and independent human review only if actually true. Scope IDs bind tests to matrix rows; pair reference/target records by case ID, identical fixture identity and executable SHA-256 (including a failed target result). Report SHA-256 values identify independent evidence reports and are not required to match.

- `context_evidence_ids` are informative only. Static format checks, export presence, a stub returning success, upstream documentation/implementation, native ELF success, sample app launch, synthetic test, or stock Wine success cannot automatically promote a ConcordNT API.
- `reference_evidence_ids` must reference scoped, authorized, independently reviewed actual Windows behavioral tests. `target_evidence_ids` must refer to scoped, independently reviewed actual ConcordNT behavioral tests on the accepted baseline. Compare matching case IDs, fixture identity and executable SHA-256 for each reference/target pair, including failures; passing Windows expectations and output alone are not sufficient if state, side effects or error semantics differ.
- For `implemented`, all agreed planned case IDs must pass on both reference and accepted candidate. For `partial`, a paired measured subset passes but required scope remains failing or untested. For a measured `unsupported`, all scoped tested cases fail against passing reference; distinguish policy exclusion explicitly. Do not exclude failures to inflate coverage. State exactly the scoped behavior demonstrated. Unknown or missing qualification stays `untested`, not assumed unsupported.
- For `vendor-blocked`, a particular ConcordNT/driver/game authorization is missing; no protected-session experimentation. To leave blocked status requires a documented permitted scope, a sanitized public authorization reference (a source ID of kind `vendor-authorization`), lawful vendor-authorized test environment, independent security review and actual scoped results. Natively run only genuine vendor-approved integrations; never spoof, bypass, disable controls or infer permission from a launch. No blanket monitoring, punitive OS lockout or data destruction. See #3/#7/#9/#26.
- A schema check is structural/policy consistency, not cryptographic attestation or proof that human review or vendor acceptance actually occurred. A future evidence reviewer must independently inspect artifacts and provenance. If upstream or candidate versions change, revalidate affected cases and demote stale claims to untested/partial or vendor-blocked as appropriate. No agent may self-approve.

### Error semantics and reporting policy

Preserve each API's **documented return domain and actual state** rather than choosing one universal failure number.

| Domain | Required reporting |
|---|---|
| NTSTATUS | Capture the raw native status and relevant documented output/I/O status; recognize success, informational, warning and error semantics. Translate only at a defined boundary, e.g. public RtlNtStatusToDosError when appropriate. It has no general inverse, and unmapped statuses have a documented result. |
| Win32 last error | Retain the true API return value and calling thread's last-error value when that function's contract defines it. Inspect immediately where meaningful; some functions set last error even on success. Do not force it to zero or invent an error for APIs that do not specify it. |
| Direct Win32 codes | APIs returning a direct LSTATUS/system error (e.g. registry operations) are not necessarily last-error APIs. Record the actual result. |
| HRESULT | Preserve the actual HRESULT and API-specific semantics; use documented conversion, e.g. HRESULT_FROM_WIN32 when applicable, not reinterpretation of arbitrary Linux errno/NTSTATUS. |
| Wait/message outcomes | Distinguish successful wait, timeout, abandoned state and actual failure according to the specific API. GetMessageW has separate message, quit and failure outcomes; never treat every nonzero return identically. |
| Winsock | Preserve its own failure/return and documented WSAGetLastError contract; no indiscriminate GetLastError substitution. |
| Loader/installer/process | Record real launch error, process exit, stdio and state/cleanup; distinguish a missing/unsupported application capability, install rollback and a normal process exit. The app's exit number is not automatically an NTSTATUS or Win32 code. |
| Native Linux authorization/vendor policy | Record a native denied/unavailable/unsupported result and meaningful reason. Never grant privileged access or imply vendor eligibility as a compatibility workaround. |

If behavior is unsupported, return the documented or reference-verified appropriate failure for that specific boundary. A general not-implemented code may be used only where appropriate to the specific contract; no generic `STATUS_NOT_IMPLEMENTED`/Win32 code injected across unrelated APIs. No silent success: never return successful handles, fabricated values, fake installation results, bogus render output, or claimed protected-session eligibility. Where exact documented behavior is not established, mark it unknown and require a qualified test/review. Do not create unsupported private ABI promises.

For ordinary desktop users, show clear application-oriented messages (e.g. application cannot be installed on this version, required component unavailable, permission denied) and legitimate remediation steps, while keeping Wine configuration automatic and advanced diagnostics optional. For maintainers, separately record row/case, API, environment/version, raw domain/code (numeric and documented symbolic name if known), actual output/state, expected versus observed, source reference, and reviewer outcome. Do not log unrelated personal files, credential values or protected vendor data.

## Agent workflow (once scope permitted)

1. Read live [#2 claim rules](https://github.com/bsmokeee/ConcordNT/issues/2), the selected issue and dependencies; wait for maintainer-confirmed account/alias. Existing claim/PR means stop and coordinate. No duplicate implementations; propose non-overlapping child issues for further tests.
2. Read the matrix row and corresponding sources. Confirm rights and immutable upstream revisions before proposed reuse; favor approved upstream Wine/native Linux implementations instead of new broad kernel changes.
3. Replace PLAN placeholders only with original named reproducible tests and agreed bounded scope. Record actual reference and candidate evidence on identical case IDs; do not execute the static PE format probe. Attach raw measured outcomes and explicit failures, not inferred support. Keep stock Wine measurements separately as comparison context.
4. Update schema-compatible data, run validation and submit a focused PR. Review any proposed status promotion independently; no local manipulation of expected oracle to pass a test. The register never grants permissions or substitutes for #7 security review, vendor approval or accepted baseline.

## Validation actually performed

Local non-root research environment: Python 3.12.16, preinstalled jsonschema 4.26.0. No packages installed. The JSON Schema itself, 44 rows, 42 source references, 14 evidence records, uniqueness, cross-references, evidence roles, status policies and promotion gate checked. A05 checksum and exact seven native ELF console plus two format observations reconciled. Eleven negative self-tests reject duplicate/unknown records, static/ELF/stub promotion, unsupported claims without grounds, missing vendor approval, fabricated not-run observation, invalid domain and premature promotion. Two in-memory synthetic positive controls show the validator can accept a future fully or partly measured row. They are intentionally fake validator controls, never stored as actual evidence and not compatibility tests.

```sh
cd docs/compatibility
python3 -m py_compile validate-matrix.py
python3 validate-matrix.py --self-test
# Also reconcile the exact immutable A05 evidence file, once separately obtained:
python3 validate-matrix.py --self-test --a05-evidence /path/to/verified/a05/evidence.json
```

[validation.log](validation.log) records the focused offline check using the actual pinned A05 file: E02–E08 must match the ELF build digest, exactly C01–C07 must occur, and both runs of each format/build record must agree. Synthetic PE positive and digest/fixture mismatch controls use distinct fabricated report provenance; none is matrix evidence. No CI automation configured, no signatures or builds/ABI implementations tested, no third-party source imported. No vendor contacts, permissions or protected runs. References in the matrix include 35 public API/format documentation pages and 7 project policy/research links accessed 2026-12-29; inaccessible COM overview was replaced with public individual API references, not bypassed. API documentation is not a license approval, tested support claim, exhaustive interface spec or immutable source pin. The schema/registry/test script are original MIT documentation/orchestration research under [project license policy](../LICENSE-POLICY.md); independently review changes before merging.

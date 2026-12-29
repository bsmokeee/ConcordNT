# AGENTS.md — ConcordNT contributor contract

## Mission and non-negotiable constraints
- Linux is the sole authoritative kernel, with hardware, CPU scheduling, physical memory, access control and drivers managed by Linux.
- On supported same-architecture hardware, Windows binaries execute natively as Linux-hosted processes. No KVM, guest NT kernel, CPU emulation or VM in the product runtime.
- Aim for modern x86-64 NT/Win32 compatibility; extend only through measured, reviewed increments. A Windows-compatible environment is not a copy of Microsoft Windows.
- Prefer upstream implementations and documented Linux UAPIs. Do not import a complete old kernel or force all OS services into kernel space.
- Mandatory scope: pursue legitimate anti-cheat support in cooperation with vendors. Never bypass, disable, deceive, impersonate or evade security controls; never alter or fake attestation or signatures.

## Live task discovery

The [issue tracker](https://github.com/bsmokeee/ConcordNT/issues) and [issue index](docs/ISSUES.md) link all 32 initial tasks. Consult current issue state and prerequisites before starting; claim one bounded task. The JSON backlog is a publication snapshot, not a live claim or assignment mechanism.

## Before writing code
1. Read README.md, docs/ARCHITECTURE.md, docs/RESEARCH.md, docs/LICENSE-POLICY.md, SECURITY.md, and the task in docs/issues.json or its GitHub issue.
2. Check the current issue, dependencies, PRs and linked work. Claim one bounded task via the normal issue coordination process; do not duplicate another contributor's effort.
3. Audit existing upstream functionality first. Record repository, immutable commit/tag, file path, license, and evidence for any proposed reuse. Ask maintainers before importing if uncertain.
4. Establish a measurable acceptance test and baseline. Check that your assignment is not already implemented. Mark unknowns as unknown.
5. If upstream code can meet the requirement unchanged, prefer integration or upstream contribution over a fork.

## Working procedure
- Use an isolated branch and original test fixtures; do not run untrusted executable content or load experimental kernel modules on production systems. Do not claim a result not actually tested.
- Begin with reproducing the intended benign behavior on a supported baseline. Implement the smallest correct change, add tests, then run the relevant suites.
- Keep kernel patches narrowly scoped. User-space compatibility code must not obtain broad host access. Keep privilege boundaries, native Linux isolation, security policy, code integrity and resource accounting intact.
- Do not fetch or use leaked/proprietary Windows source or redistribute Microsoft DLLs, games, drivers or SDK content without authorization. Never treat a repository's public visibility as a license.
- Do not use upstream restricted-source code, including BFSL LSW, until provenance/licensing approval. Study public documentation independently, not restricted implementation for clean-room contribution when rights or provenance are uncertain.
- Do not replace the actual NT API semantics with silent success or placeholders. Unsupported features must return an explicit appropriate result and appear in the compatibility matrix.
- Follow each upstream's own contribution and AI policy. No unsolicited automated PRs, mass issue posting, or auto-merge.
- Stop and escalate genuine blockers (license uncertainty, unsupported scope, missing dependencies, safety/security risk, irreproducibility) with evidence. Do not fabricate tests or repeat completed work.

## Required output for any issue
Submit a focused PR, with:
- issue ID and exact scope;
- design and alternatives;
- source attribution and licenses;
- test commands, environment, raw outcomes, and reproducible fixtures;
- measured changes versus baseline, if relevant;
- remaining limitations, risks and future tasks.

Follow the [independent review and merge rules](CONTRIBUTING.md#independent-review-and-merge). A person or a separate AI reviewer can assess the change. Record who reviewed which commit, what they checked, limitations and the verdict. Disclose AI involvement. An agent may execute an explicit owner instruction to merge the reviewed change after checks pass. Never self-review, claim human approval, grant yourself privileges or bypass required checks.

## Short reusable prompt
You are contributing to ConcordNT. Read AGENTS.md and the selected issue. Verify upstream implementations and licensing before creating code. Work only on that issue, in a branch, with reproducible tests. Preserve the Linux-only kernel architecture, security boundaries, and truthful support reporting. Do not bypass anti-cheat or other security controls. Submit a small reviewed PR with evidence, attribution, test results and unresolved blockers. Do not duplicate assigned or completed work.

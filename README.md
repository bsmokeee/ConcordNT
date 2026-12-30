# ConcordNT

![Official ConcordNT gold logo](assets/branding/concordnt-gold-logo.png)

**One Linux kernel. Two application ecosystems.**

ConcordNT is a proposed open-source operating-system integration project. Its goal is to make Windows-compatible and Linux applications first-class citizens of one Linux-based system, with no Windows guest OS, hypervisor, KVM, or CPU emulation on the supported x86-64 runtime path.

**Status: research and architecture foundation. Not a working OS.** No third-party source has been merged. Windows application, driver and anti-cheat support are engineering goals, not verified compatibility claims.

The project will reuse existing open-source technology rather than rewrite it: modern Linux, Wine, Proton, ReactOS references, Longene's historical kernel work, NTSync, DXVK and VKD3D-Proton. Additional projects are tracked in [the upstream registry](docs/upstreams.json). Only license-compatible, reviewed code may be imported. Restricted-source projects such as LSW are reference-only until the necessary permissions are established.

## Start here

Find tasks in the [GitHub issue tracker](https://github.com/bsmokeee/ConcordNT/issues). Search terms: Linux NT compatibility, native Windows PE execution on Linux, Win32 ABI, NT subsystem, Linux Unified Kernel successor, Wine and Proton integration.

- [Official branding and boot animation](assets/branding/README.md)
- [Agent instructions](AGENTS.md) — required for AI-assisted contributors.
- [Technical evidence and comparison](docs/RESEARCH.md) — what existing projects achieved and where our approach differs.
- [Architecture](docs/ARCHITECTURE.md) — proposed boundaries and choices.
- [Roadmap](docs/ROADMAP.md) — phase gates.
- [Issue backlog](docs/ISSUES.md) / [machine-readable backlog](docs/issues.json).
- [Contributing](CONTRIBUTING.md) — one focused contribution per issue, reproducible tests, review.
- [Security](SECURITY.md) — safe development and vendor-authorized compatibility.
- [Vendor collaboration plan](docs/VENDOR-COLLABORATION.md) — official Linux anti-cheat routes, permission gates and evidence checklist.
- [Licensing and provenance](docs/LICENSE-POLICY.md).

## Start contributing today

The initial 32-issue backlog is live. The independent entry points are:
- [#4 — Audit the historical Longene implementation](https://github.com/bsmokeee/ConcordNT/issues/4)
- [#1 — Review upstream licensing and dependency ledger](https://github.com/bsmokeee/ConcordNT/issues/1)
- [#2 — Establish contributor governance](https://github.com/bsmokeee/ConcordNT/issues/2)
- [#3 — Establish authorized vendor collaboration plan](https://github.com/bsmokeee/ConcordNT/issues/3)

Please choose an unclaimed task, follow AGENTS.md, and submit reviewable evidence. Open does not mean ready: dependency links must be checked first.

## What we need from contributors

Linux kernel engineers, Win32/NT specialists, graphics developers, packaging engineers, test and documentation contributors, and people willing to direct their AI coding agents to small, clearly defined tasks. The first priority is reliable evidence and reproducible tests.

Compatibility includes mandatory pursuit of official, vendor-supported anti-cheat integrations. No bypasses, impersonation, or false attestation.

This is independent of Microsoft, Valve and all listed upstream projects. ConcordNT is a working name, not evidence of endorsement or trademark clearance.

# Security policy

ConcordNT is an early architecture project, not production-ready software.

Treat Windows binaries and external source as untrusted. Keep development and testing isolated from sensitive machines. No changes that weaken Linux security, grant indiscriminate privileged access, or circumvent protections. Keep trust boundaries enforceable and review proposals with security implications.

Report suspected security flaws privately through a repository maintainer or configured private vulnerability reporting; do not include sensitive details in public issues. A maintainer should confirm receipt and coordinate a responsible fix and disclosure.

Anti-cheat goals are restricted to genuine, transparent, vendor-authorized compatibility. Do not impersonate a supported Windows environment, falsify measurements, suppress checks, deceive attestation, tamper with integrity mechanisms, or access live protected games without the vendor's explicit permission. An unsupported title remains unsupported until the vendor verifies support.

No secrets, personal data, proprietary software assets or copyrighted Windows source in issues, logs or artifacts.

For the proposed security architecture, trust-boundary inventory, update/recovery design and future validation plan, see [F01 — Security architecture and trusted updates](docs/SECURITY-DESIGN.md). The design grants no implementation, release or vendor approval. [Production requires independent human security review and explicit human approval](CONTRIBUTING.md#security-design-review).

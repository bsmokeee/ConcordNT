# License and upstream policy

The original foundation documents are published under the root MIT licence. Future code and upstream reuse are subject to owner and maintainer approval before release:
- New kernel-bound work: GPL-2.0-only or compatible per-file SPDX expressions, respecting upstream Linux rules.
- New standalone original documentation and orchestration tools: permissively licensed (MIT by default). Separate packages retain their respective original licenses.
- Do not blanket-relicense upstream work, combine incompatible derivative code, or include copyrighted third-party binaries. No source imported at the foundation stage.
- Maintain a dependency register: upstream URL, immutable revision, license evidence, changes, distribution obligations, reviewer, status.
- Use versioned, individually licensed external components and documented interfaces; fork only for a justified need and maintain upstream synchronization.
- GPLv3 code must not be directly incorporated into GPLv2-only kernel code. Check exact file licenses and legal compatibility for any linked work.
- Barrer LSW BFSL: non-commercial restrictions. Reference-only unless rights holders grant suitable permission and any conflicting headers are resolved.
- Clean-source provenance is non-negotiable: public specifications, independently created test fixtures, authorized reference observations, and approved open-source code only.
- Public visibility alone does not permit reuse. If no license, conflicting license, or unclear provenance, block import and request clarification.
- This is a preliminary engineering policy, not legal advice; obtain appropriate licensing review where needed.

## Initial upstream licensing evidence

See [dependency ledger](DEPENDENCY-LEDGER.md) and its [machine-readable register](dependency-ledger.json) from issue #1. Their immutable snapshots record evidence, not approved build pins. Use the per-component intake and independent review gate before importing any upstream code or redistributing artifacts. No candidate is authorized to be imported solely by inclusion in the register.

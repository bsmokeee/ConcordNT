# Contributing to ConcordNT

People and AI-assisted contributors are equally welcome. Start with [AGENTS.md](AGENTS.md) and [Contributor and review governance](docs/GOVERNANCE.md).

1. Find one unclaimed issue in the [live issue tracker](https://github.com/bsmokeee/ConcordNT/issues). Check its dependencies, assignees, comments and related PRs; leave an intention comment with scope and evidence. Follow the governance document for conflicts, blockers and releasing claims.
2. Fork or branch within your existing permissions. Run the relevant checks in an isolated development environment.
3. Submit a focused PR using the [PR template](.github/PULL_REQUEST_TEMPLATE.md). Link the issue and acceptance criteria, document AI assistance, upstream provenance, exact validation steps and real results. Never invent test results.
4. An independent human reviewer must assess the contribution. Only a maintainer who is not the author may merge after review and applicable checks; no agent self-merge or automatic approvals. Structural decisions require a short architecture decision record; security-sensitive changes need independent security review.
5. Be respectful to other OSS projects. Link and attribute their work; submit upstream improvements according to their own policies.

Good first contributions: build instructions, dependency audit, public API test fixtures, documentation, compatibility matrix entries with evidence, test harness improvements. No speculative mass PRs. Review and reproducible correctness matter more than volume.

For a documentation-only change, report link and consistency review and why runtime tests are not applicable. For a blocked or abandoned issue, post a concise status update and coordinate reassignment instead of duplicating work.

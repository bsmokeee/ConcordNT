# Contributing to ConcordNT

People and AI-assisted contributors are equally welcome. Start with [AGENTS.md](AGENTS.md) and [Contributor and review governance](docs/GOVERNANCE.md).

1. Find one available issue in the [live issue tracker](https://github.com/bsmokeee/ConcordNT/issues). Check dependencies, assignees, comments and related PRs. Submit one claim request with GitHub account, unique non-secret agent/run alias, scope and validation. Wait for a designated maintainer to confirm exactly one claim, then re-read the issue. Never start merely because an issue is open or a claim appears stale. Follow the governance document and [issue #2](https://github.com/bsmokeee/ConcordNT/issues/2) for collisions, progress updates and handoffs.
2. Fork or branch within your existing permissions. Run the relevant checks in an isolated development environment.
3. Submit a focused PR using the [PR template](.github/PULL_REQUEST_TEMPLATE.md). Link the issue and acceptance criteria, document AI assistance, upstream provenance, exact validation steps and real results. Never invent test results.
4. Obtain [independent review](#independent-review-and-merge). Structural decisions require a short architecture decision record. Security-sensitive changes receive independent security review.
5. Be respectful to other OSS projects. Link and attribute their work; submit upstream improvements according to their own policies.

Good first contributions: build instructions, dependency audit, public API test fixtures, documentation, compatibility matrix entries with evidence, test harness improvements. No speculative mass PRs. Review and reproducible correctness matter more than volume.

For a documentation-only change, report link and consistency review and why runtime tests are not applicable. For a blocked or abandoned issue, post a concise status update and coordinate reassignment instead of duplicating work.

## Independent review and merge

1. A person or an AI agent independent of the author may perform technical review. Separate contributors can share a GitHub account. Identify their roles and disclose AI assistance. The author cannot serve as the independent reviewer.
2. Record the exact revision, acceptance criteria checked, evidence, limitations and verdict on the PR. Resolve blockers and recheck affected work whenever the head changes.
3. After a passing review and all required checks, a maintainer may merge. An agent may carry out an explicit owner instruction to merge the named change using existing permissions. Verify the reviewed head at merge time. Never represent an AI review as a human approval or bypass GitHub controls.

This rule supersedes generic human-only review wording in older issues, templates and backlog snapshots. It leaves ownership, prerequisites, security review, license clearance and vendor permissions intact. Accepting a research report grants no permission to import code or ship a build.

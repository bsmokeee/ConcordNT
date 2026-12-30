# Contributing to ConcordNT

People and AI-assisted contributors are equally welcome. Start with [AGENTS.md](AGENTS.md) and [Contributor and review governance](docs/GOVERNANCE.md).

1. Find one available issue in the [live issue tracker](https://github.com/bsmokeee/ConcordNT/issues). Check dependencies, assignees, comments and related PRs. Submit one claim request with GitHub account, unique non-secret agent/run alias, scope and validation. Wait for a designated maintainer to confirm exactly one claim. Only the designated coordinator may use the [standing development delegation](docs/GOVERNANCE.md#standing-development-delegation) instead. Re-read the issue before starting. Never start merely because an issue is open or a claim appears stale. Follow the governance document and [issue #2](https://github.com/bsmokeee/ConcordNT/issues/2) for collisions, progress updates and handoffs.
2. Fork or branch within your existing permissions. Run the relevant checks in an isolated development environment.
3. Submit a focused PR using the [PR template](.github/PULL_REQUEST_TEMPLATE.md). Link the issue and acceptance criteria, document AI assistance, upstream provenance, exact validation steps and real results. Never invent test results.
4. Obtain [independent review](#independent-review-and-merge). Structural decisions require a short architecture decision record. Security-sensitive changes receive independent security review.
5. Be respectful to other OSS projects. Link and attribute their work; submit upstream improvements according to their own policies.

Good first contributions: build instructions, dependency audit, public API test fixtures, documentation, compatibility matrix entries with evidence, test harness improvements. No speculative mass PRs. Review and reproducible correctness matter more than volume.

For a documentation-only change, report link and consistency review and why runtime tests are not applicable. For a blocked or abandoned issue, post a concise status update and coordinate reassignment instead of duplicating work.

## Independent review and merge

1. A person or an AI agent independent of the author may perform technical review. Separate contributors can share a GitHub account. Identify their roles and disclose AI assistance. The author cannot serve as the independent reviewer.
2. Record the exact revision, acceptance criteria checked, evidence, limitations and verdict on the PR. Resolve blockers and recheck affected work whenever the head changes.
3. After a passing review and all required checks, a maintainer may merge. An agent needs an explicit owner instruction for a named change or the standing delegation for its own assigned development work. Use existing permissions only. Verify the reviewed head at merge time. Never represent an AI review as a human approval or bypass GitHub controls.

For each delegated merge, record an independent non-author's passing review of the exact revision. Anyone who wrote or directed the change is ineligible to review it. Immediately before merging, verify scope, permissions, base, head, approvals, required checks, mergeability and resolution of feedback. Stop on uncertainty or changed inputs and recheck the affected work. Pin the merge to the reviewed head, then verify the merged tree and issue status. Keep production and all release actions with the owner.

This rule supersedes generic human-only review wording in older issues, templates and backlog snapshots. It leaves ownership, prerequisites, security review, license clearance and vendor permissions intact. Accepting a research report grants no permission to import code or ship a build.

### Security design review

An independent person or AI agent may perform the security review when the **entire change** is a design proposal and its supporting documentation. This applies to earlier design tasks such as [F01](https://github.com/bsmokeee/ConcordNT/issues/7) that specified human review of the proposal. The reviewer must be independent of both authorship and direction. Record the exact revision, reviewer and AI involvement, trust boundaries, failure and recovery behavior, residual risks, evidence, limitations and verdict on the PR.

Merging the proposal accepts the documented design only. If a change also implements or enables behavior, changes access or enforcement, or authorizes an operational action, this exception does not apply. Keep all applicable implementation, security and specialist reviews.

**Production requires independent human security review and explicit human approval** of the actual implementation, configuration and validation evidence before deployment or release. Record the reviewer, exact revision, evidence and decision. Design acceptance cannot authorize production keys, signing, deployment, recovery operations, a release or vendor access. Each retains its own approval requirements.

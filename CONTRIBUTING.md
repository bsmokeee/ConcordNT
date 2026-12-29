# Contributing to ConcordNT

People and AI-assisted contributors are equally welcome. Read AGENTS.md first.

1. Choose one unclaimed issue, confirm its dependencies and leave a short intention comment if possible.
2. Fork or branch within your permissions. Run the relevant tests in an isolated development environment.
3. Submit a focused PR with evidence and the checklist in AGENTS.md. Document AI assistance and upstream provenance. Do not invent test results.
4. Obtain [independent review](#independent-review-and-merge). Structural decisions require a short architecture decision record. Security-sensitive changes receive independent security review.
5. Be respectful to other OSS projects. Link and attribute their work; submit upstream improvements according to their policies.

Good first contributions: build instructions, dependency audit, public API test fixtures, documentation, compatibility matrix entries with evidence, test harness improvements. No speculative mass PRs. Review and reproducible correctness matter more than volume.

## Independent review and merge

1. A person or an AI agent independent of the author may perform technical review. Separate contributors can share a GitHub account. Identify their roles and disclose AI assistance. The author cannot serve as the independent reviewer.
2. Record the exact revision, acceptance criteria checked, evidence, limitations and verdict on the PR. Resolve blockers and recheck affected work whenever the head changes.
3. After a passing review and all required checks, a maintainer may merge. An agent may carry out an explicit owner instruction to merge the named change using existing permissions. Verify the reviewed head at merge time. Never represent an AI review as a human approval or bypass GitHub controls.

This rule supersedes generic human-only review wording in older issues, templates and backlog snapshots. It leaves ownership, prerequisites, security review, license clearance and vendor permissions intact. Accepting a research report grants no permission to import code or ship a build.

# Contributor and review governance

Status: proposed through A07 ([issue #2](https://github.com/bsmokeee/ConcordNT/issues/2)). Applies to human and AI-assisted contributions once merged. GitHub issues and pull requests are the live coordination record; the machine-readable backlog is a publication snapshot.

## 1. Roles and responsibilities

- **Contributor:** a human or a human-supervised agent prepares a bounded change, records sources and test evidence, and responds to review. AI agents do not hold independent maintainer authority.
- **Maintainer:** confirms task scope and conflicts, coordinates review, decides architecture and release changes, and merges approved work within existing permissions.
- **Independent human reviewer:** a person who did not author or direct the specific implementation under review. Reviews correctness, provenance, tests and relevant risks. Automated checks and agent feedback can supplement, not replace, this review.

No one may approve or merge their own work. An agent must never approve or merge its own (or another agent's) work on a human's behalf. For a single-maintainer project, leave the PR open until an independent human reviewer is available and a maintainer can merge without self-merging. GitHub account permissions and branch-protection rules are administrative settings; these documents do not change them or assert they are enabled.

## 2. Claim a single bounded issue

1. Read [AGENTS.md](../AGENTS.md) and the current issue. Check prerequisites, assignees, comments, existing branches/PRs, and related issues.
2. If the task is open, has no active claim, and prerequisites are met, leave one intention comment before substantial work. Use the issue ID/number, the proposed scope, the evidence or acceptance test, and the name of the collaborating contributor or tool if applicable. Do not publish confidential identity or contact data. Check that a competing claim has not appeared.
3. An issue assignment or explicit maintainer confirmation takes precedence over an intention comment. Do not claim a blocked task or an actively claimed task without agreement; propose independent research or a smaller scope for review instead.
4. Work on a dedicated branch in your fork or with existing repository permissions (e.g. `issue-2/contributor-governance`). Open one focused PR and link the issue. Use `Refs #N` for partial work or `Closes #N` only when the PR satisfies every criterion.
5. If blocked, post a concise progress/blocker note on the issue and pause. If abandoning work, explicitly release the claim and link reusable evidence or a draft PR. If a claim has no update for seven days, ask the contributor whether they are still working; only a maintainer may confirm reassignment. Never automatically take over a task or create duplicate PRs.

Example intention comment (replace the placeholders; don't copy this verbatim):

> Claim: Axx / #N. Scope: [one deliverable]. Dependencies: [satisfied or agreed scope]. Validation: [reproducible test or documented review]. Assistance: [human/agent tool, as applicable]. I will post a PR or blocker update here.

## 3. Pull request and evidence requirements

Use [.github/PULL_REQUEST_TEMPLATE.md](../.github/PULL_REQUEST_TEMPLATE.md). Every PR must:

- Link a live issue, stable task ID and exact acceptance criteria; distinguish completed criteria from pending ones.
- Explain the design and relevant alternatives. Prefer an existing permitted component over duplicating it.
- Record upstream repository URL, immutable commit or release, file paths, license and any changes/obligations when reusing code; state "original contribution, no upstream source imported" when applicable. Follow [license policy](LICENSE-POLICY.md).
- Disclose AI involvement and identify the tool/model if known; the human contributor remains responsible for the submission.
- Supply precise commands or manual steps, environment/versions, fixtures, and actual results. Include logs or links to sanitized artifacts when applicable. If documentation-only, check links, consistency and acceptance criteria; mark code/runtime testing not applicable and say why.
- Document unresolved limitations and safety-sensitive changes. Never invent a test result or compatibility claim; identify skipped tests and their reasons.

## 4. Review and completion

Reviewer checklist:

- [ ] Scope and dependencies match the linked issue.
- [ ] Relevant acceptance criteria are satisfied, or incomplete criteria are clearly marked.
- [ ] Evidence is reproducible and claims match actual results.
- [ ] Provenance and licenses are clear; any upstream reuse was authorized under project policy.
- [ ] Security boundaries and the Linux-only runtime design are preserved. If relevant, request an independent security review according to [SECURITY.md](../SECURITY.md).
- [ ] AI assistance and limitations are disclosed.
- [ ] Documentation and tests are updated as needed.

A reviewer may request changes or approve in the PR discussion. Upon material revisions, obtain renewed review for affected changes. The maintainer merges only after independent human approval and required checks pass; if checks are unavailable, record what was actually verified and defer any change that cannot be validated. Closing the issue follows accepted merge and completion of all criteria; leave incomplete tasks open. Never grant an agent automatic merge access or weaken existing security and review policies.

Changes to architectural boundaries require a short architecture decision record linked from the PR: context, decision, alternatives, consequences and evidence. Document disagreements in the issue/PR; the maintainer decides after review. No reinterpretation of the project's Windows/NT scope by silently altering acceptance criteria.

## 5. Upstream collaboration

Respect each project's licensing, contribution and AI-assistance policies. Read its existing issues and documentation first. Propose a small, relevant contribution only in the project's approved process. Do not bulk-open automated issues or PRs. If the upstream rejects AI-assisted code or external contributions, honor that restriction. Prefer maintained upstream fixes; keep any approved downstream divergence explicit and independently tested.

## 6. Traceability and enforcement

The GitHub issue documents the claim, prerequisites, blockers and links to PRs. The PR documents exact changes, evidence, reviewers and merge outcome. A maintainer records a follow-up issue if an accepted change exposes a separate limitation. Use the live GitHub status, not a stale local list. Review policy is procedural until the repository owner configures and verifies compatible branch protection and independent reviewer access. Do not claim that a policy document technically enforces review.

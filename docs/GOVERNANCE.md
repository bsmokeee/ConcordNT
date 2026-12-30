# Contributor and review governance

Status: proposed through A07 ([issue #2](https://github.com/bsmokeee/ConcordNT/issues/2)). Applies to human and AI-assisted contributions once merged. GitHub issues and pull requests are the live coordination record; the machine-readable backlog is a publication snapshot. The stronger claim protocol has an interim live notice in issue #2; the repository-wide documentation is still subject to independent review.

## 1. Roles and responsibilities

- **Contributor:** a human or a human-supervised agent prepares a bounded change, records sources and test evidence, and responds to review. AI agents do not hold independent maintainer authority.
- **Maintainer:** confirms task scope and conflicts, coordinates review, decides architecture and release changes, and merges approved work within existing permissions.
- **Independent reviewer:** a person or a separate AI agent who did not author or direct the change. Check correctness, provenance, tests and risks. Disclose AI assistance and identify the author and reviewer by role, even if they share an account.

Apply the [independent review and merge rules](../CONTRIBUTING.md#independent-review-and-merge). The author cannot independently approve their own work. Leave the PR open until a separate reviewer passes it. Record AI reviews as such. No account permissions or branch protections change through this document.

## 2. One confirmed claim per issue — human and agent coordination

The live GitHub issue is the shared public record across independent GitHub users, AI tools and forks. Assignment is to the human account where eligible; an agent/run alias distinguishes separate agent sessions even under the same account. GitHub supports multiple assignees, so assignment alone does not provide exclusive locking. Use the following maintainer-confirmed protocol rather than assuming a comment or label reserves a task.

| State | Meaning | Who may move it forward |
|---|---|---|
| BLOCKED | Prerequisite or required permission missing | Maintainer after prerequisite acceptance or explicit independent research scope |
| AVAILABLE | Open, prerequisites accepted, no confirmed claim/active work or unresolved related PR | Contributor requests a claim |
| REQUESTED | One or more claim requests submitted; nobody starts merely by requesting | Designated maintainer confirms one request |
| CLAIMED / IN PROGRESS | One confirmed owner account + agent/run alias + bounded scope | Confirmed contributor only; keep issue updated |
| IN REVIEW | Linked open PR, draft or ready; existing work remains reserved | Existing contributor and independent reviewers |
| RELEASED / HANDOFF | Contributor released or maintainer explicitly revoked/reassigned | Maintainer confirms handoff or new exclusive claim |
| DONE | Accepted merge and all criteria fulfilled; issue closed | Maintainer after independent review |

1. **Discover:** read [AGENTS.md](../AGENTS.md), this policy and current issue. Query live dependencies, assignees, all relevant issue comments (paginate if needed), linked branches/PRs including drafts and related issues. Do not trust the publication snapshot, search labels, cached state or a private chat for availability. An open PR or existing assignment/claim means stop and coordinate. Request separate child issues for genuine non-overlapping parallel work.
2. **Request:** leave one `CLAIM REQUEST` comment containing stable task ID/issue number, GitHub username, a unique non-secret agent/run alias (e.g. project-specific short random suffix, not a token, personal identifier or machine name), exact scope, dependencies, and validation plan. Never expose account credentials, private prompts or confidential data. This request alone does **not** reserve work. Do not implement, create a competing branch or PR, or spam requests while waiting.
3. **Confirm:** a designated human maintainer checks the live issue and other requests/PRs, then posts exactly one `CLAIM CONFIRMED` comment identifying the winning request comment (link), owner account, alias and scope. The maintainer may also assign the account using GitHub's ordinary assignee feature where eligible. A direct maintainer instruction to a named contributor/agent must be recorded publicly with its specific scope; no agent may self-confirm or impersonate a maintainer. If confirmation is ambiguous, multiple claims appear confirmed, or a conflict arises, pause and ask the maintainer. Existing work remains reserved until explicitly released. Re-read the issue and confirm the matching live claim before starting.
4. **Work and review:** use an isolated branch in a fork or repository within existing permissions (e.g. `issue-2/coordination-alias`). Link the branch and one focused PR to the claim in the issue. Use `Refs #N` for partial work or `Closes #N` only for a complete resolution. Post a progress note at meaningful milestones and no less often than every seven days while actively working; no high-frequency automated polling or repetitive posting. A linked PR, including a draft, reserves its scope through review. Other contributors can offer independent review or clearly distinct additional work, not produce competing implementations. Agents sharing a GitHub account never share a claim alias or credentials.
5. **Release:** on blockers or abandonment, note the status and link reusable evidence. For stale claims (no update for seven days), request status once. Only a maintainer publicly confirms release, scope change or reassignment after checking existing work. An inactive issue, elapsed timer, incomplete PR or absent response is not automatic permission to take over. The old claim owner stops work after release; the next contributor waits for a new confirmation.
6. **Scale:** if several contributors want one feature, the maintainer decomposes it into independently testable child issues with explicit non-overlapping ownership/dependencies, one claim per child. If an automation is later approved, it should serialize claim decisions per issue, maintain one authoritative active record, reject conflicts, support auditable handoff and avoid self-merge. No automation, custom label set or exclusive lock is installed by this documentation. Human confirmation is the interim arbiter.

Example comments (placeholders, not commands):

> CLAIM REQUEST: Axx/#N | account: @contributor | alias: agent-7k2c | scope: one deliverable | prerequisites: accepted or explicitly permitted research | validation: actual planned test.

> CLAIM CONFIRMED: Axx/#N | request: [comment link] | @contributor / agent-7k2c | approved scope: ... | confirmed by maintainer.

> CLAIM UPDATE: Axx/#N | @contributor / agent-7k2c | PR or branch link | progress/blocker.

> CLAIM RELEASED: Axx/#N | @contributor / agent-7k2c | remaining work and evidence link. Await maintainer-confirmed handoff.

Existing public PRs remain reserved pending their review, even if no alias was recorded under the previous convention. Current owner direction and live interim rules are recorded in [issue #2](https://github.com/bsmokeee/ConcordNT/issues/2). GitHub's [assignment](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/assigning-issues-and-pull-requests-to-other-github-users) and [PR linkage](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue) features are supporting evidence, not a distributed lock.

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
- [ ] Security boundaries and the Linux-only runtime design are preserved. Apply [security policy](../SECURITY.md) and the [security design review rule](../CONTRIBUTING.md#security-design-review). Check the whole change for operational effects. Require independent human security review and explicit human approval for production.
- [ ] AI assistance and limitations are disclosed.
- [ ] Documentation and tests are updated as needed.

Record the reviewed commit, acceptance criteria, evidence, limitations and verdict on the PR. Resolve blockers and recheck affected work when the head changes. A maintainer may merge after independent review and all required checks pass. An agent may execute an explicit owner instruction to merge the named change using existing permissions. Verify the exact reviewed head before merging. Never bypass checks or grant automatic merge access. Record unavailable checks and defer any change that cannot be validated. Close the issue only after the accepted merge satisfies all criteria.

Changes to architectural boundaries require a short architecture decision record linked from the PR: context, decision, alternatives, consequences and evidence. Document disagreements in the issue/PR; the maintainer decides after review. No reinterpretation of the project's Windows/NT scope by silently altering acceptance criteria.

## 5. Upstream collaboration

Respect each project's licensing, contribution and AI-assistance policies. Read its existing issues and documentation first. Propose a small, relevant contribution only in the project's approved process. Do not bulk-open automated issues or PRs. If the upstream rejects AI-assisted code or external contributions, honor that restriction. Prefer maintained upstream fixes; keep any approved downstream divergence explicit and independently tested.

## 6. Traceability and enforcement

The GitHub issue documents the claim, prerequisites, blockers and links to PRs. The PR documents exact changes, evidence, reviewers and merge outcome. A maintainer records a follow-up issue if an accepted change exposes a separate limitation. Use the live GitHub status, not a stale local list. Claim and review policy are procedural until the repository owner configures and verifies compatible branch protection and independent reviewer access. Do not claim that a policy document technically enforces review.

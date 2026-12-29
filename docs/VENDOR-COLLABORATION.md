# Authorized vendor collaboration plan (A08 / issue #3)

Research date: 2026-12-29. Status: proposed, for independent maintainer review. No vendor has been contacted on behalf of this task. No vendor permission, endorsement, security certification, compatible game or test result is claimed.

## Purpose and boundaries

ConcordNT aims to run Windows-compatible and native Linux applications under one Linux kernel, without a guest Windows kernel, VM or CPU emulation on its supported x86-64 path. Legitimate competitive gaming is a long-term goal, not an existing capability. Prefer vendor-maintained Linux integrations and existing upstream compatibility components to reimplementing trust-sensitive proprietary drivers. Linux retains authority for hardware and system security.

Support for running a game executable is separate from permission to use its protected services. Vendor support for a particular distribution, runtime or title does not imply support for ConcordNT. No spoofing, bypass, binary alteration, security disabling, false attestation, deceptive testing, proprietary binary redistribution, or unsupported protected multiplayer. An anti-cheat is not a component to reverse engineer for this task. Never use an ordinary player's account or a public protected service as a development test environment.

## Public evidence and candidate channels

All sources below are vendor-published documents read on the research date; statements reflect the published scope, not independent verification. Recheck before outreach. The priority order is a project recommendation, not a vendor commitment.

| Candidate | Published support and limitations | Proposed contact route after review | ConcordNT status |
|---|---|---|---|
| 1. Epic / Easy Anti-Cheat (EAC) | Original Linux/Wine/Proton support is opt-in by game developers [E1, V1]. EAC Linux v2 went live in the Fortnite Linux beta announced 2026-12-02; Epic describes a distribution collaboration initiative and a Linux-native security approach. Tournament participation is not supported in that beta; broader developer rollout is planned, not established by the announcement [E2, E3]. | Epic's published distribution-maintainer address: linux-gaming@epicgames.com [E2, E3]. The EOS developer community is a secondary channel for game partners [E4]. Ask about eligibility for an early research project, its official requirements and whether a future pilot is possible. | Approval needed; no ConcordNT support verified. |
| 2. Valve / Proton and VAC | Valve documents Proton support for participating EAC and BattlEye game builds; game-side action is required. Its Proton guidance does not support Windows kernel-space anti-cheat solutions [V1]. VAC is a separate Valve service; Valve's ordinary VAC guidance is not platform certification [V3]. | Steamworks developer support / existing Valve technical contact, preferably alongside a participating publisher [V1, V2]. Ask for the correct reporting and compatibility review process; do not assume Steamworks access or a commercial relationship. | Approval needed; VAC support unknown on ConcordNT. |
| 3. BattlEye | Valve documents title-specific Proton configuration in collaboration with the vendor/developer [V1]. BattlEye publishes a licensing/contact route for developers and publishers [B1]. | A participating game publisher's BattlEye technical contact; otherwise request routing through BattlEye's published contact form [B2]. The licensing route is intended for studios/publishers, not a verified OS certification program. | Approval needed; no title verified. |
| 4. Riot Games / Vanguard | Riot's League of Legends explanation states that Linux is not officially supported and its Wine setup does not satisfy Vanguard requirements [R1]. The published VALORANT PC specifications list Windows [R2]. | Riot Developer Relations support [R3] is a public developer-services channel, not a published Vanguard integration program. Request routing to an appropriate team only if the project has a credible proposal. | Unsupported; no approved route established. |
| 5. FACEIT / ESL FACEIT Group | FACEIT's own FAQ states that its anti-cheat is available for Windows 10/11 and not for Linux or macOS [F1]. | EFG public business contact [F2]; request referral to a suitable platform-security or partnerships representative. No dedicated third-party OS integration channel was verified. | Unsupported; no approved route established. |
| 6. EA / Javelin | EA announced the transition of Apex Legends PC anti-cheat from EAC to Javelin, effective 2026-09-29 [A1]. We did not establish a Javelin Linux/ConcordNT integration program during this review. | Identify a publisher-authorized development liaison in a later follow-up; no verified platform integration channel in scope. Do not treat player support, ban appeals or public forums as authorization. | Unknown vendor route; unsupported for ConcordNT protected play. |

### Why prioritize Epic?

Epic explicitly requests engagement from Linux distribution maintainers [E2, E3]. Its v2 approach uses existing Linux platform security rather than loading a Windows anti-cheat kernel driver. This aligns with our single-kernel boundary. The announcements describe published support conditions (including secure boot and approved signed components); they do not constitute approval for an altered compatibility runtime, experimental kernel or new distribution. We must ask Epic directly what evidence and support scope it would require. Do not infer compatibility merely from using upstream Linux or Proton.

## Collaboration workflow and permission gates

| Gate | Action and exit criterion | Owner |
|---|---|---|
| G0 — public research | Record official sources, dates, contact routes, support limitations and unanswered questions. Independent review accepts this plan. No outreach or tests. | A08 contributor / maintainer |
| G1 — approve outreach | A human maintainer decides whether a named representative may send a tailored, factual introduction. Review the message, channel and public material; no confidential data, claims of certification or duplicate messages. | Maintainer |
| G2 — establish scope | Vendor and, where applicable, game publisher explicitly agree in writing to a defined collaboration scope. Confirm eligible versions, licensing, permitted environment, allowed activities, data handling, disclosure terms, support boundaries and contact owner. A generic response, public invitation or silence is not authorization to test. | Maintainer + vendor/publisher |
| G3 — readiness and independent security review | Accepted architecture and threat model (#5, #7), reproducible development baseline (#8), verified benign offline compatibility fixtures (#10, #12), approved dependencies (#1), and vendor-defined integrity requirements reviewed with #9. Provide evidence of preserved Linux security and controlled updates, without asking to weaken protection. No vendor software acquired or distributed without appropriate rights. | Engineering + security reviewer |
| G4 — authorized validation | Only proceed in vendor-supplied or explicitly permitted test conditions with agreed scope, builds, accounts, environments and stop conditions. Use original benign fixtures for ConcordNT's own tests; protected-service testing is a separate permission. Vendor evaluates its own controls. Report failures honestly and stop if permission is absent, expired or revoked. No public protected servers or personal accounts for experimental testing. | Vendor-authorized human test lead |
| G5 — publish scoped support | Publish a compatibility claim only after written vendor (and publisher where applicable) acceptance, review of reproducible permitted evidence, version/scope labeling, and explicit permission to publish supporting material. Revalidate after relevant updates; remove or suspend claims if acceptance changes. | Maintainer + independent reviewer |

G0 is the deliverable for issue #3. G1 through G5 are future, not started. No integration work or protected test is authorized by this document. If a vendor declines or cannot allocate a partner, record the outcome and keep the unsupported status; prioritize other benign platform work.

## Vendor introduction package (prepare after G1)

- Public project URL, early-stage status, intent, contact representative and reviewed architecture description.
- Explain that Linux remains the sole kernel, supported upstream interfaces are preferred, and no trust-control bypass is in scope.
- Show accepted build and release practices, reproducible benign fixture results, independent security review, provenance and issue tracking when actually available; mark missing items pending rather than inventing them.
- Ask for the appropriate official program, eligibility, permitted integration path, required documentation, readiness criteria, authorized test process, game-publisher involvement, licensing and data-handling expectations, escalation and disclosure rules.
- Request a specific next step or a referral; do not request privileged exceptions, weakened protections, proprietary implementation details or test access before permission.
- Use one designated contact, log approved correspondence privately, and follow up only at an appropriate agreed interval. Never disclose vendor confidential material in public issues.

### Draft for Epic (NOT SENT; human review required)

Subject: ConcordNT — inquiry about official Linux anti-cheat collaboration

Hello Epic Linux Gaming team,

ConcordNT (https://github.com/bsmokeee/ConcordNT) is an early-stage open-source research project aiming to make Windows-compatible and Linux applications work side by side on a single Linux kernel, using upstream technology wherever possible. We are not yet a released distribution.

We read your EAC Linux v2 distribution collaboration announcement and want to explore a legitimate future support path that preserves your security and fair-play requirements. Could you advise whether an early-stage project is eligible for technical discussion, what readiness and documentation you expect, and the appropriate channel for future authorized validation? If a participating game publisher must be involved, we would appreciate guidance on that process.

We do not seek exceptions to integrity protections or claim current EAC compatibility. We would be happy to share our public architecture and, once available and reviewed, relevant reproducible benign test evidence.

Thank you for your time,
[Maintainer-approved representative]

## Evidence checklist for later contributors (#9 and #26)

Use this record per vendor, title and specific version/scope. The fields are intentionally unfilled where no evidence exists.

- [x] Official public support statements, source URLs, access date, limitations and proposed contact routes for this initial shortlist.
- [x] Separate existing vendor-supported environments from ConcordNT's unverified status.
- [x] Identify human outreach, explicit written authorization, licensing, independent security review, validation and publication gates.
- [ ] Outreach approval, responsible representative, approved message, date and case reference.
- [ ] Written vendor/publisher decision with precise scope, expiration/revalidation conditions and applicable terms; store sensitive correspondence privately.
- [ ] Reviewed platform build/runtime, version identifiers, dependency provenance, security review reference and requirements supplied by vendor.
- [ ] Approved validation plan (scope, environment, accounts, permitted activities, stop conditions, data retention and disclosure).
- [ ] Actual results and official vendor acceptance linked through an approved evidence reference; record any exclusions, failures and remaining unknowns.
- [ ] Independent reviewer, review date, approved public compatibility wording and version-specific release decision.

Public support reporting: **unknown**, **unsupported**, **approval needed**, **authorized evaluation (not supported)**, or **vendor accepted for documented scope**. No row in this initial plan is in either of the last two states. A test successfully launching a game, a compatibility anecdote or a Steam Deck badge is not sufficient for ConcordNT. For #9, review official requirements and permission evidence; for #26, carry the same boundaries into driver-dependent support policy.

## Official source register

All accessed 2026-12-29. Sources are public reference material; this original documentation does not import proprietary materials or third-party code.

- E1 — Epic, [EOS anti-cheat Linux/Mac/Steam Deck announcement](https://onlineservices.epicgames.com/news/epic-online-services-launches-anti-cheat-support-for-linux-mac-and-steam-deck), 2021-09-23.
- E2 — Epic, [EAC Linux v2 announcement and invitation](https://onlineservices.epicgames.com/news/introducing-easy-anti-cheat-linux-v2), 2026-10-14, updated 2026-12-02.
- E3 — Epic, [Fortnite Linux beta announcement](https://onlineservices.epicgames.com/news/eac-linux-v2-brings-fortnite-to-linux-in-beta), 2026-12-02.
- E4 — Epic, [EOS developer community](https://dev.epicgames.com/community/epic-online-services).
- V1 — Valve, [Steam Hardware and Proton](https://partner.steamgames.com/doc/steamhardware/proton), sections on anti-cheat and reporting.
- V2 — Valve, [Contacting Valve / Steam](https://partner.steamgames.com/doc/help/contact?l=english).
- V3 — Valve, [Valve Anti-Cheat System](https://help.steampowered.com/en/faqs/view/571A-97DA-70E9-FF74).
- B1 — BattlEye, [About / integration inquiries](https://www.battleye.com/about/).
- B2 — BattlEye, [Contact](https://www.battleye.com/contact/).
- R1 — Riot, [Vanguard x LoL](https://www.leagueoflegends.com/en-sg/news/dev/dev-vanguard-x-lol/), Linux FAQ.
- R2 — Riot, [VALORANT PC specifications](https://playvalorant.com/en-us/specs/).
- R3 — Riot, [Developer Relations support announcement](https://www.riotgames.com/en/DevRel/new-support-site).
- F1 — FACEIT, [Anti-cheat overview and OS policy](https://support.faceit.com/hc/en-us/articles/9394666828188-What-is-FACEIT-Anti-cheat-and-how-does-it-work).
- F2 — ESL FACEIT Group, [Company contact / imprint](https://eslfaceitgroup.com/imprint/).
- A1 — EA, [Javelin anticheat transition for Apex Legends](https://www.ea.com/games/apex-legends/apex-legends/news/javelin-anticheat-announcement).

## Validation and limitations

Documentation-only research, not a software audit. Reviewed public primary-source material and compared the plan with issue #3, AGENTS.md, SECURITY.md and architecture boundaries. No SDK, game or anti-cheat binaries downloaded; no tests run, no vendor or developer contacted, no platform configuration modified. Policy and public channels may change. Independent human review is required before merge or outreach.

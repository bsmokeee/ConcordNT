# Which protected game builds could ConcordNT support?

[F02 / #9](https://github.com/bsmokeee/ConcordNT/issues/9) · Public requirements review · 2026-12-31

**No protected game session is qualified on ConcordNT.** The first question for an authorized introduction is whether Epic will assess a specific ConcordNT build under its Linux distribution program. Epic describes a Linux path and invites distribution maintainers to discuss it. No introduction has been authorized or sent as part of this review.

## Reading the evidence

A vendor can support **a middleware capability**, a publisher can enable **a particular game build**, and a vendor can recognize **a specific system configuration**. Keep three separate records. A positive answer in one column of a review cannot fill in the others. Record the title, distribution channel, game and middleware versions, OS image, kernel, runtime and play mode before assessing a particular combination.

The table uses **supported** only for a scope stated by the cited provider. **Approval needed** means there is a documented option worth discussing. **Unsupported** means ConcordNT has no approved route to offer for the stated use. Where public documentation is silent, the answer remains **unknown**. These are research decisions. The [compatibility matrix](compatibility/README.md) retains its own evidence rules.

## Evidence by product

I checked the linked first-party pages on 2026-12-31. The permission column describes a future decision by the relevant parties. No entry grants test access.

| Product and scope | Publicly supported scope or constraint | ConcordNT decision and next permission |
| --- | --- | --- |
| Epic Online Services · established Easy Anti-Cheat (EAC) | Epic documents [native Linux support](https://onlineservices.epicgames.com/news/introducing-easy-anti-cheat-linux-v2) and [developer-enabled Wine or Proton use](https://onlineservices.epicgames.com/news/epic-online-services-launches-anti-cheat-support-for-linux-mac-and-steam-deck). [Valve](https://partner.steamgames.com/doc/steamhardware/proton) describes game-build enablement. Support for a middleware version does not opt in a title. | **Approval needed.** The publisher must identify the enabled build, distribution channel and runtime. Obtain Epic and applicable publisher scope before validation. |
| Epic · EAC Linux v2 and Fortnite | [Epic’s December beta](https://onlineservices.epicgames.com/news/eac-linux-v2-brings-fortnite-to-linux-in-beta) covers the Windows game through Proton on qualifying Linux systems. Epic excludes tournaments at that announcement. Its [distribution requirements](https://onlineservices.epicgames.com/news/introducing-easy-anti-cheat-linux-v2) apply to this route. | **Approval needed** for the exact OS and beta scope. **Unsupported** for tournaments in that evidence. Confirm the current eligibility rules and obtain authorization for the exact image and launcher. Other games require separate evidence. |
| Valve · Counter-Strike 2 and VAC | The [official game listing](https://store.steampowered.com/app/730/CounterStrike_2/) identifies Valve Anti-Cheat and lists SteamOS + Linux requirements. This is title-level platform evidence. Valve’s [Proton guidance](https://partner.steamgames.com/doc/steamhardware/proton) for third-party middleware answers a different question. | **Approval needed.** ConcordNT’s eligibility for a VAC-protected session is **unknown**. Ask Valve to specify the native build and permitted evaluation scope. Do not infer permission for another server, tournament or third-party client. |
| BattlEye · participating titles | [Valve](https://partner.steamgames.com/doc/steamhardware/proton) describes Proton support with individual title configuration. [BattlEye](https://www.battleye.com/about/) directs integration inquiries to its licensing channel for developers and publishers. | **Approval needed.** A participating publisher must identify its enabled build and coordinate with BattlEye. Confirm which environments and activities both parties authorize. |
| Riot Vanguard · League of Legends and VALORANT | [Riot’s League FAQ](https://www.leagueoflegends.com/en-sg/news/dev/dev-vanguard-x-lol/) says its Wine route cannot meet Vanguard requirements. [VALORANT’s PC specifications](https://playvalorant.com/en-us/specs/) include TPM 2.0 and UEFI Secure Boot for Windows 11. Matching hardware cannot establish Linux support. | **Unsupported.** Preserve the long-term goal of a Riot-approved native Linux integration. Only Riot can establish a suitable route. Review each game separately if one becomes available. |
| FACEIT Anti-Cheat | [FACEIT’s platform policy](https://support.faceit.com/hc/en-us/articles/9394666828188-What-is-FACEIT-Anti-cheat-and-how-does-it-work) excludes Linux. Its [Windows requirements](https://support.faceit.com/hc/en-us/articles/23117181142556-Windows-Security-Requirements-FAQ) further limit supported Windows configurations, including 22H2 with Extended Security Updates for Windows 10 from October 14, 2026. | **Unsupported.** Native Linux support remains a goal requiring FACEIT’s participation. The base game’s Linux listing gives no authority to use this separate service. |
| EA Javelin · Apex Legends PC | [EA’s announcement](https://www.ea.com/games/apex-legends/apex-legends/news/javelin-anticheat-announcement) identifies a September 2026 switch from EAC to Javelin. [EA’s PC requirements](https://help.ea.com/en/articles/platforms/pc-ea-anticheat/) give a Windows 10 20H1 minimum for Javelin. The earlier middleware’s Linux path cannot establish support for this build. | **Unsupported.** A vendor-approved Linux route is **unknown**. EA must identify a supported integration and authorize the scope before any reassessment. |

## What a Linux v2 review would need

Epic’s [published requirements](https://onlineservices.epicgames.com/news/introducing-easy-anti-cheat-linux-v2) cover signed kernels and modules, TPM 2.0, Secure Boot, measured boot, IOMMU protection, kernel lockdown integrity mode, disabled kexec and BPF LSM support. Epic describes a system service during protected play and eBPF logic. This is a different deployment decision from enabling the original middleware for one game.

| Review question | Evidence still needed |
| --- | --- |
| Will Epic recognize this distribution? | Written scope for the image and boot trust chain, including key recognition and the treatment of updates. Choosing an Ubuntu base or a stock kernel alone proves neither. |
| Is the required environment acceptable? | Independent review of effective controls on the specified hardware, including the service’s authority, data access, retention, start and stop behavior, failure handling and removal. A kernel configuration checklist cannot establish runtime enforcement. |
| What can the user do if ineligible? | Explain the affected mode and official support route. Preserve ordinary Linux use, other applications, files and recovery. Do not change trust settings automatically. |
| What can be claimed? | Only the publisher’s authorized game build, launcher, runtime, mode and qualified system combination, with the agreed expiry and review conditions. |

## Permission record and stop conditions

Follow [the collaboration plan](VENDOR-COLLABORATION.md), [security design](SECURITY-DESIGN.md) and [driver policy](DRIVER-SUPPORT.md). This work reaches **G0 only**.

| Gate | Required record before advancing |
| --- | --- |
| G0 · research | Dated public evidence, uncertainties, supported scope and questions for the owner. |
| G1 · outreach | A human maintainer authorizes a named representative, message and channel. A public invitation alone cannot substitute. |
| G2 · written permission | Vendor and applicable publisher specify the exact combination, licensing, approved actions, environment, accounts, data restrictions, expiry and stop conditions. Keep correspondence private. |
| G3 · readiness | Verify the collaboration plan’s prerequisites, reproducible inputs, original benign fixtures, dependency review, privacy limits and independent security assessment. |
| G4 · validation | A vendor-authorized human lead uses only the agreed environment. Protected-service testing requires separate permission. No public protected servers or personal accounts. Stop on refusal, changed inputs, revoked or uncertain authorization. Retain only permitted evidence. |
| G5 · publication | Require written vendor and applicable publisher acceptance, explicit approval of the scoped public claim and evidence, independent review and a sanitized authorization reference. Permission to evaluate a build alone gives no right to publish support. |

The matrix rows `VND-01` to `VND-04` remain `vendor-blocked`. Neither VAC nor Javelin has a dedicated row in this snapshot. Recheck before any claim and suspend affected eligibility when coverage lapses. No vendor may be impersonated and no protection may be disabled or evaded. This review uses public documentation only. It imports no licensed material, modifies no system and involved no protected binaries, accounts or sessions. It authorizes no release.

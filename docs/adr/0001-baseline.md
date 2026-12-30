# ADR 0001 — Linux and userspace baseline (A03 / #5)

- Date: 2026-12-29
- Status: **Accepted as research only. #1, #4 and #5 are closed.**
- Scope: research-only baseline selection, not permission to implement, approve build pins, import sources, install, redistribute or release.
- Previous evidence: the #1 licensing ledger ([PR #34](https://github.com/bsmokeee/ConcordNT/pull/34)) and #4 Longene audit ([PR #36](https://github.com/bsmokeee/ConcordNT/pull/36)) were open on the research date. Both reports have since merged as research.
- The [first review](https://github.com/bsmokeee/ConcordNT/pull/37#issuecomment-8203411480) requested changes. The independent AI coordinator [re-reviewed](https://github.com/bsmokeee/ConcordNT/pull/37#issuecomment-8204526055) `57e20d661838e5851bb7665cd71604a12ac4bb8c` under [PR #67](https://github.com/bsmokeee/ConcordNT/pull/67) and passed the revised proposal. [PR #37 merged](https://github.com/bsmokeee/ConcordNT/commit/247ba32b743ae45e34889c11b645e56f9ab25e20).
- The measurements below describe the original research. Later [Ubuntu input checks](https://github.com/bsmokeee/ConcordNT/issues/8#issuecomment-8214982492) compared the verified Ubuntu Base package list with the compiler selections. The [Wine 11.0 source audit](https://github.com/bsmokeee/ConcordNT/pull/72#issuecomment-8213987232) checked the signed archive and source inventory. #8 still needs the actual package inventory, license and notice review, and build evidence.

## Proposed build baseline

| Layer | Candidate |
|---|---|
| Sole kernel | Linux **7.3 LTS**, initial snapshot **7.3.11**, unmodified upstream source |
| Secondary kernel | Linux **6.18 LTS / 6.18.71**, same architecture and permitted features |
| Forward-compatibility track | Linux **7.4** mainline, not the production baseline |
| Development/reference userspace | **Ubuntu Base 26.04.1 LTS amd64**, exact published rootfs identifier and checksum below |
| Windows-compatible runtime | **Upstream Wine 11.0** stable, x86-64 PE32+ first; reuse its current loader and server |
| NT synchronization | Stock Linux NTSync, enabled as a module in the proposed research configuration; verify Wine-supported fallback |
| Gaming comparison | **Proton 11.0-3**, reference only; later qualified integration, not included in first build |
| Native apps and devices | Native Linux ELF applications, Linux hardware drivers and normal Linux security policy |
| Initial rendering/desktop | No desktop or graphics stack required for the first console fixture; later integrate existing Wayland/X11, Vulkan/DXVK/VKD3D-Proton and PipeWire after review |

The exact source candidates and observed evidence are recorded in [baseline-candidates.json](../baseline-candidates.json). This is a **proposal, not an activated dependency lockfile**. The first build may use a supported host for unprivileged fixture preparation, but it does not validate the selected kernel until actual tests on it. Source selection, configuration and distro boot integration are separate from release signing and certification.

## 1. Kernel comparison

Kernel.org's current release and lifecycle pages [K1, K2] list the following versions on the research date. End-of-life months are projections, not guarantees.

| Series / observed release | Projected upstream EOL | NTSync evidence | Proposed disposition |
|---|---|---|---|
| 7.3 / 7.3.11 | 2028-10 | Selectable in source; not explicitly selected by defconfig | primary |
| 6.18 / 6.18.71 | 2028-12 | Selectable in source; not explicitly selected by defconfig | secondary |
| 7.4 / 7.4 | Not established | Selectable in source; not explicitly selected by defconfig | forward-test |
| 6.12 / 6.12.123 | 2028-12 | Definition present but disabled by dependency | fallback-reference-only |
| 6.6 / 6.6.166 | 2027-12 | Predates upstream usable support described by Wine [W2]; no file audit here | Do not select |
| 6.1 / 6.1.196 | 2027-12 | Predates upstream usable support; no file audit here | Do not select |

Reasons:
- 7.3 provides a newer supported longterm branch without following every short-lived mainline release. Its initial patch tag is recent as of the research date; no claim of benchmark advantage or specific hardware support is made.
- 6.18 has a longer projected maintenance window and is a mature alternative if hardware, package, driver or stability acceptance fails on 7.3. Compare actual results rather than assuming the newest kernel is better.
- 7.4 is the forward test candidate, useful for detecting upcoming compatibility changes while remaining outside the initial stable target.
- The stock 6.12.123 source does contain an NTSync Kconfig declaration, but the dependency disables normal selection. Do not modify it to bypass this condition. 6.12 is only a historical/fallback comparison on existing supported hosts; not our primary feature target. Distribution-specific backports are not assessed in this ADR.
- No RC, linux-next, unsupported old Longene kernel or modified privileged compatibility module is in scope. The accepted Longene research report ([PR #36](https://github.com/bsmokeee/ConcordNT/pull/36)) has a 44-file analysis supporting an upstream-first approach but demonstrates no working runtime; its unresolved device-dependent case remains with #26, outside the initial console fixture.

### Exact source candidate pins

The published version list was cross-checked against the version Makefiles and tag commits retrieved from the GitHub mirrors/repositories. Official kernel.org links identify the release tags; the canonical commit pages could not be retrieved in this environment. Reverify canonical signed sources, provenance and exact equivalence before any build.

| Tag | Observed commit | Source |
|---|---|---|
| v7.3.11 | `5e357b17c0c27529e0b1b9f1cf9abac3050b4d6f` | [Observed repository commit](https://github.com/gregkh/linux/commit/5e357b17c0c27529e0b1b9f1cf9abac3050b4d6f) / [canonical release tag](https://git.kernel.org/stable/h/v7.3.11) |
| v6.18.71 | `68322516d3972657bbf338e17fd1dcad276aa2ad` | [Observed repository commit](https://github.com/gregkh/linux/commit/68322516d3972657bbf338e17fd1dcad276aa2ad) / [canonical release tag](https://git.kernel.org/stable/h/v6.18.71) |
| v7.4 | `87b69755cfd30f028f8f8822a7f1ea88036f7d88` | [Observed repository commit](https://github.com/torvalds/linux/commit/87b69755cfd30f028f8f8822a7f1ea88036f7d88) / [canonical release tag](https://git.kernel.org/torvalds/h/v7.4) |
| v6.12.123 | `013075f5de70b3c9e3d12bd3fd15e18faad91552` | [Observed repository commit](https://github.com/gregkh/linux/commit/013075f5de70b3c9e3d12bd3fd15e18faad91552) / [canonical release tag](https://git.kernel.org/stable/h/v6.12.123) |

### Stock kernel configuration proposal

- Start from the selected tag's upstream `arch/x86/configs/x86_64_defconfig`, pinned source path and blob recorded in JSON. The reviewed 7.3.11 file supports x86-64-oriented distro development and contains SMP, EFI, modules, cgroups, DRM and SELinux settings; it is not a full product hardware list or final security configuration.
- For the NTSync-enabled research build, specify the upstream setting `CONFIG_NTSYNC=m`; do not patch the driver or kernel. The stock defconfig we retrieved does **not** explicitly set NTSync. In the separately built fallback reference, leave NTSync unselected and use the runtime's normal fallback. No disabling of security mechanisms on a live host.
- Validate the final resolved kernel configuration, native devices, boot, filesystem, graphics, power management, isolation, access control and required signed kernel/module support through #7/#8 and #28. Preserve normal security limits. A clean source tree does not establish a secure or vendor-accepted configuration; avoid treating the minimal defconfig as release-ready.
- Store the exact resolved configuration and hash with each build; record compiler identity, firmware and driver versions and kernel artifact checksums. Config-only changes are not kernel source patches, but still require review. Do not change host settings or load any modules during this research task.
- No VM or guest kernel is needed for the product runtime. The kernel may have capabilities unrelated to ConcordNT; their presence is not a runtime dependency. Do not require KVM, QEMU, a Windows VM, CPU instruction emulation or virtualization to execute supported x86-64 PE processes. NTSync implements synchronization semantics, not CPU emulation.

## 2. Userspace choice and release pin

**Ubuntu Base 26.04.1 LTS amd64** is the preferred initial minimal development/reference userspace, not Ubuntu Desktop and not a pre-approved redistributable OS image. Canonical publishes the base rootfs and longterm release policy (approximately April 2031 standard support; component-level coverage differs) [U1–U3]. Its small rootfs permits addition of only necessary packages and services. No idle memory or performance measurement has been made.

| Artifact field | Candidate value |
|---|---|
| Release | Ubuntu Base 26.04.1 LTS, Resolute Raccoon, amd64 |
| File | [ubuntu-base-26.04.1-base-amd64.tar.gz](https://cdimage.ubuntu.com/ubuntu-base/releases/26.04/release/ubuntu-base-26.04.1-base-amd64.tar.gz) |
| Published SHA-256 | `a496a960472ce474a59590b8987d3a1135d3cbef1991f3b1abe8cacfea8bf85a` |
| Checksum evidence | [SHA256SUMS](https://cdimage.ubuntu.com/ubuntu-base/releases/26.04/release/SHA256SUMS), [published signature file](https://cdimage.ubuntu.com/ubuntu-base/releases/26.04/release/SHA256SUMS.gpg) |
| Package reference timestamp requested | 20261228T000000Z (UTC), using documented Ubuntu snapshot service [U4]; availability and signed repository metadata still unverified |
| Complete runtime/build package lock | Pending #8 (resolve and verify exact versions/checksums plus dependencies against a reviewed snapshot) |

On the research date the SHA-256 was **publisher-listed, not computed locally**. We read the official checksum text and release directory; no rootfs binary was downloaded, checksum signature checked or rootfs unpacked. The snapshot timestamp is an explicit proposed research cutoff, not proof that the actual metadata is available. If snapshot validation or Wine build dependencies fail, consult maintainers and revise the ADR rather than silently substituting a version. Never ship a frozen obsolete package set as a security update strategy.

### Alternative userspace

| Candidate | Why consider | Why not primary now |
|---|---|---|
| Debian 13 (Trixie), amd64 | Stable package base, snapshot archive and published full support through August 2028 plus LTS through June 2030 [D1, D2]. | Published stock Wine is 10.0 [D3], so we'd still need a qualified newer Wine build. Excellent alternative if Ubuntu licensing, tooling or packaging constraints block the chosen baseline. |
| Ubuntu Base 26.04.1 | Exact published rootfs evidence, LTS horizon and documented package snapshots. | Requires independent validation of Wine 11.0 build dependencies, kernel/boot combination, licences and branding before redistribution. |
| Rolling or interim distro | Can expose recent toolchains and graphics quickly. | Adds frequent moving dependencies and greater baseline maintenance; not our first reproducible reference. |

Ubuntu's default distro-provided wine package also lists version 10.0 [U6], so it is **not** our selected runtime. Evaluate upstream Wine 11.0 in a separately staged, unprivileged build/package location, without replacing host system packages. The stock release package remains a comparison only if appropriately reviewed. #8 determines exact compiler/linker/package versions and lawful PE toolchain dependencies; the published MinGW-w64 Win64 compiler candidate [U7] is available in the package index but not installed/locked. Do not install anything or run build commands in this task.

The project remains ConcordNT, not Ubuntu-branded. Canonical publishes an IP/trademark policy [U5] for modified Ubuntu redistribution; independent review must determine component-license obligations, rebranding and any necessary permissions before producing or redistributing an image. If this creates unacceptable complexity, revisit Debian rather than assume rights. Ubuntu Base is an external reference input proposed for #8, not a permission to redistribute Canonical's modified binaries. Our kernel source proposal is upstream Linux, not a claim to be running a Canonical build or keys. The package universe and future non-free firmware are separate provenance decisions; do not bundle third-party proprietary material without rights.

## 3. NT/Win32 runtime

Wine 11.0 release notes [W1, W2] report NTSync support and new WoW64 maturity. On the research date a development Wine 12.0 release candidate was published [W3]; do not choose it as initial stable baseline. The proposed Wine 11.0 runtime mirror revision is shared with the accepted Longene research reference from #4 ([PR #36](https://github.com/bsmokeee/ConcordNT/pull/36)); it is distinct from the licensing ledger's Wine evidence revision ([PR #34](https://github.com/bsmokeee/ConcordNT/pull/34)). No vendor or security support horizon for Wine releases has been established; recheck stable releases and security notices before first use and each update.

- Wine tag `wine-11.0`, observed mirror commit `db11d0fe6a169c457e23d007e20404643d067aa8` from [GitHub mirror](https://github.com/wine-mirror/wine/commit/db11d0fe6a169c457e23d007e20404643d067aa8). Official stable release announcement [W1] and full release notes [W2] identify the release and official source tarball. Canonical GitLab access was blocked by its site protection; mirror equivalence and release artifact signatures/hashes were not independently verified. No bypass attempted.
- [Pinned source LICENSE](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/LICENSE) declares LGPL-2.1-or-later, and VERSION confirms 11.0 [W4–W6]. The merged #1 ledger recorded Wine evidence at [`4b6832c74120862389b8a273a68a00efd1fbc288`](https://github.com/wine-mirror/wine/tree/4b6832c74120862389b8a273a68a00efd1fbc288), not the proposed runtime at [`db11d0fe6a169c457e23d007e20404643d067aa8`](https://github.com/wine-mirror/wine/tree/db11d0fe6a169c457e23d007e20404643d067aa8). Its status is eligible for scoped evaluation, with build revision unset and import/redistribution approvals false.
- The [independent technical review](https://github.com/bsmokeee/ConcordNT/pull/37#issuecomment-8203411480) reports that root LICENSE and COPYING.LIB and the sampled leading comment blocks of loader/main.c and server/object.c match at those two revisions. This is a limited comparison, not package-specific license clearance. The ledger revision has a [root NOTICES.md](https://github.com/wine-mirror/wine/blob/4b6832c74120862389b8a273a68a00efd1fbc288/NOTICES.md); the reviewed [Wine 11.0 recursive tree](https://api.github.com/repos/wine-mirror/wine/git/trees/db11d0fe6a169c457e23d007e20404643d067aa8?recursive=1) (12,422 entries, not truncated) has no root NOTICES.md. Examples of separate notices at the proposed mirror revision are [Capstone](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/libs/capstone/LICENSE.TXT), [Little CMS](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/libs/lcms2/COPYING) and [XML](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/libs/xml2/COPYING). These are reviewer-reported source-tree observations, not verified archive contents or evidence that those libraries would ship.
- #8 must inventory actual files in the selected, independently authenticated source archive and resulting package(s) against the proposed revision, including paths, hashes, per-file and transitive licenses/notices, bundled libraries/fonts, dependency closure, modifications, LGPL source/relink/replace obligations and distribution method. Obtain qualified license/provenance review and explicit scope approval before importing source or producing distributable packages. At the time of this proposal, source archive identity, signatures/hashes, per-file notice audit, dependency/package lock, build revision and build results were unverified or unapproved. Release, runtime and redistribution approval remain separate and pending.
- Run the original x86-64 PE32+ console fixture as an ordinary Linux user process using the upstream loader and userspace Wine server. ELF processes remain native. No NT kernel from Microsoft or ReactOS, no proprietary Windows files. No unsupported claims about running actual unmodified Windows or arbitrary Windows drivers.
- Keep app state isolated and initial launch explicit (no global .exe registration). Make an original, desktop-independent launcher only where the existing upstream workflow needs a narrow integration. Do not fork Wine or Longene without measured evidence and a reviewed decision.
- NTSync is present in primary and secondary source and Wine 11.0 reports using the driver where available [K3, W2]. It supplies documented NT events, mutexes and semaphores, not a comprehensive NT kernel. Verify the actual resolved configuration, access according to distro-approved policy, and both supported synchronization paths on lawful fixtures (#20). No direct custom driver work is justified yet.
- WoW64/PE32 (32-bit applications) and graphics are later milestones; do not make them requirements or claims for the first PE32+ test.

### Proton reference

Valve's published [Proton 11.0-3 release](https://github.com/ValveSoftware/Proton/releases/tag/proton-11.0-3) was observed as the latest listed published non-beta stable release at this retrieval (2026-11-24). Observed repository commit `e78e12322b45bb31e95420a98d41e9aa13c2c07f`. This is a future gaming comparison reference only, not the primary desktop runtime and not a qualified package/submodule manifest. Proton's top-level licensing document explicitly identifies multiple component licenses [P2]. Verify the entire pinned component tree, package and licenses separately before gaming integration (#25/#29). Keep the first build free of game, anti-cheat or unnecessary graphics dependencies.

## 4. Architecture boundary, licensing, and vendor integrity

Linux is the only privileged kernel. A PE process invokes Wine's NT/Win32 services; Wine uses standard Linux services and compatible documented interfaces as needed. Linux-native processes do not route through the Windows API personality. Windows ABI compatibility is not an alternative kernel authority.

- The Linux release is GPL-2.0-only as a whole with the explicit Linux syscall exception; pinned COPYING and the NTSync UAPI header confirm the licensing boundary [K4]. Use compatible per-file terms and fulfill applicable corresponding-source and notice obligations on distribution. Userspace communicating through ordinary documented Linux syscalls is a separate licensing boundary, not a blanket exemption for linked/derived code. User-space Wine stays under its licensed terms. The separate original ConcordNT integration/documentation follows project policy; never relicense third-party work.
- Do not mix GPLv3-only code into the GPLv2-only kernel; do not copy Longene or restricted/reference-only upstream implementation. Approved external packages retain their own terms. Apply the accepted #1 ledger obligations to the actual selected package manifests, files, licenses, modifications and distribution method in #8 and release manifest #32. No imported or redistributed binaries/source authorized here.
- Preserve the Linux security model. #7 must define trust boundaries, signed updates, recovery, least privilege and a secure configuration before a product build. Epic's official EAC Linux v2 distribution outreach [E1] is encouraging, but Ubuntu on a custom ConcordNT kernel is not covered by any existing verification solely because of its userland. No automatic certification, signing-key trust, or protected game support follows from baseline selection.
- Vanguard and FACEIT remain explicit owner-requested goals through vendor-maintained or expressly accepted native Linux integration (#3/#7/#9/#26). No unsupported protected-service testing, bypass, impersonation, fake attestation, security disabling or unreviewed driver execution. Fail closed on protected gaming sessions when integrity is rejected; ordinary OS access, user data and recovery remain available.

## 5. Version/update policy

1. Acceptance of #1, #4 and #5 covers research only. Confirm canonical source and artifact authenticity (including signatures and hashes), the version-specific notice audit and applicable rights **before** approving build revisions or source import. Package and build locks, runtime, release and redistribution checks are still pending. The candidate JSON retains its original verification flags. Never substitute mutable branch heads.
2. Keep a source tag, immutable commit, signature/identity verification, artifact hashes, complete package dependency lock, resolved kernel config, compiler and test-environment metadata. For Ubuntu snapshots retain signed repository metadata and hash-check artifacts; update package sources to a fresh validated snapshot when new fixes are required. Do not relax signature verification or run stale images as a production strategy.
3. Check kernel stable patch updates regularly (weekly review is proposed); check Wine and distro security advisories and supported releases, promptly triaging relevant security fixes. Propose a tested version update in a focused PR; for urgent security issues prioritize timely review, not an unreviewed indefinite freeze. No auto-merge.
4. Apply updates in isolated stages; rerun benign PE/ELF and isolation tests, sync enabled/fallback, device and later graphics regression suite as applicable; record raw results and previous-good signed artifacts for rollback. Versions are per platform/scope, not claims of universal compatibility.
5. Review kernel and distro support horizons at least quarterly; plan a successor six months before projected EOL and migrate before support lapses. Review when Wine 12.0 becomes stable, but require a qualified upgrade. Reconfirm vendor scope after runtime/kernel/security-sensitive changes.

## 6. Evidence gates and downstream handoff

| Gate | Required evidence before progressing |
|---|---|
| #1 / #4 / #5 | All three research reports merged and their issues closed. Exact source selection and approval of its use remain open. No on-host changes. |
| #7 and #8 | Pending: reviewed threat boundary, rootless reproducible build instructions; confirmed canonical tags/archives, verified signatures and checksums, selected-archive/package file and license/notice inventory, applicable source import authorization, fully resolved package/config lock, reproducible logs |
| #10 | Original PE32+ console and native ELF fixtures with known marker and exit status; no proprietary binaries; record exact source/hash and toolchain |
| #12 | Actual expected PE output/status using selected Wine on selected stock Linux; ELF unaffected; normal user rights; no VM/no guest kernel dependency; report invalid input correctly |
| #20 | Correct documented synchronization semantics on authorized benign fixtures with selected and fallback configurations; matched measurements only |
| #21/#25/#29/#28/#32 | Desktop/graphics and real bare-metal image acceptance later; separate license/provenance, signed release/security review, redistribution and release authorization pending |
| #9/#26 | Explicit vendor/publisher written approval and scoped verification before support claim, with failure and recovery policy |

This issue does not perform any of those builds or tests; test execution belongs to the downstream tasks after prerequisites are met. No performance claims, vendor contacts, signature checks, system configuration changes or compatibility certification have occurred.

## 7. Source register and validation

Public sources read 2026-12-29; exact observed source file URLs and blob hashes for the four kernel candidates are in the JSON.

- K1 — [Current releases](https://www.kernel.org/)
- K2 — [Projected longterm maintenance](https://www.kernel.org/releases.html)
- K3 — [NTSync public userspace API](https://docs.kernel.org/userspace-api/ntsync.html)
- K4 — [Kernel licensing and syscall boundary](https://docs.kernel.org/process/license-rules.html)
- K5 — [Kernel internal interface stability policy](https://docs.kernel.org/process/stable-api-nonsense.html)
- W1 — [Wine 11.0 stable release](https://www.winehq.org/news/2026011301)
- W2 — [Wine 11.0 full release notes](https://list.winehq.org/hyperkitty/list/wine-releases%40list.winehq.org/message/UL6L2GJ55VYUJ5KUMBZ3TZSXRFJ52QG6/)
- W3 — [Wine 12.0 RC2 development release](https://www.winehq.org/news/2026121101)
- W4 — [Wine 11.0 license (mirror revision)](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/LICENSE)
- W5 — [Wine 11.0 source version (mirror revision)](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/VERSION)
- W6 — [Wine 11.0 README (mirror revision)](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/README.md)
- P1 — [Proton 11.0-3 published release](https://github.com/ValveSoftware/Proton/releases/tag/proton-11.0-3)
- P2 — [Proton license manifest](https://github.com/ValveSoftware/Proton/blob/e78e12322b45bb31e95420a98d41e9aa13c2c07f/LICENSE)
- U1 — [Ubuntu 26.04 LTS release notes and support horizon](https://documentation.ubuntu.com/release-notes/26.04/index.html)
- U2 — [Ubuntu Base release index](https://cdimage.ubuntu.com/ubuntu-base/releases/26.04/release/)
- U3 — [Published SHA256SUMS](https://cdimage.ubuntu.com/ubuntu-base/releases/26.04/release/SHA256SUMS)
- U4 — [Ubuntu snapshot service documentation](https://ubuntu.com/os/docs/latest/how-to/software/updates/snapshot-service/)
- U5 — [Ubuntu intellectual property policy](https://canonical.com/legal/intellectual-property-policy)
- U6 — [Ubuntu stock Wine package](https://packages.ubuntu.com/en/resolute/wine)
- U7 — [Ubuntu Win64 compiler package candidate](https://packages.ubuntu.com/en/resolute/devel/gcc-mingw-w64-x86-64)
- D1 — [Debian 13 release information](https://www.debian.org/releases/trixie/)
- D2 — [Debian package snapshot documentation](https://snapshot.debian.org/)
- D3 — [Debian Wine package](https://packages.debian.org/trixie/wine)
- E1 — [Epic EAC Linux v2 Fortnite beta / distro outreach](https://onlineservices.epicgames.com/news/eac-linux-v2-brings-fortnite-to-linux-in-beta)

Original validation (research date 2026-12-29): fetched live issue and pending PR status, read foundation architecture/roadmap/security/licensing policy, inspected pending audit findings, checked official kernel release table, compared tag commit IDs and Makefile version fields, inspected NTSync configuration and UAPI presence and exact defconfigs at four source revisions, checked Wine release/version/LICENSE, Ubuntu public rootfs checksum and support information, and Valve Proton release/tag/license metadata. Original scripted checks reconciled candidate records, exact versions, SHA formats, status flags and ADR. Follow-up: reconciled the accepted research reports ([PR #34](https://github.com/bsmokeee/ConcordNT/pull/34), [PR #36](https://github.com/bsmokeee/ConcordNT/pull/36)), reused the [independent technical review](https://github.com/bsmokeee/ConcordNT/pull/37#issuecomment-8203411480) of `d1a630f7183110b09ea47271fb3f6913530ec19b` (AI-assisted coordinator independent of the draft author; changes requested), and aligned the three documents with [PR #67](https://github.com/bsmokeee/ConcordNT/pull/67). No repeat of upstream research, downloads of binaries/archives, kernel or Wine builds, runtime test fixtures, signature verification, vendor communication or host security changes. At that stage, verification of canonical signed inputs, the selected archive and package-specific notices, full package/configuration and build checks, import, redistribution and release approvals, and runtime validation remained pending. Any revised head requires independent review by a person or separate AI reviewer under #67, with AI disclosure, specialized reviews and required checks. Authors cannot review or approve their own changes. An agent may execute a merge only on explicit owner instruction after passing review and checks and verifying the reviewed head.

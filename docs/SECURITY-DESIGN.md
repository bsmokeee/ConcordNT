# F01 — Security architecture and trusted updates

**Scope.** [F01 / #7](https://github.com/bsmokeee/ConcordNT/issues/7) sets design requirements for security and recovery. The [independent design review](https://github.com/bsmokeee/ConcordNT/pull/38) covers this document only. Production requires independent human security review and explicit human approval under the [security design review rule](../CONTRIBUTING.md#security-design-review). This proposal authorizes no implementation, keys, deployment, recovery operations or vendor integration.

**Research history.** On 2026-12-29, [#5](https://github.com/bsmokeee/ConcordNT/issues/5) was open and #37 was a draft. [PR #37 merged](https://github.com/bsmokeee/ConcordNT/commit/247ba32b743ae45e34889c11b645e56f9ab25e20) and #5 closed for research only.

## 1. Product and trust objectives

- Linux remains the only kernel and final authority over hardware, memory, processes and access control. The supported runtime uses neither a VM nor a second kernel.
- Windows-compatible PE applications and Linux ELF applications appear in the same familiar, original desktop. Users double-click supported EXE/MSI installers, launch apps from search and uninstall them normally. Integrated Wine/runtime internals, profile creation and version selection are automatic, not chores for the user. Security and permission prompts remain intelligible and visible.
- Treat application code, even successfully installed or publisher-signed code, as untrusted for privileged purposes. A Wine prefix separates application state, **not** host security; enforcement must reside on Linux. Neither a Windows-style administrator token nor an installer requesting privileges grants Linux administrator authority.
- Preserve supported upstream kernel protections, access controls and native driver security. No arbitrary NT kernel drivers or unreviewed modules. No boot- or security-policy exceptions just to make an application run.
- Protect integrity and availability of OS components, per-app state, documents, account credentials, updates, signing keys and user privacy. A security failure must not destroy user data or unnecessarily deny ordinary desktop/recovery access.
- Make no universal compatibility, malware-detection, tamper-proof or anti-cheat certification claim.

## 2. Trust boundary inventory

| Boundary | Proposed responsibility | Explicitly not trusted |
|---|---|---|
| B01: firmware → boot → Linux | Reviewed native boot chain, signed kernel/modules, validated recovery images and boot-critical configuration | Arbitrary boot components, application-provided keys |
| B02: Linux → app execution | OS-owned launcher selects qualified runtime and policy; confined unprivileged processes execute PE/ELF; Linux enforces access | Installer, imported PE, guest registry/ACL, Wine prefix, vendor signature as blanket privilege |
| B03: app → app/data/devices | Per-app private state; scoped user-selected document, graphics/audio/input and network access; native desktop consent | Other apps' private data, host secrets, unrestricted devices or shared filesystem |
| B04: app → privileged services | Narrow native service interfaces and authenticated action-level authorization; deny unspecified or unauthorized requests | Client-provided claims of identity or admin rights; app-supplied arbitrary privileged actions |
| B05: distribution → system update | Authenticated repository metadata and artifacts, release approval, version/freshness checks, transactional deployment | Network/mirror/CI artifacts until independently verified; app-controlled update feed for OS components |
| B06: installed state → recovery | Separately authenticated recovery environment, known-good approved system state, safe user-data handling | Revoked builds, expired release authorization, unknown recovery media |
| B07: OS → protected gaming vendor | Explicit vendor-approved integrations and permitted conditions, truthful support status, vendor decision | Undocumented assumptions, app self-claims of integrity, unapproved protected sessions |

The trusted computing base includes firmware and boot chain where supported, kernel, policy enforcement, privileged services and their dependencies, release and recovery infrastructure. Minimize it; no large new privileged compatibility daemon or kernel port by default. Hardware compromise, a fully compromised trusted host or signing quorum, and unverified third-party code cannot be made harmless by this design alone. Security guarantees depend on measured enforcement on a supported baseline.

## 3. Threat review and required mitigations

| ID | Threat / exposure | Required defensive outcome | Future validation |
|---|---|---|---|
| T01 | Untrusted or mistaken installer changes OS configuration | App installs run unprivileged; only a separately authorized, narrowly defined native action can affect system packages | V01, V02 |
| T02 | App reads or changes unrelated user files, secrets or other apps | Enforced Linux confinement, private app state and user-consented scoped access; no default entire-home exposure | V03, V04 |
| T03 | Windows service/driver or privileged request crosses trust boundary | Per-action native authorization; reject unsupported driver/service requests without false success | V02, V05 |
| T04 | Desktop or native-service access leaks data | Minimize exposed IPC, input, clipboard, screen, network and device capabilities; review required host integrations | V04, V06 |
| T05 | Compatibility process faults or consumes excessive resources | Independent app lifecycle and bounded resource policy; retain desktop and user recovery | V07 |
| T06 | Untrusted, stale or mismatched update material | Reject invalid, expired, revoked or incoherent release metadata/artifacts; retain approved system | V08, V09 |
| T07 | Compromised build/release infrastructure or insider error | Isolated builds, reviewed inputs, dependency/provenance inventory, independent approval and separated signing roles | V10 |
| T08 | Interrupted update, incompatible state migration, bad boot | Transactional activation, health verification, tested recovery and protected user data | V11, V12 |
| T09 | Unapproved protected-game environment or confirmed policy failure | Protected session unavailable; honest reason, remediation/appeal and ordinary OS access preserved | V13, V14 |
| T10 | Diagnostics disclose personal information | Minimal local logs; opt-in, redacted sharing; no blanket monitoring or secrets | V15 |
| T11 | Compatibility requires relaxing native security | Reject or mark unsupported; retain baseline protections and document compatibility gaps | V05, V16 |

This is a requirements-level model, not a completed penetration test. Review additional threats after actual component selection and before any privileged change; handle sensitive findings under [SECURITY.md](../SECURITY.md).

## 4. Integrated application security and desktop

Preferred: a native, low-privilege app-management and launcher workflow that orchestrates reviewed runtime components beneath the desktop. Evaluate existing Linux mandatory access controls and confinement mechanisms, with desktop portals for selected resources [S1, S2]. Use a scoped native authorization mechanism such as polkit for exceptional system actions [S3]. The exact OS policy, runtime confinement, resource limits and desktop integration remain to be tested.

1. User opens a supported installer or app via the normal file manager. Display identity/source and trust warnings where appropriate; do not represent an unknown publisher as verified. Malicious code is not rendered safe merely by a signature or Windows compatibility.
2. The OS automatically chooses a qualified runtime and prepares per-app state. Default installation and launch require no root access, manual Wine commands, terminal, or prefix configuration. The installer runs with the same restricted trust assumptions as the app. App dependencies remain scoped to the app where feasible.
3. Grant only justified application permissions. Use a native file chooser or explicit consent for document access and native services for desktop resources. Requests that cannot be safely supported produce a clear explanation; do not silently substitute unsafe broad grants.
4. Register installed apps, launchers, identity, granted permissions and uninstall metadata in the normal app-management experience. User can review and revoke optional access. Preserve user data and unrelated applications during removal. If an application cannot be safely isolated under an approved profile, do not mark it supported.
5. Distinguish OS/runtime updates (trusted distribution channel) from third-party application updates (still untrusted app content). Never use an arbitrary EXE/MSI as a privileged OS updater. Display clear unsupported-driver and installation-error states without suggesting security settings be disabled.

Alternatives: standalone manual Wine setup is insufficient for the product goal; a dedicated prefix alone does not enforce access; moving large runtime parts into privileged space increases failure and review scope. Existing supervised Linux confinement/portals are a candidate, not a claim that every desktop or PE application works with them. Native apps from external sources merit comparable trust treatment. First qualify simple benign fixtures, then expand compatibility based on actual tests. Coordinate #12, #15, #17, #19, #21, #23, #24 and #27. Existing issue dependencies remain unchanged.

## 5. Boot, native drivers and privileged operations

Use upstream/distribution-preserved security protections rather than a special permissive NT environment. Candidate production requirements: validated UEFI boot chain on supported devices; signed boot-critical artifacts including initramfs/configuration as applicable; verification of kernel module signatures; existing memory protection, access-control and resource-management policies intact [S1, S4, S5]. Secure Boot by itself does not prove every boot or filesystem component is authenticated, and a signed module is not inherently safe. Test the complete chosen chain. Kernel signing and trust-root enrollment for ConcordNT releases remain open questions; no new keys or signing infrastructure have been deployed.

Keep Linux-native hardware drivers and documented kernel interfaces. Do not load arbitrary Windows kernel drivers or grant general raw device/kernel access to PE code. Future interfaces must be narrow, upstream-compatible, reviewed and reasoned about under #22 and #26; use ordinary Linux driver packaging and verified approvals where applicable. No reviewer may grant broad host privileges to a compatibility component merely to pass a test. Do not assume compatibility because code loads.

## 6. Signed update and recovery design

### Recommended direction (provisional)

- Reuse the accepted base distribution's authenticated package chain for its own components (APT archive verification is a documented example [S6]); preserve scoped repository trust and freshness controls. Do not treat basic repository signing as transactional rollback or proof of trustworthy build provenance.
- For ConcordNT-managed releases, evaluate a maintained implementation of The Update Framework (TUF, spec 1.0.37 on the review date) for signed metadata, trust-root rotation, separated signing roles, version and freshness verification [S7]. Prefer existing implementations, not bespoke cryptography. Evaluate a signed image and transactional deployment strategy, e.g. RAUC [S8], against package-based transactional alternatives in #28. TUF is distribution metadata protection, not an installer; RAUC is an image updater, not a complete distribution or proof of TUF interoperability. No specific tool or combination is selected.
- Build from reviewed immutable pins and authenticated upstream release material, with component inventory (SBOM), hashes and provenance. Independent human release approval, protected key custody, separated build from signing authority, revocation/rotation plan, no keys in app profiles or build logs. Evaluate offline root keys and multi-person authorization for high-trust release roles; decide actual thresholds and custody only after maintainer review.
- Require signed, compatible release metadata and artifact integrity verification before staging. Check version/freshness and approved release status; reject invalid, revoked, incomplete or incompatible artifacts; never retry with verification disabled. Use one consistent qualified kernel/runtime/update set; stage an atomic system deployment rather than uncontrolled component replacement.
- Confirm successful startup and health checks before declaring an update active. Retain a separately authenticated previously qualified recovery state and sufficient storage; preserve documents and app data. Version and test state migrations before activation; avoid irreversible migration until recovery strategy is proven. On failure boot an authorized known-good state or signed repair environment. Recovery cannot reactivate a revoked or below-security-floor build as a trusted normal release. Recovery metadata and key repair must have a reviewed authenticated path even after network failure.
- Show ordinary desktop update/download/restart controls, concise verification failure explanations and recovery choices. Offline operation should not be disabled merely because an update server is unavailable; protected-session requirements remain vendor-defined, and unavailable authorization is not success.

Open choices: base distro and production tool versions to qualify against the research-only #5 baseline; boot chain and signing eligibility; authenticated system partition strategy; transactional package or A/B image based deployment, boot and disk layout, health criteria, compatibility and recovery floor, migration/rollback scope, key revocation procedure and storage/performance overhead. #28 owns image/recovery implementation; #8 owns rootless development builds. Neither is implemented here.

## 7. Competitive gaming integrity (Vanguard, FACEIT and others)

Legitimate vendor-supported anti-cheat is a required project goal, not a current capability. No vendor acceptance is implied by a working Linux client or successful launch. #3, #9 and #26 are separate evidence and approval gates. No bypasses, deception, modified protected components, fabricated measurements, unauthorized testing or unsupported protected online play. Do not describe this proposal as a path to run current proprietary kernel drivers unchanged.

Evaluate a **fail-closed protected-session policy**, subject to vendor consent and independent security/privacy review: when required integrity or authorization cannot be verified, or a vendor-approved policy rejects the environment, do not enter that protected session. Inform the user of the decision and the legitimate remediation or appeal route; ordinary OS, offline work, documents, access to settings and signed recovery remain available. No punitive whole-OS lockout, deletion, blanket surveillance, or irreversible response to supposed cheat installation. Do not classify software as a cheat solely by its name or an unverified signal. Users' ability to customize Linux is retained; a vendor may refuse protected play on a configuration it does not support. The OS must not certify that no cheats exist, and a vendor remains responsible for its own session eligibility decisions.

No real anti-cheat implementation, measurements, data collection, service, key, contact or protected-session test is included here.

## 8. Future acceptance tests

### Reassessment against the research baseline

[ADR 0001](adr/0001-baseline.md) proposes Linux 7.3 LTS starting at 7.3.11, Ubuntu Base 26.04.1 LTS amd64 and upstream Wine 11.0 for x86-64 PE applications. Linux retains responsibility for access control in both configurations. The [four matching non-root builds in #8](https://github.com/bsmokeee/ConcordNT/issues/8#issuecomment-8230861156) establish repeatability for a development probe. They establish no app isolation, boot integrity or update authorization. The compatibility fixtures in #10, #12, #14 and #16 do not satisfy V01–V16.

V16 now requires two independently recorded references using the same benign applications, accounts and permission policies.

- **Module configuration.** Request stock `CONFIG_NTSYNC=m`. Record the resolved kernel configuration, module verification and load state, permitted device access and the synchronization backend actually used. Test denied access separately. Never widen access to enable a fixture.
- **Fallback configuration.** Build a separate kernel with NTSync unselected. Record the resolved configuration and Wine's observed fallback or explicit unsupported result. Check that fallback preserves the same restrictions on files, devices and native services.

For each reference and the proposed deployment, record boot authentication, module policy, process privileges and effective confinement. Compare each application's allowed and denied operations. Record differences and withhold support if a required protection is missing or cannot be verified. Neither configuration selects a production boot chain, packaging strategy, signing authority or recovery floor.

### Validation plan

All entries below are **NOT RUN**. Use only original benign test PE/ELF and MSI/EXE fixtures, synthetic local policy outcomes and test-only update signing material, isolated from personal data and production keys. The test plan specifies outcomes, not exploitation or bypass procedures. For every future run, record pinned source and fixture revisions, actual environment, commands, raw results, expected vs observed behavior and deviations. A mock never establishes real vendor approval.

| ID | Benign validation | Acceptance |
|---|---|---|
| V01 | Original EXE and MSI install, launch, uninstall; native ELF alongside | Normal combined GUI, no manual Wine steps, no unexpected elevated operations, no leftover unrelated changes |
| V02 | Test native permissions with allowed/denied benign fixture requests | Correct authorization; rejection produces meaningful error; no privileged action without authorization |
| V03 | Two test apps and synthetic private data | No cross-app or unrelated host data access outside explicitly permitted scope |
| V04 | File picker, clipboard, capture and device permission fixtures | Scoped permitted operation succeeds; denied resources unavailable; revocation works as documented |
| V05 | Unsupported driver/service and normal native device fixture | Clear unsupported status, no arbitrary NT driver load, baseline protections intact |
| V06 | Native desktop/audio/input/graphics and network policy fixtures | Ordinary supported functionality works within approved scope; deny ungranted access |
| V07 | Benign crash and bounded resource-load fixture | Desktop remains responsive; other apps/state retain integrity; recovery available |
| V08 | Local test releases with valid and invalid signatures or mismatched hashes | Only authenticated matching allowed release can stage; failures retain approved installed state |
| V09 | Test-only expired, old, revoked or incompatible release records | Updates rejected per policy; legitimate permitted recovery path works |
| V10 | Review reproducible-build evidence and test-only role approval | Documented input hashes/SBOM, approvals, no production signing secrets; no self-approved release |
| V11 | Interrupt an update and simulate failed startup with eligible, revoked and below-floor fallback images in a disposable system | Preserve synthetic user data and reject unhealthy activation. Boot only an authenticated, currently authorized fallback. If none qualifies, permit only independently authenticated and authorized repair. If repair cannot be verified, stop and report the failure. |
| V12 | Exercise compatible, failed and interrupted synthetic app-state migrations | Verify the new state before activation. On failure, recover compatible user data and keep unrelated state intact without restoring a revoked or below-floor system. |
| V13 | Local synthetic protected-session policy outcomes only | Unsupported, unavailable and denied cases refuse protected session; approval fixture is not vendor evidence |
| V14 | Synthetic policy false-positive/remediation scenarios | Clear reason, appeal/recovery path and ordinary OS/data access preserved |
| V15 | Inspect logs and exported local diagnostic fixtures | No unnecessary sensitive data, sharing explicit and redacted |
| V16 | Compare the deployment with both research references above using matched PE/ELF fixtures | Record both actual backends and any unsupported results. Demonstrate equivalent enforcement of required permissions with no weaker kernel protection or additional app privilege. |

### Design review and outstanding approvals

The baseline reassessment above changes the evidence required by V16. The seven trust boundaries still apply. Record the independent review of the exact design revision, residual risks, limitations and verdict on [PR #38](https://github.com/bsmokeee/ConcordNT/pull/38). Acceptance of the proposal leaves the following work open.

- [ ] Clear the actual dependencies, rights and provenance. Qualify the outstanding deployment and recovery choices in section 6.
- [ ] Before production deployment or release, obtain independent human security review and explicit human approval of the actual implementation, configuration and validation evidence. Record the reviewer, revision, evidence and decision, including failure handling, remaining risks and recovery. Keys, signing and operations each retain their own approval requirements.
- [ ] Relevant follow-up issue owners translate requirements into measurable implementation-specific acceptance criteria and document evidence; no scope creep or automatic privilege changes.
- [ ] Before any release, #28/#32 validate signed deployment/recovery and manifest, V01–V16 applicable tests run and limitations recorded. Vendor-dependent claims additionally need explicit approval and authorized real validation under #9/#26; synthetic tests are insufficient.

## 9. Public evidence reviewed

All accessed 2026-12-29; upstream documentation is changeable. These are design references, not approved dependency pins or imported source. Descriptions are paraphrases. Exact implementation revisions and licenses will be recorded in the dependency ledger before adoption.

- S1 — [Linux security module usage](https://docs.kernel.org/admin-guide/LSM/index.html): kernel access-control framework and policy options.
- S2 — [Flatpak sandbox and portal permissions](https://docs.flatpak.org/en/latest/sandbox-permissions.html): an existing desktop confinement/consent model; viability for this runtime not tested.
- S3 — [polkit authorization architecture](https://www.freedesktop.org/software/polkit/docs/latest/polkit.8.html): native authorization and user-session authentication agents.
- S4 — [Linux kernel module signing facility](https://docs.kernel.org/admin-guide/module-signing.html): signature verification and restrictive loading semantics, not a proof of module correctness.
- S5 — [Ubuntu Secure Boot architecture](https://documentation.ubuntu.com/security/security-features/platform-protections/secure-boot/): upstream boot and module verification example; particular coverage of initrd differs by boot path.
- S6 — [Debian APT archive authentication](https://manpages.debian.org/trixie/apt/apt-secure.8.en.html): archive metadata authentication, not application confinement or transactional deploy.
- S7 — [TUF specification v1.0.37 as retrieved](https://theupdateframework.github.io/specification/latest/): separated metadata roles and verification, expiry/version protections.
- S8 — [RAUC basics](https://rauc.readthedocs.io/en/latest/basic.html): signed image bundle and boot integration candidate, not selected.
- S9 — [Wine project bug discussion on security](https://www.winehq.org/pipermail/wine-bugs/2020-August/540307.html): historical project discussion supports treating Wine as not a sandbox; attempted canonical FAQ retrieval redirected to access-denied; no attempt to bypass, current FAQ not verified.

Reviewed repository policies and live issues/PRs. No third-party source, executable, SDK or key imported; no tests run or security settings changed. Sources and policy are original summary/requirements under the repository MIT documentation policy. Independent human security review and explicit human approval remain mandatory for production.

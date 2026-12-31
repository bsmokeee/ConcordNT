# Driver-dependent software support

[F03 / #26](https://github.com/bsmokeee/ConcordNT/issues/26) · Development policy · 2026-12-31

**Decide support for each requested function.** A working mouse does not establish that its configuration utility can change firmware. Launching a game does not establish eligibility for its protected sessions. Keep separately supported functions available when they can run safely on their own.

## Which paths qualify for evaluation?

| Request | Candidate path | Boundary and failure |
| --- | --- | --- |
| Ordinary device use | A maintained Linux driver and an existing desktop or native service interface. For example, deliver pointer events through the user’s session. | Linux controls the device. Successful enumeration alone proves neither data delivery nor access to other features. |
| Settings or optional device features | A documented, versioned user-space API with narrow operations, normal authorization and a defined way to verify the result. | Check the specific device, operation and current permissions. A read grants no write authority. If a device or service changes, retire the selection and require a new observation. |
| Vendor-dependent feature | A genuine vendor-maintained or explicitly approved Linux-compatible integration for the exact product and use. | Verify scope, licensing, data use, review, tests and expiry. An optional helper must not expand unrelated apps’ access. Decline when an essential dependency cannot be met. |
| New native Linux driver | Separate upstream and distribution review of provenance, maintenance, hardware IDs, privileges, signing, update and recovery. | A signature alone cannot establish compatibility or safety. An app installer cannot load modules or change the system trust policy. This document admits no new driver. |
| Windows kernel driver | No Windows kernel execution path. Ask whether a supported native implementation supplies the function. | Reject the kernel-dependent operation explicitly. Arbitrary unreviewed Windows kernel drivers remain unsupported. Never report simulated driver success. |

Keep Linux as the only kernel, with the [documented interface boundary](adr/0002-linux-interfaces.md). An ordinary application has no general right to raw devices, input from another session, kernel memory or elevated permissions. [The hardware matrix](HARDWARE-CAPABILITIES.md) separates detection, authority, verified effect and restoration. Apply those distinctions to both native and Windows-compatible apps. If a package requires an excluded component, refuse it before installation when known. A separate mode is eligible only when the supplier supports it and it preserves all required protections.

## Decision and recovery

1. **Identify the function.** Record the app build, requested operation, applicable device class and firmware version, runtime, Linux kernel and driver version, interface version and declared data purpose. Avoid personal identifiers. Never infer support from a filename, device model, signature or parent process.
2. **Check authority.** Use the least privileged documented interface for the current user and session. Separate OS authorization, vendor or publisher approval where required, and permission to publish results. None implies another. A known policy refusal stays a refusal. An unexplained failure stays unknown.
3. **Validate the exact scope.** Reproduce allowed and refused cases on authorized fixtures. Include missing dependencies, changed permissions, disconnect, service restart, cleanup and data preservation. Record native failures at their actual API boundary. Verify both the intended effect and absence of unexpected access. Preserve the last verified state separately from the current observation.
4. **Recover conservatively.** If a write’s outcome is unknown, stop and read back through the authorized owner. Do not resubmit automatically. Reversal needs its own authorization, a known prior state and verification. When inspection is impossible, say so. Leave unrelated devices, apps, files, settings and recovery available.
5. **Requalify changes.** Suspend the affected claim when the approved scope expires, is revoked or no longer covers a changed build, driver, kernel, service or policy. Recheck the scope and evidence before restoring it. Never use an older approval to continue an ineligible session.

If ordinary movement still works, the user can act on a short message like this.

> Your mouse still works. This version can’t change the side buttons. You can keep using the current settings or check supported models.

Show the affected function and a legitimate next step in the owning app. Make the message reachable by keyboard and assistive technology. Avoid prompts to weaken security or install an unverified driver.

## Protected sessions and vendor decisions

Riot Vanguard and FACEIT Anti-Cheat remain long-term native Linux objectives on this single-kernel design without a VM. [The owner’s scope](https://github.com/bsmokeee/ConcordNT/issues/26#issuecomment-8200707164) requires genuine vendor participation. [Valve’s Proton guidance](https://partner.steamgames.com/doc/steamhardware/proton) illustrates why middleware availability alone cannot qualify a particular EAC or BattlEye game build.

Apply [the existing collaboration gates](VENDOR-COLLABORATION.md) in order. Public research (G0) permits no outreach. A human maintainer must authorize a specific introduction (G1). Obtain written vendor and applicable publisher scope (G2), complete readiness and independent security review (G3), then validate only in explicitly authorized conditions (G4). G5 requires separate approval of the scoped claim and the supporting material. [F02 / #9](https://github.com/bsmokeee/ConcordNT/issues/9) evaluates vendor-specific requirements.

When required approval or reliable eligibility evidence is missing, do not enter protected play. Respect the vendor’s decision and provide the official support or appeal route. Never impersonate a platform, falsify attestation, disable controls or treat an unknown signal as proof of misconduct. No blanket monitoring, punitive system lockout or data deletion. Preserve ordinary OS access under the [security design](SECURITY-DESIGN.md).

## Decision checks

These are synthetic policy examples. They make no assertion about a real device or title.

| Given | Expected decision |
| --- | --- |
| A supported pointer works but the side-button tool requires a Windows kernel driver | Keep ordinary input. Refuse the customization path. |
| A settings API returns access denied | Preserve the denial. Never seek broader raw device access. |
| A device disappears after a settings request and another of the same model appears | Report an unknown outcome for the original. Do not write to its replacement. |
| A signed module lacks a maintenance and recovery review | Defer admission. Keep current policy intact. |
| A publisher permits validation for one build only | Stay within that exact test scope after G3. A second build and public claims remain outside it. |
| Approval expired but a cached launch still works | Suspend the affected claim and refuse protected entry pending fresh approval and evidence. |

I checked the [compatibility matrix](compatibility/compatibility-matrix.json) against its [evidence rules](compatibility/README.md). `DRV-01` stays `unsupported` by policy. `VND-01` Vanguard, `VND-02` FACEIT, `VND-03` Easy Anti-Cheat and `VND-04` BattlEye stay `vendor-blocked` for ConcordNT. All four lack a recorded authorization reference. Keep unmeasured capabilities `untested`. Only a separately reviewed evidence update can establish `partial` or `implemented` for the measured scope.

## Evidence boundary

I consulted the Linux [HID overview](https://github.com/torvalds/linux/blob/ec4bfec84a86f7dc056c3d44d7bf27e394e2c2d7/Documentation/hid/hidintro.rst), [input interfaces](https://github.com/torvalds/linux/blob/ec4bfec84a86f7dc056c3d44d7bf27e394e2c2d7/Documentation/input/input.rst), [module signing](https://github.com/torvalds/linux/blob/ec4bfec84a86f7dc056c3d44d7bf27e394e2c2d7/Documentation/admin-guide/module-signing.rst) and [security framework](https://github.com/torvalds/linux/blob/ec4bfec84a86f7dc056c3d44d7bf27e394e2c2d7/Documentation/security/lsm.rst) at `ec4bfec84a86f7dc056c3d44d7bf27e394e2c2d7`. These explain kernel responsibilities and checks. See the [license ledger](DEPENDENCY-LEDGER.md) for Linux’s GPL-2.0-only scope, syscall note and file-specific terms. Valve guidance is public documentation consulted on 2026-12-31. No code, drivers, assets or redistribution rights are imported. No vendor outreach, device access, binaries or protected sessions were involved. This policy grants no production or release authorization.

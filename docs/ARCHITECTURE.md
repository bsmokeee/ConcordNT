# Architecture proposal

## 1. Product boundary

Linux is the sole privileged system authority. An independent NT/Win32 personality provides Windows-compatible execution and services on the same machine as Linux-native applications. A product build must have no guest OS, KVM, QEMU or CPU emulation dependency in its supported x86-64 runtime. Isolated test environments may be used during development; this does not change the product architecture.

```text
 Windows PE executables              Linux ELF executables
          |                                   |
 Win32/NT user-space runtime            Native Linux libraries
          |                                   |
 NT object / service coordination       Linux system services
          |             |                     |
          +---- Documented Linux UAPI --------+
                       |
    Upstream Linux kernel + narrow reviewed NT primitives (e.g. NTSync)
                       |
    Linux-native CPU, GPU, storage, networking, security, power management
```

## 2. Baseline (proposed, 2026-12-29)

- Linux 7.3 LTS primary; Linux 6.18 LTS secondary; latest upstream mainline (7.4 on the research date) forward-compatibility track. Reconfirm supported release series before release.
- x86-64 PE32+ initially; 32-bit PE/WoW64 after core semantics are validated.
- An upstream-based userspace distribution, not a fork of obsolete Longene.
- Existing hardware drivers, graphics stack, compositor, audio, networking, package management and Linux security remain authoritative.
- Use a reproducible pinned dependency manifest; update each dependency independently with integration tests.

Proposed exact release and userspace candidates, source pins, configuration requirements, and update policy are in [ADR 0001](adr/0001-baseline.md) and the [candidate manifest](baseline-candidates.json). The prerequisite research reports are accepted and merged: #1 licensing ledger ([PR #34](https://github.com/bsmokeee/ConcordNT/pull/34)) and #4 Longene audit ([PR #36](https://github.com/bsmokeee/ConcordNT/pull/36)); both issues are closed. ADR 0001 and the candidate manifest remain proposed, with [independent technical review](https://github.com/bsmokeee/ConcordNT/pull/37#issuecomment-8203411480) changes awaiting independent re-review under [PR #67](https://github.com/bsmokeee/ConcordNT/pull/67). The review may be performed by an independent person or separate AI reviewer (disclose AI involvement); owner-directed merge authority and all required specialized reviews/checks remain intact. Acceptance of the reports is not approval of source import, build pins, artifact/signature verification, runtime compatibility, redistribution or release. These gates remain open, including the exact Wine 11.0 package notice inventory in #8.

Source: https://www.kernel.org/releases.html and https://www.kernel.org/ . Upstream dates and maintenance windows may change.

## 3. Subsystems

| Subsystem | Default strategy | Critical acceptance property |
|---|---|---|
| Executable loader and runtime | Reuse Wine loader/lib APIs or a reviewed compatible boundary; evaluate alternatives with parity tests | PE32+ loads and runs a native process with correct calling conventions, imports, TLS/exceptions |
| NT handles and object semantics | Reuse proven Wine mechanisms; selectively improve Linux-backed paths | Correct lifetime, permissions, waits, inheritance, cross-process behavior |
| Synchronization | Upstream NTSync when enabled, supported fallback when absent | Validated object semantics and no regression from baseline |
| Memory/process/thread | Linux scheduler and MM with userspace NT semantics | Isolation, correct allocation and lifecycle |
| File/registry/services | Native filesystem plus Windows semantic adapters in user space | Case/path semantics, locking/access rights, crash-safe registry, service lifecycle |
| Graphics | Wine/Proton-compatible interfaces, DXVK and VKD3D-Proton on Vulkan | Actual rendering, correctness and frame pacing |
| Audio/input/desktop | Native PipeWire, Wayland/Xwayland, existing Linux input APIs | Consistent interaction with application and host boundaries |
| Installation | Reuse MSI tooling and tested package/service integration | Nonprivileged, reversible, isolated install/uninstall |
| Security | Linux policies, signed components, minimal privileges, permission broker as necessary | No weakening of OS security |
| Driver-dependent software | Linux native drivers first; separate feasibility and vendor-approved interfaces research | Explicitly permitted compatibility; no unsafe arbitrary kernel execution |
| Anti-cheat | Official vendor-supported client modules or explicitly approved integration | Written vendor acceptance + permitted validation; never infer from launch success |

## 4. Why not port the entire Longene module?
The older kernel port used dated, non-stable kernel internals and moved broad Wine server functions into privileged space. Even its later kernel-module model requires a modern re-evaluation. Its NT design and its historical attempts at shared objects are valuable research, not production-ready code. Directly importing an entire historical module increases the maintenance burden and crash impact. Use a userspace-first reference and selectively move measured, narrowly bounded NT semantics into Linux through reviewed interfaces. Target upstream acceptance.

Linux internal driver interfaces are not promised stable; userspace interfaces are separated for a reason. See https://github.com/torvalds/linux/blob/master/Documentation/process/stable-api-nonsense.rst and https://docs.kernel.org/admin-guide/syscall-user-dispatch.html .

## 5. Product success definition
- Native PE/ELF side by side, no VM or guest kernel; documented process/service architecture.
- Correctness measured against licensed reference Windows behavior, reproducible test corpus and current Wine/Proton baseline.
- Demonstrated GUI and installation workflows.
- Measured resource, latency and performance results on matched hardware, not assumptions about speed.
- Audited kernel/userspace boundary with no unsupported privilege grants or misleading success.
- Explicit compatibility statuses per app and vendor; kernel-level anti-cheat remains an important long-term externally dependent requirement, not a release claim until verified.

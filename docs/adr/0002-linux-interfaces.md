# ADR 0002 · Keep the Linux interface narrow and stable

**Decision for development** · [C06 / #22](https://github.com/bsmokeee/ConcordNT/issues/22) · 2026-12-31

## Decision

Keep one stock Linux kernel. Use its documented interfaces from an unprivileged runtime. Adopt the existing NTSync interface as an optional synchronization backend for further qualification. Keep Wine’s device-absent path in the test matrix. **Add zero ConcordNT kernel calls, modules or private control operations.** No measured gap in the current fixtures requires one.

The stable boundary is the behavior an application can rely on. The same supported operation must preserve its results, errors, ownership and side effects across qualified backends. Freeze those expectations for each supported profile. A later change must preserve old callers or introduce a separately qualified profile and a migration decision. Kernel and runtime builds can receive updates. A build identifier alone cannot grant support.

| Responsibility | Owner | Boundary |
| --- | --- | --- |
| Process credentials, memory protection, file and device access | Linux | Ordinary Linux access checks and documented user interfaces apply to every process. |
| PE loading, NT handles and names, service and registry semantics | Wine in user space | Keep these in the maintained loader, libraries and server. Translate errors at the runtime boundary. |
| Event, mutex, semaphore and multi-object waits | Wine, optionally using stock NTSync | Let Wine select and operate the backend. ConcordNT does not assign kernel object numbers, expose a new app ABI or implement a second wait manager. |
| Launch and compatibility decisions | Unprivileged desktop and runtime integration | Select a tested profile, report unavailable operations and retain the same access policy on every path. Driver-dependent software has a separate [policy task](https://github.com/bsmokeee/ConcordNT/issues/26). |

This follows the [Longene audit](../LONGENE-AUDIT.md), [baseline decision](0001-baseline.md) and [security design](../SECURITY-DESIGN.md). A broad kernel personality would move parsers, object policy and application failures into a privileged maintenance domain. The [kernel interface policy](https://github.com/torvalds/linux/blob/ec4bfec84a86f7dc056c3d44d7bf27e394e2c2d7/Documentation/process/stable-api-nonsense.rst) distinguishes the user ABI from internal kernel interfaces. No internal hooks, layout dependencies, out-of-tree NT subsystem or arbitrary Windows kernel drivers are required.

## What the measurements justify

[C02](../../tests/c02/README.md) used the same x64 image on Windows 10.0.19044 and Wine 11.0 with the Ubuntu 7.3.0-23-generic guest kernel. All five semantic runs agreed byte for byte, one native and a traced and untraced run for each Wine path. All four output groups matched. The [checker](../../tests/c02/check.py) also requires independent trace evidence.

| Observable | Measured outcome | Remaining gap |
| --- | --- | --- |
| Events | Manual reset and single automatic consumption matched. | Concurrent wake order and fairness. |
| Semaphore | Overflow refused, two tokens remained. | Cross-process contention. |
| Mutex | Recursion, non-owner refusal and handoff matched. | Ownership after a thread exits. |
| Wait-all | Timeout preserved state, success consumed it. | Alert delivery, abandoned ownership and competing waiters. |

With the driver, the trace includes all three creation requests and the ordered timeout and success pair. Without the device it shows an open returning `ENOENT` and no NTSync requests. These are two observed cases. The absent device in a guest with the module unloaded leaves the separate kernel build with NTSync unselected, permission denial and mid-session loss untested.

C02’s three untraced rounds of 256 uncontended pairs per primitive gave these median microseconds per pair. The order is event, mutex, semaphore.

| Wine guest condition | Event | Mutex | Semaphore |
| --- | ---: | ---: | ---: |
| Device absent | 392.992 | 431.583 | 414.116 |
| NTSync available | 10.764 | 12.406 | 8.693 |

These figures justify a controlled hardware comparison. One virtual CPU under software emulation cannot establish a desktop speedup or a frame-time target. A trace from a separate process cannot identify every call in a timed run. The [proposed baseline](0001-baseline.md) includes upstream 7.3.11 and 6.18.71. The distro build does not qualify either exact upstream tree.

## Why these interfaces

- **NTSync.** The [v2 upstream proposal](https://list.winehq.org/hyperkitty/list/wine-devel%40list.winehq.org/thread/VQJN5WSZLFTC4W4XIUD4J53PJYQHAEQU/) explains why wait-all needs coordinated acquisition. Use the merged [contract](https://github.com/torvalds/linux/blob/ec4bfec84a86f7dc056c3d44d7bf27e394e2c2d7/Documentation/userspace-api/ntsync.rst) and [UAPI header](https://github.com/torvalds/linux/blob/ec4bfec84a86f7dc056c3d44d7bf27e394e2c2d7/include/uapi/linux/ntsync.h), never a draft request number. A separate open file description on the device creates a separate instance. Objects used together must belong to one instance. The [Wine server](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/server/inproc_sync.c) caches the device open and creates objects. Wine’s [wait implementation](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/ntdll/unix/sync.c) selects the appropriate request and maps terminal statuses. A successful open alone says nothing about a complete operation.
- **Wait on multiple futexes.** [`futex_waitv`](https://github.com/torvalds/linux/blob/ec4bfec84a86f7dc056c3d44d7bf27e394e2c2d7/Documentation/userspace-api/futex2.rst) can report the index of a woken futex. That alone cannot atomically acquire an entire mixed set of NT objects. Acquiring them one by one could consume a token before a later timeout. Keep user-space coordination where needed.
- **Syscall User Dispatch.** [This per-thread facility](https://github.com/torvalds/linux/blob/ec4bfec84a86f7dc056c3d44d7bf27e394e2c2d7/Documentation/admin-guide/syscall-user-dispatch.rst) can help compatibility runtimes redirect calls. It supplies no authorization boundary. No new requirement follows from C02. If a future profile depends on it, exercise signal return, nested signals and child initialization after fork or exec. Successful setup cannot establish those behaviors.
- **A new interface.** Defer. First reproduce a missing semantic or a material cost on supported hardware. Compare against stock Wine and existing Linux interfaces. Follow the [upstream interface review process](https://github.com/torvalds/linux/blob/ec4bfec84a86f7dc056c3d44d7bf27e394e2c2d7/Documentation/process/adding-syscalls.rst) with maintainers, including an extensible ABI, old-caller behavior, resource limits, documentation and selftests. A proposal stays experimental until merged upstream and independently qualified on the target builds.

## Failure and recovery rules

These are admission criteria for future profiles. The desktop does not currently enforce them.

| Observation | Required response |
| --- | --- |
| Device absent at startup in a known configuration | Allow a fresh session on a separately tested Wine fallback with the same policy. If unavailable, refuse the affected operation. Absence never permits skipping synchronization. |
| Device present but access denied, or policy hides it | Preserve the denial and distinguish an unknown cause from proven absence. Do not widen permissions, load a module, elevate the app or route around policy. Hold the profile if the runtime cannot expose the distinction. |
| Open succeeds but a required operation is unsupported | Reject the affected profile. Record the failed operation and status. Do not infer readiness from a kernel version, config flag or open alone. |
| Timeout or abandoned ownership | A wait-all timeout changes no objects. An abandoned mutex can yield `EOWNERDEAD` **after acquisition**. Preserve the abandoned result and ownership. Blind retry could acquire twice. |
| Backend fails with live objects or completion is uncertain | Stop dependent work and report uncertainty. Do not replay mutations or migrate live handles into a new instance. Quiesce the affected session, clean up through its owner and start a fresh qualified session only after state is reconciled. |

Treat file descriptors as authority. Keep unrelated apps out of each other’s synchronization instances and prevent unintended descriptor inheritance. Names and profiles alone do not isolate processes. Verify isolation, handle passing, closure on exit, resource exhaustion and equivalent restrictions on files, devices and services under each backend. Retain a minimal result record without personal paths or raw traces.

## Maintenance and verification

1. The runtime owner records architecture, kernel package and resolved configuration, module provenance and state, effective policy, Wine build and fixture digest. Recheck on kernel, runtime, architecture, confinement or module-policy changes. Keep the previous qualified combination available for comparison.
2. In fresh isolated environments compare a native reference, stock module enabled, module unselected, access denied and interrupted operation. Record semantics and backend evidence separately. Add contention, process death, alert and handle-lifetime cases before extending support. A denied or lost backend must produce the documented safe outcome.
3. A non-author reviews the exact change, including security implications. Reject semantic drift or wider access even when timings improve. Hold the affected combination, preserve the evidence and requalify a known-good supported combination in a new session. No live kernel rollback, release or deployment is authorized here.

## Source scope

Linux references above use `ec4bfec84a86f7dc056c3d44d7bf27e394e2c2d7`. The [driver](https://github.com/torvalds/linux/blob/ec4bfec84a86f7dc056c3d44d7bf27e394e2c2d7/drivers/misc/ntsync.c) is GPL-2.0-only and the UAPI header carries GPL-2.0 WITH Linux-syscall-note. Wine references use `db11d0fe6a169c457e23d007e20404643d067aa8` under LGPL-2.1-or-later for the cited files. See the [dependency ledger](../DEPENDENCY-LEDGER.md) and [Wine audit](../audits/wine-11.0/README.md). These are source review pins. The C02 report identifies its actual packaged inputs. This decision reuses existing measurements and imports no source or binaries.

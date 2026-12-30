# Initial evidence-led technical reconnaissance
Date: 2026-12-29. This is a targeted source and documentation review, not a full line-by-line security audit or independent build/benchmark. Repository claims are not equivalent to verified performance. The reasons for abandoned projects cannot be established without maintainer evidence.

## Longene: the closest historical predecessor
Primary references: https://github.com/steelcowboy/longene , https://github.com/tsuibin/longene , https://sourceforge.net/projects/longene/ , https://lwn.net/Articles/319298/ .

The 2009 announcement describes a goal of integrating NT object management, process/thread handling, virtual memory, synchronization, system calls, registry and driver-related behavior into Linux, without a virtual machine. It is almost the same strategic goal as ConcordNT. It also explicitly prioritizes Linux mechanisms rather than accumulating two kernels.

Evidence inspected:
- [Older installation instructions](https://github.com/tsuibin/longene/blob/master/INSTALL) specify Linux 2.6.34 patches, an old Wine fork and a module. The earlier documentation describes disabling SMP and weakening a memory-randomization setting; do not reproduce those constraints.
- [RC2 change log](https://github.com/steelcowboy/longene/blob/master/CHANGELOG) records RC1 no longer requiring a patched kernel, SMP support, and Wine 1.7.9; RC2 updated underlying Wine to 1.7.10, registered PE binary format and made permission/bug fixes.
- [RC2 Makefile](https://github.com/steelcowboy/longene/blob/master/module/Makefile) compiles a substantial set of kernel-side object, process, file, event, registry, socket, window, and other modules, not just a conceptual README.
- [Module main](https://github.com/steelcowboy/longene/blob/master/module/main.c), [objects](https://github.com/steelcowboy/longene/blob/master/module/object.c), [threads](https://github.com/steelcowboy/longene/blob/master/module/thread.c), [processes](https://github.com/steelcowboy/longene/blob/master/module/process.c), [request](https://github.com/steelcowboy/longene/blob/master/module/request.c), [lib](https://github.com/steelcowboy/longene/blob/master/module/lib.c) contain adapted Wine server logic and kernel integration. These are historical implementations of NT semantics, but not proof of complete driver compatibility.
- [RC2 installation instructions](https://github.com/steelcowboy/longene/blob/master/INSTALL) explicitly warn that some apps may crash the system. The inspected history ends at the 2014-01-14 RC2 release ([commits](https://github.com/steelcowboy/longene/commits/master/)); SourceForge lists a 2016 last update, pre-alpha.
- The source headers and repository README have differing applicable GPL/LGPL terms; maintain file-level attribution. Audit before reuse.

Likely technical obstacles (engineering inference, not a proven reason for abandonment): reliance on private Linux internals, obsolete Wine integration, broad privileged subsystem surface, correctness of complex NT semantics, and maintenance across Linux releases. Modern 64-bit coverage must be independently established, not assumed. The project archive is not evidence of support on current hardware or Windows 11 applications.

ConcordNT approach: reproduce a small historical behavioral test corpus; map every subsystem to present-day Wine, Linux and NTSync; reuse applicable original code only after file-level audit, and rewrite or decline outdated coupling. Aim for small upstreamable kernel changes. Keep desktop, registry, and complex service logic outside kernel space unless measured evidence mandates a narrow primitive.

## Other candidate projects

| Project | Observed state | Decision |
|---|---|---|
| [Barrer LSW](https://github.com/barrersoftware/lsw) | PE loader, API stubs, two kernel-module source locations, tests and claimed CLI app successes; June 2026 commit history shows active work and corrections. GUI, DirectX and driver-dependent support are explicitly incomplete. | Inspiration/reference only; compare public design descriptions and challenges. No implementation, test, binary or asset import. |
| [LSW licence](https://github.com/barrersoftware/lsw/blob/main/LICENSE) | BFSL 1.2 prevents commercial redistribution and derivative commercialization; some source headers differ and module metadata says GPL. | Treat licence inconsistency as a blocker requiring clarification from rights holders, not permission. |
| [Weave](https://github.com/The-Libre-Project/Weave) | Rust workspace, PE loader and NT/Win32 crates; README distinguishes hundreds of qualified implementations from thousands of exports. Sandboxing is a stated design objective. | Evaluate as separate GPLv3 userspace reference/component; its contribution policy rejects external code. Refer bugs or fork only within license. Linked live status document was not available via repository fetch, so claims remain project-reported. |
| [LinuxNT](https://github.com/sch36-dev/LinuxNT) | README, MIT license file; README says license undecided. No implementation tree. | Inspiration/reference only; compare public design descriptions and challenges. No implementation, test, binary or asset import. |
| [SuperNova](https://github.com/ProjectSuperNova/supernova-kernel) | Plan for own kernel. Inspected Makefile builds early 32-bit boot components, not a ready NT subsystem. | Inspiration/reference only; compare public design descriptions and challenges. No implementation, test, binary or asset import. |
| [Pratech LSW](https://github.com/Pratech1015/lsw) | Default line relies on virtualization; earlier main branch describes native compatibility plan. Maturity not established. | Reject VM path. Evaluate native line separately after rights review, no imported OS assets. |
| [ReactOS](https://github.com/reactos/reactos) | Real NT-compatible kernel research, Win32 userspace, driver and conformance knowledge; README identifies alpha quality and Server 2003 compatibility target. | Inspiration/reference only; compare public design descriptions and challenges. No implementation, test, binary or asset import. |
| [Wine](https://github.com/wine-mirror/wine) | Established native PE loading and Windows API implementation, LGPL. | Primary working userspace base and benchmark; maintain upstream. |
| [Proton](https://github.com/ValveSoftware/Proton) | Wine-based gaming integration and game-specific compatibility, with multiple independent components. | Reuse gaming stack; track upstream and test against it. |
| [DXVK](https://github.com/doitsujin/dxvk) | D3D8–11 over Vulkan, zlib/libpng license. | Integrate existing component rather than duplicate. |
| [VKD3D-Proton](https://github.com/HansKristian-Work/vkd3d-proton) | D3D12 over Vulkan, LGPL 2.1 license file. | Integrate; preserve modern driver requirements. |
| [NTSync](https://docs.kernel.org/userspace-api/ntsync.html) | Linux upstream implements NT synchronization primitives for compatibility userspace. | Existing kernel-level aid; use first and measure. |

## Additional candidates to audit rather than blindly bundle
See upstream registry for tools, graphics, desktop, audio, installer and test components. The list is an expanding dependency map, not a claim to include every repository on GitHub. Each candidate must be assessed for licensing, health, tested coverage, interface boundaries and maintainer policy.

## Cross-cutting constraints
The OSI definition requires unrestricted commercial redistribution: https://opensource.org/osd . BFSL's non-commercial restriction is inconsistent with that criterion. Kernel code licensing is GPL-2.0-only as a whole, with a documented system-call exception (https://docs.kernel.org/process/license-rules.html). Different projects must remain in licensable boundaries. No proprietary DLL redistribution, leaked source, or claims of vendor endorsement.

Official Steamworks guidance: https://partner.steamgames.com/doc/steamhardware/proton . Some EAC and BattlEye configurations are supported with game-side enablement; kernel-space anti-cheat is not currently supported by Proton. Anti-cheat compatibility requires vendor support and permitted testing, never spoofing or bypass.

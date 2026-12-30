# A10 — Additional upstream candidate survey

**Date:** 2026-12-29 · **Issue:** [#6](https://github.com/bsmokeee/ConcordNT/issues/6) · **Status:** read-only research, pending independent review

## Decision and scope

ConcordNT should compose qualified existing components, not merge every source tree into one kernel or build competing implementations by default. This survey adds **12 candidates** to the existing [27-project registry](upstreams.json). It intentionally does not edit the original registry or the merged [A02 licensing ledger PR #34](https://github.com/bsmokeee/ConcordNT/pull/34); #1 is closed following research acceptance. The [machine-readable addendum](upstream-candidates-a10.json) stays separate from the original 27 entries; #68 checks only those original files. No source import, redistribution approval, production dependency version, or compatibility claim is made. Original documentation retains ConcordNT's foundation license.

The owner approved an independent research scope while #1 was awaiting review; the merged ledger is research evidence, not source import or dependency approval. Keep the 2026-12-29 survey date and route later selection review through each owning integration issue. Linux remains the sole kernel. Same-architecture native execution is the product target; no guest OS, KVM or CPU emulation. Containers are not virtual machines but still need policy, performance and runtime-lifecycle review. Preserve native Linux drivers, security, and a transparent normal application workflow. Do not copy proprietary software, download unapproved binary assets or bypass protected software checks. All protected multiplayer compatibility remains vendor-authorized only.

## What should we use first?

| Priority | Candidate | Intended role | Follow-through |
|---|---|---|---|
| high | [FAudio](https://github.com/FNA-XNA/FAudio) | DirectX audio — runtime-candidate | [#48](https://github.com/bsmokeee/ConcordNT/issues/48) |
| high | [DirectXShaderCompiler](https://github.com/microsoft/DirectXShaderCompiler) | shader tooling — toolchain-candidate | [#46](https://github.com/bsmokeee/ConcordNT/issues/46) |
| high | [DirectX-Headers](https://github.com/microsoft/DirectX-Headers) | D3D12 header tooling — toolchain-candidate | [#29](https://github.com/bsmokeee/ConcordNT/issues/29), [#46](https://github.com/bsmokeee/ConcordNT/issues/46), [#50](https://github.com/bsmokeee/ConcordNT/issues/50) |
| high | [SPIRV-Tools](https://github.com/KhronosGroup/SPIRV-Tools) | shader validation tooling — developer-tool-candidate | [#46](https://github.com/bsmokeee/ConcordNT/issues/46), [#50](https://github.com/bsmokeee/ConcordNT/issues/50) |
| high | [Vulkan-Loader](https://github.com/KhronosGroup/Vulkan-Loader) | native graphics loader — native-package-candidate | [#44](https://github.com/bsmokeee/ConcordNT/issues/44), [#45](https://github.com/bsmokeee/ConcordNT/issues/45) |
| high | [Vulkan-ValidationLayers](https://github.com/KhronosGroup/Vulkan-ValidationLayers) | graphics developer testing — developer-tool-candidate | [#45](https://github.com/bsmokeee/ConcordNT/issues/45), [#50](https://github.com/bsmokeee/ConcordNT/issues/50) |
| medium | [SDL](https://github.com/libsdl-org/SDL) | input/device reference — native-package-candidate | [#49](https://github.com/bsmokeee/ConcordNT/issues/49) |
| high | [umu-launcher](https://github.com/Open-Wine-Components/umu-launcher) | standalone Proton launch orchestration — design-reference | [#12](https://github.com/bsmokeee/ConcordNT/issues/12), [#15](https://github.com/bsmokeee/ConcordNT/issues/15), [#44](https://github.com/bsmokeee/ConcordNT/issues/44) |
| medium | [MangoHud](https://github.com/flightlessmango/MangoHud) | performance instrumentation — developer-tool-candidate | [#13](https://github.com/bsmokeee/ConcordNT/issues/13), [#30](https://github.com/bsmokeee/ConcordNT/issues/30) |
| low | [GameMode](https://github.com/FeralInteractive/gamemode) | optional reversible performance profiles — optional-hold | [#30](https://github.com/bsmokeee/ConcordNT/issues/30) |
| high | [xdg-desktop-portal](https://github.com/flatpak/xdg-desktop-portal) | native desktop permissions/API — native-package-candidate | [#21](https://github.com/bsmokeee/ConcordNT/issues/21), [#23](https://github.com/bsmokeee/ConcordNT/issues/23), [#27](https://github.com/bsmokeee/ConcordNT/issues/27), [#41](https://github.com/bsmokeee/ConcordNT/issues/41) |
| medium | [Vulkan-Headers](https://github.com/KhronosGroup/Vulkan-Headers) | Vulkan ABI definitions — toolchain-candidate | [#25](https://github.com/bsmokeee/ConcordNT/issues/25), [#29](https://github.com/bsmokeee/ConcordNT/issues/29), [#45](https://github.com/bsmokeee/ConcordNT/issues/45), [#50](https://github.com/bsmokeee/ConcordNT/issues/50) |

### Architecture and sequencing

1. **Foundation remains unchanged:** existing Wine, Linux, Proton, DXVK, VKD3D-Proton, NTSync and native desktop/audio foundations are already covered in the initial registry. The Longene audit and inspiration-only restrictions for ReactOS, Barrer LSW, LinuxNT and SuperNova remain in force; do not reopen them as reuse candidates here.
2. **First-class DirectX (#43):** FAudio and DXC are the strongest additions to evaluate for audio and shader interfaces. DirectX-Headers, Vulkan-Headers and SPIRV-Tools are selective toolchain candidates; the Vulkan loader is an existing native package dependency, not a new kernel or replacement driver. Vulkan-ValidationLayers are developer diagnostics, not a production requirement.
3. **Desktop and launch:** SDL may already be required by FAudio; qualify only one coherent native package set. UMU is a particularly useful launch orchestration design reference for the no-manual-configuration promise. Its containerized runtime and automatic download behavior are not accepted as ConcordNT defaults. XDG Desktop Portal can help with permission-aware desktop interactions; it does not replace the security model or establish complete Windows API behavior.
4. **Performance:** MangoHud is a candidate for authorized, offline instrumentation. GameMode is on hold until a trustworthy baseline and a reviewed, safe, reversible tuning policy exist. Do not benchmark protected games without authorization, or claim performance improvements without controlled measurements.

## Candidate evidence

Each evidence revision below is the full commit SHA of the observed default-branch head on the survey date, **not** a recommended build version. All 12 repositories were publicly accessible and neither archived nor disabled in their observed metadata. These are activity signals only; they do not establish project viability, release quality, maintenance guarantees or code completeness. GameMode's older commit merits rechecking releases and maintainer responsiveness.

### FAudio

- **Source:** [FNA-XNA/FAudio](https://github.com/FNA-XNA/FAudio) · [`416790340e817b0a23d24d141ff8df222d33376d`](https://github.com/FNA-XNA/FAudio/commit/416790340e817b0a23d24d141ff8df222d33376d) · branch `master`; recorded head date 2026-12-26.
- **Observed functionality and scope:** XAudio2, X3DAudio, XAPO, XACT3 implementation; SDL >=3.2.0 dependency documented.
- **License evidence (preliminary):** Zlib per README and root license; audit selected files and SDL dependency.
- **Upstream contribution rules:** Prohibits AI-generated code contributions; human must independently verify issues. PR template confirms human authorship; no AI-authored upstream code.
- **Tests observed:** README describes optional BUILD_TESTS; inspected tests/ listing with xaudio2.c and Makefile. No run.
- **Recommendation / boundary:** Evaluate existing Wine/Proton incorporation first, then qualify original audio fixtures through native audio services. Do not assume DirectSound or DirectMusic coverage; avoid duplicate copies.
- **Pinned source evidence:** [README](https://github.com/FNA-XNA/FAudio/blob/416790340e817b0a23d24d141ff8df222d33376d/README) · [LICENSE](https://github.com/FNA-XNA/FAudio/blob/416790340e817b0a23d24d141ff8df222d33376d/LICENSE) · [AGENTS.md](https://github.com/FNA-XNA/FAudio/blob/416790340e817b0a23d24d141ff8df222d33376d/AGENTS.md) · [.github/PULL_REQUEST_TEMPLATE.md](https://github.com/FNA-XNA/FAudio/blob/416790340e817b0a23d24d141ff8df222d33376d/.github/PULL_REQUEST_TEMPLATE.md) · [tests](https://github.com/FNA-XNA/FAudio/tree/416790340e817b0a23d24d141ff8df222d33376d/tests).
- **Status:** `runtime-candidate`; review pending, no runtime tests or import approval.

### DirectXShaderCompiler

- **Source:** [microsoft/DirectXShaderCompiler](https://github.com/microsoft/DirectXShaderCompiler) · [`9c9779de3d7a60f9ff6bf7e3fdc566dd32de8956`](https://github.com/microsoft/DirectXShaderCompiler/commit/9c9779de3d7a60f9ff6bf7e3fdc566dd32de8956) · branch `main`; recorded head date 2026-12-19.
- **Observed functionality and scope:** HLSL compiler with DXIL and SPIR-V targets; LLVM-derived compiler, not complete D3DCompiler/DirectX runtime.
- **License evidence (preliminary):** University of Illinois/NCSA LLVM release license with component-specific third-party terms; pinned ThirdPartyNotices.txt is evidence, review selected files and notices before adoption.
- **Upstream contribution rules:** CLA; substantial changes coordinated; human review/accountability required; [label substantial tool-generated content](https://github.com/microsoft/DirectXShaderCompiler/blob/9c9779de3d7a60f9ff6bf7e3fdc566dd32de8956/AIToolPolicy.md#L23-L28) separately from human review; cloud agent work in forks.
- **Tests observed:** Observed test/ and unittests/ listings; AGENTS notes inherited test discovery limitations. No run.
- **Recommendation / boundary:** Evaluate build-tool and application-facing compiler interface separately; confirm actual compiler/ABI and shader model coverage. Never redistribute proprietary SDK DLLs on this basis.
- **Pinned source evidence:** [README.md](https://github.com/microsoft/DirectXShaderCompiler/blob/9c9779de3d7a60f9ff6bf7e3fdc566dd32de8956/README.md) · [LICENSE.TXT](https://github.com/microsoft/DirectXShaderCompiler/blob/9c9779de3d7a60f9ff6bf7e3fdc566dd32de8956/LICENSE.TXT) · [ThirdPartyNotices.txt](https://github.com/microsoft/DirectXShaderCompiler/blob/9c9779de3d7a60f9ff6bf7e3fdc566dd32de8956/ThirdPartyNotices.txt) · [AIToolPolicy.md](https://github.com/microsoft/DirectXShaderCompiler/blob/9c9779de3d7a60f9ff6bf7e3fdc566dd32de8956/AIToolPolicy.md) · [AGENTS.md](https://github.com/microsoft/DirectXShaderCompiler/blob/9c9779de3d7a60f9ff6bf7e3fdc566dd32de8956/AGENTS.md) · [CONTRIBUTING.md](https://github.com/microsoft/DirectXShaderCompiler/blob/9c9779de3d7a60f9ff6bf7e3fdc566dd32de8956/CONTRIBUTING.md) · [test](https://github.com/microsoft/DirectXShaderCompiler/tree/9c9779de3d7a60f9ff6bf7e3fdc566dd32de8956/test) · [unittests](https://github.com/microsoft/DirectXShaderCompiler/tree/9c9779de3d7a60f9ff6bf7e3fdc566dd32de8956/unittests).
- **Status:** `toolchain-candidate`; review pending, no runtime tests or import approval.

### DirectX-Headers

- **Source:** [microsoft/DirectX-Headers](https://github.com/microsoft/DirectX-Headers) · [`364a2f4446b845e2046b3121a5d315e9e4e12f78`](https://github.com/microsoft/DirectX-Headers/commit/364a2f4446b845e2046b3121a5d315e9e4e12f78) · branch `main`; recorded head date 2026-12-23.
- **Observed functionality and scope:** Official D3D12 declarations and helpers, not the DirectX implementation. Linux/WSL shim explicitly has different ABI conventions.
- **License evidence (preliminary):** MIT root license. Audit individual header and bundled dependency rights.
- **Upstream contribution rules:** README: contributions usually require CLA; no separate AI policy identified in reviewed files; verify live policy before upstream contribution.
- **Tests observed:** Observed test/ listing with feature_check_test.cpp, test.cpp and CMake/Meson. No run.
- **Recommendation / boundary:** Compare existing MinGW/Wine headers; qualify PE ABI and use approved headers only where needed. Exclude WSL-specific ABI from the native PE path, no WSL/KVM dependency.
- **Pinned source evidence:** [README.md](https://github.com/microsoft/DirectX-Headers/blob/364a2f4446b845e2046b3121a5d315e9e4e12f78/README.md) · [LICENSE](https://github.com/microsoft/DirectX-Headers/blob/364a2f4446b845e2046b3121a5d315e9e4e12f78/LICENSE) · [test](https://github.com/microsoft/DirectX-Headers/tree/364a2f4446b845e2046b3121a5d315e9e4e12f78/test).
- **Status:** `toolchain-candidate`; review pending, no runtime tests or import approval.

### SPIRV-Tools

- **Source:** [KhronosGroup/SPIRV-Tools](https://github.com/KhronosGroup/SPIRV-Tools) · [`4276f839c27e956aa71fe0e509b149070c3bfcfa`](https://github.com/KhronosGroup/SPIRV-Tools/commit/4276f839c27e956aa71fe0e509b149070c3bfcfa) · branch `main`; recorded head date 2026-12-28.
- **Observed functionality and scope:** Assembler, disassembler, validator and optimizer for SPIR-V; existing backend dependency/tool, not HLSL compiler.
- **License evidence (preliminary):** Apache-2.0 root license; audit dependency revisions and notices.
- **Upstream contribution rules:** CONTRIBUTING requires CLA, reproducer/tests and style review. No specific AI permission established by inspected policy.
- **Tests observed:** Observed source and test/ contents including assembly, binary, parser and API tests. No run.
- **Recommendation / boundary:** Use selected version as build/test tool; validate generated original shaders and report diagnostics. Avoid installing redundant runtime tools or reimplementing backend shader translation.
- **Pinned source evidence:** [README.md](https://github.com/KhronosGroup/SPIRV-Tools/blob/4276f839c27e956aa71fe0e509b149070c3bfcfa/README.md) · [LICENSE](https://github.com/KhronosGroup/SPIRV-Tools/blob/4276f839c27e956aa71fe0e509b149070c3bfcfa/LICENSE) · [CONTRIBUTING.md](https://github.com/KhronosGroup/SPIRV-Tools/blob/4276f839c27e956aa71fe0e509b149070c3bfcfa/CONTRIBUTING.md) · [test](https://github.com/KhronosGroup/SPIRV-Tools/tree/4276f839c27e956aa71fe0e509b149070c3bfcfa/test).
- **Status:** `developer-tool-candidate`; review pending, no runtime tests or import approval.

### Vulkan-Loader

- **Source:** [KhronosGroup/Vulkan-Loader](https://github.com/KhronosGroup/Vulkan-Loader) · [`b56f13ff99988510f25a1a902ad24b78baee49cf`](https://github.com/KhronosGroup/Vulkan-Loader/commit/b56f13ff99988510f25a1a902ad24b78baee49cf) · branch `main`; recorded head date 2026-12-21.
- **Observed functionality and scope:** Native Vulkan driver/ICD selection and instance/layer routing; not a GPU driver or DXGI implementation.
- **License evidence (preliminary):** Mostly Apache-2.0; LICENSES listing also contains MIT variants, HPND-Kevlin-Henney and CC-BY-4.0; audit applicable files.
- **Upstream contribution rules:** CONTRIBUTING describes upstream coordination, fork/PR, tests, style and maintainer CI. No explicit AI allowance verified.
- **Tests observed:** Observed tests/ listing with adapter, regression and loader behavior suites. No run.
- **Recommendation / boundary:** Use distro-qualified loader and existing GPU drivers; verify against official component version requirements and actual hardware. No redundant custom loader or system-wide overrides.
- **Pinned source evidence:** [README.md](https://github.com/KhronosGroup/Vulkan-Loader/blob/b56f13ff99988510f25a1a902ad24b78baee49cf/README.md) · [LICENSE.txt](https://github.com/KhronosGroup/Vulkan-Loader/blob/b56f13ff99988510f25a1a902ad24b78baee49cf/LICENSE.txt) · [LICENSES](https://github.com/KhronosGroup/Vulkan-Loader/tree/b56f13ff99988510f25a1a902ad24b78baee49cf/LICENSES) · [CONTRIBUTING.md](https://github.com/KhronosGroup/Vulkan-Loader/blob/b56f13ff99988510f25a1a902ad24b78baee49cf/CONTRIBUTING.md) · [tests](https://github.com/KhronosGroup/Vulkan-Loader/tree/b56f13ff99988510f25a1a902ad24b78baee49cf/tests).
- **Status:** `native-package-candidate`; review pending, no runtime tests or import approval.

### Vulkan-ValidationLayers

- **Source:** [KhronosGroup/Vulkan-ValidationLayers](https://github.com/KhronosGroup/Vulkan-ValidationLayers) · [`c34697386027f6882080c9b0dba061d9509abf55`](https://github.com/KhronosGroup/Vulkan-ValidationLayers/commit/c34697386027f6882080c9b0dba061d9509abf55) · branch `main`; recorded head date 2026-12-29.
- **Observed functionality and scope:** Vulkan API usage diagnostics and validation for graphics development, not application feature support or a production requirement.
- **License evidence (preliminary):** Mostly Apache-2.0, with separate license files/exceptions for MIT, BSD-2-Clause, BSL-1.0 and LLVM exception; per-file review.
- **Upstream contribution rules:** CONTRIBUTING and AGENTS require suitable reproducers/tests and truthful actual results, with agent-specific guidance. No unsolicited submissions.
- **Tests observed:** Observed tests/ structure including unit/, framework/ and ICD test facilities. No run.
- **Recommendation / boundary:** Install only in an explicitly reviewed development profile; verify against original graphics fixtures; do not enable overhead-inducing layers by default or use with protected games.
- **Pinned source evidence:** [README.md](https://github.com/KhronosGroup/Vulkan-ValidationLayers/blob/c34697386027f6882080c9b0dba061d9509abf55/README.md) · [LICENSE.txt](https://github.com/KhronosGroup/Vulkan-ValidationLayers/blob/c34697386027f6882080c9b0dba061d9509abf55/LICENSE.txt) · [LICENSES](https://github.com/KhronosGroup/Vulkan-ValidationLayers/tree/c34697386027f6882080c9b0dba061d9509abf55/LICENSES) · [CONTRIBUTING.md](https://github.com/KhronosGroup/Vulkan-ValidationLayers/blob/c34697386027f6882080c9b0dba061d9509abf55/CONTRIBUTING.md) · [AGENTS.md](https://github.com/KhronosGroup/Vulkan-ValidationLayers/blob/c34697386027f6882080c9b0dba061d9509abf55/AGENTS.md) · [tests](https://github.com/KhronosGroup/Vulkan-ValidationLayers/tree/c34697386027f6882080c9b0dba061d9509abf55/tests).
- **Status:** `developer-tool-candidate`; review pending, no runtime tests or import approval.

### SDL

- **Source:** [libsdl-org/SDL](https://github.com/libsdl-org/SDL) · [`ba0ca277b2fbddb0f80eb8be520a657129bf63c2`](https://github.com/libsdl-org/SDL/commit/ba0ca277b2fbddb0f80eb8be520a657129bf63c2) · branch `main`; recorded head date 2026-12-29.
- **Observed functionality and scope:** Cross-platform media/device library; FAudio names SDL3 dependency. Candidate for ordinary input/gamepad integration, not a replacement Linux input system.
- **License evidence (preliminary):** Zlib root license; per-file and dependency review.
- **Upstream contribution rules:** AGENTS prohibits generative AI in upstream contributions including comments/issues and PRs; PR template confirms human-authored code only.
- **Tests observed:** Observed test/ tree including multimedia and device fixtures. No run.
- **Recommendation / boundary:** Prefer approved system SDL if applicable; validate real devices and permissions through #21/#24. Humans alone may author upstream contributions; no AI-generated upstream reports.
- **Pinned source evidence:** [README.md](https://github.com/libsdl-org/SDL/blob/ba0ca277b2fbddb0f80eb8be520a657129bf63c2/README.md) · [LICENSE.txt](https://github.com/libsdl-org/SDL/blob/ba0ca277b2fbddb0f80eb8be520a657129bf63c2/LICENSE.txt) · [AGENTS.md](https://github.com/libsdl-org/SDL/blob/ba0ca277b2fbddb0f80eb8be520a657129bf63c2/AGENTS.md) · [.github/PULL_REQUEST_TEMPLATE.md](https://github.com/libsdl-org/SDL/blob/ba0ca277b2fbddb0f80eb8be520a657129bf63c2/.github/PULL_REQUEST_TEMPLATE.md) · [test](https://github.com/libsdl-org/SDL/tree/ba0ca277b2fbddb0f80eb8be520a657129bf63c2/test).
- **Status:** `native-package-candidate`; review pending, no runtime tests or import approval.

### umu-launcher

- **Source:** [Open-Wine-Components/umu-launcher](https://github.com/Open-Wine-Components/umu-launcher) · [`abb308d92fa4c4bdb6ba55f3ef346082fd35f454`](https://github.com/Open-Wine-Components/umu-launcher/commit/abb308d92fa4c4bdb6ba55f3ef346082fd35f454) · branch `main`; recorded head date 2026-12-29.
- **Observed functionality and scope:** Launches Proton outside Steam using a userspace containerized runtime and per-game configuration. Not a VM, but not a required core OS dependency or general PE launcher.
- **License evidence (preliminary):** GPLv3 license file; exact file/linked component license and downloaded runtime provenance review required.
- **Upstream contribution rules:** README welcomes contributions and specifies tooling; [reports for unsupported compatibility tools go to those tools' maintainers first](https://github.com/Open-Wine-Components/umu-launcher/blob/abb308d92fa4c4bdb6ba55f3ef346082fd35f454/README.md#L91). No specific AI permission identified. Review policy before contacting.
- **Tests observed:** Observed tests/ including offline, configuration, install and update tests. No run.
- **Recommendation / boundary:** Learn automatic profile resolution and versioned runtime orchestration as design reference only for #12/#15/#44. [Automatic runtime downloads](https://github.com/Open-Wine-Components/umu-launcher/blob/abb308d92fa4c4bdb6ba55f3ef346082fd35f454/README.md#L56-L61), Steam runtime licensing/configuration, trust, size and overhead require qualification; do not adopt UMU as the #12 launcher or import its code.
- **Pinned source evidence:** [README.md](https://github.com/Open-Wine-Components/umu-launcher/blob/abb308d92fa4c4bdb6ba55f3ef346082fd35f454/README.md) · [LICENSE](https://github.com/Open-Wine-Components/umu-launcher/blob/abb308d92fa4c4bdb6ba55f3ef346082fd35f454/LICENSE) · [pyproject.toml](https://github.com/Open-Wine-Components/umu-launcher/blob/abb308d92fa4c4bdb6ba55f3ef346082fd35f454/pyproject.toml) · [tests](https://github.com/Open-Wine-Components/umu-launcher/tree/abb308d92fa4c4bdb6ba55f3ef346082fd35f454/tests).
- **Status:** `design-reference`; review pending, no runtime tests or import approval.

### MangoHud

- **Source:** [flightlessmango/MangoHud](https://github.com/flightlessmango/MangoHud) · [`bfb68085df9f11341284360d946697f88dd2c50c`](https://github.com/flightlessmango/MangoHud/commit/bfb68085df9f11341284360d946697f88dd2c50c) · branch `master`; recorded head date 2026-12-28.
- **Observed functionality and scope:** Vulkan/OpenGL performance overlay and frame metrics logging; optional measurement tool, not runtime necessity.
- **License evidence (preliminary):** MIT root license; submodules, graphics and monitoring dependencies require review.
- **Upstream contribution rules:** No root explicit contribution/AI policy in inspected README or root/.github listing. Verify current rules with maintainer before any submission.
- **Tests observed:** Observed tests/ with AMD GPU metrics and test_amdgpu.cpp; Meson tests option documented. No run.
- **Recommendation / boundary:** Use only in original offline or authorized benchmark fixtures, quantify instrumentation overhead, record raw data and disable by default. No protected-game experimentation.
- **Pinned source evidence:** [README.md](https://github.com/flightlessmango/MangoHud/blob/bfb68085df9f11341284360d946697f88dd2c50c/README.md) · [LICENSE](https://github.com/flightlessmango/MangoHud/blob/bfb68085df9f11341284360d946697f88dd2c50c/LICENSE) · [meson.build](https://github.com/flightlessmango/MangoHud/blob/bfb68085df9f11341284360d946697f88dd2c50c/meson.build) · [tests](https://github.com/flightlessmango/MangoHud/tree/bfb68085df9f11341284360d946697f88dd2c50c/tests) · [.github](https://github.com/flightlessmango/MangoHud/tree/bfb68085df9f11341284360d946697f88dd2c50c/.github).
- **Status:** `developer-tool-candidate`; review pending, no runtime tests or import approval.

### GameMode

- **Source:** [FeralInteractive/gamemode](https://github.com/FeralInteractive/gamemode) · [`a74b8106a2236d1f2696aa44c93bc4c8ef13b42e`](https://github.com/FeralInteractive/gamemode/commit/a74b8106a2236d1f2696aa44c93bc4c8ef13b42e) · branch `master`; recorded head date 2026-06-15.
- **Observed functionality and scope:** Linux daemon/library allowing temporarily requested performance policies; some options change CPU/GPU and host settings. Last reviewed head June 2026, older than other candidates; not proof of abandonment.
- **License evidence (preliminary):** BSD-3-Clause root license; audit all selected modules and configuration helpers.
- **Upstream contribution rules:** No explicit root contribution/AI policy in reviewed files; verify before any submission.
- **Tests observed:** README describes self-test; inspected build-and-test workflow invokes Meson tests. No run.
- **Recommendation / boundary:** Hold until security design and measured baseline; only opt-in, reversible, vendor-safe policies with permission and rollback. No overclocking, security weakening, privileged blanket tuning or guaranteed speed gains.
- **Pinned source evidence:** [README.md](https://github.com/FeralInteractive/gamemode/blob/a74b8106a2236d1f2696aa44c93bc4c8ef13b42e/README.md) · [LICENSE.txt](https://github.com/FeralInteractive/gamemode/blob/a74b8106a2236d1f2696aa44c93bc4c8ef13b42e/LICENSE.txt) · [meson.build](https://github.com/FeralInteractive/gamemode/blob/a74b8106a2236d1f2696aa44c93bc4c8ef13b42e/meson.build) · [.github/workflows/build-and-test.yml](https://github.com/FeralInteractive/gamemode/blob/a74b8106a2236d1f2696aa44c93bc4c8ef13b42e/.github/workflows/build-and-test.yml).
- **Status:** `optional-hold`; review pending, no runtime tests or import approval.

### xdg-desktop-portal

- **Source:** [flatpak/xdg-desktop-portal](https://github.com/flatpak/xdg-desktop-portal) · [`383383e02538af1487e14b9e2acda7a3684bc410`](https://github.com/flatpak/xdg-desktop-portal/commit/383383e02538af1487e14b9e2acda7a3684bc410) · branch `main`; recorded head date 2026-12-18.
- **Observed functionality and scope:** Documented D-Bus portals and desktop-specific backends for permission-mediated native services such as file chooser and URI opening.
- **License evidence (preliminary):** LGPL-2.1-or-later found in README and sampled file-chooser source; LICENSES includes GPL-2.0-or-later, MIT, CC0 and font license. Audit package selection.
- **Upstream contribution rules:** Contributor docs describe fork, tested commits and merge requirements; no specific AI permission verified.
- **Tests observed:** Observed tests/ includes permission database, file/document portal and other test cases. No run.
- **Recommendation / boundary:** Use compatible native portals where appropriate for ordinary OS interactions, preserve consent and backend boundaries. Do not claim portal integration is a comprehensive PE sandbox.
- **Pinned source evidence:** [README.md](https://github.com/flatpak/xdg-desktop-portal/blob/383383e02538af1487e14b9e2acda7a3684bc410/README.md) · [LICENSES/LGPL-2.1-or-later.txt](https://github.com/flatpak/xdg-desktop-portal/blob/383383e02538af1487e14b9e2acda7a3684bc410/LICENSES/LGPL-2.1-or-later.txt) · [LICENSES](https://github.com/flatpak/xdg-desktop-portal/tree/383383e02538af1487e14b9e2acda7a3684bc410/LICENSES) · [desktop-portal/file-chooser.c](https://github.com/flatpak/xdg-desktop-portal/blob/383383e02538af1487e14b9e2acda7a3684bc410/desktop-portal/file-chooser.c) · [doc/for-contributors.rst](https://github.com/flatpak/xdg-desktop-portal/blob/383383e02538af1487e14b9e2acda7a3684bc410/doc/for-contributors.rst) · [doc/pull-requests.rst](https://github.com/flatpak/xdg-desktop-portal/blob/383383e02538af1487e14b9e2acda7a3684bc410/doc/pull-requests.rst) · [doc/merge-requirements.rst](https://github.com/flatpak/xdg-desktop-portal/blob/383383e02538af1487e14b9e2acda7a3684bc410/doc/merge-requirements.rst) · [tests](https://github.com/flatpak/xdg-desktop-portal/tree/383383e02538af1487e14b9e2acda7a3684bc410/tests).
- **Status:** `native-package-candidate`; review pending, no runtime tests or import approval.

### Vulkan-Headers

- **Source:** [KhronosGroup/Vulkan-Headers](https://github.com/KhronosGroup/Vulkan-Headers) · [`b32b336a4e540ca06c830c48deee337b6f5bca20`](https://github.com/KhronosGroup/Vulkan-Headers/commit/b32b336a4e540ca06c830c48deee337b6f5bca20) · branch `main`; recorded head date 2026-12-18.
- **Observed functionality and scope:** Vulkan ABI declarations, registry and generated headers. Toolchain dependency; does not implement Vulkan drivers or API behavior.
- **License evidence (preliminary):** Apache-2.0 and MIT per LICENSE.md; generated/source-project notices and exceptional files require review.
- **Upstream contribution rules:** CLA and explicit AI-assisted contribution policy require contributor's original creative direction/review and no known third-party restriction. Most generated files belong to Vulkan-Docs or Vulkan-Hpp.
- **Tests observed:** Observed tests/ with C/C++ header and integration tests. No run.
- **Recommendation / boundary:** Use a matching approved package version for selected loader/backends; no independent fork or duplicate header import. Send any upstream changes only to appropriate project through humans.
- **Pinned source evidence:** [README.md](https://github.com/KhronosGroup/Vulkan-Headers/blob/b32b336a4e540ca06c830c48deee337b6f5bca20/README.md) · [LICENSE.md](https://github.com/KhronosGroup/Vulkan-Headers/blob/b32b336a4e540ca06c830c48deee337b6f5bca20/LICENSE.md) · [LICENSES](https://github.com/KhronosGroup/Vulkan-Headers/tree/b32b336a4e540ca06c830c48deee337b6f5bca20/LICENSES) · [CONTRIBUTING.md](https://github.com/KhronosGroup/Vulkan-Headers/blob/b32b336a4e540ca06c830c48deee337b6f5bca20/CONTRIBUTING.md) · [tests](https://github.com/KhronosGroup/Vulkan-Headers/tree/b32b336a4e540ca06c830c48deee337b6f5bca20/tests).
- **Status:** `toolchain-candidate`; review pending, no runtime tests or import approval.


## Agent handoff and acceptance gates

For future agents on the related issues:

- Read [AGENTS.md](../AGENTS.md), the live [claim protocol #2](https://github.com/bsmokeee/ConcordNT/issues/2), the relevant issue and this addendum. Claim only a bounded eligible task after maintainer confirmation. Existing tasks already own the listed integration work; no duplicate issue or fork is needed.
- Start with the existing qualified dependency tree. Detect whether a candidate is already present transitively or provided by the distro. Prefer existing package/toolchain management rather than adding another bundled copy.
- The merged #1 ledger supplies research and obligations, not production clearance. Route selection review through the owning integration issue; select a supported release only after its actual build dependency versions, source/notice obligations, source provenance, file/ABI boundaries, expected behavior and compatibility are reviewed there. Record a separate immutable production pin (currently intentionally null), do not select moving default branches or unreviewed automatic downloads.
- Adopt only where an original benign fixture demonstrates a real unmet requirement, correct behavior and acceptable resources/security. Use independent technical review under [#67](https://github.com/bsmokeee/ConcordNT/pull/67) (independent person or separate AI with disclosure), required specialized license/security review and applicable permissions before incorporating sources or binaries.
- Respect upstream contribution policies. **Do not send AI-generated SDL contributions or AI-authored FAudio code.** No automated outreach, unsolicited pull requests or policy circumvention. Re-read live policy before contacting any upstream; no explicit AI allowance discovered is not permission.
- For user-facing integration, apply #43's normal install/update/diagnostics requirements. Never use vendor identities, false feature signals or unapproved protected sessions.

## Validation performed

- Queried repository metadata and resolved each default branch to a full immutable Git commit using GitHub's repository/commits endpoints.
- Read root file inventories and the linked pinned README, license, contribution/agent policy and build evidence; inspected relevant test-directory listings or the declared test workflow. The source-evidence records explicitly distinguish file contents from directory listings.
- Compared all 12 names/URLs with the existing 27 registry entries; verified all 12 unique, every evidence revision is a valid 40-character hexadecimal SHA, 61 original pinned evidence paths were retrieved successfully; the review follow-up adds the independently identified DXC ThirdPartyNotices.txt at the same revision (62 evidence paths total), and every entry has a null build revision, false import and redistribution flags and false runtime-tested status.
- Checked JSON/data agreement, issue targets and candidate statuses. Re-check source evidence and policies when using this record later. No upstream source was copied, binaries built or executed, tests run, security controls altered, benchmarks performed, or upstream contact made.

**Limitations:** this is a public repository/source-metadata survey and selected document review, not a comprehensive file-by-file license, security, dependency or code-completeness audit. No actual API conformance, CI outcome, package supply-chain, release support window, performance or commercial redistribution conclusion is established. Repository completeness is assessed only by documented implemented scope, source/test tree and gaps. No adoption approval. The accepted initial licensing report does not clear this addendum; per-component licensing and later integration prerequisites remain in force. Independent re-review of the corrected draft is pending.

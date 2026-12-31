# E02 · Direct3D 12 offscreen readback

[Issue #29](https://github.com/bsmokeee/ConcordNT/issues/29) uses the [E01 software graphics guest](../e01/README.md) and its exact DXGI. I evaluated x86-64 VKD3D-Proton with an original Windows program. This case exercises the D3D12 command queue and resource model. It uses no game binaries, external textures, shaders or visible desktop.

## Scene and acceptance

[scene.c](scene.c) requests a D3D12 device at minimum feature level 11_0 on the first DXGI adapter. The adapter must report llvmpipe and the device must return the same locally unique identifier. The clear function on the live command list must belong to `d3d12core.dll`. The [runner](run.sh) checks the native DLL hashes and load paths separately. A DXGI file alone cannot establish a successful D3D12 call.

The target is a 63 × 47 RGBA8 texture. A blue background receives a red rectangle at [5,35) × [6,26), then a green rectangle at [24,56) × [19,40). Green must win the 77 overlapping pixels. I chose an odd width to exercise row padding. A pass requires all four channels at every position to match, including alpha 255, with exactly 523 red, 672 green and 1,766 blue pixels.

The target starts in `RENDER_TARGET` and transitions to `COPY_SOURCE` before the copy. The buffer uses a readback heap in `COPY_DEST`. I check the layout, row size, pitch and bounds before recording the copy. The queue executes one closed command list and signals a fence. Only a signaled event, exact completion value 1 and a successful device status allow the map. Device removal, including the sentinel maximum fence value, fails the test. An uncertain submission exits the process without reading or prematurely releasing in-flight objects.

## Driver requirements and result

**Pass for this one offscreen scene.** In a disposable QEMU TCG guest on Ubuntu Base 26.04.1 amd64 I observed the following.

| Upstream requirement | Observation in this guest |
| --- | --- |
| Vulkan 1.3 or later | 1.4.354 on Lavapipe, reported as llvmpipe (LLVM 22.1.2, 256 bits) by Mesa 26.2.4 |
| Descriptor indexing and at least one million update-after-bind descriptors for types other than uniform buffers | 1,015,808 each for sampler, storage buffer, sampled image and storage image set limits. I sampled these four limits. Full indexing and feature coverage remain open. |
| Mirror clamp to edge and shader draw parameters | Both flags true |
| Robustness2 and push descriptors | `VK_EXT_robustness2` revision 1 and `VK_KHR_push_descriptor` revision 2 advertised |

The trace showed app-local native `dxgi.dll`, `d3d12.dll` and `d3d12core.dll`, built-in Wine Vulkan support, llvmpipe and VKD3D-Proton 3.2.0 build `16ff748bd71a866`. This identifies the process path. I did not take a Vulkan command capture. The real queue, fence and exact CPU readback provide the result.

```text
DXGI llvmpipe and D3D12 device LUID matched
ClearRenderTargetView in d3d12core.dll
Readback pitch=256 bytes=12028
Direct queue fence 1 completed
RGBA pixels red=523 green=672 blue=1766
D3D12 exit 0
```

The final row ended after 46 padded rows plus 252 bytes. All 2,961 pixels matched and the guest exited zero. I checked both source hashes, the three module hashes, 229 package records and empty package audits. The trace warned about unavailable VR interfaces, a mesh shader workaround for missing barycentrics, insufficient cooperative matrix features and a lane count estimate. These capabilities are outside this result. There is no physical GPU in this test.

## Reproduction

1. Use the [E01 guest inputs and isolation](../e01/README.md#reproduction), including the [107 package pins](../e01/ubuntu-extra.tsv), verified Wine 11.0 and the same unprivileged environment. Use a fresh offline VM without a network card, host shares, sound, a physical GPU or a forwarded display. Do not run in a personal session.
2. Before starting the guest, obtain the official [VKD3D-Proton 3.2 release](https://github.com/HansKristian-Work/vkd3d-proton/releases/tag/v3.2). I compared the release asset size (5,739,576 bytes) and SHA-256 against GitHub release metadata and checked the two x64 PE headers. Stage only the two unmodified files under `vkd3d-proton-3.2/x64/` as administrator-owned files in `/lab/vkd3d/`. The archive installer is unnecessary. The release digest checks identity against that publication. It supplies no independent build attestation.
3. Stage LF copies of the E02 sources in `/lab/e02` and the verified Wine package at `/lab/wine.deb`. Run as the guest test account. Discard the entire guest afterwards, including on timeout or error. The environment checks cannot substitute for VM isolation.

```bash
set -eu
bash -n /lab/e02/run.sh
mkdir -m700 "$HOME/winelab" "$HOME/stock"
dpkg-deb -x /lab/wine.deb "$HOME/stock"
export CONCORDNT_WINE_BIN="$HOME/stock/opt/wine-stable/bin"
export HOME="$HOME/winelab" E02_GUEST=isolated
cd "$HOME"
timeout -k 8 565 xvfb-run -a -s "-screen 0 640x480x24 -nolisten tcp" \
    /bin/bash /lab/e02/run.sh
```

The runner builds the PE twice with MinGW-w64 GCC 13-posix and requires byte equality. Wine uses a fresh prefix. Native DLL selection applies only to this test command. The hashes identify my inputs and the local run. The last archive contains logs, with no binaries published here.

```text
48c7bec7ce0846d045d97998a66a9d1a34bc7643ef6dae75a3cb81e810d08d9b  vkd3d-proton-3.2.tar.zst
c53ef84c0948df474b71c50c70dfd3e885101af3a5582c276a48e181e760c90b  d3d12.dll
9718e470804f3f1bd78fa2cb6af8dbecbb1b2184d2becab35b513723be8a5340  d3d12core.dll
c971b1435e74d3a871dec12e08d6650ad67b209f72c48f731a960a40f11ebd92  dxgi.dll
cff0a7fedbff6f5d767fd7e09177fb7a6116ce06deb3ad9b704b8ebe8e0ac364  scene.exe
2fdf33ee8c705c2317dbacedeada16f236772e8e485a1d8f542e97b4532f7ea9  evidence.tar.gz
```

## Upstream and scope

- VKD3D-Proton [driver requirements and shared DXGI](https://github.com/HansKristian-Work/vkd3d-proton/blob/16ff748bd71a8662ac993fdf66f79370357608c4/README.md), [D3D12 entry](https://github.com/HansKristian-Work/vkd3d-proton/blob/16ff748bd71a8662ac993fdf66f79370357608c4/libs/d3d12/main.c), [core adapter selection](https://github.com/HansKristian-Work/vkd3d-proton/blob/16ff748bd71a8662ac993fdf66f79370357608c4/libs/d3d12core/main.c), [device implementation](https://github.com/HansKristian-Work/vkd3d-proton/blob/16ff748bd71a8662ac993fdf66f79370357608c4/libs/vkd3d/device.c) and [LGPL-2.1-or-later declaration](https://github.com/HansKristian-Work/vkd3d-proton/blob/16ff748bd71a8662ac993fdf66f79370357608c4/COPYING). The project documents a shared DXVK 2.1+ DXGI. I reused Ubuntu’s E01 DXVK 2.6 build. The [E01 audit](../e01/README.md#upstream-evidence-and-limits) covers Wine, Mesa, DXVK and Vulkan inputs.
- [Separate upstream dependencies](https://github.com/HansKristian-Work/vkd3d-proton/blob/16ff748bd71a8662ac993fdf66f79370357608c4/.gitmodules) include [dxil-spirv](https://github.com/HansKristian-Work/dxil-spirv/blob/7ce4a2d2aae92fd4a078c10a59178bafa0668af0/LICENSE.MIT) under MIT, [Vulkan headers](https://github.com/KhronosGroup/Vulkan-Headers/blob/ee2ec5fd83dafce291024683b50dc89219333076/LICENSE.md) under file-specific Apache-2.0 or MIT terms and [SPIR-V headers](https://github.com/KhronosGroup/SPIRV-Headers/blob/f88a2d766840fc825af1fc065977953ba1fa4a91/LICENSE) with separate exceptions. This is scoped evaluation under the [dependency ledger](../../docs/DEPENDENCY-LEDGER.md). No upstream code or binaries are imported or distributed. The fixture is original MIT code.
- Microsoft documents [copy layout](https://learn.microsoft.com/en-us/windows/win32/api/d3d12/nf-d3d12-id3d12device-getcopyablefootprints), [texture copies](https://learn.microsoft.com/en-us/windows/win32/api/d3d12/nf-d3d12-id3d12graphicscommandlist-copytextureregion), [clears](https://learn.microsoft.com/en-us/windows/win32/api/d3d12/nf-d3d12-id3d12graphicscommandlist-clearrendertargetview), [fence values](https://learn.microsoft.com/en-us/windows/win32/api/d3d12/nf-d3d12-id3d12fence-getcompletedvalue), [events](https://learn.microsoft.com/en-us/windows/win32/api/d3d12/nf-d3d12-id3d12fence-seteventoncompletion), [transitions](https://learn.microsoft.com/en-us/windows/win32/api/d3d12/nf-d3d12-id3d12graphicscommandlist-resourcebarrier), [queue signals](https://learn.microsoft.com/en-us/windows/win32/api/d3d12/nf-d3d12-id3d12commandqueue-signal) and [mapping](https://learn.microsoft.com/en-us/windows/win32/api/d3d12/nf-d3d12-id3d12resource-map).

I did not test presentations, physical adapters, application performance, games, PE32, shader compilation, ray tracing or broad D3D12 feature support. [#44](https://github.com/bsmokeee/ConcordNT/issues/44) covers automatic integration, [#45](https://github.com/bsmokeee/ConcordNT/issues/45) presentation, [#46](https://github.com/bsmokeee/ConcordNT/issues/46) shader interfaces and [#50](https://github.com/bsmokeee/ConcordNT/issues/50) extended capabilities.

# E12 · What the graphics stack actually ran

[Issue #50](https://github.com/bsmokeee/ConcordNT/issues/50) · 2026-12-31 · [Results](results.json) · [Query transcript](../../../tests/e12/observed.txt)

The named CPU renderer passed selected Direct3D 8–12 readbacks. Both devices reported feature level 11.1 with the explicit lists below. **No physical GPU or DirectX 12 Ultimate qualification.** This extends the [A06 matrix](../compatibility-matrix.json) separately. GFX-01 and GFX-02 still need an approved native driver stack. Both remain untested there.

## Experiments

I used the same OS, Wine and Mesa versions for the reference and candidate paths in disposable offline QEMU TCG guests. The reference for D3D8–11 is WineD3D on llvmpipe OpenGL. The candidates use DXVK on Lavapipe and, for D3D12, VKD3D-Proton with DXVK’s DXGI. D3D12 has a known pixel oracle without a second runtime comparison. This is x86-64 lab evidence. The product requires native execution on Linux.

| Evidence | What passed | Boundary |
| --- | --- | --- |
| [E01](../../../tests/e01/README.md) | For each of 8, 9, 10 and 11, three RGB frames per path matched the expected pixels. Each wrong-frame control failed as intended. | Offscreen clears and surface updates. No inference of shader model or maximum device level. |
| [E02](../../../tests/e02/README.md) | D3D12 queue, fence and 2,961 RGBA pixels including the overlap. | Minimum level 11.0 requested. |
| [E07](../../../tests/e07/README.md) | One shared adapter, four presentations per API across resize and fullscreen changes. Virtual output counts 1 → 2 → 1. | No physical scanout. Sway and Xwayland replace Xvfb for this case. |
| [E08](../../../tests/e08/README.md) | Built-in compiler produced repeatable SM4 DXBC and correct D3D11 draws on both paths. | The same compiler rejected `ps_6_0`. Device shader support cannot supply a missing compiler. |
| [E09](../../../tests/e09/README.md) | DirectDraw 7 palette and indexed blit, D3D7 triangle and D3DX9 matrix operations. | Earlier interfaces and the remaining helpers are inventoried separately there. |

## New device queries

The [original query](../../../tests/e12/query.c) checks that both devices return the selected adapter’s LUID within one process. Vulkan identified a CPU even though DXGI flags were zero. The requested list determines what a [feature-level](https://learn.microsoft.com/en-us/windows/win32/direct3d12/hardware-feature-levels) result means. E07’s default D3D11 list selected 11.0. E12 requests 11.1 explicitly. Neither result measures speed.

| API and field | Request | Observed result |
| --- | --- | --- |
| D3D11 creation | 11.1, 11.0 | 11.1 (`b100`) |
| D3D12 [levels](https://learn.microsoft.com/en-us/windows/win32/api/d3d12/ns-d3d12-d3d12_feature_data_feature_levels) | Device minimum 11.0, query 12.2 down to 11.0 | 11.1. Empty request rejected with `80070057`. |
| D3D12 [shader model](https://learn.microsoft.com/en-us/windows/win32/api/d3d12/ns-d3d12-d3d12_feature_data_shader_model) | Ceiling 6.7 | 6.0 (`60` hex). No DXIL workload. |
| [Options 5](https://learn.microsoft.com/en-us/windows/win32/api/d3d12/ns-d3d12-d3d12_feature_data_d3d12_options5) | Ray tracing | Tier 1.1 (11 decimal) reported |
| [Options 6](https://learn.microsoft.com/en-us/windows/win32/api/d3d12/ns-d3d12-d3d12_feature_data_d3d12_options6) | Variable rate shading | Tier 0, unsupported |
| [Options 7](https://learn.microsoft.com/en-us/windows/win32/api/d3d12/ns-d3d12-d3d12_feature_data_d3d12_options7) | Mesh shaders and sampler feedback | Mesh tier 0, unsupported. Feedback tier 0.9 (90 decimal) reported. |

[CheckFeatureSupport](https://learn.microsoft.com/en-us/windows/win32/api/d3d12/nf-d3d12-id3d12device-checkfeaturesupport) returned S_OK on each nonempty query. Query success only tells me that the device answered. I did not issue any of the four optional workloads. I keep them all untested, including the two reporting nonzero tiers. The missing tiers already rule out inferring the [Ultimate feature set](https://devblogs.microsoft.com/directx/announcing-directx-12-ultimate/). Recheck the [DirectX release inventory](https://learn.microsoft.com/en-us/windows/win32/direct3d12/new-releases) when adding a new runtime or query.

## Reading and checking the snapshot

`environment` records the software inventory. Each case selects only the components described by `path`, then joins its fixture to one display and archive ID. The unique key is fixture, API, path and feature. `exercised` requires observable output or the intended failure control. `reported` is an API answer. `unsupported` records explicit rejection or tier zero on the specified path. `unverified` tracks untested workloads and their prerequisites. `vendor_blocked` is empty because no selected generic fixture encountered a documented vendor restriction. A missing test device is an evidence gap. Game and vendor decisions stay in [E04](https://github.com/bsmokeee/ConcordNT/issues/31), performance in [E03](https://github.com/bsmokeee/ConcordNT/issues/30), packaging and release review in [#44](https://github.com/bsmokeee/ConcordNT/issues/44) and [#32](https://github.com/bsmokeee/ConcordNT/issues/32).

Run `python3 -B docs/compatibility/directx/validate.py --self-test` from the repository root. The [validator](validate.py) checks the A06 join, case identity, status boundaries, archive references, query lines and LF-normalized source hashes. Five negative controls cover duplicate cases, version drift, fixture substitution and both kinds of promotion. It pins the canonical JSON and the filtered transcript for this reviewed snapshot. New observations require a new review of the underlying traces and updated pins. This checks consistency, without rerunning or authenticating the private guest archives.

## Reproduce E12

Use [E02’s exact guest setup](../../../tests/e02/README.md#reproduction), including the [107 E01 packages](../../../tests/e01/ubuntu-extra.tsv), the same Wine 11.0 package and the two verified VKD3D-Proton 3.2 x64 DLLs. Stage the LF [source](../../../tests/e12/query.c) and [runner](../../../tests/e12/run.sh) at `/lab/e12`. Start with a fresh account home in a disposable offline VM, without a NIC, shares, real input, audio, GPU or host display. Run as the unprivileged test account and discard the VM on exit or failure.

```bash
set -eu
bash -n /lab/e12/run.sh
mkdir -m700 "$HOME/winelab" "$HOME/stock"
dpkg-deb -x /lab/wine.deb "$HOME/stock"
export CONCORDNT_WINE_BIN="$HOME/stock/opt/wine-stable/bin"
export HOME="$HOME/winelab" E12_GUEST=isolated
cd "$HOME"
timeout -k 8 565 xvfb-run -a -s "-screen 0 640x480x24 -nolisten tcp" \
    /bin/bash /lab/e12/run.sh
```

An initial Vulkan inventory attempted an XCB surface connection and failed before the query. I removed DISPLAY only for that inventory. Wine still ran under Xvfb. The fresh run exited zero with 229 installed package records, clean audits, two byte-identical PE builds, verified native module hashes and load paths, built-in Wine Vulkan and the expected build IDs. The transcript retains selected output with normalized whitespace, omitting loader addresses, plus SHA-256 references to the inputs and private log archive.

I reviewed [DXVK device selection](https://github.com/doitsujin/dxvk/blob/ad253b8a7e20b7cf16fce7d1c505928a434eac29/src/d3d11/d3d11_features.cpp) and [VKD3D-Proton device queries](https://github.com/HansKristian-Work/vkd3d-proton/blob/16ff748bd71a8662ac993fdf66f79370357608c4/libs/vkd3d/device.c). [E01](../../../tests/e01/README.md#upstream-evidence-and-limits) records the distribution DXVK build (Zlib and file-specific terms), Wine (LGPL-2.1-or-later), Vulkan and Mesa licenses. [E02](../../../tests/e02/README.md#upstream-and-scope) covers VKD3D-Proton (LGPL-2.1-or-later) and dependency exceptions. Original MIT fixture only. No upstream code, binaries or assets are redistributed.

## Proposed follow-up issues

1. **Optional D3D12 workloads.** On a separately authorized physical stack record exact device, OS, driver, shader toolchain and query results first. Run only supported paths, using the four independent oracles in `unverified`. Keep each result scoped to that driver.
2. **Direct2D bitmap rendering.** Start with upstream Wine, one offscreen alpha blend, known interior colors and an invalid target control. Coordinate DirectWrite layout and fallback with [#66](https://github.com/bsmokeee/ConcordNT/issues/66).
3. **DirectPlay local objects.** Inventory existing versioned interfaces and test creation, local state and teardown with no network device. Report unavailable interfaces explicitly.
4. **DirectStorage local reads.** Check upstream availability and decoder licensing, then compare a generated local buffer and truncated input against a CPU reference. Keep throughput out of this correctness test.

[Audio](https://github.com/bsmokeee/ConcordNT/issues/48) has separate offline evidence. [Input](https://github.com/bsmokeee/ConcordNT/issues/49) still needs device qualification. No duplication of those tasks or support promotion here.

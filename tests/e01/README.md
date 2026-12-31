# E01 · Offline Direct3D frame checks

[Issue #25](https://github.com/bsmokeee/ConcordNT/issues/25) builds on [D01](../d01/README.md) and [B02](https://github.com/bsmokeee/ConcordNT/issues/14). I compared stock Wine with DXVK on the same Linux software graphics stack. Each API runs the same Windows x64 executable in both cases. This checks application-visible render target contents before presentation. It cannot establish desktop presentation, hardware support or game performance.

## What the fixture verifies

[frames.c](frames.c) renders three 64 × 48 frames. Their backgrounds cycle red, green and blue. A 16 × 12 patch cycles green, blue and red at (4, 5), (22, 16) and (40, 27). Each frame must match all 3,072 pixels in memory. The check uses the returned row pitch, accounts for RGB byte order, ignores alpha and padding and requires the same bytes to fail the next frame’s expectation. A stale previous frame, blank buffer, swapped channel or misplaced patch therefore fails.

- D3D8 and D3D9 create a hidden window, clear a back buffer and clear a rectangle on it. D3D8 uses `CopyRects` to an image surface. D3D9 uses `GetRenderTargetData` to a system-memory surface. Both read the result through `LockRect`. This MinGW toolchain includes the D3D8 header without an import library, so the test resolves `Direct3DCreate8` dynamically.
- D3D10 and D3D11 clear two offscreen render targets, copy the smaller onto the larger and copy the result into a staging texture. D3D10 maps the texture directly. D3D11 maps it through the immediate context. These cases exercise the public D3D10 and D3D11 entry points separately.
- The API requests a hardware-type device from the translation layer. Both underlying Linux drivers are CPU implementations. Testing generated clears and copies keeps shader compiler and display behavior separate. A screenshot alone could not identify which DLL or driver handled the call.

## Support matrix

| API | Stock WineD3D / OpenGL | DXVK / Vulkan | Native DXVK files in the second arm | Module owning the clear method in both arms |
| --- | --- | --- | --- | --- |
| D3D8 | 3/3 | 3/3 | d3d8, d3d9 | d3d8.dll |
| D3D9 | 3/3 | 3/3 | d3d9 | d3d9.dll |
| D3D10 | 3/3 | 3/3 | d3d10core, d3d11, dxgi | d3d11.dll |
| D3D11 | 3/3 | 3/3 | d3d11, dxgi | d3d11.dll |

I observed 24 matching frames and 24 rejected wrong-frame expectations. Each arm matched 36,864 RGB pixels. The runner compares each pair’s complete fixture output and checks the loader and renderer evidence separately. Both arms reported llvmpipe, LLVM 22.1.2. I used Mesa `26.2.4-1ubuntu1~26.04.1`, Vulkan loader `1.4.341.0-1` and the Lavapipe manifest `lvp_icd.json`. The driver advertised Vulkan 1.4.354. DXVK reported 2.6.0.

**How I distinguished the two paths.** Stock Wine must load its built-in API and WineD3D with the llvmpipe OpenGL renderer. DXVK must load the specified native files from each case directory and report its version and llvmpipe device. Both arms check the module that contains the live device’s clear function. My first run produced matching D3D10 pixels but rejected its DXVK trace because WineD3D also loaded. Wine’s built-in D3D10 entry DLL imports WineD3D even when it calls the native D3D10Core. I checked that path separately and added the clear function check to all four APIs. The other three DXVK cases reject a WineD3D load. A second run correctly identified the clear methods but failed my exact-version check because DXVK logs use CRLF. I allowed trailing whitespace on the version line and retained the full version check.

**Scope.** This is a narrow pass for these calls, formats and exact x64 inputs. Frame presentation, shaders, PE32, hardware GPU support, latency, throughput and real games remain unqualified. [#29](https://github.com/bsmokeee/ConcordNT/issues/29) should start by checking compatibility with this same DXGI build (SHA-256 `c971b1435e74d3a871dec12e08d6650ad67b209f72c48f731a960a40f11ebd92`). A change to the shared build requires repeating the affected pairs. [#44](https://github.com/bsmokeee/ConcordNT/issues/44) owns automatic runtime selection, [#45](https://github.com/bsmokeee/ConcordNT/issues/45) presentation, [#46](https://github.com/bsmokeee/ConcordNT/issues/46) shader interfaces and [#50](https://github.com/bsmokeee/ConcordNT/issues/50) wider feature support. These guest settings are for engineering tests only.

## Reproduction

Use a disposable offline Ubuntu Base 26.04.1 amd64 guest with [A04 inputs](../../docs/experiments/a04-ubuntu-inputs/README.md), [A12 snapshot verification](../../docs/experiments/a12-ubuntu-compiler-inputs.md) and [B01’s verified Wine runtime](../../docs/experiments/b01-console-launch.md#reproduction-inputs). I used QEMU TCG, one virtual CPU, 12 GiB RAM, no default devices, no network card, no GPU or audio passthrough, no host shares and no host display. Use only trusted inputs and a fresh guest. Do not point this at a real user session, existing prefix or physical device.

1. Match the 122-package base and validate each row in [ubuntu-extra.tsv](ubuntu-extra.tsv) against the authenticated Ubuntu snapshot at `20261228T000000Z`. The 107 rows contain package, version, architecture and SHA-256 separated by tabs. The file has no header and its SHA-256 is `bae4f554cddc1388e20eeabb22080aa537bf6a42a808b86384b85845e46bc09c`. Install only the verified local packages offline without recommends. Check for an empty package audit and the exact combined 229-package inventory.
2. Stage LF sources under `/lab/e01` and the verified Wine package at `/lab/wine.deb`, both administrator-owned. Run as a fresh unprivileged guest user (UID 1208, no supplementary groups, no new privileges). Start with an empty private home, `PATH=/usr/bin:/bin`, `LC_ALL=C`, `TZ=UTC` and `SOURCE_DATE_EPOCH=0`. Keep all other user variables unset.
3. Run the following commands inside the guest and discard the entire guest afterwards, including on failure. The environment flag and device checks are guards against mistakes. The VM supplies the isolation.

```bash
set -eu
bash -n /lab/e01/run.sh
mkdir -m700 "$HOME/winelab" "$HOME/stock"
dpkg-deb -x /lab/wine.deb "$HOME/stock"
export CONCORDNT_WINE_BIN="$HOME/stock/opt/wine-stable/bin"
export HOME="$HOME/winelab" E01_GUEST=isolated
cd "$HOME"
timeout -k 8 565 xvfb-run -a -s "-screen 0 640x480x24 -nolisten tcp" \
    /bin/bash /lab/e01/run.sh
```

The [runner](run.sh) checks Wine and DLL hashes. It builds each test twice using MinGW-w64 GCC 13-posix with the PE timestamp disabled and compares the two binaries before execution. Wine 11.0 uses a fresh prefix. The two arms have separate working directories. Only the DXVK directories contain the required app-local DLLs, with native selection limited to those processes. The distribution uses the suffix `.dll.so` for these five files. I checked their PE32+ AMD64 DLL headers and imports before using the original bytes under their `.dll` names.

## Evidence from the final run

Each pair passed the frame check and produced identical fixture output. For example, the D3D10 clear method belonged to `d3d11.dll` in both runs. The loader identified that module as Wine built-in in the baseline and as the app-local native DXVK file in the second run. The following fixture lines therefore need the accompanying driver and loader checks.

```text
D3D10 clear method in d3d11.dll
D3D10 frame 0 RGB 3072/3072, wrong frame rejected
D3D10 frame 1 RGB 3072/3072, wrong frame rejected
D3D10 frame 2 RGB 3072/3072, wrong frame rejected
D3D10 exit 0
```

I checked all four binary pairs, the staged source hashes, the five DXVK hashes, the full package inventory, empty package audits and guest exit zero. The last digest identifies my local evidence for this run only. The guest logs and executables stay outside Git.

```text
848e0a1cef689c6c94bcee153826b00ccb5d19d76894c7b973441919ebedacf9  frame8.exe
aa0b0acb3183667c485b0b5594c87d8fbc27ac4376764fbbd9d86ae8ce43294f  frame9.exe
4f3d09c7152715cce307e04223c7eb5eae85d2c4378831a05a07384ebfb31551  frame10.exe
eb69325df9b2b6261c9a51f3410ba6a5e05e854f0260dfe9504f664b3a64c53f  frame11.exe
7af835dba238e281c92245caefdc1f830ba2ff4754d27cef3064da43d1771f6b  evidence.tar.gz
```

## Upstream evidence and limits

- I checked DXVK [v2.6 setup and DLL combinations](https://github.com/doitsujin/dxvk/blob/ad253b8a7e20b7cf16fce7d1c505928a434eac29/README.md), [license](https://github.com/doitsujin/dxvk/blob/ad253b8a7e20b7cf16fce7d1c505928a434eac29/LICENSE), [D3D8](https://github.com/doitsujin/dxvk/blob/ad253b8a7e20b7cf16fce7d1c505928a434eac29/src/d3d8/d3d8_main.cpp), [D3D9](https://github.com/doitsujin/dxvk/blob/ad253b8a7e20b7cf16fce7d1c505928a434eac29/src/d3d9/d3d9_main.cpp), [D3D10Core](https://github.com/doitsujin/dxvk/blob/ad253b8a7e20b7cf16fce7d1c505928a434eac29/src/d3d10/d3d10_core.cpp), [D3D11](https://github.com/doitsujin/dxvk/blob/ad253b8a7e20b7cf16fce7d1c505928a434eac29/src/d3d11/d3d11_main.cpp) and [DXGI](https://github.com/doitsujin/dxvk/blob/ad253b8a7e20b7cf16fce7d1c505928a434eac29/src/dxgi/dxgi_main.cpp). The actual binaries come from Ubuntu `dxvk-wine64 2.6+ds-1`. For D3D10, [Wine’s imports](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/d3d10/Makefile.in) explain the WineD3D dependency. DXVK’s [D3D11 build](https://github.com/doitsujin/dxvk/blob/ad253b8a7e20b7cf16fce7d1c505928a434eac29/src/d3d11/meson.build) includes the [D3D10 device](https://github.com/doitsujin/dxvk/blob/ad253b8a7e20b7cf16fce7d1c505928a434eac29/src/d3d10/d3d10_device.cpp). The upstream pin identifies the reviewed source and the package hash identifies the distribution build. The Debian copyright file lists Zlib with additional terms for specific assets, headers, tools and packaging, including SIL OFL, BSD and LGPL.
- I checked [Wine 11.0](../../docs/audits/wine-11.0/README.md) and its [D3D8](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/d3d8/device.c), [D3D9](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/d3d9/device.c), [D3D10](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/d3d10/d3d10_main.c), [D3D11](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/d3d11/d3d11_main.c) and [WineD3D OpenGL renderer](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/wined3d/adapter_gl.c) sources under LGPL-2.1-or-later.
- I used the distribution packages in the manifest for [Mesa software rendering](https://docs.mesa3d.org/envvars.html) and the [Vulkan loader](https://github.com/KhronosGroup/Vulkan-Loader/blob/main/docs/LoaderDriverInterface.md). I checked `/usr/share/doc/<package>/copyright` in the pinned packages. Mesa’s default MIT terms have file-specific exceptions. Vulkan loader and tools list Apache-2.0 and MIT terms. LLVM lists Apache-2.0 with LLVM exceptions and other component terms. See the [dependency ledger](../../docs/DEPENDENCY-LEDGER.md). These checks concern evaluation only. Redistribution and production require separate review.
- Microsoft documents [D3D9 surface changes](https://learn.microsoft.com/en-us/windows/win32/direct3d9/converting-to-directx-9), [render target readback](https://learn.microsoft.com/en-us/windows/win32/api/d3d9/nf-d3d9-idirect3ddevice9-getrendertargetdata), [D3D10 texture mapping](https://learn.microsoft.com/en-us/windows/win32/api/d3d10/nf-d3d10-id3d10texture2d-map) and [D3D11 context mapping](https://learn.microsoft.com/en-us/windows/win32/api/d3d11/nf-d3d11-id3d11devicecontext-map). The fixture uses [module lookup by address](https://learn.microsoft.com/en-us/windows/win32/api/libloaderapi/nf-libloaderapi-getmodulehandleexw) while the device is live. The MIT fixture is original. No upstream code, binaries, SDK files, user assets or games are included.

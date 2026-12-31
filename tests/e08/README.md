# E08 · Compiling and drawing original HLSL

For [#46](https://github.com/bsmokeee/ConcordNT/issues/46) I selected the Windows x64 `D3DCompile` entry in Wine’s built-in `d3dcompiler_47.dll`. The [fixture](shaders.c) checks the compiler output twice and exercises it through the two D3D11 paths from [E01](../e01/README.md). Both run on a software renderer in a disposable guest. [E02](../e02/README.md) exercised D3D12 copies without shaders and supplies no DXIL evidence.

## What the application sees

| Interface or format | Evidence and boundary |
| --- | --- |
| [D3DCompile](https://learn.microsoft.com/en-us/windows/win32/api/d3dcompiler/nf-d3dcompiler-d3dcompile) | In-memory HLSL, explicit byte lengths, entry `main`, zero flags, no macros or includes. I check the HRESULT and both returned COM blobs independently, use their reported sizes and release each reference. |
| DXBC | One pass-through vertex shader (`vs_4_0`) and two constant pixel shaders (`ps_4_0`). Both compiles of each must return S_OK and equal bytes with the DXBC header. The input layout, shader creation and draws check consumption. The magic alone cannot identify the shader model. |
| Other D3DCompiler exports | Wine’s [version 47 export table](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/d3dcompiler_47/d3dcompiler_47.spec) lists Compile2, file compilation, preprocessing, reflection, disassembly, signature extraction and stripping. Library reflection and compression are stubs here. No separate qualification of these exports, earlier DLL versions or file/include behavior. |
| Legacy helpers | Wine’s [D3DX9_43 build](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/d3dx9_43/Makefile.in) imports compiler 43. Its [shared implementation](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/d3dx9_36/shader.c) can also return the [D3DX constant table](https://learn.microsoft.com/en-us/windows/win32/direct3d9/d3dxcompileshader). [D3DX11_43](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/d3dx11_43/d3dx11_43.spec) declares memory and file compiles but stubs resource compilation. D3DX9/10/11, effects, assembly and older shader profiles remain untested. |
| DXIL and DXC | [DXC](https://github.com/microsoft/DirectXShaderCompiler/blob/9c9779de3d7a60f9ff6bf7e3fdc566dd32de8956/README.md) is the separate candidate for Shader Model 6. Its [ABI](https://github.com/microsoft/DirectXShaderCompiler/blob/9c9779de3d7a60f9ff6bf7e3fdc566dd32de8956/include/dxc/dxcapi.h) uses class and interface IDs with `DxcCreateInstance`, [IDxcCompiler3](https://learn.microsoft.com/en-us/windows/win32/api/dxcapi/ns-dxcapi-idxccompiler3) and structured results. Check the call HRESULT, compilation status and object/error outputs separately. A Linux shared library alone cannot satisfy Windows PE imports. Compiler, validator, driver and consumer compatibility need separate checks. No DXC, validator or DXIL execution here. |

## Controls and reproduction

The [runner](run.sh) builds the same MinGW-w64 x64 PE twice with timestamps disabled. It checks Wine and DXVK hashes, compares builds, and requires identical fixture output and all three identical DXBC files across runs. Stock uses WineD3D/OpenGL. DXVK uses only its app-local D3D11 and DXGI modules over Vulkan. Both use the built-in compiler. I check the loader, renderer and the module containing the live context’s Draw method. The compiler itself [imports WineD3D](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/d3dcompiler_47/Makefile.in), so loading WineD3D alone does not identify the drawing path.

I clear the 37 × 19 RGBA8 target to transparent blue before each draw. One oversized triangle covers the viewport. The pixel shader changes from opaque red to opaque cyan. On the staging copy I check all four bytes of every pixel using the mapped row pitch and count any matches to the opposite shader. A clear alone or a stale red draw cannot pass both checks.

Use the exact [E01 reproduction inputs](../e01/README.md#reproduction) and guest isolation. Match its 122 base packages and all 107 [additional pins](../e01/ubuntu-extra.tsv). Use QEMU TCG, one vCPU, 12 GiB RAM, Ubuntu Base 26.04.1 amd64, no NIC, physical devices, host display or shared folders. Stage only the two LF sources in `/lab/e08` and the verified B01 Wine package at `/lab/wine.deb` as administrator-owned inputs. Run the following as E01’s unprivileged user with a fresh private home and clean environment inside that guest. The VM provides isolation. Discard the guest on success or failure.

```bash
set -eu
sha256sum /lab/e08/*
bash -n /lab/e08/run.sh
mkdir -m700 "$HOME/winelab" "$HOME/stock"
dpkg-deb -x /lab/wine.deb "$HOME/stock"
export CONCORDNT_WINE_BIN="$HOME/stock/opt/wine-stable/bin"
export HOME="$HOME/winelab" E08_GUEST=isolated
cd "$HOME"
timeout -k 8 565 xvfb-run -a -s "-screen 0 640x480x24 -nolisten tcp" \
    /bin/bash /lab/e08/run.sh
```

## Observed in the guest

Wine 11.0, GCC 13-posix, DXVK 2.6.0, Mesa 26.2.4-1ubuntu1~26.04.1 and LLVM 22.1.2. Stock reported llvmpipe via OpenGL. DXVK reported llvmpipe through the Lavapipe Vulkan driver (API 1.4.354). Both runs loaded the built-in compiler, and Draw belonged to the respective built-in or native D3D11 module.

| Case | Stock | DXVK |
| --- | --- | --- |
| Position / red / cyan DXBC, two compiles each | 420 / 380 / 380 bytes | Same sizes and bytes |
| Red draw | 703/703 RGBA, 0 cyan | 703/703 RGBA, 0 cyan |
| Cyan draw | 703/703 RGBA, 0 red | 703/703 RGBA, 0 red |
| Undeclared identifier in `ps_4_0` | `80004005`, E5005 at 1:38, no code | Same |
| Valid red source targeting `ps_6_0` | `80004001`, E5033 unknown profile, no code | Same |

For the errors, I require a failing HRESULT, no shader blob and a diagnostic naming the missing identifier (`absent_color`) or requested profile. The exact numbers and location above were observed. The profile refusal applies to this compiler, independently of any GPU capability.

I checked the staged source hashes, all 229 package records, empty package audits, loopback-only networking and exit zero. Both runs ended with identical fixture output. SHA-256 values for this run follow. The last identifies a local archive and may change on repetition.

```text
c0bbf09ff35ec7ce3ecaaedad84cffe8e0e41ca0d05d9a542ff0a226a59e9096  shaders.c
7df08460ebedc06460186c84147c6447e0d5288fb2670a5c488c4fdb6dc84022  run.sh
9e6df8868e03e635fa2b5e61301e049f8747e5434c60b0926c4b70724a0e5a52  draw.exe
0ce2afdf84ed21064c1d664a46a8227f32b7d58ece980805002b621a332ca4b5  position.dxbc
ac1a797ffc11dca7d0f66510eeda4ecaffcd8856e8b386e975de4eecce2339a7  red.dxbc
ca3d3b620a3de5e70b36a59aca7e69b4925fa5f0239b95bc92eced773d51da69  cyan.dxbc
c2853d58f98a977cc302efafee81ee6b63d0ccef7b1f7642399a8a81a4f74db9  evidence.tar.gz
```

## Integration limits and provenance

- [Wine 11.0](../../docs/audits/wine-11.0/README.md), revision `db11d0fe6a169c457e23d007e20404643d067aa8`. Version 47 builds the [shared compiler](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/d3dcompiler_43/compiler.c), which forwards through Compile2 to [vkd3d utilities](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/libs/vkd3d/libs/vkd3d-utils/vkd3d_utils_main.c) and the [HLSL implementation](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/libs/vkd3d/libs/vkd3d-shader/hlsl.c). These Wine sources are LGPL-2.1-or-later. Preserve notices and corresponding source obligations in any future packaging review.
- I used the [E01 pins and license audit](../e01/README.md) for DXVK 2.6.0, Mesa, LLVM, the Vulkan loader and toolchain. DXVK’s internal translation remains its own concern. For #44, keep compiler selection separate from renderer selection. For #45 and #50, report compile and draw results separately from adapter features and display support. This does not promote [A06](../../docs/compatibility/README.md) rows.
- I reviewed DXC revision `9c9779de3d7a60f9ff6bf7e3fdc566dd32de8956` as a source-only candidate. Its [Illinois/NCSA license](https://github.com/microsoft/DirectXShaderCompiler/blob/9c9779de3d7a60f9ff6bf7e3fdc566dd32de8956/LICENSE.TXT) and [third-party notices](https://github.com/microsoft/DirectXShaderCompiler/blob/9c9779de3d7a60f9ff6bf7e3fdc566dd32de8956/ThirdPartyNotices.txt) require component-specific review. Preserve applicable notices and check rights for each compiler, validator or SDK artifact before any redistribution. No proprietary binaries, upstream sources, games or SDK files are included.
- The original MIT fixture covers only these SM4 vertex and pixel programs. PE32, feature-level coverage, complex HLSL, presentation, hardware, performance, Windows parity and production support remain unverified.

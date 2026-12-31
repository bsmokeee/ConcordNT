# E09 · Legacy graphics inventory

[Issue #47](https://github.com/bsmokeee/ConcordNT/issues/47) · Revision 1 · 2026-12-31 · Windows x64 under Wine 11.0

I evaluated the existing Wine interfaces before considering new runtime code. This snapshot covers selected offscreen operations. A successful factory or a loaded DLL is insufficient evidence of drawing.

## API families and limits

| Family | Upstream candidate and evidence | What remains open |
| --- | --- | --- |
| DirectDraw 1, 2, 4 and 7 | Wine’s [entry points](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/ddraw/ddraw.spec) and [interface tables](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/ddraw/ddraw.c) distinguish these revisions. I used [DirectDrawCreateEx](https://learn.microsoft.com/en-us/windows/win32/api/ddraw/nf-ddraw-directdrawcreateex) with IID_IDirectDraw7 and normal cooperative mode. | Earlier interfaces, mode switching, primary surfaces, flip chains, clipping, stretch, color keys, overlays and lost surface restoration. |
| DirectDraw 7 indexed surfaces | I checked the [surface](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/ddraw/surface.c) and [palette](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/ddraw/palette.c) paths against [Blt](https://learn.microsoft.com/en-us/windows/win32/api/ddraw/nf-ddraw-idirectdrawsurface7-blt), [Lock](https://learn.microsoft.com/en-us/windows/win32/api/ddraw/nf-ddraw-idirectdrawsurface7-lock), [GetPalette](https://learn.microsoft.com/en-us/windows/win32/api/ddraw/nf-ddraw-idirectdrawsurface7-getpalette), [SetEntries](https://learn.microsoft.com/en-us/windows/win32/api/ddraw/nf-ddraw-idirectdrawpalette-setentries) and [GetEntries](https://learn.microsoft.com/en-us/windows/win32/api/ddraw/nf-ddraw-idirectdrawpalette-getentries). | Index storage and palette lookup are separate. No displayed palette conversion or hardware scanout was measured. |
| Early Direct3D | Wine exposes [Direct3D 1, 2, 3 and 7 interfaces](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/ddraw/ddraw.c). The [device implementation](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/ddraw/device.c) includes v1 execute buffers, v2/v3 immediate calls and v7 primitive submission. I exercised only v7. | Execute buffers, older viewport and material behavior, indexed draws, textures, lighting, depth, blending and exact edge rules. |
| Retained mode | The [D3DRM export table](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/d3drm/d3drm.spec) exposes Direct3DRMCreate. | Factory behavior, scene graphs, animation and asset loading are untested. |
| Non-shader D3DX | [D3DX9_43](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/d3dx9_43/Makefile.in) builds [shared math](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/d3dx9_36/math.c). I selected [translation](https://learn.microsoft.com/en-us/windows/win32/direct3d9/d3dxmatrixtranslation), [coordinate transformation](https://learn.microsoft.com/en-us/windows/win32/direct3d9/d3dxvec3transformcoord) and [matrix inversion](https://learn.microsoft.com/en-us/windows/win32/direct3d9/d3dxmatrixinverse). | Other DLL revisions, D3DX10/11, image and texture helpers, sprites, fonts, meshes and effects are untested. No SDK redistributables. |
| Adjacent 2D and text | [Direct2D](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/d2d1/d2d1.spec) and [DirectWrite](https://github.com/wine-mirror/wine/blob/db11d0fe6a169c457e23d007e20404643d067aa8/dlls/dwrite/dwrite.spec) expose separate factory entry points. | No factory calls, rasterization, font fallback or text layout results in this snapshot. |

## Fixture controls

- [legacy.c](legacy.c) creates two 13 × 9 system-memory surfaces. The destination starts at index 7. A 7 × 5 blit from an index-42 source must change only the rectangle at (3, 2). I compare each index byte using the returned pitch and independently verify that entry 42 reads back as RGB (19, 71, 201) through the attached palette. The initial lookup must return DDERR_NOPALETTEATTACHED.
- The same program requests the Direct3D 7 HAL interface on a separate 32 × 32 target. A premature EndScene must return D3DERR_SCENE_NOT_IN_SCENE. After a blue clear I draw a solid red triangle with pretransformed vertices and lighting and culling disabled. I check the 32-bit RGB masks, read the locked surface by row pitch and compare two 8 × 8 blocks away from the edges. The inside must be red and the outside blue. I ignore the high byte.
- [transform.c](transform.c) keeps the D3DX9 headers separate. A translation maps (1, 3, −2) to (8, 1, 1). Its inverse must recover the exact coordinates. Inversion of an all-zero matrix must return NULL. These small integers do not test floating-point tolerance.

## Observed results

I ran the fixture under Wine 11.0 with GCC 13-posix. The loader reported built-in DDRAW, d3dx9_43 and WineD3D. Both the guest OpenGL query and the WineD3D trace reported llvmpipe (LLVM 22.1.2, 256 bits). The HAL request therefore used software rendering. I observed these lines and exit zero.

```text
D3DX9_43 translation and inverse passed, singular rejected
unattached 0x8876023c
P8 indices 117/117 entry 42 RGB 19 71 201
outside scene 0x887602f9
D3D7 triangle red 64/64 outside blue 64/64
```

The two builds matched. I checked the staged hashes, all 229 guest package records, clean audits, loopback-only networking and guest exit. These SHA-256 values identify this run. The local evidence archive can change on repetition.

```text
1e0b85467e5cbd8355940bb37deb724bc2b2acb48da9f50ed30057de49e9ed1f  legacy.c
d841d3a0ea007fba6ed508a931c9eb8515ec428af2d013be35f108cc975fca0e  run.sh
dc7824c58378d33a027925213f1d20fc8be9ec40c272bab537ecdc1698c18bfc  transform.c
7af22574c050623e8c0187ce81e70ecac7c3224fffc51732f5d6e2799c7432ac  legacy.exe
318558cd1e584068c4609d34c4d88fb82350123ebbe87e7b38d0bce809b32af8  evidence.tar.gz
```

## Reproduce in the guest

Use [E01’s pinned guest](../e01/README.md#reproduction) and [B01 Wine inputs](../../docs/experiments/b01-console-launch.md#reproduction-inputs). The guest is Ubuntu Base 26.04.1 amd64 on QEMU TCG with one vCPU, 12 GiB RAM, no NIC, host shares, host display or physical GPU or audio devices. Use its 122 base packages and all 107 [additional pins](../e01/ubuntu-extra.tsv). Stage the three LF source files as administrator-owned inputs under `/lab/e09` and the verified Wine package at `/lab/wine.deb`.

Run as E01’s unprivileged guest user with its clean environment and a fresh private home. The VM provides isolation. Discard it after the run, even on failure.

```bash
set -eu
sha256sum /lab/e09/*
bash -n /lab/e09/run.sh
uname -r
mkdir -m700 "$HOME/winelab" "$HOME/stock"
dpkg-deb -x /lab/wine.deb "$HOME/stock"
export CONCORDNT_WINE_BIN="$HOME/stock/opt/wine-stable/bin"
export HOME="$HOME/winelab" E09_GUEST=isolated
cd "$HOME"
timeout -k 8 565 xvfb-run -a -s "-screen 0 640x480x24 -nolisten tcp" \
    /bin/bash /lab/e09/run.sh
```

## Scope and next checks

The original MIT programs and [runner](run.sh) use public interfaces only. I reviewed [Wine 11.0](../../docs/audits/wine-11.0/README.md) at `db11d0fe6a169c457e23d007e20404643d067aa8`. The reviewed DirectDraw, Direct3D and math source files are LGPL-2.1-or-later. E01 documents the Mesa and toolchain inputs. No external code, binaries, games or artwork are included. #44 retains packaging and redistribution review. [E01](../e01/README.md), [E02](../e02/README.md) and [E08](../e08/README.md) cover later D3D or shader work.

For #50, report these individual operations separately from hardware features. A useful follow-up for Direct2D and DirectWrite would compare offscreen geometry and glyph layout at two scales against an independent reference, coordinating font coverage with #66. No PE32, Windows parity, presentation, physical performance or title compatibility claim.

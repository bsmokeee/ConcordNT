// SPDX-License-Identifier: MIT
// E09. System-memory indices and a separate fixed-function RGB draw.
#define WIN32_LEAN_AND_MEAN
#define DIRECTDRAW_VERSION 0x0700
#define DIRECT3D_VERSION 0x0700
#include <windows.h>
#include <ddraw.h>
#include <d3d.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CALL(p, method, ...) (p)->lpVtbl->method(p, __VA_ARGS__)
#define DROP(p) do { if (p) (p)->lpVtbl->Release(p); } while (0)
#define REQUIRE(expr) do { if (!(expr)) { printf("failed: %s\n", #expr); goto done; } } while (0)
#define CHECK(expr) do { HRESULT r_ = (expr); if (FAILED(r_)) { \
    printf("failed: %s 0x%08lx\n", #expr, (unsigned long)r_); goto done; } } while (0)

int test_math(void);

static int indexed(IDirectDraw7 *dd)
{
    IDirectDrawSurface7 *src = NULL, *dst = NULL;
    IDirectDrawPalette *pal = NULL, *attached = NULL;
    PALETTEENTRY entries[256] = {0}, color = {19, 71, 201, 0}, actual = {0};
    DDSURFACEDESC2 desc = {0}, map = {0};
    RECT patch = {3, 2, 10, 7};
    DDBLTFX fill = {0};
    int matched = 0, ok = 0;
    desc.dwSize = sizeof(desc);
    desc.dwFlags = DDSD_WIDTH | DDSD_HEIGHT | DDSD_CAPS | DDSD_PIXELFORMAT;
    desc.ddsCaps.dwCaps = DDSCAPS_OFFSCREENPLAIN | DDSCAPS_SYSTEMMEMORY;
    desc.dwWidth = 13;
    desc.dwHeight = 9;
    desc.ddpfPixelFormat.dwSize = sizeof(DDPIXELFORMAT);
    desc.ddpfPixelFormat.dwFlags = DDPF_RGB | DDPF_PALETTEINDEXED8;
    desc.ddpfPixelFormat.dwRGBBitCount = 8;
    CHECK(CALL(dd, CreateSurface, &desc, &src, NULL));
    CHECK(CALL(dd, CreateSurface, &desc, &dst, NULL));
    HRESULT no_pal = CALL(dst, GetPalette, &attached);
    printf("unattached 0x%08lx\n", (unsigned long)no_pal);
    REQUIRE(no_pal == DDERR_NOPALETTEATTACHED && !attached);
    CHECK(CALL(dd, CreatePalette, DDPCAPS_8BIT | DDPCAPS_ALLOW256, entries, &pal, NULL));
    CHECK(CALL(dst, SetPalette, pal));
    CHECK(CALL(dst, GetPalette, &attached));
    REQUIRE(attached == pal);
    fill.dwSize = sizeof(fill);
    fill.dwFillColor = 42;
    CHECK(CALL(src, Blt, NULL, NULL, NULL, DDBLT_COLORFILL | DDBLT_WAIT, &fill));
    fill.dwFillColor = 7;
    CHECK(CALL(dst, Blt, NULL, NULL, NULL, DDBLT_COLORFILL | DDBLT_WAIT, &fill));
    RECT part = {0, 0, 7, 5};
    CHECK(CALL(dst, Blt, &patch, src, &part, DDBLT_WAIT, NULL));
    CHECK(CALL(pal, SetEntries, 0, 42, 1, &color));
    CHECK(CALL(attached, GetEntries, 0, 42, 1, &actual));
    REQUIRE(actual.peRed == 19 && actual.peGreen == 71 && actual.peBlue == 201);
    map.dwSize = sizeof(map);
    CHECK(CALL(dst, Lock, NULL, &map, DDLOCK_WAIT | DDLOCK_READONLY, NULL));
    if (map.ddpfPixelFormat.dwRGBBitCount == 8 && map.lPitch >= 13) {
        for (int y = 0; y < 9; ++y) {
            const BYTE *row = (const BYTE *)map.lpSurface + y * map.lPitch;
            for (int x = 0; x < 13; ++x) {
                int inside = x >= 3 && x < 10 && y >= 2 && y < 7;
                matched += row[x] == (inside ? 42 : 7);
            }
        }
    }
    CHECK(CALL(dst, Unlock, NULL));
    printf("P8 indices %d/117 entry 42 RGB 19 71 201\n", matched);
    ok = matched == 117;
done:
    DROP(attached); DROP(pal); DROP(dst); DROP(src);
    return ok;
}

static int triangle(IDirectDraw7 *dd)
{
    IDirect3D7 *api = NULL;
    IDirect3DDevice7 *dev = NULL;
    IDirectDrawSurface7 *image = NULL;
    DDSURFACEDESC2 desc = {0}, map = {0};
    D3DVIEWPORT7 vp = {0, 0, 32, 32, 0, 1};
    struct vertex { float x, y, z, rhw; DWORD diffuse; } vertices[] = {
        {2, 2, 0, 1, 0xffff0000}, {26, 2, 0, 1, 0xffff0000}, {2, 26, 0, 1, 0xffff0000}
    };
    int red = 0, blue = 0, ok = 0;
    CHECK(CALL(dd, QueryInterface, &IID_IDirect3D7, (void **)&api));
    desc.dwSize = sizeof(desc);
    desc.dwFlags = DDSD_WIDTH | DDSD_HEIGHT | DDSD_CAPS;
    desc.ddsCaps.dwCaps = DDSCAPS_OFFSCREENPLAIN | DDSCAPS_3DDEVICE;
    desc.dwWidth = desc.dwHeight = 32;
    CHECK(CALL(dd, CreateSurface, &desc, &image, NULL));
    CHECK(CALL(api, CreateDevice, &IID_IDirect3DHALDevice, image, &dev));
    HRESULT no_scene = dev->lpVtbl->EndScene(dev);
    printf("outside scene 0x%08lx\n", (unsigned long)no_scene);
    REQUIRE(no_scene == D3DERR_SCENE_NOT_IN_SCENE);
    CHECK(CALL(dev, SetViewport, &vp));
    CHECK(CALL(dev, SetRenderState, D3DRENDERSTATE_CULLMODE, D3DCULL_NONE));
    CHECK(CALL(dev, SetRenderState, D3DRENDERSTATE_LIGHTING, FALSE));
    CHECK(CALL(dev, Clear, 0, NULL, D3DCLEAR_TARGET, 0xff0000ff, 1, 0));
    CHECK(dev->lpVtbl->BeginScene(dev));
    CHECK(CALL(dev, DrawPrimitive, D3DPT_TRIANGLELIST, D3DFVF_XYZRHW | D3DFVF_DIFFUSE,
               vertices, 3, 0));
    CHECK(dev->lpVtbl->EndScene(dev));
    map.dwSize = sizeof(map);
    CHECK(CALL(image, Lock, NULL, &map, DDLOCK_WAIT | DDLOCK_READONLY, NULL));
    const DDPIXELFORMAT *f = &map.ddpfPixelFormat;
    if (f->dwRGBBitCount == 32 && f->dwRBitMask == 0xff0000 && f->dwGBitMask == 0xff00 &&
        f->dwBBitMask == 0xff && map.lPitch >= 128) {
        // Keep both sample blocks away from x=2, y=2 and x+y=28.
        for (int y = 5; y < 13; ++y) {
            const BYTE *base = map.lpSurface;
            const DWORD *in = (const DWORD *)(base + y * map.lPitch);
            const DWORD *out = (const DWORD *)(base + (y+15) * map.lPitch);
            for (int x = 5; x < 13; ++x) {
                red += (in[x] & 0xffffff) == 0xff0000;
                blue += (out[x+15] & 0xffffff) == 0xff;
            }
        }
    }
    CHECK(CALL(image, Unlock, NULL));
    printf("D3D7 triangle red %d/64 outside blue %d/64\n", red, blue);
    ok = red == 64 && blue == 64;
done:
    DROP(dev); DROP(image); DROP(api);
    return ok;
}

int main(void)
{
    const char *lab = getenv("E09_GUEST");
    if (!lab || strcmp(lab, "isolated") ||
        !GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "wine_get_version"))
        return 77;
    int ok = test_math();
    IDirectDraw7 *dd = NULL;
    CHECK(DirectDrawCreateEx(NULL, (void **)&dd, &IID_IDirectDraw7, NULL));
    CHECK(CALL(dd, SetCooperativeLevel, NULL, DDSCL_NORMAL));
    ok &= indexed(dd);
    ok &= triangle(dd);
    DROP(dd);
    return !ok;
done:
    DROP(dd);
    return 1;
}

// SPDX-License-Identifier: MIT
// E01. Build a separate x86-64 PE for each API in the offline guest.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#if API == 8
#include <d3d8.h>
#elif API == 9
#include <d3d9.h>
#elif API == 10
#include <d3d10.h>
#elif API == 11
#include <d3d11.h>
#else
#error Select one D3D API
#endif

enum { WIDTH = 64, HEIGHT = 48, PATCH_W = 16, PATCH_H = 12, FRAMES = 3 };

#define CALL(p, method, ...) (p)->lpVtbl->method(p, __VA_ARGS__)
#define DROP(p) do { if (p) (p)->lpVtbl->Release(p); } while (0)
#define CHECK(expr) do { \
    HRESULT hr_ = (expr); \
    if (FAILED(hr_)) { fprintf(stderr, "%s: 0x%08lx\n", #expr, (unsigned long)hr_); goto done; } \
} while (0)

// A dependency can be loaded without implementing the device. Identify
// the module containing the clear method while the device is still live.
static int clear_owner(LPCWSTR address)
{
    const char *name = API == 8 ? "d3d8.dll" : API == 9 ? "d3d9.dll" : "d3d11.dll";
    HMODULE owner = NULL;
    if (!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS, address, &owner))
        return 0;
    int match = owner == GetModuleHandleA(name);
    FreeLibrary(owner);
    if (match) printf("D3D%d clear method in %s\n", API, name);
    return match;
}

// Check every RGB byte, independent of row padding and unused X/alpha.
static int matches(const unsigned char *data, UINT pitch, int frame)
{
    static const int left[] = {4, 22, 40}, top[] = {5, 16, 27};
    if (!data || pitch < WIDTH * 4) return 0;
    for (int y = 0; y < HEIGHT; ++y) {
        const unsigned char *row = data + (size_t)y * pitch;
        for (int x = 0; x < WIDTH; ++x) {
            int patch = x >= left[frame] && x < left[frame] + PATCH_W &&
                        y >= top[frame] && y < top[frame] + PATCH_H;
            int channel = (frame + patch) % 3;
            for (int c = 0; c < 3; ++c) {
                int byte = API < 10 ? 2 - c : c;
                if (row[4 * x + byte] != (c == channel ? 255 : 0)) return 0;
            }
        }
    }
    return 1;
}

static int verify(const void *data, UINT pitch, int frame)
{
    if (!matches(data, pitch, frame) || matches(data, pitch, (frame + 1) % FRAMES)) {
        fprintf(stderr, "D3D%d frame %d readback mismatch\n", API, frame);
        return 0;
    }
    printf("D3D%d frame %d RGB 3072/3072, wrong frame rejected\n", API, frame);
    return 1;
}

#if API < 10
static int render(void)
{
    const D3DCOLOR rgb[] = {0xffff0000, 0xff00ff00, 0xff0000ff};
    int result = 1;
    D3DPRESENT_PARAMETERS pp = {0};
    HWND window = CreateWindowW(L"STATIC", L"E01", WS_POPUP, 0, 0, WIDTH, HEIGHT,
                                NULL, NULL, GetModuleHandleW(NULL), NULL);
    if (!window) return 1;
    pp.hDeviceWindow = window;
    pp.Windowed = TRUE;
    pp.BackBufferWidth = WIDTH;
    pp.BackBufferHeight = HEIGHT;
    pp.BackBufferFormat = D3DFMT_X8R8G8B8;
    pp.BackBufferCount = 1;
    pp.SwapEffect = D3DSWAPEFFECT_DISCARD;

#if API == 8
    IDirect3DDevice8 *dev = NULL;
    IDirect3DSurface8 *target = NULL, *cpu = NULL;
    IDirect3D8 *d3d = NULL;
    // This MinGW package has the D3D8 header but no import library.
    HMODULE module = LoadLibraryW(L"d3d8.dll");
    if (!module) goto done;
    IDirect3D8 *(WINAPI *create)(UINT);
    FARPROC proc = GetProcAddress(module, "Direct3DCreate8");
    if (!proc) goto done;
    memcpy(&create, &proc, sizeof(create));
    d3d = create(D3D_SDK_VERSION);
#else
    IDirect3DDevice9 *dev = NULL;
    IDirect3DSurface9 *target = NULL, *cpu = NULL;
    IDirect3D9 *d3d = Direct3DCreate9(D3D_SDK_VERSION);
#endif
    if (!d3d) goto done;
    CHECK(CALL(d3d, CreateDevice, D3DADAPTER_DEFAULT, D3DDEVTYPE_HAL, window,
               D3DCREATE_HARDWARE_VERTEXPROCESSING, &pp, &dev));
    if (!clear_owner((LPCWSTR)dev->lpVtbl->Clear)) goto done;
#if API == 8
    CHECK(CALL(dev, GetBackBuffer, 0, D3DBACKBUFFER_TYPE_MONO, &target));
    CHECK(CALL(dev, CreateImageSurface, WIDTH, HEIGHT, pp.BackBufferFormat, &cpu));
#else
    CHECK(CALL(dev, GetBackBuffer, 0, 0, D3DBACKBUFFER_TYPE_MONO, &target));
    CHECK(CALL(dev, CreateOffscreenPlainSurface, WIDTH, HEIGHT, pp.BackBufferFormat,
               D3DPOOL_SYSTEMMEM, &cpu, NULL));
#endif
    for (int i = 0; i < FRAMES; ++i) {
        LONG x = 4 + 18 * i, y = 5 + 11 * i;
        D3DRECT rect = {x, y, x + PATCH_W, y + PATCH_H};
        D3DLOCKED_RECT map;
        CHECK(CALL(dev, Clear, 0, NULL, D3DCLEAR_TARGET, rgb[i], 1.0f, 0));
        CHECK(CALL(dev, Clear, 1, &rect, D3DCLEAR_TARGET, rgb[(i + 1) % 3], 1.0f, 0));
#if API == 8
        CHECK(CALL(dev, CopyRects, target, NULL, 0, cpu, NULL));
#else
        CHECK(CALL(dev, GetRenderTargetData, target, cpu));
#endif
        CHECK(CALL(cpu, LockRect, &map, NULL, D3DLOCK_READONLY));
        int ok = map.Pitch > 0 && verify(map.pBits, (UINT)map.Pitch, i);
        CHECK(cpu->lpVtbl->UnlockRect(cpu));
        if (!ok) goto done;
    }
    result = 0;
done:
    DROP(cpu);
    DROP(target);
    DROP(dev);
    DROP(d3d);
#if API == 8
    if (module) FreeLibrary(module);
#endif
    DestroyWindow(window);
    return result;
}
#else
static int render(void)
{
    const float rgb[][4] = {{1,0,0,1}, {0,1,0,1}, {0,0,1,1}};
    int result = 1;
#if API == 10
    ID3D10Device *dev = NULL, *ctx = NULL;
    ID3D10Texture2D *image = NULL, *tile = NULL, *cpu = NULL;
    ID3D10RenderTargetView *back = NULL, *front = NULL;
    D3D10_TEXTURE2D_DESC desc = {0};
    typedef ID3D10Resource Resource;
    desc.BindFlags = D3D10_BIND_RENDER_TARGET;
    CHECK(D3D10CreateDevice(NULL, D3D10_DRIVER_TYPE_HARDWARE, NULL, 0, D3D10_SDK_VERSION, &dev));
    ctx = dev;
#else
    ID3D11Device *dev = NULL;
    ID3D11DeviceContext *ctx = NULL;
    ID3D11Texture2D *image = NULL, *tile = NULL, *cpu = NULL;
    ID3D11RenderTargetView *back = NULL, *front = NULL;
    D3D11_TEXTURE2D_DESC desc = {0};
    typedef ID3D11Resource Resource;
    desc.BindFlags = D3D11_BIND_RENDER_TARGET;
    CHECK(D3D11CreateDevice(NULL, D3D_DRIVER_TYPE_HARDWARE, NULL, 0, NULL, 0,
                            D3D11_SDK_VERSION, &dev, NULL, &ctx));
#endif
    if (!clear_owner((LPCWSTR)ctx->lpVtbl->ClearRenderTargetView)) goto done;
    desc.Format = DXGI_FORMAT_R8G8B8A8_UNORM;
    desc.MipLevels = desc.ArraySize = desc.SampleDesc.Count = 1;
    desc.Width = PATCH_W;
    desc.Height = PATCH_H;
    CHECK(CALL(dev, CreateTexture2D, &desc, NULL, &tile));
    CHECK(CALL(dev, CreateRenderTargetView, (Resource *)tile, NULL, &front));
    desc.Width = WIDTH;
    desc.Height = HEIGHT;
    CHECK(CALL(dev, CreateTexture2D, &desc, NULL, &image));
    CHECK(CALL(dev, CreateRenderTargetView, (Resource *)image, NULL, &back));
    desc.BindFlags = 0;
#if API == 10
    desc.Usage = D3D10_USAGE_STAGING;
    desc.CPUAccessFlags = D3D10_CPU_ACCESS_READ;
#else
    desc.Usage = D3D11_USAGE_STAGING;
    desc.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
#endif
    CHECK(CALL(dev, CreateTexture2D, &desc, NULL, &cpu));
    for (int i = 0; i < FRAMES; ++i) {
        CALL(ctx, ClearRenderTargetView, back, rgb[i]);
        CALL(ctx, ClearRenderTargetView, front, rgb[(i + 1) % 3]);
        CALL(ctx, CopySubresourceRegion, (Resource *)image, 0, 4 + 18 * i, 5 + 11 * i, 0,
             (Resource *)tile, 0, NULL);
        CALL(ctx, CopyResource, (Resource *)cpu, (Resource *)image);
#if API == 10
        D3D10_MAPPED_TEXTURE2D map;
        CHECK(CALL(cpu, Map, 0, D3D10_MAP_READ, 0, &map));
        int ok = verify(map.pData, map.RowPitch, i);
        CALL(cpu, Unmap, 0);
#else
        D3D11_MAPPED_SUBRESOURCE map;
        CHECK(CALL(ctx, Map, (Resource *)cpu, 0, D3D11_MAP_READ, 0, &map));
        int ok = verify(map.pData, map.RowPitch, i);
        CALL(ctx, Unmap, (Resource *)cpu, 0);
#endif
        if (!ok) goto done;
    }
    result = 0;
done:
    DROP(cpu);
    DROP(front);
    DROP(back);
    DROP(tile);
    DROP(image);
#if API == 11
    DROP(ctx);
#endif
    DROP(dev);
    return result;
}
#endif

int main(void)
{
    const char *lab = getenv("E01_GUEST");
    if (!lab || strcmp(lab, "isolated") ||
        !GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "wine_get_version"))
        return 77;
    int result = render();
    printf("D3D%d exit %d\n", API, result);
    return result;
}

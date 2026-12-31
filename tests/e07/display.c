// SPDX-License-Identifier: MIT
// E07. One native DXGI, one adapter and two live translation devices.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <initguid.h>
#include <dxgi1_4.h>
#include <d3d11.h>
#include <d3d12.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>

#define CALL(p, method, ...) (p)->lpVtbl->method(p, __VA_ARGS__)
#define DROP(p) do { if (p) (p)->lpVtbl->Release(p); } while (0)
#define REQUIRE(expr) do { if (!(expr)) { printf("failed: %s\n", #expr); goto done; } } while (0)
#define CHECK(expr) do { HRESULT r_ = (expr); if (FAILED(r_)) { \
    printf("failed: %s 0x%08lx\n", #expr, (unsigned long)r_); goto done; } } while (0)

static const DXGI_FORMAT format = DXGI_FORMAT_R8G8B8A8_UNORM;
static const float colors[][4] = {{1,0,0,1}, {0,1,0,1}, {0,0,1,1}, {1,1,0,1}};

static void dispatch(void)
{
    MSG msg;
    while (PeekMessageW(&msg, NULL, 0, 0, PM_REMOVE)) {
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
}

static int owns(LPCWSTR address, const wchar_t *name)
{
    HMODULE module = NULL;
    if (!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS, address, &module)) return 0;
    int match = module == GetModuleHandleW(name);
    FreeLibrary(module);
    return match;
}

static int same_luid(LUID a, LUID b)
{
    return a.LowPart == b.LowPart && a.HighPart == b.HighPart;
}

static int same_gpu(const DXGI_ADAPTER_DESC1 *a, const DXGI_ADAPTER_DESC1 *b)
{
    return same_luid(a->AdapterLuid, b->AdapterLuid) && a->VendorId == b->VendorId &&
           a->DeviceId == b->DeviceId && a->Flags == b->Flags && !wcscmp(a->Description, b->Description);
}

static int outputs(IDXGIAdapter1 *gpu, const char *label)
{
    int count = 0;
    while (count < 4) {
        IDXGIOutput *out = NULL;
        HRESULT hr = CALL(gpu, EnumOutputs, count, &out);
        if (hr == DXGI_ERROR_NOT_FOUND && !out) return count;
        DXGI_OUTPUT_DESC desc;
        if (hr != S_OK || !out || CALL(out, GetDesc, &desc) != S_OK) {
            DROP(out);
            return -1;
        }
        DROP(out);
        RECT r = desc.DesktopCoordinates;
        if (!desc.AttachedToDesktop || !desc.Monitor || r.right <= r.left || r.bottom <= r.top)
            return -1;
        printf("%s output %d %ls [%ld,%ld,%ld,%ld]\n", label, count, desc.DeviceName,
               r.left, r.top, r.right, r.bottom);
        ++count;
    }
    return -1;
}

// Handshake with the guest's private compositor controller, never a host display.
static int transition(IDXGIAdapter1 *gpu, const char *request, const char *ack, int expected)
{
    FILE *signal = fopen(request, "wb");
    if (!signal || fclose(signal)) return 0;
    DWORD start = GetTickCount();
    while (GetFileAttributesA(ack) == INVALID_FILE_ATTRIBUTES) {
        if (GetTickCount() - start > 20000) return 0;
        dispatch();
        Sleep(40);
    }
    start = GetTickCount();
    do {
        dispatch();
        if (GetSystemMetrics(SM_CMONITORS) == expected) break;
        Sleep(50);
    } while (GetTickCount() - start < 5000);
    int win = GetSystemMetrics(SM_CMONITORS);
    int n = outputs(gpu, ack);
    printf("%s Windows %d DXGI %d expected %d\n", ack, win, n, expected);
    return win == expected && n == expected;
}

static int clear11(IDXGISwapChain3 *chain, ID3D11Device *dev, ID3D11DeviceContext *ctx,
                   UINT w, UINT h, const float *color)
{
    ID3D11Texture2D *texture = NULL;
    ID3D11RenderTargetView *view = NULL;
    D3D11_TEXTURE2D_DESC desc;
    int ok = 0;
    CHECK(CALL(chain, GetBuffer, 0, &IID_ID3D11Texture2D, (void **)&texture));
    CALL(texture, GetDesc, &desc);
    REQUIRE(desc.Width == w && desc.Height == h && desc.Format == format);
    CHECK(CALL(dev, CreateRenderTargetView, (ID3D11Resource *)texture, NULL, &view));
    CALL(ctx, ClearRenderTargetView, view, color);
    ctx->lpVtbl->Flush(ctx);
    ok = 1;
done:
    DROP(view);
    DROP(texture);
    return ok;
}

static int clear12(IDXGISwapChain3 *chain, ID3D12Device *dev, ID3D12CommandQueue *queue,
                   UINT w, UINT h, const float *color)
{
    ID3D12Resource *texture = NULL;
    ID3D12CommandAllocator *allocator = NULL;
    ID3D12GraphicsCommandList *list = NULL;
    ID3D12DescriptorHeap *heap = NULL;
    ID3D12Fence *fence = NULL;
    HANDLE event = NULL;
    int ok = 0;
    UINT index = chain->lpVtbl->GetCurrentBackBufferIndex(chain);
    REQUIRE(index < 2);
    CHECK(CALL(chain, GetBuffer, index, &IID_ID3D12Resource, (void **)&texture));
    D3D12_RESOURCE_DESC desc;
    CALL(texture, GetDesc, &desc);
    REQUIRE(desc.Width == w && desc.Height == h && desc.Format == format);
    CHECK(CALL(dev, CreateCommandAllocator, D3D12_COMMAND_LIST_TYPE_DIRECT,
               &IID_ID3D12CommandAllocator, (void **)&allocator));
    CHECK(CALL(dev, CreateCommandList, 0, D3D12_COMMAND_LIST_TYPE_DIRECT, allocator,
               NULL, &IID_ID3D12GraphicsCommandList, (void **)&list));
    REQUIRE(owns((LPCWSTR)list->lpVtbl->ClearRenderTargetView, L"d3d12core.dll"));
    D3D12_DESCRIPTOR_HEAP_DESC hd = {.Type = D3D12_DESCRIPTOR_HEAP_TYPE_RTV, .NumDescriptors = 1};
    CHECK(CALL(dev, CreateDescriptorHeap, &hd, &IID_ID3D12DescriptorHeap, (void **)&heap));
    D3D12_CPU_DESCRIPTOR_HANDLE handle;
    CALL(heap, GetCPUDescriptorHandleForHeapStart, &handle);
    CALL(dev, CreateRenderTargetView, texture, NULL, handle);
    D3D12_RESOURCE_BARRIER barrier = {
        .Type = D3D12_RESOURCE_BARRIER_TYPE_TRANSITION,
        .Transition = {texture, 0, D3D12_RESOURCE_STATE_PRESENT, D3D12_RESOURCE_STATE_RENDER_TARGET}
    };
    CALL(list, ResourceBarrier, 1, &barrier);
    CALL(list, ClearRenderTargetView, handle, color, 0, NULL);
    barrier.Transition.StateBefore = D3D12_RESOURCE_STATE_RENDER_TARGET;
    barrier.Transition.StateAfter = D3D12_RESOURCE_STATE_PRESENT;
    CALL(list, ResourceBarrier, 1, &barrier);
    CHECK(list->lpVtbl->Close(list));
    CHECK(CALL(dev, CreateFence, 0, D3D12_FENCE_FLAG_NONE, &IID_ID3D12Fence, (void **)&fence));
    event = CreateEventW(NULL, FALSE, FALSE, NULL);
    REQUIRE(event);
    ID3D12CommandList *commands[] = {(ID3D12CommandList *)list};
    CALL(queue, ExecuteCommandLists, 1, commands);
    // On a hung or failed submission never release objects still used by the queue.
    if (FAILED(CALL(queue, Signal, fence, 1)) || FAILED(CALL(fence, SetEventOnCompletion, 1, event)) ||
        WaitForSingleObject(event, 15000) != WAIT_OBJECT_0 || fence->lpVtbl->GetCompletedValue(fence) != 1)
        ExitProcess(5);
    ok = 1;
done:
    if (event) CloseHandle(event);
    DROP(fence); DROP(heap); DROP(list); DROP(allocator); DROP(texture);
    return ok;
}

static int present(IDXGIFactory4 *factory, ID3D11Device *dev11, ID3D11DeviceContext *ctx,
                   ID3D12Device *dev12, ID3D12CommandQueue *queue)
{
    IDXGISwapChain1 *base = NULL;
    IDXGISwapChain3 *chain = NULL;
    int ok = 0, api = queue ? 12 : 11;
    HWND hwnd = CreateWindowExW(0, L"STATIC", L"E07-DXGI", WS_POPUP | WS_VISIBLE,
                                48, 48, 160, 112, NULL, NULL, GetModuleHandleW(NULL), NULL);
    REQUIRE(hwnd);
    dispatch();
    DXGI_SWAP_CHAIN_DESC1 desc = {
        .Width = 160, .Height = 112, .Format = format, .SampleDesc.Count = 1,
        .BufferUsage = DXGI_USAGE_RENDER_TARGET_OUTPUT, .BufferCount = 2,
        .SwapEffect = DXGI_SWAP_EFFECT_FLIP_DISCARD
    };
    IUnknown *source = queue ? (IUnknown *)queue : (IUnknown *)dev11;
    CHECK(CALL(factory, CreateSwapChainForHwnd, source, hwnd, &desc, NULL, NULL, &base));
    CHECK(CALL(base, QueryInterface, &IID_IDXGISwapChain3, (void **)&chain));
    REQUIRE(owns((LPCWSTR)chain->lpVtbl->Present, L"dxgi.dll"));
    HRESULT bad_sync = CALL(chain, Present, 5, 0);
    HRESULT bad_resize = CALL(chain, ResizeBuffers, 0, 99, 71, DXGI_FORMAT_UNKNOWN,
                              DXGI_SWAP_CHAIN_FLAG_FRAME_LATENCY_WAITABLE_OBJECT);
    printf("D3D%d invalid sync %08lx invalid resize %08lx\n", api,
           (unsigned long)bad_sync, (unsigned long)bad_resize);
    REQUIRE(bad_sync == DXGI_ERROR_INVALID_CALL && bad_resize == DXGI_ERROR_INVALID_CALL);
    for (int i = 0; i < 4; ++i) {
        UINT width[] = {160, 240, 320, 192}, height[] = {112, 152, 200, 128};
        UINT w = width[i], h = height[i], before, after;
        BOOL fullscreen = FALSE;
        if (i >= 2) REQUIRE(CALL(chain, SetFullscreenState, i == 2, NULL) == S_OK);
        if (i == 1 || i == 3)
            REQUIRE(SetWindowPos(hwnd, NULL, 48, 48, w, h, SWP_NOZORDER | SWP_SHOWWINDOW));
        dispatch();
        if (i) CHECK(CALL(chain, ResizeBuffers, 0, w, h, DXGI_FORMAT_UNKNOWN, 0));
        CHECK(CALL(chain, GetFullscreenState, &fullscreen, NULL));
        REQUIRE(!!fullscreen == (i == 2));
        CHECK(CALL(chain, GetDesc1, &desc));
        REQUIRE(desc.Width == w && desc.Height == h && desc.Format == format && desc.BufferCount == 2);
        if (queue) REQUIRE(clear12(chain, dev12, queue, w, h, colors[i]));
        else REQUIRE(clear11(chain, dev11, ctx, w, h, colors[i]));
        CHECK(CALL(chain, GetLastPresentCount, &before));
        HRESULT hr = CALL(chain, Present, 1, 0);
        CHECK(CALL(chain, GetLastPresentCount, &after));
        printf("D3D%d %ux%u full %d Present %08lx count %u->%u\n",
               api, w, h, (int)fullscreen, (unsigned long)hr, before, after);
        REQUIRE(hr == S_OK && after == before + 1);
        dispatch();
    }
    ok = 1;
done:
    if (chain) CALL(chain, SetFullscreenState, FALSE, NULL);
    DROP(chain); DROP(base);
    if (hwnd) DestroyWindow(hwnd);
    dispatch();
    return ok;
}

int main(void)
{
    const char *lab = getenv("E07_GUEST");
    if (!lab || strcmp(lab, "isolated") ||
        !GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "wine_get_version"))
        return 77;
    setvbuf(stdout, NULL, _IONBF, 0);
    IDXGIFactory4 *factory = NULL;
    IDXGIAdapter1 *gpu = NULL, *by_id = NULL, *extra = NULL;
    IDXGIDevice *dx11 = NULL;
    IDXGIAdapter *from11 = NULL;
    ID3D11Device *d11 = NULL;
    ID3D11DeviceContext *ctx = NULL;
    ID3D12Device *d12 = NULL;
    ID3D12CommandQueue *queue = NULL;
    DXGI_ADAPTER_DESC1 info, roundtrip;
    DXGI_ADAPTER_DESC info11;
    D3D_FEATURE_LEVEL fl;
    LUID id12;
    int ok = 0;
    CHECK(CreateDXGIFactory1(&IID_IDXGIFactory4, (void **)&factory));
    REQUIRE(owns((LPCWSTR)factory->lpVtbl->EnumAdapters1, L"dxgi.dll"));
    CHECK(CALL(factory, EnumAdapters1, 0, &gpu));
    REQUIRE(CALL(factory, EnumAdapters1, 1, &extra) == DXGI_ERROR_NOT_FOUND && !extra);
    CHECK(CALL(gpu, GetDesc1, &info));
    REQUIRE(wcsstr(info.Description, L"llvmpipe"));
    CHECK(CALL(factory, EnumAdapterByLuid, info.AdapterLuid, &IID_IDXGIAdapter1, (void **)&by_id));
    CHECK(CALL(by_id, GetDesc1, &roundtrip));
    REQUIRE(same_gpu(&info, &roundtrip));
    printf("adapter %ls IDs %04x:%04x flags %x LUID %08lx.%08lx\n", info.Description,
           info.VendorId, info.DeviceId, info.Flags, (unsigned long)info.AdapterLuid.HighPart,
           info.AdapterLuid.LowPart);
    REQUIRE(outputs(gpu, "initial") == 1);
    CHECK(D3D11CreateDevice((IDXGIAdapter *)gpu, D3D_DRIVER_TYPE_UNKNOWN, NULL, 0, NULL, 0,
                            D3D11_SDK_VERSION, &d11, &fl, &ctx));
    REQUIRE(owns((LPCWSTR)ctx->lpVtbl->ClearRenderTargetView, L"d3d11.dll"));
    CHECK(CALL(d11, QueryInterface, &IID_IDXGIDevice, (void **)&dx11));
    CHECK(CALL(dx11, GetAdapter, &from11));
    CHECK(CALL(from11, GetDesc, &info11));
    REQUIRE(same_luid(info.AdapterLuid, info11.AdapterLuid) && info11.VendorId == info.VendorId &&
            info11.DeviceId == info.DeviceId);
    CHECK(D3D12CreateDevice((IUnknown *)gpu, D3D_FEATURE_LEVEL_11_0, &IID_ID3D12Device, (void **)&d12));
    CALL(d12, GetAdapterLuid, &id12);
    REQUIRE(same_luid(info.AdapterLuid, id12));
    D3D12_COMMAND_QUEUE_DESC q = {.Type = D3D12_COMMAND_LIST_TYPE_DIRECT};
    CHECK(CALL(d12, CreateCommandQueue, &q, &IID_ID3D12CommandQueue, (void **)&queue));
    UINT format11 = 0;
    D3D12_FEATURE_DATA_FORMAT_SUPPORT format12 = {.Format = format};
    CHECK(CALL(d11, CheckFormatSupport, format, &format11));
    CHECK(CALL(d12, CheckFeatureSupport, D3D12_FEATURE_FORMAT_SUPPORT, &format12, sizeof(format12)));
    printf("matched LUID D3D11 feature %x RGBA8 flags %x D3D12 RGBA8 flags %x\n",
           fl, format11, format12.Support1);
    REQUIRE((format11 & D3D11_FORMAT_SUPPORT_RENDER_TARGET) &&
            (format12.Support1 & D3D12_FORMAT_SUPPORT1_RENDER_TARGET));
    int a = present(factory, d11, ctx, NULL, NULL);
    int added = transition(gpu, "add.request", "add.done", 2);
    int b = present(factory, NULL, NULL, d12, queue);
    int removed = transition(gpu, "remove.request", "remove.done", 1);
    ok = a && b && added && removed;
done:
    DROP(queue); DROP(d12); DROP(from11); DROP(dx11); DROP(ctx); DROP(d11);
    DROP(extra); DROP(by_id); DROP(gpu); DROP(factory);
    return !ok;
}

// SPDX-License-Identifier: MIT
// Original offscreen D3D12 check for an isolated x64 Wine guest.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <initguid.h>
#include <dxgi1_2.h>
#include <d3d12.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>

#define CALL(p, method, ...) (p)->lpVtbl->method(p, __VA_ARGS__)
#define DROP(p) do { if (p) (p)->lpVtbl->Release(p); } while (0)
#define CHECK(expr) do { \
    HRESULT hr_ = (expr); \
    if (FAILED(hr_)) { fprintf(stderr, "%s: 0x%08lx\n", #expr, (unsigned long)hr_); goto done; } \
} while (0)

enum { WIDTH = 63, HEIGHT = 47 };

static int verify(const BYTE *image, UINT pitch)
{
    unsigned int count[3] = {0};
    for (UINT y = 0; y < HEIGHT; ++y) {
        for (UINT x = 0; x < WIDTH; ++x) {
            const BYTE *pixel = image + y * pitch + x * 4;
            int red = 5 <= x && x < 35 && 6 <= y && y < 26;
            int green = 24 <= x && x < 56 && 19 <= y && y < 40;
            int index = green ? 1 : red ? 0 : 2;
            for (int c = 0; c < 4; ++c) {
                if (pixel[c] != (c == index || c == 3 ? 255 : 0)) {
                    fprintf(stderr, "Pixel mismatch at %u,%u component %d\n", x, y, c);
                    return 0;
                }
            }
            ++count[index];
        }
    }
    printf("RGBA pixels red=%u green=%u blue=%u\n", count[0], count[1], count[2]);
    return count[0] == 523 && count[1] == 672 && count[2] == 1766;
}

static int scene(void)
{
    IDXGIFactory1 *factory = NULL;
    IDXGIAdapter1 *adapter = NULL;
    ID3D12Device *dev = NULL;
    ID3D12CommandQueue *queue = NULL;
    ID3D12CommandAllocator *allocator = NULL;
    ID3D12GraphicsCommandList *list = NULL;
    ID3D12DescriptorHeap *views = NULL;
    ID3D12Resource *target = NULL, *buffer = NULL;
    ID3D12Fence *fence = NULL;
    HANDLE finished = NULL;
    HMODULE owner = NULL;
    int result = 1, submitted = 0;
    DXGI_ADAPTER_DESC1 info;
    LUID device_id;

    CHECK(CreateDXGIFactory1(&IID_IDXGIFactory1, (void **)&factory));
    CHECK(CALL(factory, EnumAdapters1, 0, &adapter));
    CHECK(CALL(adapter, GetDesc1, &info));
    if (!wcsstr(info.Description, L"llvmpipe")) goto done;
    CHECK(D3D12CreateDevice((IUnknown *)adapter, D3D_FEATURE_LEVEL_11_0,
                            &IID_ID3D12Device, (void **)&dev));
    CALL(dev, GetAdapterLuid, &device_id);
    if (device_id.LowPart != info.AdapterLuid.LowPart ||
        device_id.HighPart != info.AdapterLuid.HighPart) goto done;
    puts("DXGI llvmpipe and D3D12 device LUID matched");

    D3D12_COMMAND_QUEUE_DESC q = {.Type = D3D12_COMMAND_LIST_TYPE_DIRECT};
    CHECK(CALL(dev, CreateCommandQueue, &q, &IID_ID3D12CommandQueue, (void **)&queue));
    CHECK(CALL(dev, CreateCommandAllocator, q.Type, &IID_ID3D12CommandAllocator, (void **)&allocator));
    CHECK(CALL(dev, CreateCommandList, 0, q.Type, allocator, NULL,
               &IID_ID3D12GraphicsCommandList, (void **)&list));
    if (!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS,
                            (LPCWSTR)list->lpVtbl->ClearRenderTargetView, &owner) ||
        owner != GetModuleHandleW(L"d3d12core.dll")) goto done;
    puts("ClearRenderTargetView in d3d12core.dll");
    CHECK(CALL(dev, CreateFence, 0, D3D12_FENCE_FLAG_NONE, &IID_ID3D12Fence, (void **)&fence));
    finished = CreateEventW(NULL, FALSE, FALSE, NULL);
    if (!finished) goto done;

    D3D12_RESOURCE_DESC texture = {
        .Dimension = D3D12_RESOURCE_DIMENSION_TEXTURE2D,
        .Width = WIDTH, .Height = HEIGHT, .DepthOrArraySize = 1, .MipLevels = 1,
        .Format = DXGI_FORMAT_R8G8B8A8_UNORM, .SampleDesc.Count = 1,
        .Flags = D3D12_RESOURCE_FLAG_ALLOW_RENDER_TARGET
    };
    D3D12_HEAP_PROPERTIES heap = {
        .Type = D3D12_HEAP_TYPE_DEFAULT, .CreationNodeMask = 1, .VisibleNodeMask = 1
    };
    CHECK(CALL(dev, CreateCommittedResource, &heap, D3D12_HEAP_FLAG_NONE, &texture,
               D3D12_RESOURCE_STATE_RENDER_TARGET, NULL, &IID_ID3D12Resource, (void **)&target));
    D3D12_DESCRIPTOR_HEAP_DESC rtv = {.Type = D3D12_DESCRIPTOR_HEAP_TYPE_RTV, .NumDescriptors = 1};
    CHECK(CALL(dev, CreateDescriptorHeap, &rtv, &IID_ID3D12DescriptorHeap, (void **)&views));
    D3D12_CPU_DESCRIPTOR_HANDLE handle;
    CALL(views, GetCPUDescriptorHandleForHeapStart, &handle);
    CALL(dev, CreateRenderTargetView, target, NULL, handle);

    D3D12_PLACED_SUBRESOURCE_FOOTPRINT layout;
    UINT rows;
    UINT64 row_bytes, bytes;
    CALL(dev, GetCopyableFootprints, &texture, 0, 1, 0, &layout, &rows, &row_bytes, &bytes);
    UINT pitch = layout.Footprint.RowPitch;
    if (layout.Offset || rows != HEIGHT || row_bytes != WIDTH * 4 ||
        layout.Footprint.Format != texture.Format || layout.Footprint.Width != WIDTH ||
        layout.Footprint.Height != HEIGHT || layout.Footprint.Depth != 1 ||
        pitch < row_bytes || pitch > 4096 || pitch % D3D12_TEXTURE_DATA_PITCH_ALIGNMENT ||
        bytes < (rows - 1) * pitch + row_bytes || bytes > rows * pitch) goto done;
    printf("Readback pitch=%u bytes=%llu\n", pitch, (unsigned long long)bytes);
    D3D12_RESOURCE_DESC linear = {
        .Dimension = D3D12_RESOURCE_DIMENSION_BUFFER, .Width = bytes,
        .Height = 1, .DepthOrArraySize = 1, .MipLevels = 1, .SampleDesc.Count = 1,
        .Layout = D3D12_TEXTURE_LAYOUT_ROW_MAJOR
    };
    heap.Type = D3D12_HEAP_TYPE_READBACK;
    CHECK(CALL(dev, CreateCommittedResource, &heap, D3D12_HEAP_FLAG_NONE, &linear,
               D3D12_RESOURCE_STATE_COPY_DEST, NULL, &IID_ID3D12Resource, (void **)&buffer));

    const float blue[] = {0,0,1,1}, red[] = {1,0,0,1}, green[] = {0,1,0,1};
    D3D12_RECT first = {5,6,35,26}, last = {24,19,56,40};
    CALL(list, ClearRenderTargetView, handle, blue, 0, NULL);
    CALL(list, ClearRenderTargetView, handle, red, 1, &first);
    CALL(list, ClearRenderTargetView, handle, green, 1, &last);
    D3D12_RESOURCE_BARRIER barrier = {
        .Type = D3D12_RESOURCE_BARRIER_TYPE_TRANSITION,
        .Transition = {target, 0, D3D12_RESOURCE_STATE_RENDER_TARGET, D3D12_RESOURCE_STATE_COPY_SOURCE}
    };
    CALL(list, ResourceBarrier, 1, &barrier);
    D3D12_TEXTURE_COPY_LOCATION src = {
        .pResource = target, .Type = D3D12_TEXTURE_COPY_TYPE_SUBRESOURCE_INDEX, .SubresourceIndex = 0
    };
    D3D12_TEXTURE_COPY_LOCATION dst = {
        .pResource = buffer, .Type = D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT, .PlacedFootprint = layout
    };
    CALL(list, CopyTextureRegion, &dst, 0, 0, 0, &src, NULL);
    CHECK(list->lpVtbl->Close(list));
    ID3D12CommandList *commands[] = {(ID3D12CommandList *)list};
    CALL(queue, ExecuteCommandLists, 1, commands);
    submitted = 1;
    CHECK(CALL(queue, Signal, fence, 1));
    CHECK(CALL(fence, SetEventOnCompletion, 1, finished));
    if (WaitForSingleObject(finished, 30000) != WAIT_OBJECT_0 ||
        fence->lpVtbl->GetCompletedValue(fence) != 1) goto done;
    submitted = 0;
    CHECK(dev->lpVtbl->GetDeviceRemovedReason(dev));
    puts("Direct queue fence 1 completed");

    D3D12_RANGE read = {0, (SIZE_T)bytes}, written = {0, 0};
    void *ptr = NULL;
    CHECK(CALL(buffer, Map, 0, &read, &ptr));
    if (ptr && verify(ptr, pitch)) result = 0;
    CALL(buffer, Unmap, 0, &written);
done:
    if (submitted) {
        // A timeout does not establish completion. Leave any live objects
        // to process teardown and do not access the readback buffer.
        fprintf(stderr, "Submission completion unknown\n");
        ExitProcess(2);
    }
    if (finished) CloseHandle(finished);
    DROP(fence);
    DROP(list);
    DROP(allocator);
    DROP(buffer);
    DROP(views);
    DROP(target);
    DROP(queue);
    DROP(dev);
    DROP(adapter);
    DROP(factory);
    if (owner) FreeLibrary(owner);
    return result;
}

int main(void)
{
    const char *lab = getenv("E02_GUEST");
    if (!lab || strcmp(lab, "isolated") ||
        !GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "wine_get_version")) return 77;
    int rc = scene();
    printf("D3D12 exit %d\n", rc);
    return rc;
}

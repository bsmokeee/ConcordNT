// SPDX-License-Identifier: MIT
// E12. Query the named software adapter. This program never issues shader work.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <initguid.h>
#include <dxgi1_2.h>
#include <d3d11.h>
#include <d3d12.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>

#define CALL(p, method, ...) (p)->lpVtbl->method(p, __VA_ARGS__)
#define DROP(p) do { if (p) (p)->lpVtbl->Release(p); } while (0)
#define REQUIRE(expr) do { if (!(expr)) { printf("failed: %s\n", #expr); goto done; } } while (0)
#define QUERY(feature, data) REQUIRE(CALL(d12, CheckFeatureSupport, feature, &(data), sizeof(data)) == S_OK)

static int same(LUID a, LUID b)
{
    return a.HighPart == b.HighPart && a.LowPart == b.LowPart;
}

int main(void)
{
    const char *lab = getenv("E12_GUEST");
    if (!lab || strcmp(lab, "isolated") ||
        !GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "wine_get_version"))
        return 77;
    IDXGIFactory1 *factory = NULL;
    IDXGIAdapter1 *adapter = NULL;
    IDXGIDevice *dxgi = NULL;
    IDXGIAdapter *from11 = NULL;
    ID3D11Device *d11 = NULL;
    ID3D12Device *d12 = NULL;
    DXGI_ADAPTER_DESC1 gpu;
    DXGI_ADAPTER_DESC gpu11;
    LUID luid;
    int ok = 0;
    D3D_FEATURE_LEVEL chosen;
    const D3D_FEATURE_LEVEL levels[] = {D3D_FEATURE_LEVEL_12_2, D3D_FEATURE_LEVEL_12_1,
        D3D_FEATURE_LEVEL_12_0, D3D_FEATURE_LEVEL_11_1, D3D_FEATURE_LEVEL_11_0};
    D3D12_FEATURE_DATA_FEATURE_LEVELS fl = {ARRAYSIZE(levels), levels, 0};
    D3D12_FEATURE_DATA_SHADER_MODEL sm = {D3D_SHADER_MODEL_6_7};
    D3D12_FEATURE_DATA_D3D12_OPTIONS5 rt = {0};
    D3D12_FEATURE_DATA_D3D12_OPTIONS6 rates = {0};
    D3D12_FEATURE_DATA_D3D12_OPTIONS7 mesh = {0};

    REQUIRE(CreateDXGIFactory1(&IID_IDXGIFactory1, (void **)&factory) == S_OK);
    REQUIRE(CALL(factory, EnumAdapters1, 0, &adapter) == S_OK);
    REQUIRE(CALL(adapter, GetDesc1, &gpu) == S_OK && wcsstr(gpu.Description, L"llvmpipe"));
    printf("CPU %ls vendor=%x device=%x flags=%x\n", gpu.Description, gpu.VendorId, gpu.DeviceId, gpu.Flags);
    // An explicit 11.1/11.0 request differs from E07's default list.
    REQUIRE(D3D11CreateDevice((IDXGIAdapter *)adapter, D3D_DRIVER_TYPE_UNKNOWN, NULL, 0,
                              levels + 3, 2, D3D11_SDK_VERSION, &d11, &chosen, NULL) == S_OK);
    REQUIRE(chosen == levels[3] || chosen == levels[4]);
    REQUIRE(CALL(d11, QueryInterface, &IID_IDXGIDevice, (void **)&dxgi) == S_OK);
    REQUIRE(CALL(dxgi, GetAdapter, &from11) == S_OK);
    REQUIRE(CALL(from11, GetDesc, &gpu11) == S_OK && same(gpu11.AdapterLuid, gpu.AdapterLuid));
    REQUIRE(D3D12CreateDevice((IUnknown *)adapter, D3D_FEATURE_LEVEL_11_0,
                              &IID_ID3D12Device, (void **)&d12) == S_OK);
    CALL(d12, GetAdapterLuid, &luid);
    REQUIRE(same(luid, gpu.AdapterLuid));

    D3D12_FEATURE_DATA_FEATURE_LEVELS empty = {0};
    HRESULT hr = CALL(d12, CheckFeatureSupport, D3D12_FEATURE_FEATURE_LEVELS, &empty, sizeof(empty));
    printf("empty levels=%08lx\n", (unsigned long)hr);
    REQUIRE(hr == E_INVALIDARG);
    QUERY(D3D12_FEATURE_FEATURE_LEVELS, fl);
    int found = 0;
    for (UINT i = 0; i < ARRAYSIZE(levels); ++i) found |= fl.MaxSupportedFeatureLevel == levels[i];
    REQUIRE(found);
    QUERY(D3D12_FEATURE_SHADER_MODEL, sm);
    REQUIRE(sm.HighestShaderModel == D3D_SHADER_MODEL_5_1 ||
            (sm.HighestShaderModel >= D3D_SHADER_MODEL_6_0 && sm.HighestShaderModel <= D3D_SHADER_MODEL_6_7));
    QUERY(D3D12_FEATURE_D3D12_OPTIONS5, rt);
    QUERY(D3D12_FEATURE_D3D12_OPTIONS6, rates);
    QUERY(D3D12_FEATURE_D3D12_OPTIONS7, mesh);
    printf("D3D11 requested=b100,b000 returned=%x\n", chosen);
    printf("D3D12 requested=c200,c100,c000,b100,b000 returned=%x\n", fl.MaxSupportedFeatureLevel);
    printf("shader ceiling=67 returned=%x\n", sm.HighestShaderModel);
    printf("tiers decimal DXR=%u VRS=%u mesh=%u feedback=%u\n", rt.RaytracingTier,
           rates.VariableShadingRateTier, mesh.MeshShaderTier, mesh.SamplerFeedbackTier);
    puts("same adapter, query only");
    ok = 1;
done:
    DROP(d12); DROP(from11); DROP(dxgi); DROP(d11); DROP(adapter); DROP(factory);
    return !ok;
}

// SPDX-License-Identifier: MIT
// E08. Generated HLSL and readback only in the disposable guest.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <d3d11.h>
#include <d3dcompiler.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CALL(p, method, ...) (p)->lpVtbl->method(p, __VA_ARGS__)
#define DROP(p) do { if (p) (p)->lpVtbl->Release(p); } while (0)
#define CHECK(expr) do { \
    HRESULT hr_ = (expr); \
    if (FAILED(hr_)) { fprintf(stderr, "%s: 0x%08lx\n", #expr, (unsigned long)hr_); goto done; } \
} while (0)

static const char *const source[] = {
    "float4 main(float4 p : POSITION) : SV_Position { return p; }",
    "float4 main() : SV_Target { return float4(1,0,0,1); }",
    "float4 main() : SV_Target { return float4(0,1,1,1); }"
};

static const void *bytes(ID3DBlob *b) { return b->lpVtbl->GetBufferPointer(b); }
static SIZE_T length(ID3DBlob *b) { return b->lpVtbl->GetBufferSize(b); }

static int reject(const char *text, const char *target, const char *needle)
{
    ID3DBlob *code = NULL, *messages = NULL;
    HRESULT hr = D3DCompile(text, strlen(text), "negative.hlsl", NULL, NULL, "main",
                            target, 0, 0, &code, &messages);
    // A diagnostics blob need not include a trailing NUL.
    char diagnostic[1024] = {0};
    if (messages && length(messages) < sizeof(diagnostic))
        memcpy(diagnostic, bytes(messages), length(messages));
    printf("reject %s 0x%08lx no-code=%d %s\n", target, (unsigned long)hr, !code, diagnostic);
    int ok = FAILED(hr) && !code && strstr(diagnostic, needle);
    DROP(messages);
    DROP(code);
    return ok;
}

static int compile_pair(int index, const char *target, const char *file, ID3DBlob **first)
{
    int ok = 0;
    ID3DBlob *second = NULL;
    for (int i = 0; i < 2; ++i) {
        ID3DBlob *messages = NULL;
        HRESULT hr = D3DCompile(source[index], strlen(source[index]), "sample.hlsl",
                                NULL, NULL, "main", target, 0, 0, i ? &second : first, &messages);
        if (messages) {
            fwrite(bytes(messages), 1, length(messages), stderr);
            DROP(messages);
        }
        if (hr != S_OK) {
            fprintf(stderr, "%s compile 0x%08lx\n", file, (unsigned long)hr);
            goto done;
        }
    }
    if (!*first || !second || length(*first) < 32 || length(*first) != length(second) ||
        memcmp(bytes(*first), "DXBC", 4) || memcmp(bytes(*first), bytes(second), length(second)))
        goto done;
    FILE *out = fopen(file, "wb");
    if (!out) goto done;
    SIZE_T written = fwrite(bytes(second), 1, length(second), out);
    if (fclose(out) || written != length(second)) goto done;
    printf("%s %s %lu bytes identical\n", target, file, (unsigned long)written);
    ok = 1;
done:
    DROP(second);
    return ok;
}

static int draw_owner(ID3D11DeviceContext *ctx)
{
    HMODULE owner = NULL;
    if (!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS, (LPCWSTR)ctx->lpVtbl->Draw, &owner))
        return 0;
    int match = owner == GetModuleHandleW(L"d3d11.dll");
    FreeLibrary(owner);
    return match;
}

static int render(ID3DBlob **blobs)
{
    enum { WIDTH = 37, HEIGHT = 19 };
    static const float vertices[3][4] = {{-1,-1,0,1}, {-1,3,0,1}, {3,-1,0,1}};
    static const float clear[4] = {0,0,1,0};
    static const BYTE colors[2][4] = {{255,0,0,255}, {0,255,255,255}};
    ID3D11Device *dev = NULL;
    ID3D11DeviceContext *ctx = NULL;
    ID3D11Texture2D *image = NULL, *cpu = NULL;
    ID3D11RenderTargetView *view = NULL;
    ID3D11InputLayout *layout = NULL;
    ID3D11Buffer *vb = NULL;
    ID3D11VertexShader *vs = NULL;
    ID3D11PixelShader *ps[2] = {0};
    const D3D11_INPUT_ELEMENT_DESC pos = {"POSITION", 0, DXGI_FORMAT_R32G32B32A32_FLOAT,
                                           0, 0, D3D11_INPUT_PER_VERTEX_DATA, 0};
    const D3D11_VIEWPORT vp = {0, 0, WIDTH, HEIGHT, 0, 1};
    const D3D11_BUFFER_DESC buf = {sizeof(vertices), D3D11_USAGE_IMMUTABLE, D3D11_BIND_VERTEX_BUFFER, 0, 0, 0};
    const D3D11_SUBRESOURCE_DATA init = {vertices, 0, 0};
    UINT stride = sizeof(vertices[0]), offset = 0;
    D3D11_TEXTURE2D_DESC tex = {0};
    int ok = 0;
    CHECK(D3D11CreateDevice(NULL, D3D_DRIVER_TYPE_HARDWARE, NULL, 0, NULL, 0,
                            D3D11_SDK_VERSION, &dev, NULL, &ctx));
    if (!draw_owner(ctx)) goto done;
    puts("Draw in d3d11.dll");
    CHECK(CALL(dev, CreateVertexShader, bytes(blobs[0]), length(blobs[0]), NULL, &vs));
    CHECK(CALL(dev, CreateInputLayout, &pos, 1, bytes(blobs[0]), length(blobs[0]), &layout));
    CHECK(CALL(dev, CreateBuffer, &buf, &init, &vb));
    tex.Width = WIDTH;
    tex.Height = HEIGHT;
    tex.Format = DXGI_FORMAT_R8G8B8A8_UNORM;
    tex.MipLevels = tex.ArraySize = tex.SampleDesc.Count = 1;
    tex.BindFlags = D3D11_BIND_RENDER_TARGET;
    CHECK(CALL(dev, CreateTexture2D, &tex, NULL, &image));
    CHECK(CALL(dev, CreateRenderTargetView, (ID3D11Resource *)image, NULL, &view));
    tex.Usage = D3D11_USAGE_STAGING;
    tex.BindFlags = 0;
    tex.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
    CHECK(CALL(dev, CreateTexture2D, &tex, NULL, &cpu));
    CALL(ctx, IASetInputLayout, layout);
    CALL(ctx, IASetVertexBuffers, 0, 1, &vb, &stride, &offset);
    CALL(ctx, IASetPrimitiveTopology, D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    CALL(ctx, VSSetShader, vs, NULL, 0);
    CALL(ctx, RSSetViewports, 1, &vp);
    CALL(ctx, OMSetRenderTargets, 1, &view, NULL);
    for (int i = 0; i < 2; ++i) {
        D3D11_MAPPED_SUBRESOURCE map;
        CHECK(CALL(dev, CreatePixelShader, bytes(blobs[i+1]), length(blobs[i+1]), NULL, &ps[i]));
        CALL(ctx, PSSetShader, ps[i], NULL, 0);
        CALL(ctx, ClearRenderTargetView, view, clear);
        CALL(ctx, Draw, 3, 0);
        CALL(ctx, CopyResource, (ID3D11Resource *)cpu, (ID3D11Resource *)image);
        CHECK(CALL(ctx, Map, (ID3D11Resource *)cpu, 0, D3D11_MAP_READ, 0, &map));
        int matched = 0, wrong = 0;
        for (int y = 0; y < HEIGHT; ++y) {
            const BYTE *row = (const BYTE *)map.pData + y * map.RowPitch;
            for (int x = 0; x < WIDTH; ++x) {
                matched += !memcmp(row + 4*x, colors[i], 4);
                wrong += !memcmp(row + 4*x, colors[1-i], 4);
            }
        }
        CALL(ctx, Unmap, (ID3D11Resource *)cpu, 0);
        printf("draw %d RGBA %d/%d opposite %d\n", i, matched, WIDTH * HEIGHT, wrong);
        if (matched != WIDTH * HEIGHT || wrong) goto done;
    }
    ok = 1;
done:
    DROP(ps[1]); DROP(ps[0]); DROP(vs); DROP(vb); DROP(layout);
    DROP(view); DROP(cpu); DROP(image); DROP(ctx); DROP(dev);
    return ok;
}

int main(void)
{
    const char *lab = getenv("E08_GUEST");
    if (!lab || strcmp(lab, "isolated") ||
        !GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "wine_get_version"))
        return 77;
    ID3DBlob *blobs[3] = {0};
    int invalid = reject("float4 main() : SV_Target { return absent_color; }", "ps_4_0", "absent_color");
    int unsupported = reject(source[1], "ps_6_0", "ps_6_0");
    int drawn = compile_pair(0, "vs_4_0", "position.dxbc", &blobs[0]) &&
                compile_pair(1, "ps_4_0", "red.dxbc", &blobs[1]) &&
                compile_pair(2, "ps_4_0", "cyan.dxbc", &blobs[2]) && render(blobs);
    for (int i = 0; i < 3; ++i) DROP(blobs[i]);
    return !(invalid && unsupported && drawn);
}

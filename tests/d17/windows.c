// SPDX-License-Identifier: MIT
#define COBJMACROS
#include <windows.h>
#include <initguid.h>
#include <dwrite.h>
#include "corpus.h"

static IDWriteFontCollection *fonts;
static IDWriteBitmapRenderTarget *target;
static IDWriteRenderingParams *params;

static void check(HRESULT hr, int line)
{
    if (FAILED(hr)) {
        fprintf(stderr, "DirectWrite line %d HRESULT %08lx\n", line, (unsigned long)hr);
        exit(2);
    }
}
#define OK(expr) check((expr), __LINE__)

static void wide(const char *text, WCHAR dest[128])
{
    if (!MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, text, -1, dest, 128)) exit(3);
}

static void utf8(const WCHAR *text, char dest[512])
{
    if (!WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, text, -1, dest, 512, NULL, NULL))
        exit(4);
}

static BOOL covers(const WCHAR *name, UINT32 cp)
{
    UINT32 index;
    BOOL found;
    IDWriteFontFamily *family;
    IDWriteFont *font;
    OK(IDWriteFontCollection_FindFamilyName(fonts, name, &index, &found));
    if (!found) exit(5);
    OK(IDWriteFontCollection_GetFontFamily(fonts, index, &family));
    OK(IDWriteFontFamily_GetFirstMatchingFont(family, DWRITE_FONT_WEIGHT_NORMAL,
         DWRITE_FONT_STRETCH_NORMAL, DWRITE_FONT_STYLE_NORMAL, &font));
    OK(IDWriteFont_HasCharacter(font, cp, &found));
    IDWriteFont_Release(font);
    IDWriteFontFamily_Release(family);
    return found;
}

// Identify the actual face handed to the renderer, including the TTC index.
static void identify(IDWriteFontFace *face, char family[512], char path[512])
{
    IDWriteFont *font;
    IDWriteFontFamily *group;
    IDWriteLocalizedStrings *names;
    WCHAR buffer[512];
    UINT32 index;
    BOOL found;
    OK(IDWriteFontCollection_GetFontFromFontFace(fonts, face, &font));
    OK(IDWriteFont_GetFontFamily(font, &group));
    OK(IDWriteFontFamily_GetFamilyNames(group, &names));
    OK(IDWriteLocalizedStrings_FindLocaleName(names, L"en-us", &index, &found));
    OK(IDWriteLocalizedStrings_GetString(names, found ? index : 0, buffer, 512));
    utf8(buffer, family);
    IDWriteLocalizedStrings_Release(names);
    IDWriteFontFamily_Release(group);
    IDWriteFont_Release(font);

    IDWriteFontFile *file;
    IDWriteFontFileLoader *loader;
    IDWriteLocalFontFileLoader *local;
    UINT32 count = 1, length;
    const void *key;
    OK(IDWriteFontFace_GetFiles(face, &count, &file));
    if (count != 1) exit(6);
    OK(IDWriteFontFile_GetReferenceKey(file, &key, &length));
    OK(IDWriteFontFile_GetLoader(file, &loader));
    OK(IDWriteFontFileLoader_QueryInterface(loader, &IID_IDWriteLocalFontFileLoader,
                                           (void **)&local));
    OK(IDWriteLocalFontFileLoader_GetFilePathFromKey(local, key, length, buffer, 512));
    utf8(buffer, path);
    IDWriteLocalFontFileLoader_Release(local);
    IDWriteFontFileLoader_Release(loader);
    IDWriteFontFile_Release(file);
}

typedef IDWriteTextRenderer Renderer;
static ULONG refs = 1;
static ULONG WINAPI retain(Renderer *self) { (void)self; return ++refs; }
static ULONG WINAPI drop(Renderer *self) { (void)self; return --refs; }

static HRESULT WINAPI query(Renderer *self, REFIID id, void **out)
{
    if (!out) return E_POINTER;
    *out = NULL;
    if (!IsEqualIID(id, &IID_IUnknown) && !IsEqualIID(id, &IID_IDWritePixelSnapping) &&
        !IsEqualIID(id, &IID_IDWriteTextRenderer)) return E_NOINTERFACE;
    *out = self;
    retain(self);
    return S_OK;
}

static HRESULT WINAPI snapping(Renderer *self, void *data, BOOL *disabled)
{
    (void)self; (void)data;
    *disabled = TRUE;
    return S_OK;
}

static HRESULT WINAPI matrix(Renderer *self, void *data, DWRITE_MATRIX *m)
{
    (void)self; (void)data;
    *m = (DWRITE_MATRIX){1, 0, 0, 1, 0, 0};
    return S_OK;
}

static HRESULT WINAPI scale(Renderer *self, void *data, FLOAT *value)
{
    (void)self; (void)data;
    *value = 1;
    return S_OK;
}

static HRESULT WINAPI draw(Renderer *self, void *context, FLOAT x, FLOAT y,
                           DWRITE_MEASURING_MODE mode, const DWRITE_GLYPH_RUN *run,
                           const DWRITE_GLYPH_RUN_DESCRIPTION *info, IUnknown *effect)
{
    (void)self; (void)context; (void)effect;
    if (!info || !info->clusterMap || !run->glyphAdvances || run->isSideways) return E_FAIL;
    char family[512], path[512];
    identify(run->fontFace, family, path);
    trace(info->textPosition, info->stringLength, run->bidiLevel, family, path,
          IDWriteFontFace_GetIndex(run->fontFace));
    // Preserve the raw cluster map. For simple left-to-right runs, independently
    // check whether the face maps every character to the exact emitted glyph.
    BOOL direct = !(run->bidiLevel & 1) && info->stringLength == run->glyphCount;
    if (!info->string || !info->stringLength) return E_FAIL;
    for (UINT32 n = 0; direct && n < info->stringLength; ++n) {
        UINT32 cp = info->string[n];
        UINT16 id;
        OK(IDWriteFontFace_GetGlyphIndices(run->fontFace, &cp, 1, &id));
        if (id != run->glyphIndices[n]) direct = FALSE;
    }
    printf("MAP\t%s", direct ? "cmap" : "cluster");
    for (UINT32 n = 0; n < info->stringLength; ++n) printf("\t%u", info->clusterMap[n]);
    putchar('\n');
    double pen = x;
    for (UINT32 g = 0; g < run->glyphCount; ++g) {
        // Attribute each glyph to the first code unit of its source cluster.
        UINT32 pos = 0;
        for (UINT32 n = 1; n < info->stringLength; ++n)
            if (info->clusterMap[n] <= g && info->clusterMap[n] > info->clusterMap[pos]) pos = n;
        double step = run->glyphAdvances[g];
        double delta = (run->bidiLevel & 1) ? -step : step;
        glyph(info->textPosition + (direct ? g : pos), run->glyphIndices[g], !run->glyphIndices[g],
              pen + delta / 2, step);
        pen += delta;
    }
    return IDWriteBitmapRenderTarget_DrawGlyphRun(target, x, y, mode, run, params,
                                                 RGB(0, 0, 0), NULL);
}

// No decorations or inline objects are requested by this corpus.
static HRESULT WINAPI underline(Renderer *r, void *p, FLOAT x, FLOAT y,
                                const DWRITE_UNDERLINE *u, IUnknown *e)
{
    (void)r; (void)p; (void)x; (void)y; (void)u; (void)e;
    return E_NOTIMPL;
}

static HRESULT WINAPI strike(Renderer *r, void *p, FLOAT x, FLOAT y,
                             const DWRITE_STRIKETHROUGH *s, IUnknown *e)
{
    (void)r; (void)p; (void)x; (void)y; (void)s; (void)e;
    return E_NOTIMPL;
}

static HRESULT WINAPI object(Renderer *r, void *p, FLOAT x, FLOAT y, IDWriteInlineObject *o,
                             BOOL sideways, BOOL rtl, IUnknown *e)
{
    (void)r; (void)p; (void)x; (void)y; (void)o; (void)sideways; (void)rtl; (void)e;
    return E_NOTIMPL;
}

static IDWriteTextRendererVtbl methods = {
    query, retain, drop, snapping, matrix, scale, draw, underline, strike, object
};
static Renderer renderer = {&methods};

static void save(HDC dc)
{
    // Copy by logical coordinates. The backing DIB's reported orientation
    // need not describe its private row storage under a compatibility runtime.
    BITMAPINFO fmt = {0};
    fmt.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
    fmt.bmiHeader.biWidth = WIDTH;
    fmt.bmiHeader.biHeight = -HEIGHT;
    fmt.bmiHeader.biPlanes = 1;
    fmt.bmiHeader.biBitCount = 32;
    fmt.bmiHeader.biCompression = BI_RGB;
    HDC copy = CreateCompatibleDC(dc);
    void *bits = NULL;
    HBITMAP image = CreateDIBSection(dc, &fmt, DIB_RGB_COLORS, &bits, NULL, 0);
    if (!copy || !image || !bits) exit(7);
    HGDIOBJ old = SelectObject(copy, image);
    if (!old || !BitBlt(copy, 0, 0, WIDTH, HEIGHT, dc, 0, 0, SRCCOPY)) exit(8);
    GdiFlush();
    FILE *out = fopen("windows.gray", "wb");
    if (!out) exit(9);
    int checked = 0;
    for (int y = 0; y < HEIGHT; ++y) {
        const BYTE *p = (const BYTE *)bits + y * WIDTH * 4;
        for (int x = 0; x < WIDTH; ++x) {
            int channel = p[4 * x + 1];
            if (checked == y / STEP && channel < 128) {
                if (GetGValue(GetPixel(dc, x, y)) != channel) exit(10);
                ++checked;
            }
            if (fputc(channel, out) == EOF) exit(11);
        }
    }
    if (fclose(out) || checked != COUNT) exit(12);
    SelectObject(copy, old);
    DeleteObject(image);
    DeleteDC(copy);
}

int main(void)
{
    if (!GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "wine_get_version")) return 1;
    IDWriteFactory *factory;
    IDWriteGdiInterop *gdi;
    OK(DWriteCreateFactory(DWRITE_FACTORY_TYPE_ISOLATED, &IID_IDWriteFactory, (IUnknown **)&factory));
    OK(IDWriteFactory_GetSystemFontCollection(factory, &fonts, FALSE));
    OK(IDWriteFactory_GetGdiInterop(factory, &gdi));
    OK(IDWriteGdiInterop_CreateBitmapRenderTarget(gdi, NULL, WIDTH, HEIGHT, &target));
    OK(IDWriteBitmapRenderTarget_SetPixelsPerDip(target, 1));
    OK(IDWriteFactory_CreateRenderingParams(factory, &params));
    HDC dc = IDWriteBitmapRenderTarget_GetMemoryDC(target);
    if (!PatBlt(dc, 0, 0, WIDTH, HEIGHT, WHITENESS)) return 11;
    printf("DirectWrite %dpx 96dpi LTR\n", SIZE_PX);
    for (int i = 0; i < COUNT; ++i) {
        const struct line *row = &corpus[i];
        announce(row);
        WCHAR text[128], family[128], locale[128];
        wide(row->text, text);
        wide(row->family, family);
        wide(row->locale, locale);
        IDWriteTextFormat *format;
        IDWriteTextLayout *layout;
        OK(IDWriteFactory_CreateTextFormat(factory, family, fonts, DWRITE_FONT_WEIGHT_NORMAL,
            DWRITE_FONT_STYLE_NORMAL, DWRITE_FONT_STRETCH_NORMAL, SIZE_PX, locale, &format));
        OK(IDWriteTextFormat_SetReadingDirection(format, DWRITE_READING_DIRECTION_LEFT_TO_RIGHT));
        OK(IDWriteFactory_CreateTextLayout(factory, text, lstrlenW(text), format,
                                          WIDTH - 2 * LEFT, STEP - TOP, &layout));
        if (row->alternate) {
            WCHAR other[128];
            wide(row->alternate, other);
            if (covers(family, text[1]) || !covers(other, text[1])) return 12;
            DWRITE_TEXT_RANGE middle = {1, 1};
            OK(IDWriteTextLayout_SetFontFamilyName(layout, other, middle));
        }
        OK(IDWriteTextLayout_Draw(layout, NULL, &renderer, LEFT, i * STEP + TOP));
        if (!strcmp(row->name, "mixed")) {
            for (int k = 0; text[k]; ++k) {
                FLOAT x, y;
                DWRITE_HIT_TEST_METRICS metric;
                HRESULT status = IDWriteTextLayout_HitTestTextPosition(
                    layout, k, FALSE, &x, &y, &metric);
                if (status == E_NOTIMPL && k == 0) {
                    printf("HIT_UNSUPPORTED\t%08lx\n", (unsigned long)status);
                    break;
                }
                OK(status);
                printf("HIT\t%d\t%.3f\t%.3f\n", k, LEFT + metric.left, metric.width);
            }
        }
        IDWriteTextLayout_Release(layout);
        IDWriteTextFormat_Release(format);
    }
    save(dc);
    IDWriteRenderingParams_Release(params);
    IDWriteBitmapRenderTarget_Release(target);
    IDWriteGdiInterop_Release(gdi);
    IDWriteFontCollection_Release(fonts);
    IDWriteFactory_Release(factory);
    return refs != 1;
}

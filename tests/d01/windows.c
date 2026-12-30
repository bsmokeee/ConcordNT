/* SPDX-License-Identifier: MIT */
/* Original D01 PE fixture. Only run in the disposable D01 guest. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <wchar.h>
#include <string.h>

static const wchar_t *expected, *reply;

static int receive(HWND w)
{
    if (!OpenClipboard(w)) return 0;
    HANDLE h = GetClipboardData(CF_UNICODETEXT);
    size_t bytes = (wcslen(expected) + 1) * sizeof(WCHAR);
    const WCHAR *s = h && GlobalSize(h) >= bytes ? GlobalLock(h) : NULL;
    int match = s && !memcmp(s, expected, bytes);
    if (s) GlobalUnlock(h);
    return CloseClipboard() && match;
}

static int publish(HWND w)
{
    size_t bytes = (wcslen(reply) + 1) * sizeof(WCHAR);
    HGLOBAL h = GlobalAlloc(GMEM_MOVEABLE, bytes);
    WCHAR *s = h ? GlobalLock(h) : NULL;
    if (s) {
        memcpy(s, reply, bytes);
        GlobalUnlock(h);
        if (OpenClipboard(w)) {
            int ok = EmptyClipboard() && SetClipboardData(CF_UNICODETEXT, h);
            int closed = CloseClipboard();
            if (ok) return closed;
        }
    }
    if (h) GlobalFree(h);
    return 0;
}

static LRESULT CALLBACK events(HWND w, UINT msg, WPARAM key, LPARAM data)
{
    switch (msg) {
    case WM_SETFOCUS: puts("in"); break;
    case WM_KILLFOCUS: puts("out"); break;
    case WM_NCLBUTTONDOWN: puts("FAIL border"); break;
    case WM_LBUTTONDOWN: puts("click"); return 0;
    case WM_KEYDOWN:
        if (key == VK_F1) puts(receive(w) ? "F1 read" : "FAIL read");
        if (key == VK_F2) puts(publish(w) ? "F2 sent" : "FAIL send");
        return 0;
    case WM_CLOSE: puts("close"); DestroyWindow(w); return 0;
    case WM_DESTROY: puts("destroy"); PostQuitMessage(0); return 0;
    }
    return DefWindowProcW(w, msg, key, data);
}

int wmain(int argc, wchar_t **argv)
{
    if (argc != 3 || !*argv[1] || !*argv[2] || !wcscmp(argv[1], argv[2])) return 2;
    expected = argv[1];
    reply = argv[2];
    setvbuf(stdout, NULL, _IONBF, 0);
    WNDCLASSW wc = {0};
    wc.lpfnWndProc = events;
    wc.hCursor = LoadCursorW(NULL, MAKEINTRESOURCEW(32512));
    wc.hbrBackground = (HBRUSH)(COLOR_WINDOW + 1);
    wc.hInstance = GetModuleHandleW(NULL);
    wc.lpszClassName = L"D01Fixture";
    if (!RegisterClassW(&wc)) return 3;
    HWND w = CreateWindowW(wc.lpszClassName, L"D01-Windows", WS_OVERLAPPEDWINDOW,
                           CW_USEDEFAULT, CW_USEDEFAULT, 440, 220,
                           NULL, NULL, wc.hInstance, NULL);
    if (!w) return 4;
    ShowWindow(w, SW_SHOW);
    UpdateWindow(w);
    if (!GetModuleHandleW(L"winex11.drv")) return 5;
    puts("shown winex11");
    MSG msg;
    int rc;
    while ((rc = GetMessageW(&msg, NULL, 0, 0)) > 0) {
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
    return rc ? 6 : 0;
}

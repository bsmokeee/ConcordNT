// SPDX-License-Identifier: MIT
// Two original guest-only sample apps. Sprout is its own installer.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <shlobj.h>
#include <msi.h>
#include <stdio.h>
#include <wchar.h>

#ifdef SPROUT
#define TITLE L"Sprout"
static int setup(BOOL install)
{
    WCHAR folder[MAX_PATH], here[MAX_PATH], target[MAX_PATH];
    DWORD len = GetModuleFileNameW(NULL, here, MAX_PATH);
    if (!len || len >= MAX_PATH ||
        SHGetFolderPathW(NULL, CSIDL_LOCAL_APPDATA, NULL, 0, folder) != S_OK)
        return 2;
    int n = swprintf(target, MAX_PATH, L"%ls\\Sprout.exe", folder);
    if (n <= 0 || n >= MAX_PATH) return 3;
    // Only the reviewed setup copy is invoked for either operation.
    if (!(install ? CopyFileW(here, target, TRUE) : DeleteFileW(target))) {
        fprintf(stderr, "Sprout setup error %lu\n", GetLastError());
        return 4;
    }
    puts(install ? "Sprout copied" : "Sprout removed");
    return 0;
}
#else
#define TITLE L"Orbit"
static int registration(BOOL installed)
{
    INSTALLSTATE state = MsiQueryProductStateW(L"{A9D84C0A-CC17-40D3-96CF-4B36E37306C9}");
    printf("Orbit product state %d\n", (int)state);
    return state == (installed ? INSTALLSTATE_DEFAULT : INSTALLSTATE_UNKNOWN) ? 0 : 5;
}
#endif

static LRESULT CALLBACK window(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp)
{
    if (msg == WM_DESTROY) {
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcW(hwnd, msg, wp, lp);
}

static int show_app(BOOL check)
{
    WNDCLASSW wc = {0};
    wc.lpfnWndProc = window;
    wc.hInstance = GetModuleHandleW(NULL);
    wc.lpszClassName = L"ConcordSample";
    wc.hCursor = LoadCursorW(NULL, IDC_ARROW);
    wc.hbrBackground = (HBRUSH)(COLOR_WINDOW + 1);
    if (!RegisterClassW(&wc)) return 6;
    HWND main = CreateWindowW(wc.lpszClassName, TITLE, WS_OVERLAPPEDWINDOW,
                             CW_USEDEFAULT, 0, 320, 160, NULL, NULL, wc.hInstance, NULL);
    if (!main || !CreateWindowW(L"STATIC", TITLE L" is ready.", WS_VISIBLE | WS_CHILD,
                                20, 24, 230, 36, main, NULL, wc.hInstance, NULL)) return 7;
    ShowWindow(main, SW_SHOWNORMAL);
    UpdateWindow(main);
    if (!IsWindowVisible(main)) return 8;
    wprintf(L"%ls window visible\n", TITLE);
    if (check && !PostMessageW(main, WM_CLOSE, 0, 0)) return 9;
    MSG message;
    int status;
    while ((status = GetMessageW(&message, NULL, 0, 0)) > 0) {
        TranslateMessage(&message);
        DispatchMessageW(&message);
    }
    return status ? 10 : 0;
}

int wmain(int argc, WCHAR **argv)
{
    const WCHAR *lab = _wgetenv(L"CONCORDNT_D03");
    if (!lab || wcscmp(lab, L"offline") ||
        !GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "wine_get_version")) return 11;
    if (argc == 1) return show_app(FALSE);
    if (argc != 2) return 12;
    if (!wcscmp(argv[1], L"--check-window")) return show_app(TRUE);
#ifdef SPROUT
    if (!wcscmp(argv[1], L"--install")) return setup(TRUE);
    if (!wcscmp(argv[1], L"--uninstall")) return setup(FALSE);
#else
    if (!wcscmp(argv[1], L"--installed")) return registration(TRUE);
    if (!wcscmp(argv[1], L"--removed")) return registration(FALSE);
#endif
    return 12;
}

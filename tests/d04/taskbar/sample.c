// SPDX-License-Identifier: MIT
// Add a cooperative test channel to the two original D03 windows only.
#define wmain d03_main
#include "/lab/d03/fixture.c"
#undef wmain

static WCHAR folder[MAX_PATH];

static BOOL signal_path(const WCHAR *name, WCHAR *out)
{
    int n = swprintf(out, MAX_PATH, L"%ls\\%ls", folder, name);
    return n > 0 && n < MAX_PATH;
}

static BOOL requested(const WCHAR *name)
{
    WCHAR path[MAX_PATH];
    return signal_path(name, path) && DeleteFileW(path);
}

static BOOL acknowledge(const WCHAR *name)
{
    WCHAR path[MAX_PATH];
    if (!signal_path(name, path)) return FALSE;
    HANDLE h = CreateFileW(path, GENERIC_WRITE, 0, NULL, CREATE_NEW,
                           FILE_ATTRIBUTE_NORMAL, NULL);
    return h != INVALID_HANDLE_VALUE && CloseHandle(h);
}

static BOOL shown(HWND hwnd)
{
    RECT r, screen;
    return IsWindowVisible(hwnd) && !IsIconic(hwnd) && GetClientRect(hwnd, &r)
        && r.right > r.left && r.bottom > r.top && GetWindowRect(hwnd, &screen)
        && screen.right > 0 && screen.bottom > 0
        && screen.left < GetSystemMetrics(SM_CXSCREEN)
        && screen.top < GetSystemMetrics(SM_CYSCREEN);
}

static BOOL CALLBACK sample(HWND hwnd, LPARAM unused)
{
    static BOOL ready;
#ifdef D04_ACTIVATE
    static unsigned focus_ticks;
#endif
    WCHAR cls[64];
    (void)unused;
    if (!GetClassNameW(hwnd, cls, 64) || wcscmp(cls, L"ConcordSample")) return TRUE;
    BOOL ok = TRUE;
    if (!ready) {
        if (shown(hwnd)) ok = ready = acknowledge(L"ready");
    } else if (requested(L"close")) {
        ok = PostMessageW(hwnd, WM_CLOSE, 0, 0);
#ifdef D04_ACTIVATE
    } else if (focus_ticks) {
        if (shown(hwnd) && GetForegroundWindow() == hwnd &&
            GetActiveWindow() == hwnd && GetFocus() == hwnd) {
            focus_ticks = 0;
            ok = acknowledge(L"active");
        } else if (!--focus_ticks) {
            ok = acknowledge(L"inactive");
        }
    } else if (requested(L"activate")) {
        // Request only our own visible fixture. Check focus on later ticks.
        if (shown(hwnd)) {
            // The foreground, active window and keyboard focus are
            // separate on the isolated Wine desktop.
            BringWindowToTop(hwnd);
            SetForegroundWindow(hwnd);
            SetActiveWindow(hwnd);
            SetFocus(hwnd);
            focus_ticks = 20;
        } else {
            ok = acknowledge(L"inactive");
        }
#endif
    } else if (requested(L"hide")) {
        ShowWindow(hwnd, SW_HIDE);
        ok = !IsWindowVisible(hwnd) && acknowledge(L"hidden");
    } else if (requested(L"restore")) {
        ShowWindow(hwnd, SW_RESTORE);
        UpdateWindow(hwnd);
        ok = shown(hwnd) && acknowledge(L"visible");
    }
    if (!ok) ExitProcess(15);
    return FALSE;
}

static void CALLBACK tick(HWND hwnd, UINT msg, UINT_PTR id, DWORD time)
{
    (void)hwnd; (void)msg; (void)id; (void)time;
    EnumThreadWindows(GetCurrentThreadId(), sample, 0);
}

int wmain(int argc, WCHAR **argv)
{
    if (argc != 3 || wcscmp(argv[1], L"--taskbar")) return d03_main(argc, argv);
    if (wcslen(argv[2]) != 16 || wcsspn(argv[2], L"0123456789abcdef") != 16) return 13;
    int n = swprintf(folder, MAX_PATH, L"Z:\\home\\a04\\winelab\\d03\\runtime\\"
                     TITLE L"-%ls", argv[2]);
    if (n <= 0 || n >= MAX_PATH) return 13;
    UINT_PTR timer = SetTimer(NULL, 0, 100, tick);
    if (!timer) return 14;
    // Preserve D03's lab and runtime checks, window creation and message loop.
    int status = d03_main(1, argv);
    KillTimer(NULL, timer);
    return status;
}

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

#ifdef D04_GARDEN
#include <commctrl.h>

// Rain Garden lives in this Sprout window only. Collect both drops,
// then return the seedling to the gold flower in the top right.
static int tile;
static unsigned water, moves, paints;

static BOOL rock(int at)
{
    return at == 1 || at == 8 || at == 11 || at == 13;
}

static BOOL bloomed(void)
{
    return tile == 4 && water == 3;
}

static void draw_garden(HWND hwnd)
{
    PAINTSTRUCT ps;
    RECT bounds;
    HDC dc = BeginPaint(hwnd, &ps);
    if (!dc || !GetClientRect(hwnd, &bounds)) ExitProcess(16);
    int saved = SaveDC(dc);
    if (!saved) ExitProcess(16);
    SelectObject(dc, GetStockObject(NULL_PEN));
    SelectObject(dc, GetStockObject(DC_BRUSH));
    SetDCBrushColor(dc, RGB(15, 39, 42));
    Rectangle(dc, 0, 0, bounds.right, bounds.bottom);
    int unit = min(44, min((bounds.right - 126) / 5, (bounds.bottom - 8) / 4));
    int y0 = (bounds.bottom - 4 * unit) / 2;
    if (unit >= 14) {
        int r = unit / 2;
        for (int i = 0; i < 20; i++) {
            int x = 5 + (i % 5) * unit, y = y0 + (i / 5) * unit;
            SetDCBrushColor(dc, (i % 2) ? RGB(35, 74, 68) : RGB(39, 83, 74));
            RoundRect(dc, x, y, x + unit - 1, y + unit - 1, 6, 6);
            x += r;
            y += r;
            if (rock(i)) {
                SetDCBrushColor(dc, RGB(133, 151, 150));
                RoundRect(dc, x-r+3, y-r+3, x+r-3, y+r-3, 6, 6);
            } else if (i == 4) {
                SetDCBrushColor(dc, RGB(255, 193, 82));
                for (int j = -1; j <= 1; j += 2) {
                    int d = j * r / 2, p = r / 3;
                    Ellipse(dc, x+d-p, y-p, x+d+p, y+p);
                    Ellipse(dc, x-p, y+d-p, x+p, y+d+p);
                }
            } else if ((i == 6 && !(water & 1)) || (i == 18 && !(water & 2))) {
                POINT drop[] = {{x, y-r+2}, {x+r/2, y+1}, {x, y+r-2}, {x-r/2, y+1}};
                SetDCBrushColor(dc, RGB(104, 219, 255));
                Polygon(dc, drop, 4);
            }
            if (i == tile) {
                SetDCBrushColor(dc, RGB(194, 251, 145));
                Rectangle(dc, x-1, y, x+1, y+r-2);
                Ellipse(dc, x-r+2, y-r/2, x+1, y+2);
                Ellipse(dc, x-1, y-r+2, x+r-2, y+1);
            }
        }
    }
    int left = unit >= 14 ? 5 * unit + 12 : 4;
    SelectObject(dc, GetStockObject(DEFAULT_GUI_FONT));
    SetBkMode(dc, TRANSPARENT);
    SetTextColor(dc, RGB(194, 251, 145));
    RECT label = {left, max(0, bounds.bottom / 2 - 40), bounds.right, bounds.bottom};
    DrawTextW(dc, L"RAIN GARDEN", -1, &label, DT_LEFT | DT_SINGLELINE);
    label.top += 22;
    SetTextColor(dc, RGB(243, 248, 238));
    const WCHAR *goal = bloomed() ? L"In bloom!" : water == 3 ? L"Find the flower" :
                        water ? L"Water  1 / 2" : L"Water  0 / 2";
    DrawTextW(dc, unit >= 14 ? goal : L"Enlarge window", -1, &label, DT_LEFT | DT_SINGLELINE);
    label.top += 23;
    DrawTextW(dc, L"Arrows to move\nR to restart", -1, &label, DT_LEFT);
    RestoreDC(dc, saved);
    if (!EndPaint(hwnd, &ps)) ExitProcess(16);
    if (unit >= 14) paints++;
}

static LRESULT CALLBACK garden(HWND hwnd, UINT msg, WPARAM key, LPARAM info,
                               UINT_PTR id, DWORD_PTR data)
{
    (void)data;
    if (msg == WM_NCDESTROY) RemoveWindowSubclass(hwnd, garden, id);
    if (msg == WM_PAINT) {
        draw_garden(hwnd);
        return 0;
    }
    if (msg != WM_KEYDOWN || (key != 'R' && (key < VK_LEFT || key > VK_DOWN)))
        return DefSubclassProc(hwnd, msg, key, info);
    if (!shown(hwnd) || GetFocus() != hwnd || (info & (1L << 30))) return 0;
    if (key == 'R') {
        tile = 0;
        moves = water = 0;
    } else if (!bloomed()) {
        int next = tile;
        if (key == VK_LEFT && tile % 5) next--;
        if (key == VK_RIGHT && tile % 5 < 4) next++;
        if (key == VK_UP && tile >= 5) next -= 5;
        if (key == VK_DOWN && tile < 15) next += 5;
        if (next != tile && !rock(next)) {
            tile = next;
            moves++;
            if (tile == 6) water |= 1;
            if (tile == 18) water |= 2;
        }
    }
    unsigned before = paints;
    InvalidateRect(hwnd, NULL, FALSE);
    UpdateWindow(hwnd);
    // Answer only a pending check on the existing private test channel.
    if (requested(L"garden-step")) {
        WCHAR reply[80];
        int n = swprintf(reply, 80, L"garden-%d-%u-%u-%d", tile, water, moves, bloomed());
        if (paints == before || n <= 0 || n >= 80 || !acknowledge(reply)) ExitProcess(17);
    }
    return 0;
}
#endif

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
        if (shown(hwnd)) {
#ifdef D04_GARDEN
            // This thread owns the original D03 sample and its one label.
            HWND label = FindWindowExW(hwnd, NULL, L"STATIC", TITLE L" is ready.");
            if (!label || !SetWindowSubclass(hwnd, garden, 1, 0)) ExitProcess(16);
            ShowWindow(label, SW_HIDE);
            InvalidateRect(hwnd, NULL, FALSE);
            UpdateWindow(hwnd);
            if (!paints) ExitProcess(16);
#endif
            ok = ready = acknowledge(L"ready");
        }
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

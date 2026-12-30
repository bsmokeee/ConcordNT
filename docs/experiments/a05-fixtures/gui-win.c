/* SPDX-License-Identifier: MIT */
/* Original A05 Win32 window fixture; ordinary user-mode GUI only. */
#include <windows.h>

static const wchar_t title[] = L"ConcordNT A05 GUI";
static const wchar_t marker[] = L"A05: interactive window";
static const wchar_t class_name[] = L"ConcordNT.A05.Fixture";

static LRESULT CALLBACK fixture_window(HWND window, UINT message,
                                       WPARAM wparam, LPARAM lparam)
{
    if (message == WM_PAINT) {
        PAINTSTRUCT paint;
        HDC dc = BeginPaint(window, &paint);
        if (dc != NULL) {
            TextOutW(dc, 20, 24, marker, (int)(sizeof marker / sizeof marker[0] - 1));
            EndPaint(window, &paint);
        }
        return 0;
    }
    if (message == WM_DESTROY) {
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcW(window, message, wparam, lparam);
}

int WINAPI wWinMain(HINSTANCE instance, HINSTANCE previous, PWSTR command, int show)
{
    (void)previous;
    (void)command;
    WNDCLASSEXW wc = {0};
    wc.cbSize = sizeof wc;
    wc.hInstance = instance;
    wc.lpfnWndProc = fixture_window;
    wc.lpszClassName = class_name;
    wc.hCursor = LoadCursorW(NULL, IDC_ARROW);
    wc.hbrBackground = (HBRUSH)(COLOR_WINDOW + 1);
    if (!RegisterClassExW(&wc))
        return 2;
    HWND window = CreateWindowExW(0, class_name, title, WS_OVERLAPPEDWINDOW,
                                  CW_USEDEFAULT, CW_USEDEFAULT, 420, 180,
                                  NULL, NULL, instance, NULL);
    if (!window)
        return 3;
    ShowWindow(window, show);
    UpdateWindow(window);
    MSG msg;
    for (;;) {
        BOOL result = GetMessageW(&msg, NULL, 0, 0);
        if (result == -1)
            return 4;
        if (result == 0)
            return (int)msg.wParam;
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
}

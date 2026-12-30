/* SPDX-License-Identifier: MIT
 * Build twice. Both apps deliberately share the same HKCU key and value name. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <wchar.h>

#if defined(WRITER)
static const WCHAR marker[] = L"writer";
#elif defined(PAINT)
static const WCHAR marker[] = L"paint1";
#else
#error Choose one fixture
#endif

int wmain(int argc, wchar_t **argv)
{
    const WCHAR key[] = L"Software\\ConcordNT\\B03";
    if (argc != 2) return 64;
    if (!wcscmp(argv[1], L"save")) {
        HKEY h;
        if (RegCreateKeyExW(HKEY_CURRENT_USER, key, 0, NULL, 0, KEY_SET_VALUE,
                            NULL, &h, NULL) != ERROR_SUCCESS) return 1;
        LONG status = RegSetValueExW(h, L"Profile", 0, REG_SZ,
                                    (const BYTE *)marker, sizeof marker);
        return RegCloseKey(h) != ERROR_SUCCESS || status != ERROR_SUCCESS;
    }
    if (!wcscmp(argv[1], L"verify")) {
        WCHAR value[32];
        DWORD type = 0, bytes = sizeof value;
        HKEY h;
        if (RegOpenKeyExW(HKEY_CURRENT_USER, key, 0, KEY_QUERY_VALUE, &h)
            != ERROR_SUCCESS) return 2;
        LONG status = RegQueryValueExW(h, L"Profile", NULL, &type, (BYTE *)value, &bytes);
        if (RegCloseKey(h) != ERROR_SUCCESS || status != ERROR_SUCCESS) return 3;
        if (type != REG_SZ) return 4;
        if (bytes != sizeof marker) return 5;
        return wmemcmp(value, marker, sizeof marker / sizeof *marker) ? 5 : 0;
    }
    return 64;
}

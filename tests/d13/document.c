// SPDX-License-Identifier: MIT
// Original document receivers, restricted to one private lab input and output.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>

#define NOTE "D13 note 72bd\n"
#define NAME "Lab $ \u03a9.TXT"

#ifdef _WIN32
#include <windows.h>
#include <wchar.h>
int wmain(int argc, wchar_t **argv)
{
    const wchar_t *guest = _wgetenv(L"D13_GUEST");
    if (!guest || wcscmp(guest, L"isolated") || argc != 2 ||
        wcscmp(argv[1], L"Z:\\home\\a04\\winelab\\Files\\" NAME) ||
        !GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "wine_get_version")) return 1;
    char data[64] = {0};
    DWORD n;
    HANDLE h = CreateFileW(argv[1], GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, 0, NULL);
    if (h == INVALID_HANDLE_VALUE || !ReadFile(h, data, sizeof data, &n, NULL) ||
        n != sizeof NOTE - 1 || memcmp(data, NOTE, n) || !CloseHandle(h)) return 2;
    h = CreateFileW(L"Z:\\home\\a04\\winelab\\Denied\\copy.txt", GENERIC_WRITE,
                    0, NULL, CREATE_NEW, 0, NULL);
    if (h != INVALID_HANDLE_VALUE || GetLastError() != ERROR_ACCESS_DENIED) return 3;
    h = CreateFileW(L"Z:\\home\\a04\\winelab\\Saved\\Windows \u03a9.TXT", GENERIC_WRITE,
                    0, NULL, CREATE_NEW, 0, NULL);
    DWORD written;
    if (h == INVALID_HANDLE_VALUE || !WriteFile(h, data, n, &written, NULL) ||
        written != n || !CloseHandle(h)) return 4;
    puts("PE exact document, access denied and save passed");
    return 0;
}
#else
#include <unistd.h>
int main(int argc, char **argv)
{
    const char *guest = getenv("D13_GUEST");
    if (!guest || strcmp(guest, "isolated") || !geteuid() || argc != 2 ||
        strcmp(argv[1], "/home/a04/winelab/Files/" NAME)) return 1;
    char data[64];
    FILE *in = fopen(argv[1], "rb");
    if (!in || fread(data, 1, sizeof data, in) != sizeof NOTE - 1 ||
        !feof(in) || memcmp(data, NOTE, sizeof NOTE - 1) || fclose(in)) return 2;
    if (fopen("/home/a04/winelab/Denied/copy.txt", "wx") || errno != EACCES) return 3;
    FILE *out = fopen("/home/a04/winelab/Saved/Native \u03a9.TXT", "wbx");
    if (!out || fwrite(data, 1, sizeof NOTE - 1, out) != sizeof NOTE - 1 ||
        fclose(out)) return 4;
    puts("ELF exact document, access denied and save passed");
    return 0;
}
#endif

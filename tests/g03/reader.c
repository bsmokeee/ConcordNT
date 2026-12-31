// SPDX-License-Identifier: MIT
// Run only in the recovered synthetic folder, with the expected revision.
#include <stdio.h>
#include <string.h>

#ifdef _WIN32
#include <windows.h>
#define SETTINGS "windows.ini"
#define ZOOM_ONE "120"
#define ZOOM_TWO "140"
#define LABEL "Windows"
#else
#define SETTINGS "native.ini"
#define ZOOM_ONE "80"
#define ZOOM_TWO "100"
#define LABEL "native"
#endif

static int matches(const char *name, const char *expected)
{
    unsigned char bytes[128];
    FILE *f = fopen(name, "rb");
    if (!f) return 0;
    size_t n = fread(bytes, 1, sizeof bytes, f);
    int ok = feof(f) && !ferror(f) && n == strlen(expected) && !memcmp(bytes, expected, n);
    return !fclose(f) && ok;
}

int main(int argc, char **argv)
{
    if (argc != 2 || (strcmp(argv[1], "1") && strcmp(argv[1], "2"))) return 2;
#ifdef _WIN32
    if (!GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "wine_get_version")) return 3;
#endif
    int first = argv[1][0] == '1';
    if (!matches("Notes.txt", first ? "First note\n" : "Newer note\n")) return 4;
    if (!matches(SETTINGS, first ? "version=1\nzoom=" ZOOM_ONE "\n" :
                                   "version=1\nzoom=" ZOOM_TWO "\n")) return 5;
    printf("PASS %s reader revision %s document and zoom %s\n",
           LABEL, argv[1], first ? ZOOM_ONE : ZOOM_TWO);
    return 0;
}

/* SPDX-License-Identifier: MIT
 * Run only in a fresh working directory. The peer case uses existing test data. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <string.h>
#include <wchar.h>

static const WCHAR file[] = L"Lab \x03A9.TXT";
static const WCHAR alias[] = L".\\lAB \x03A9.txt";
static const char data[] = "ConcordNT Win32 fixture\n";

static int fail(const char *op, DWORD error)
{
    fprintf(stderr, "%s failed (%lu)\n", op, error);
    return 1;
}

static HANDLE open_file(const WCHAR *path, DWORD access, DWORD sharing, DWORD disposition)
{
    return CreateFileW(path, access, sharing, NULL, disposition, FILE_ATTRIBUTE_NORMAL, NULL);
}

static int refused(const char *op, const WCHAR *path, DWORD access, DWORD sharing,
                   DWORD disposition, DWORD expected)
{
    HANDLE h = open_file(path, access, sharing, disposition);
    if (h != INVALID_HANDLE_VALUE) {
        if (!CloseHandle(h)) return fail("unexpected handle close", GetLastError());
        return fail(op, ERROR_SUCCESS);
    }
    DWORD error = GetLastError();
    if (error != expected) return fail(op, error);
    printf("%s=%lu\n", op, error);
    return 0;
}

static int read_back(const WCHAR *path, const char *expected)
{
    HANDLE h = open_file(path, GENERIC_READ, FILE_SHARE_READ, OPEN_EXISTING);
    if (h == INVALID_HANDLE_VALUE) return fail("open for read", GetLastError());
    char buf[64];
    DWORD n;
    DWORD error = ReadFile(h, buf, sizeof buf, &n, NULL) ? 0 : GetLastError();
    if (!CloseHandle(h)) return fail("reader close", GetLastError());
    if (error) return fail("read", error);
    if (n != strlen(expected) || memcmp(buf, expected, n)) return fail("bytes", ERROR_INVALID_DATA);
    return 0;
}

static int peer(void)
{
    if (read_back(L"public.dat", "public\n")) return 1;
    puts("peer-read=ok");
    if (refused("peer-write", L"public.dat", GENERIC_WRITE, 0, OPEN_EXISTING,
                ERROR_ACCESS_DENIED)) return 1;
    return refused("private-read", L"private.dat", GENERIC_READ, 0, OPEN_EXISTING,
                   ERROR_ACCESS_DENIED);
}

static int files(void)
{
    HANDLE h = open_file(file, GENERIC_WRITE, 0, CREATE_NEW);
    if (h == INVALID_HANDLE_VALUE) return fail("create", GetLastError());
    DWORD n;
    int rc = 0;
    if (!WriteFile(h, data, sizeof data - 1, &n, NULL)) rc = fail("write", GetLastError());
    else if (n != sizeof data - 1) rc = fail("short write", ERROR_WRITE_FAULT);
    if (!CloseHandle(h)) return fail("writer close", GetLastError());
    if (rc || read_back(alias, data)) return 1;
    WIN32_FIND_DATAW entry;
    h = FindFirstFileW(alias, &entry);
    if (h == INVALID_HANDLE_VALUE) return fail("find", GetLastError());
    if (!FindClose(h)) return fail("find close", GetLastError());
    if (wcscmp(entry.cFileName, file)) return fail("spelling", ERROR_INVALID_DATA);
    puts("relative-case=ok spelling=preserved");

    h = open_file(file, GENERIC_READ, 0, OPEN_EXISTING);
    if (h == INVALID_HANDLE_VALUE) return fail("exclusive", GetLastError());
    rc = refused("exclusive-reader", alias, GENERIC_READ, FILE_SHARE_READ, OPEN_EXISTING,
                 ERROR_SHARING_VIOLATION);
    if (!CloseHandle(h)) return fail("exclusive close", GetLastError());
    if (rc) return rc;

    h = open_file(file, GENERIC_READ, FILE_SHARE_READ, OPEN_EXISTING);
    if (h == INVALID_HANDLE_VALUE) return fail("shared", GetLastError());
    rc = read_back(alias, data) ||
         refused("shared-writer", alias, GENERIC_WRITE, FILE_SHARE_READ, OPEN_EXISTING,
                 ERROR_SHARING_VIOLATION);
    if (!CloseHandle(h)) return fail("shared close", GetLastError());
    if (rc) return rc;
    h = open_file(alias, GENERIC_WRITE, 0, OPEN_EXISTING);
    if (h == INVALID_HANDLE_VALUE) return fail("reopen", GetLastError());
    if (!CloseHandle(h)) return fail("reopened close", GetLastError());
    puts("shared-reader=ok writer-after-close=ok");

    if (refused("duplicate", alias, GENERIC_WRITE, 0, CREATE_NEW, ERROR_FILE_EXISTS) ||
        refused("missing-file", L".\\absent.txt", GENERIC_READ, 0, OPEN_EXISTING,
                ERROR_FILE_NOT_FOUND) ||
        refused("missing-parent", L".\\absent-dir\\file.txt", GENERIC_READ, 0, OPEN_EXISTING,
                ERROR_PATH_NOT_FOUND) || read_back(file, data)) return 1;
    if (!DeleteFileW(file)) return fail("delete", GetLastError());
    puts("content=unchanged cleanup=ok");
    return 0;
}

int wmain(int argc, WCHAR **argv)
{
    if (argc == 1) return files();
    if (argc == 2 && !wcscmp(argv[1], L"--peer")) return peer();
    return 64;
}

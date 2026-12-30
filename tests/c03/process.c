/* SPDX-License-Identifier: MIT
 * C03. One private reservation, one worker and one instance of this image. */
#define WIN32_LEAN_AND_MEAN
#define _WIN32_WINNT 0x0601
#include <windows.h>
#include <stdio.h>
#include <wchar.h>

#define WAIT_MS 5000
/* A failure ends the fixture. Process exit reclaims any remaining resources. */
#define CHECK(expr) do { if (!(expr)) { \
    fprintf(stderr, "failed at line %d: %s\n", __LINE__, #expr); \
    return 1; \
} } while (0)

static BOOL region(void *address, void *base, SIZE_T bytes, DWORD state)
{
    MEMORY_BASIC_INFORMATION info;
    if (VirtualQuery(address, &info, sizeof info) != sizeof info ||
        info.State != state)
        return FALSE;
    /* Free regions can coalesce. Protect is undefined for reserved pages. */
    if (state == MEM_FREE)
        return TRUE;
    return info.BaseAddress == address && info.AllocationBase == base &&
           info.RegionSize == bytes &&
           (state != MEM_COMMIT ||
            (info.Protect == PAGE_READWRITE && info.Type == MEM_PRIVATE));
}

static int memory_probe(void)
{
    SYSTEM_INFO si;
    GetSystemInfo(&si);
    SIZE_T page = si.dwPageSize;
    CHECK(page > 0 && page <= 65536);
    BYTE *p = VirtualAlloc(NULL, page * 2, MEM_RESERVE, PAGE_NOACCESS);
    CHECK(p && region(p, p, page * 2, MEM_RESERVE));
    BYTE *b = p + page;
    CHECK(VirtualAlloc(b, page, MEM_COMMIT, PAGE_READWRITE) == b);
    CHECK(region(p, p, page, MEM_RESERVE));
    CHECK(region(b, p, page, MEM_COMMIT));
    volatile BYTE *data = b;
    for (SIZE_T i = 0; i < page; ++i) {
        CHECK(data[i] == 0);
        data[i] = 0xa5;
    }
    for (SIZE_T i = 0; i < page; ++i)
        CHECK(data[i] == 0xa5);

    CHECK(VirtualFree(b, page, MEM_DECOMMIT));
    CHECK(region(b, p, page, MEM_RESERVE));
    CHECK(VirtualAlloc(b, page, MEM_COMMIT, PAGE_READWRITE) == b);
    CHECK(region(b, p, page, MEM_COMMIT));
    for (SIZE_T i = 0; i < page; ++i)
        CHECK(data[i] == 0);

    /* MEM_RELEASE requires size zero. Rejection must preserve both pages. */
    CHECK(!VirtualFree(p, page, MEM_RELEASE));
    CHECK(region(p, p, page, MEM_RESERVE));
    CHECK(region(b, p, page, MEM_COMMIT));
    CHECK(VirtualFree(p, 0, MEM_RELEASE));
    CHECK(region(p, NULL, 0, MEM_FREE) && region(b, NULL, 0, MEM_FREE));
    puts("memory: reserve=2 commit=1 write=ok recommit=zero bad-size=denied release=free");
    return 0;
}

typedef struct {
    DWORD tls;
    HANDLE ready, go;
} probe_ctx;

static BYTE parent_tag, worker_tag;

static BOOL tls_eq(DWORD slot, void *expected)
{
    SetLastError(ERROR_INVALID_DATA);
    return TlsGetValue(slot) == expected && GetLastError() == ERROR_SUCCESS;
}

static DWORD WINAPI worker(void *arg)
{
    probe_ctx *c = arg;
    if (!tls_eq(c->tls, NULL)) return 101;
    if (!TlsSetValue(c->tls, &worker_tag)) return 102;
    if (!SetEvent(c->ready)) return 103;
    if (WaitForSingleObject(c->go, WAIT_MS) != WAIT_OBJECT_0) return 104;
    if (!tls_eq(c->tls, &worker_tag)) return 105;
    return 37;
}

static int thread_probe(void)
{
    /* One-shot static context stays valid even if a wait times out. */
    static probe_ctx c;
    c.tls = TlsAlloc();
    CHECK(c.tls != TLS_OUT_OF_INDEXES && tls_eq(c.tls, NULL));
    CHECK(TlsSetValue(c.tls, &parent_tag));
    c.ready = CreateEventW(NULL, TRUE, FALSE, NULL);
    c.go = CreateEventW(NULL, TRUE, FALSE, NULL);
    CHECK(c.ready && c.go);
    HANDLE thread = CreateThread(NULL, 0, worker, &c, 0, NULL);
    CHECK(thread);
    CHECK(WaitForSingleObject(c.ready, WAIT_MS) == WAIT_OBJECT_0);
    CHECK(tls_eq(c.tls, &parent_tag));
    CHECK(WaitForSingleObject(thread, 0) == WAIT_TIMEOUT);
    CHECK(SetEvent(c.go));
    CHECK(WaitForSingleObject(thread, WAIT_MS) == WAIT_OBJECT_0);
    DWORD code;
    CHECK(GetExitCodeThread(thread, &code) && code == 37);
    CHECK(tls_eq(c.tls, &parent_tag));
    CHECK(CloseHandle(thread) && CloseHandle(c.go) && CloseHandle(c.ready));
    CHECK(TlsFree(c.tls));
    puts("thread: tls=isolated ready=ok join-before-go=timeout exit=37");
    return 0;
}

static int process_probe(void)
{
    WCHAR path[MAX_PATH], cmd[] = L"c03.exe --child";
    DWORD n = GetModuleFileNameW(NULL, path, MAX_PATH);
    CHECK(n && n < MAX_PATH);
    STARTUPINFOW si = {0};
    PROCESS_INFORMATION child;
    si.cb = sizeof si;
    CHECK(CreateProcessW(path, cmd, NULL, NULL, FALSE, 0, NULL, NULL, &si, &child));
    CHECK(CloseHandle(child.hThread));
    CHECK(WaitForSingleObject(child.hProcess, 15000) == WAIT_OBJECT_0);
    DWORD code;
    CHECK(GetExitCodeProcess(child.hProcess, &code) && code == 23);
    CHECK(WaitForSingleObject(child.hProcess, 0) == WAIT_OBJECT_0);
    CHECK(CloseHandle(child.hProcess));
    puts("process: child=23 repeat-wait=signaled");
    return 0;
}

int wmain(int argc, wchar_t **argv)
{
    if (argc == 2 && wcscmp(argv[1], L"--child") == 0)
        return 23;
    if (argc != 1) {
        fputs("unsupported case\n", stderr);
        return 64;
    }
    return memory_probe() || thread_probe() || process_probe();
}

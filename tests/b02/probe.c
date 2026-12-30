/* SPDX-License-Identifier: MIT */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <string.h>
#include "peer.h"

#define CHECK(test) do { if (!(test)) { \
    fprintf(stderr, "failed at line %d: %s\n", __LINE__, #test); return 1; \
} } while (0)

static int imports(void)
{
    HMODULE peer = GetModuleHandleW(L"b02-peer.dll");
    CHECK(peer != NULL);
    CHECK(GetProcAddress(peer, "mix") != NULL);
    SetLastError(ERROR_SUCCESS);
    CHECK(GetProcAddress(peer, "b02_missing") == NULL);
    DWORD error = GetLastError();
    CHECK(error == ERROR_PROC_NOT_FOUND);
    printf("mix present, missing export error %lu\n", error);
    return 0;
}

static int anchor = 23;
static int *volatile link_address = &anchor;

static int relocation(void)
{
    /* The build verifies the same preferred base in both PE headers. */
    const uintptr_t preferred = UINT64_C(0x180000000);
    HMODULE self = GetModuleHandleW(NULL);
    HMODULE peer = GetModuleHandleW(L"b02-peer.dll");
    CHECK(self && peer && self != peer);
    CHECK((uintptr_t)self != preferred || (uintptr_t)peer != preferred);
    CHECK(link_address == &anchor && *link_address == 23);
    CHECK(peer_pointer_ok() == 1);
    puts("distinct bases, both initialized pointers resolved");
    return 0;
}

static int calling(void)
{
    uint64_t result = mix(UINT64_C(0x100000005), 2.5, -17, 4.25f,
                          UINT64_C(0x200000007), -6.5);
    CHECK(result == UINT64_C(0x400000011));
    CHECK(mix(UINT64_C(0x100000005), 2.5, -17, 4.25f,
              UINT64_C(0x200000007), 6.5) == 0);
    puts("mixed call 0x400000011, changed stack argument rejected");
    return 0;
}

#define PROBE_EXCEPTION ((DWORD)0xe0420014)
static volatile LONG stage;

static LONG CALLBACK on_exception(EXCEPTION_POINTERS *event)
{
    EXCEPTION_RECORD *r = event->ExceptionRecord;
    if (r->ExceptionCode != PROBE_EXCEPTION)
        return EXCEPTION_CONTINUE_SEARCH;
    stage = stage == 1 && r->NumberParameters == 2 &&
            r->ExceptionInformation[0] == 14 && r->ExceptionInformation[1] == 37 ? 2 : -1;
    return EXCEPTION_CONTINUE_EXECUTION;
}

static int exception_case(void)
{
    const ULONG_PTR args[] = {14, 37};
    PVOID handle = AddVectoredExceptionHandler(1, on_exception);
    CHECK(handle != NULL);
    stage = 1;
    RaiseException(PROBE_EXCEPTION, 0, 2, args);
    CHECK(RemoveVectoredExceptionHandler(handle) != 0);
    CHECK(stage == 2);
    puts("raised, handled with 14 and 37, resumed, removed");
    return 0;
}

static DWORD slot;
static int parent, child;

static DWORD WINAPI worker(void *unused)
{
    (void)unused;
    SetLastError(ERROR_INVALID_DATA);
    if (TlsGetValue(slot) != NULL || GetLastError() != ERROR_SUCCESS)
        return 1;
    if (!TlsSetValue(slot, &child) || TlsGetValue(slot) != &child)
        return 2;
    return 0;
}

static int tls(void)
{
    slot = TlsAlloc();
    CHECK(slot != TLS_OUT_OF_INDEXES);
    CHECK(TlsSetValue(slot, &parent));
    HANDLE thread = CreateThread(NULL, 0, worker, NULL, 0, NULL);
    CHECK(thread != NULL);
    CHECK(WaitForSingleObject(thread, 5000) == WAIT_OBJECT_0);
    DWORD status;
    CHECK(GetExitCodeThread(thread, &status));
    CHECK(CloseHandle(thread));
    CHECK(status == 0);
    CHECK(TlsGetValue(slot) == &parent);
    CHECK(TlsFree(slot));
    puts("child initially empty, child value local, parent value retained");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc == 2) {
        if (!strcmp(argv[1], "imports")) return imports();
        if (!strcmp(argv[1], "relocation")) return relocation();
        if (!strcmp(argv[1], "calling")) return calling();
        if (!strcmp(argv[1], "exception")) return exception_case();
        if (!strcmp(argv[1], "tls")) return tls();
    }
    fputs("unsupported case\n", stderr);
    return 64;
}

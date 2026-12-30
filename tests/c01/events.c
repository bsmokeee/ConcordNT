/* SPDX-License-Identifier: MIT
 * Original C01 fixture. All event objects belong to this run. */
#define WIN32_LEAN_AND_MEAN
#define _WIN32_WINNT 0x0601
#include <windows.h>
#include <winternl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <wchar.h>

#define CHECK(test) do { if (!(test)) { \
    fprintf(stderr, "failed at line %d: %s (last error %lu)\n", \
            __LINE__, #test, GetLastError()); return 1; \
} } while (0)

static BOOL copy_event(HANDLE src, HANDLE *dest, DWORD rights, BOOL inherit)
{
    return DuplicateHandle(GetCurrentProcess(), src, GetCurrentProcess(),
                           dest, rights, inherit, 0);
}

static int lifetime(const WCHAR *name)
{
    SetLastError(ERROR_SUCCESS);
    HANDLE original = CreateEventW(NULL, TRUE, FALSE, name);
    CHECK(original && GetLastError() != ERROR_ALREADY_EXISTS);
    HANDLE duplicate;
    CHECK(copy_event(original, &duplicate, SYNCHRONIZE | EVENT_MODIFY_STATE, FALSE));
    CHECK(duplicate != original);
    CHECK(NtClose(original) == 0);
    CHECK(WaitForSingleObject(duplicate, 0) == WAIT_TIMEOUT);

    HANDLE reopened = OpenEventW(SYNCHRONIZE, FALSE, name);
    CHECK(reopened);
    CHECK(SetEvent(duplicate));
    CHECK(WaitForSingleObject(reopened, 0) == WAIT_OBJECT_0);
    CHECK(CloseHandle(duplicate));
    CHECK(WaitForSingleObject(reopened, 0) == WAIT_OBJECT_0);
    CHECK(CloseHandle(reopened));
    SetLastError(ERROR_SUCCESS);
    CHECK(!OpenEventW(SYNCHRONIZE, FALSE, name));
    DWORD error = GetLastError();
    CHECK(error == ERROR_FILE_NOT_FOUND);
    printf("lifetime: NtClose=0 duplicate=live reopen=signaled last-close=%lu\n", error);
    return 0;
}

static int rights(void)
{
    HANDLE event = CreateEventW(NULL, TRUE, FALSE, NULL);
    HANDLE reader, writer;
    CHECK(event);
    CHECK(copy_event(event, &reader, SYNCHRONIZE, FALSE));
    CHECK(copy_event(event, &writer, EVENT_MODIFY_STATE, FALSE));
    CHECK(CloseHandle(event));
    SetLastError(ERROR_SUCCESS);
    CHECK(!SetEvent(reader));
    DWORD set_error = GetLastError();
    CHECK(set_error == ERROR_ACCESS_DENIED);
    CHECK(WaitForSingleObject(reader, 0) == WAIT_TIMEOUT);
    SetLastError(ERROR_SUCCESS);
    CHECK(WaitForSingleObject(writer, 0) == WAIT_FAILED);
    DWORD wait_error = GetLastError();
    CHECK(wait_error == ERROR_ACCESS_DENIED);
    CHECK(SetEvent(writer));
    CHECK(WaitForSingleObject(reader, 0) == WAIT_OBJECT_0);
    CHECK(ResetEvent(writer));
    CHECK(WaitForSingleObject(reader, 0) == WAIT_TIMEOUT);
    CHECK(CloseHandle(reader));
    CHECK(CloseHandle(writer));
    printf("rights: denied-set=%lu denied-wait=%lu set-wait-reset=ok\n",
           set_error, wait_error);
    return 0;
}

static int invalid(void)
{
    DWORD flags;
    SetLastError(ERROR_SUCCESS);
    CHECK(!GetHandleInformation(NULL, &flags));
    DWORD info_error = GetLastError();
    CHECK(info_error == ERROR_INVALID_HANDLE);
    SetLastError(ERROR_SUCCESS);
    CHECK(WaitForSingleObject(NULL, 0) == WAIT_FAILED);
    DWORD wait_error = GetLastError();
    CHECK(wait_error == ERROR_INVALID_HANDLE);
    NTSTATUS status = NtClose(NULL);
    CHECK((ULONG)status == 0xc0000008UL);
    printf("invalid: info=%lu wait=%lu NtClose=%08lx\n", info_error, wait_error,
           (ULONG)status);
    return 0;
}

static int child(HANDLE go, HANDLE reply)
{
    /* The child has no redirected streams. The parent checks its exit status. */
    if (WaitForSingleObject(go, 0) != WAIT_TIMEOUT) return 11;
    SetLastError(ERROR_SUCCESS);
    if (SetEvent(go) || GetLastError() != ERROR_ACCESS_DENIED) return 12;
    if (!SetEvent(reply)) return 13;
    if (WaitForSingleObject(go, 10000) != WAIT_OBJECT_0) return 14;
    if (!SetEvent(reply)) return 15;
    if (!CloseHandle(go) || !CloseHandle(reply)) return 16;
    return 0;
}

static int inheritance(const WCHAR *name)
{
    HANDLE go = CreateEventW(NULL, TRUE, FALSE, NULL);
    HANDLE reply = CreateEventW(NULL, FALSE, FALSE, NULL);
    CHECK(go && reply);
    SetLastError(ERROR_SUCCESS);
    HANDLE excluded = CreateEventW(NULL, TRUE, FALSE, name);
    CHECK(excluded && GetLastError() != ERROR_ALREADY_EXISTS);
    CHECK(SetHandleInformation(excluded, HANDLE_FLAG_INHERIT, HANDLE_FLAG_INHERIT));
    HANDLE list[2];
    CHECK(copy_event(go, &list[0], SYNCHRONIZE, TRUE));
    CHECK(copy_event(reply, &list[1], EVENT_MODIFY_STATE, TRUE));
    DWORD flags;
    CHECK(GetHandleInformation(go, &flags) && !(flags & HANDLE_FLAG_INHERIT));
    CHECK(GetHandleInformation(excluded, &flags) && (flags & HANDLE_FLAG_INHERIT));

    /* Limit inheritance to the two explicit event handles. */
    STARTUPINFOEXW si = {0};
    si.StartupInfo.cb = sizeof(si);
    SIZE_T bytes = 0;
    SetLastError(ERROR_SUCCESS);
    CHECK(!InitializeProcThreadAttributeList(NULL, 1, 0, &bytes));
    CHECK(GetLastError() == ERROR_INSUFFICIENT_BUFFER && bytes);
    si.lpAttributeList = malloc(bytes);
    CHECK(si.lpAttributeList);
    CHECK(InitializeProcThreadAttributeList(si.lpAttributeList, 1, 0, &bytes));
    CHECK(UpdateProcThreadAttribute(si.lpAttributeList, 0,
          PROC_THREAD_ATTRIBUTE_HANDLE_LIST, list, sizeof(list), NULL, NULL));

    WCHAR path[1024], cmd[128];
    DWORD length = GetModuleFileNameW(NULL, path, 1024);
    CHECK(length && length < 1024);
    int n = swprintf(cmd, 128, L"c01.exe child %llu %llu",
                     (unsigned long long)(uintptr_t)list[0],
                     (unsigned long long)(uintptr_t)list[1]);
    CHECK(n > 0 && n < 128);
    PROCESS_INFORMATION pi = {0};
    CHECK(CreateProcessW(path, cmd, NULL, NULL, TRUE,
          EXTENDED_STARTUPINFO_PRESENT | CREATE_NO_WINDOW,
          NULL, NULL, &si.StartupInfo, &pi));
    DeleteProcThreadAttributeList(si.lpAttributeList);
    free(si.lpAttributeList);
    CHECK(CloseHandle(pi.hThread));
    CHECK(CloseHandle(list[0]) && CloseHandle(list[1]));

    HANDLE ready[] = {reply, pi.hProcess};
    DWORD first = WaitForMultipleObjects(2, ready, FALSE, 10000);
    CHECK(first == WAIT_OBJECT_0);
    CHECK(WaitForSingleObject(go, 0) == WAIT_TIMEOUT);
    /* Check object lifetime rather than guessing whether a handle number was reused. */
    CHECK(CloseHandle(excluded));
    SetLastError(ERROR_SUCCESS);
    CHECK(!OpenEventW(SYNCHRONIZE, FALSE, name));
    CHECK(GetLastError() == ERROR_FILE_NOT_FOUND);
    CHECK(SetEvent(go));
    CHECK(WaitForSingleObject(pi.hProcess, 10000) == WAIT_OBJECT_0);
    DWORD status;
    CHECK(GetExitCodeProcess(pi.hProcess, &status));
    if (status != 0) fprintf(stderr, "child exit %lu\n", status);
    CHECK(status == 0);
    CHECK(WaitForSingleObject(reply, 0) == WAIT_OBJECT_0);
    CHECK(WaitForSingleObject(reply, 0) == WAIT_TIMEOUT);
    CHECK(CloseHandle(pi.hProcess));
    CHECK(CloseHandle(go) && CloseHandle(reply));
    puts("inheritance: wait-only=preserved omitted=absent ready-go-done=ok");
    return 0;
}

int wmain(int argc, WCHAR **argv)
{
    if (argc == 4 && !wcscmp(argv[1], L"child"))
        return child((HANDLE)(uintptr_t)wcstoull(argv[2], NULL, 10),
                     (HANDLE)(uintptr_t)wcstoull(argv[3], NULL, 10));
    if (argc != 1) {
        fputs("unsupported case\n", stderr);
        return 64;
    }
    WCHAR name[64];
    int n = swprintf(name, 64, L"Local\\ConcordNT-C01-%lu", GetCurrentProcessId());
    CHECK(n > 0 && n < 64);
    return lifetime(name) || rights() || invalid() || inheritance(name);
}

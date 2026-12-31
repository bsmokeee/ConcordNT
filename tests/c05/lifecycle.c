/* SPDX-License-Identifier: MIT
 * Original disposable Wine fixture. Never operate on a native Windows service. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <wchar.h>

static WCHAR name[] = L"ConcordC05Study";
static const WCHAR interrupt[] = L"Global\\ConcordC05WorkerExit";
static const WCHAR key[] = L"Software\\ConcordNT\\C05";
static SERVICE_STATUS_HANDLE reporter;
static HANDLE stop_event;

#define REQUIRE(test) do { if (!(test)) { \
    fprintf(stderr, "C05 line %d failed: %s (last error %lu)\n", \
            __LINE__, #test, GetLastError()); ExitProcess(1); \
} } while (0)

static void report(DWORD state)
{
    SERVICE_STATUS status = {0};
    status.dwServiceType = SERVICE_WIN32_OWN_PROCESS;
    status.dwCurrentState = state;
    if (state == SERVICE_RUNNING) status.dwControlsAccepted = SERVICE_ACCEPT_STOP;
    if (state == SERVICE_STOP_PENDING) status.dwWaitHint = 3000;
    REQUIRE(SetServiceStatus(reporter, &status));
}

static void WINAPI control(DWORD code)
{
    if (code == SERVICE_CONTROL_STOP) {
        report(SERVICE_STOP_PENDING);
        REQUIRE(SetEvent(stop_event));
    }
}

static void WINAPI worker(DWORD argc, WCHAR **argv)
{
    (void)argc;
    (void)argv;
    stop_event = CreateEventW(NULL, TRUE, FALSE, NULL);
    HANDLE fault = OpenEventW(SYNCHRONIZE, FALSE, interrupt);
    REQUIRE(stop_event && fault);
    reporter = RegisterServiceCtrlHandlerW(name, control);
    REQUIRE(reporter);
    report(SERVICE_RUNNING);
    HANDLE inputs[] = {stop_event, fault};
    DWORD result = WaitForMultipleObjects(2, inputs, FALSE, 30000);
    /* This worker alone exits without notifying the manager. No external kill. */
    if (result == WAIT_OBJECT_0 + 1) ExitProcess(73);
    REQUIRE(result == WAIT_OBJECT_0);
    REQUIRE(CloseHandle(fault));
    REQUIRE(CloseHandle(stop_event));
    report(SERVICE_STOPPED);
}

static SERVICE_STATUS_PROCESS observe(SC_HANDLE service, DWORD target)
{
    SERVICE_STATUS_PROCESS state;
    DWORD needed;
    ULONGLONG end = GetTickCount64() + 20000;
    do {
        REQUIRE(QueryServiceStatusEx(service, SC_STATUS_PROCESS_INFO,
                                     (BYTE *)&state, sizeof state, &needed));
        if (state.dwCurrentState == target) return state;
        Sleep(25);
    } while (GetTickCount64() < end);
    fprintf(stderr, "C05 expected %lu, got %lu with error %lu\n",
            target, state.dwCurrentState, state.dwWin32ExitCode);
    ExitProcess(2);
}

static void cycle(SC_HANDLE service, HANDLE fault, BOOL abrupt)
{
    SERVICE_STATUS reply;
    REQUIRE(StartServiceW(service, 0, NULL));
    SERVICE_STATUS_PROCESS state = observe(service, SERVICE_RUNNING);
    REQUIRE(state.dwProcessId && (state.dwControlsAccepted & SERVICE_ACCEPT_STOP));
    HANDLE process = OpenProcess(SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION,
                                 FALSE, state.dwProcessId);
    REQUIRE(process);
    REQUIRE(WaitForSingleObject(process, 0) == WAIT_TIMEOUT);
    if (abrupt) REQUIRE(SetEvent(fault));
    else REQUIRE(ControlService(service, SERVICE_CONTROL_STOP, &reply));

    state = observe(service, SERVICE_STOPPED);
    REQUIRE(state.dwWin32ExitCode == (abrupt ? ERROR_PROCESS_ABORTED : ERROR_SUCCESS));
    REQUIRE(WaitForSingleObject(process, 20000) == WAIT_OBJECT_0);
    DWORD code;
    REQUIRE(GetExitCodeProcess(process, &code));
    REQUIRE(code == (abrupt ? 73u : 0u));
    REQUIRE(CloseHandle(process));
    printf("running -> %s -> stopped manager=%lu process=%lu\n",
           abrupt ? "interruption" : "stop", state.dwWin32ExitCode, code);
}

static void marker(DWORD expected, BOOL create)
{
    HKEY h;
    DWORD disposition, value, type, size = sizeof value;
    if (create) {
        REQUIRE(RegCreateKeyExW(HKEY_CURRENT_USER, key, 0, NULL, 0,
                                KEY_SET_VALUE, NULL, &h, &disposition) == ERROR_SUCCESS);
        REQUIRE(disposition == REG_CREATED_NEW_KEY);
        REQUIRE(RegSetValueExW(h, L"Owner", 0, REG_DWORD, (const BYTE *)&expected,
                              sizeof expected) == ERROR_SUCCESS);
    } else {
        REQUIRE(RegOpenKeyExW(HKEY_CURRENT_USER, key, 0, KEY_QUERY_VALUE, &h) == ERROR_SUCCESS);
        REQUIRE(RegQueryValueExW(h, L"Owner", NULL, &type, (BYTE *)&value, &size) == ERROR_SUCCESS);
        REQUIRE(type == REG_DWORD && size == sizeof value && value == expected);
    }
    REQUIRE(RegCloseKey(h) == ERROR_SUCCESS);
}

static void absent(SC_HANDLE manager)
{
    SC_HANDLE service = OpenServiceW(manager, name, SERVICE_QUERY_STATUS);
    REQUIRE(!service && GetLastError() == ERROR_SERVICE_DOES_NOT_EXIST);
}

int wmain(int argc, WCHAR **argv)
{
    if (argc != 2 || !GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "wine_get_version"))
        return 64;
    if (!wcscmp(argv[1], L"worker")) {
        SERVICE_TABLE_ENTRYW table[] = {{name, worker}, {NULL, NULL}};
        return StartServiceCtrlDispatcherW(table) ? 0 : 3;
    }
    WCHAR guard[16];
    if (GetEnvironmentVariableW(L"C05_LAB", guard, 16) != 8 || wcscmp(guard, L"isolated"))
        return 64;
    BOOL seed = !wcscmp(argv[1], L"seed-a"), exercise = !wcscmp(argv[1], L"exercise");
    BOOL peer = !wcscmp(argv[1], L"seed-b") || !wcscmp(argv[1], L"verify-b");
    if (!seed && !exercise && !peer && wcscmp(argv[1], L"verify-a")) return 64;
    SC_HANDLE manager = OpenSCManagerW(NULL, NULL, SC_MANAGER_CONNECT |
                                      (seed ? SC_MANAGER_CREATE_SERVICE : 0));
    REQUIRE(manager);
    if (!exercise) absent(manager);
    marker(peer ? 202 : 101, seed || !wcscmp(argv[1], L"seed-b"));

    WCHAR file[MAX_PATH], command[MAX_PATH + 16];
    DWORD n = GetModuleFileNameW(NULL, file, MAX_PATH);
    REQUIRE(n && n < MAX_PATH);
    REQUIRE(swprintf(command, MAX_PATH + 16, L"\"%ls\" worker", file) > 0);
    if (seed) {
        SC_HANDLE service = CreateServiceW(manager, name, name, SERVICE_QUERY_STATUS,
            SERVICE_WIN32_OWN_PROCESS, SERVICE_DEMAND_START, SERVICE_ERROR_NORMAL,
            command, NULL, NULL, NULL, NULL, NULL);
        REQUIRE(service);
        observe(service, SERVICE_STOPPED);
        REQUIRE(CloseServiceHandle(service));
    }
    if (exercise) {
        SC_HANDLE service = OpenServiceW(manager, name, SERVICE_QUERY_CONFIG | SERVICE_QUERY_STATUS |
                                        SERVICE_START | SERVICE_STOP | DELETE);
        REQUIRE(service);
        QUERY_SERVICE_CONFIGW *config = HeapAlloc(GetProcessHeap(), 0, 8192);
        DWORD needed;
        REQUIRE(config && QueryServiceConfigW(service, config, 8192, &needed));
        REQUIRE(config->dwServiceType == SERVICE_WIN32_OWN_PROCESS &&
                config->dwStartType == SERVICE_DEMAND_START &&
                !wcscmp(config->lpBinaryPathName, command));
        REQUIRE(HeapFree(GetProcessHeap(), 0, config));
        observe(service, SERVICE_STOPPED);
        HANDLE fault = CreateEventW(NULL, FALSE, FALSE, interrupt);
        REQUIRE(fault && GetLastError() != ERROR_ALREADY_EXISTS);
        cycle(service, fault, FALSE);
        cycle(service, fault, TRUE);
        marker(101, FALSE);
        cycle(service, fault, FALSE);
        REQUIRE(CloseHandle(fault));
        REQUIRE(DeleteService(service));
        REQUIRE(CloseServiceHandle(service));
        absent(manager);
    }
    REQUIRE(CloseServiceHandle(manager));
    printf("%ls marker=%d service=%s\n", argv[1], peer ? 202 : 101,
           seed ? "stopped" : "absent");
    return 0;
}

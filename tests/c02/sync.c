/* SPDX-License-Identifier: MIT
 * C02. Only unnamed, process-local objects. No ambient handles or file inputs. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <wchar.h>

#define REQUIRE(test) do { if (!(test)) { \
    fprintf(stderr, "failed at line %d\n", __LINE__); return 1; \
} } while (0)

enum { LIMIT_MS = 15000, PAIRS = 256 };
struct handoff { HANDLE mutex, attempted, acquired, finish; };

static DWORD WINAPI worker(void *arg)
{
    struct handoff *h = arg;
    /* The main thread still owns the mutex at recursion depth one. */
    if (ReleaseMutex(h->mutex) || GetLastError() != ERROR_NOT_OWNER) return 2;
    if (WaitForSingleObject(h->mutex, 0) != WAIT_TIMEOUT) return 3;
    if (!SetEvent(h->attempted)) return 4;
    if (WaitForSingleObject(h->mutex, LIMIT_MS) != WAIT_OBJECT_0) return 5;
    if (!SetEvent(h->acquired)) return 6;
    if (WaitForSingleObject(h->finish, LIMIT_MS) != WAIT_OBJECT_0) return 7;
    return ReleaseMutex(h->mutex) ? 0 : 8;
}

static int semantics(void)
{
    HANDLE manual = CreateEventW(NULL, TRUE, FALSE, NULL);
    HANDLE automatic = CreateEventW(NULL, FALSE, FALSE, NULL);
    HANDLE sem = CreateSemaphoreW(NULL, 0, 3, NULL);
    struct handoff h = {
        CreateMutexW(NULL, FALSE, NULL), CreateEventW(NULL, FALSE, FALSE, NULL),
        CreateEventW(NULL, FALSE, FALSE, NULL), CreateEventW(NULL, FALSE, FALSE, NULL)
    };
    REQUIRE(manual && automatic && sem && h.mutex && h.attempted && h.acquired && h.finish);

    REQUIRE(WaitForSingleObject(manual, 0) == WAIT_TIMEOUT);
    REQUIRE(SetEvent(manual));
    REQUIRE(WaitForSingleObject(manual, 0) == WAIT_OBJECT_0);
    REQUIRE(WaitForSingleObject(manual, 0) == WAIT_OBJECT_0);
    REQUIRE(ResetEvent(manual) && WaitForSingleObject(manual, 0) == WAIT_TIMEOUT);
    REQUIRE(WaitForSingleObject(automatic, 0) == WAIT_TIMEOUT);
    REQUIRE(SetEvent(automatic) && SetEvent(automatic));
    REQUIRE(WaitForSingleObject(automatic, 0) == WAIT_OBJECT_0);
    REQUIRE(WaitForSingleObject(automatic, 0) == WAIT_TIMEOUT);
    puts("event manual=reset auto=one");

    LONG previous;
    REQUIRE(ReleaseSemaphore(sem, 2, &previous) && previous == 0);
    REQUIRE(!ReleaseSemaphore(sem, 2, NULL) && GetLastError() == ERROR_TOO_MANY_POSTS);
    REQUIRE(WaitForSingleObject(sem, 0) == WAIT_OBJECT_0);
    REQUIRE(WaitForSingleObject(sem, 0) == WAIT_OBJECT_0);
    REQUIRE(WaitForSingleObject(sem, 0) == WAIT_TIMEOUT);
    puts("semaphore overflow=refused tokens=2");

    REQUIRE(WaitForSingleObject(h.mutex, 0) == WAIT_OBJECT_0);
    REQUIRE(WaitForSingleObject(h.mutex, 0) == WAIT_OBJECT_0);
    REQUIRE(ReleaseMutex(h.mutex));
    HANDLE thread = CreateThread(NULL, 0, worker, &h, 0, NULL);
    REQUIRE(thread);
    REQUIRE(WaitForSingleObject(h.attempted, LIMIT_MS) == WAIT_OBJECT_0);
    REQUIRE(ReleaseMutex(h.mutex));
    REQUIRE(WaitForSingleObject(h.acquired, LIMIT_MS) == WAIT_OBJECT_0);
    puts("mutex recursive=ok nonowner=refused handoff=ok");

    HANDLE group[] = { automatic, sem, h.mutex };
    REQUIRE(SetEvent(automatic));
    REQUIRE(ReleaseSemaphore(sem, 1, &previous) && previous == 0);
    REQUIRE(WaitForMultipleObjects(3, group, TRUE, 0) == WAIT_TIMEOUT);
    REQUIRE(WaitForSingleObject(automatic, 0) == WAIT_OBJECT_0);
    REQUIRE(WaitForSingleObject(sem, 0) == WAIT_OBJECT_0);
    REQUIRE(WaitForSingleObject(sem, 0) == WAIT_TIMEOUT);
    REQUIRE(SetEvent(automatic) && ReleaseSemaphore(sem, 1, &previous) && previous == 0);
    REQUIRE(SetEvent(h.finish));
    REQUIRE(WaitForSingleObject(thread, LIMIT_MS) == WAIT_OBJECT_0);
    DWORD code;
    REQUIRE(GetExitCodeThread(thread, &code) && code == 0);
    REQUIRE(WaitForMultipleObjects(3, group, TRUE, 0) == WAIT_OBJECT_0);
    REQUIRE(ReleaseMutex(h.mutex));
    REQUIRE(WaitForSingleObject(sem, 0) == WAIT_TIMEOUT);
    REQUIRE(WaitForSingleObject(automatic, 0) == WAIT_TIMEOUT);

    REQUIRE(CloseHandle(thread) && CloseHandle(h.finish) && CloseHandle(h.acquired));
    REQUIRE(CloseHandle(h.attempted) && CloseHandle(h.mutex));
    REQUIRE(CloseHandle(sem) && CloseHandle(automatic) && CloseHandle(manual));
    puts("wait-all timeout=preserved success=consumed");
    return 0;
}

static int measure(void)
{
    HANDLE objects[] = { CreateEventW(NULL, FALSE, FALSE, NULL),
                         CreateMutexW(NULL, FALSE, NULL), CreateSemaphoreW(NULL, 0, 1, NULL) };
    const char *names[] = { "event", "mutex", "semaphore" };
    LARGE_INTEGER hz, start, end;
    REQUIRE(objects[0] && objects[1] && objects[2]);
    REQUIRE(QueryPerformanceFrequency(&hz) && hz.QuadPart > 0);
    printf("frequency=%lld pairs=%d\n", hz.QuadPart, PAIRS);
    for (int round = 0; round < 3; round++) {
        for (int offset = 0; offset < 3; offset++) {
            int k = (round + offset) % 3;
            HANDLE h = objects[k];
            REQUIRE(QueryPerformanceCounter(&start));
            for (int i = 0; i < PAIRS; i++) {
                if (k == 0) REQUIRE(SetEvent(h));
                if (k == 2) REQUIRE(ReleaseSemaphore(h, 1, NULL));
                REQUIRE(WaitForSingleObject(h, 0) == WAIT_OBJECT_0);
                if (k == 1) REQUIRE(ReleaseMutex(h));
            }
            REQUIRE(QueryPerformanceCounter(&end) && end.QuadPart > start.QuadPart);
            printf("%s %lld\n", names[k], end.QuadPart - start.QuadPart);
        }
    }
    for (int i = 0; i < 3; i++) REQUIRE(CloseHandle(objects[i]));
    return 0;
}

int wmain(int argc, WCHAR **argv)
{
    if (argc == 1) return semantics();
    if (argc == 2 && !wcscmp(argv[1], L"--measure")) return measure();
    return 64;
}

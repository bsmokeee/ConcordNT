// SPDX-License-Identifier: MIT
// Only for the named, live child fixtures owned by the test controller.
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <time.h>
#include <unistd.h>

int reference(int pid, long long *cpu_ns, long long *resident_kib)
{
    struct timespec ts;
    clockid_t id;
    if (pid <= 0 || clock_getcpuclockid(pid, &id) || clock_gettime(id, &ts)) return 1;
    *cpu_ns = ts.tv_sec * 1000000000LL + ts.tv_nsec;
    char name[64];
    snprintf(name, sizeof name, "/proc/%d/statm", pid);
    FILE *fp = fopen(name, "r");
    if (!fp) return 2;
    long long pages;
    int fields = fscanf(fp, "%*s %lld", &pages);
    if (fclose(fp) || fields != 1 || pages < 0) return 3;
    *resident_kib = pages * (sysconf(_SC_PAGESIZE) / 1024);
    return 0;
}

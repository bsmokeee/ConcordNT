// SPDX-License-Identifier: MIT
// Original cooperative fixture. The test controller alone drives its lifetime.
#include <stdio.h>
#include <string.h>
#include <stdint.h>

#ifdef _WIN32
#include <windows.h>
#define CLIENT "editor"
#define rest() Sleep(10)
#else
#include <sys/wait.h>
#include <unistd.h>
#define CLIENT "game"
#define rest() usleep(10000)
#endif

static int present(const char *name)
{
    FILE *f = fopen(name, "rb");
    return f && !fclose(f);
}

static int send_file(const char *name)
{
    FILE *f = fopen(name, "wb");
    return f && !fclose(f);
}

static uint32_t compute(void)
{
    volatile uint32_t n = 197;
    for (int i = 0; i < 1000000; ++i) n = n * 1664525u + 1013904223u;
    return n;
}

int main(int argc, char **argv)
{
    if (argc != 2 || setvbuf(stdout, NULL, _IONBF, 0)) return 1;
    int client = !strcmp(argv[1], CLIENT);
#ifdef _WIN32
    if (!client || !GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "wine_get_version"))
        return 2;
#else
    pid_t child = 0;
    int channel[2];
    if (!strcmp(argv[1], "service")) {
        for (int i = 0; i < 20000; ++i) {
            if (present("game.ask") && present("editor.ask")) break;
            rest();
        }
        if (!present("game.ask") || !present("editor.ask") || !send_file("both.ready"))
            return 3;
    }
    if (client) {
        if (pipe(channel) || (child = fork()) < 0) return 4;
        if (!child) {
            char token;
            close(channel[1]);
            _exit(read(channel[0], &token, 1) == 0 ? 0 : 5);
        }
        close(channel[0]);
    }
#endif
    if (client) {
        if (!send_file(CLIENT ".ask")) return 6;
        for (int i = 0; i < 20000 && !present("both.ready"); ++i) rest();
        if (!present("both.ready")) return 7;
    }
#ifdef _WIN32
    puts("ready");
#else
    if (child) printf("child %ld\n", (long)child);
    else puts("ready");
#endif
    char line[16];
    while (fgets(line, sizeof line, stdin)) {
        if (!strcmp(line, "exit\n")) break;
#ifndef _WIN32
        if (!strcmp(line, "release\n") && child) {
            int rc;
            close(channel[1]);
            if (waitpid(child, &rc, 0) != child || rc) return 8;
            child = 0;
            puts("released");
            continue;
        }
#endif
        if (!client) return 9;
        if (!strcmp(line, "once\n")) {
            printf("%u\n", (unsigned)compute());
        } else if (!strcmp(line, "load\n")) {
            puts("working");
            uint32_t value = compute();
            unsigned blocks = 1;
            while (!present("end.work")) {
                if (blocks >= 8192 || compute() != value) return 10;
                ++blocks;
            }
            printf("done %u %u\n", (unsigned)value, blocks);
        } else return 11;
    }
    return 0;
}

// SPDX-License-Identifier: MIT
#define _GNU_SOURCE
#include "scan.h"
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/resource.h>
#include <unistd.h>

extern int test_delay;
static Reader *reader;
static guint nfiles;
static gboolean seen[INDEX_NAMES];
static char folder[32];

typedef struct {
    unsigned count, indexed, bytes;
    gboolean reused, truncated;
    int error;
} Result;

static long cpu_us(void)
{
    struct rusage u;
    g_assert_cmpint(getrusage(RUSAGE_SELF, &u), ==, 0);
    return (u.ru_utime.tv_sec + u.ru_stime.tv_sec) * 1000000L +
           u.ru_utime.tv_usec + u.ru_stime.tv_usec;
}

static long rss(void)
{
    char *s = NULL;
    g_assert_true(g_file_get_contents("/proc/self/status", &s, NULL, NULL));
    const char *field = strstr(s, "VmRSS:");
    long value = 0;
    g_assert_nonnull(field);
    g_assert_cmpint(sscanf(field, "VmRSS: %ld", &value), ==, 1);
    g_free(s);
    return value;
}

static Batch *take(void)
{
    gint64 until = g_get_monotonic_time() + 60 * G_TIME_SPAN_SECOND;
    Batch *b;
    while (!(b = reader_take(reader))) {
        g_assert_cmpint(g_get_monotonic_time(), <, until);
        g_usleep(1000);
    }
    return b;
}

static Result run(const char *label, const char *path, const char *q, gboolean hidden,
                  gboolean index_names, const char *only, int error)
{
    Result r = {0};
    memset(seen, 0, sizeof seen);
    long cpu = cpu_us();
    gint64 start = g_get_monotonic_time();
    reader_request(reader, path, q, hidden, index_names);
    for (;;) {
        Batch *b = take();
        g_assert_false(reader_changed(reader));
        g_assert_cmpuint(b->count, <=, PAGE_ROWS);
        for (unsigned i = 0; i < b->count; i++) {
            Entry *e = b->rows[i];
            g_assert_true(e->valid);
            if (only) {
                g_assert_cmpstr(e->name, ==, only);
            } else {
                unsigned id = 0;
                int read = 0;
                g_assert_cmpint(sscanf(e->name, "Part-%06u.dat%n", &id, &read), ==, 1);
                g_assert_cmpuint(read, ==, strlen(e->name));
                g_assert_cmpuint(id, <, nfiles);
                g_assert_false(seen[id]);
                seen[id] = TRUE;
            }
            r.count++;
        }
        gboolean last = b->last;
        if (last) {
            r.indexed = b->indexed;
            r.bytes = b->bytes;
            r.reused = b->reused;
            r.truncated = b->truncated;
            r.error = b->error;
        }
        batch_free(b);
        if (last) break;
    }
    gint64 us = g_get_monotonic_time() - start;
    long used = cpu_us() - cpu;
    g_assert_cmpint(r.error, ==, error);
    g_assert_cmpuint(r.count, <=, MAX_ROWS);
    g_assert_cmpuint(r.indexed, <=, INDEX_NAMES);
    g_assert_cmpuint(r.bytes, <=, INDEX_BYTES);
    if (!index_names || error) g_assert_true(!r.indexed && !r.bytes && !r.reused);
    if (error) g_assert_cmpuint(r.count, ==, 0);
    if (label) {
        g_print("%u %s %u %u %u %d %" G_GINT64_FORMAT " %ld %ld\n", nfiles, label,
                r.count, r.indexed, r.bytes, r.reused, us, used, rss());
    }
    return r;
}

static void make_file(int parent, const char *name)
{
    int fd = openat(parent, name, O_WRONLY | O_EXCL | O_CREAT | O_NOFOLLOW, 0600);
    g_assert_cmpint(fd, >=, 0);
    g_assert_cmpint(close(fd), ==, 0);
}

static void populate(unsigned count)
{
    nfiles = count;
    g_snprintf(folder, sizeof folder, "Names%u", count);
    g_assert_cmpint(mkdir(folder, 0700), ==, 0);
    int dir = open(folder, O_RDONLY | O_NOFOLLOW | O_DIRECTORY);
    g_assert_cmpint(dir, >=, 0);
    for (unsigned i = 0; i < count; i++) {
        char name[32];
        g_snprintf(name, sizeof name, "Part-%06u.dat", i);
        make_file(dir, name);
    }
    close(dir);
}

static void profile(void)
{
    Result r = run("browse", folder, "", FALSE, FALSE, NULL, 0);
    g_assert_cmpuint(r.count, ==, MIN(nfiles, MAX_ROWS));
    g_assert_cmpint(r.truncated, ==, nfiles > MAX_ROWS);
    unsigned target = nfiles - 1;
    if (r.truncated) {
        target = 0;
        while (target < nfiles && seen[target]) target++;
        g_assert_cmpuint(target, <, nfiles);
    }
    char name[32], key[32];
    g_snprintf(name, sizeof name, "Part-%06u.dat", target);
    g_snprintf(key, sizeof key, "part-%06u.dat", target);
    r = run("live", folder, key, FALSE, FALSE, name, 0);
    g_assert_true(r.count == 1 && !r.truncated);
    r = run("build", folder, key, FALSE, TRUE, name, 0);
    g_assert_true(r.count == 1 && !r.reused && r.indexed == nfiles);
    g_assert_cmpuint(r.bytes, ==, nfiles * 2 * (strlen(name) + 1));
    r = run("indexed", folder, key, FALSE, TRUE, name, 0);
    g_assert_true(r.count == 1 && r.reused && r.indexed == nfiles);
    r = run("miss", folder, "absent", FALSE, TRUE, NULL, 0);
    g_assert_true(!r.count && r.reused);
    r = run("opt-out", folder, key, FALSE, FALSE, name, 0);
    g_assert_cmpuint(r.count, ==, 1);
    r = run("rebuild", folder, key, FALSE, TRUE, name, 0);
    g_assert_true(!r.reused && r.indexed == nfiles && r.count == 1);
}

static void cancellation(void)
{
    // Switch jobs with delivered and still-queued partial results.
    reader_request(reader, folder, "part-", FALSE, TRUE);
    Batch *first = take();
    g_assert_true(!first->last && first->count == PAGE_ROWS);
    batch_free(first);
    Result r = run("replace", folder, "part-099999", FALSE, TRUE, "Part-099999.dat", 0);
    g_assert_true(r.reused && r.count == 1);

    // Only one page was consumed. With a four-page queue the listing cannot
    // have settled. Change a name and replace that generation without draining.
    reader_request(reader, folder, "", FALSE, TRUE);
    first = take();
    g_assert_true(!first->last && first->count == PAGE_ROWS);
    batch_free(first);
    g_assert_cmpint(rename("Names100000/Part-099999.dat", "Names100000/changed"), ==, 0);
    g_assert_true(reader_changed(reader));
    r = run("mid-scan", folder, "changed", FALSE, TRUE, "changed", 0);
    g_assert_true(!r.reused && r.indexed == nfiles && r.count == 1);

    g_assert_cmpint(mkdir("Slow", 0700), ==, 0);
    make_file(AT_FDCWD, "Slow/stale");
    reader_request(reader, "Slow", "", FALSE, TRUE);
    gint64 until = g_get_monotonic_time() + 5 * G_TIME_SPAN_SECOND;
    while (!g_atomic_int_get(&test_delay)) {
        g_assert_cmpint(g_get_monotonic_time(), <, until);
        g_usleep(1000);
    }
    g_assert_null(reader_take(reader));
    r = run(NULL, "Missing", "", FALSE, FALSE, NULL, ENOENT);
    g_assert_cmpint(g_get_monotonic_time(), <, until);
    g_assert_false(r.count);
    g_assert_null(reader_take(reader));
    g_print("PASS queued stale replacement, delayed worker cancellation and missing path\n");
}

static void updates(void)
{
    g_assert_cmpint(mkdir("Branch", 0700), ==, 0);
    g_assert_cmpint(mkdir("Branch/Leaf", 0700), ==, 0);
    const char *path = "Branch/Leaf";
    make_file(AT_FDCWD, "Branch/Leaf/first.txt");
    Result r = run(NULL, path, "first", FALSE, TRUE, "first.txt", 0);
    g_assert_true(r.count == 1 && r.indexed == 1);
    g_assert_cmpint(rename("Branch/Leaf/first.txt", "Branch/Leaf/new.txt"), ==, 0);
    g_assert_true(reader_changed(reader));
    r = run(NULL, path, "first", FALSE, TRUE, NULL, 0);
    g_assert_true(!r.count && !r.reused && r.indexed == 1);
    r = run(NULL, path, "new", FALSE, TRUE, "new.txt", 0);
    g_assert_true(r.count == 1 && r.reused);
    g_assert_cmpint(chmod("Branch/Leaf", 0400), ==, 0);
    g_assert_true(reader_changed(reader));
    run(NULL, path, "", FALSE, TRUE, NULL, EACCES);
    g_assert_cmpint(chmod("Branch/Leaf", 0700), ==, 0);
    r = run(NULL, path, "", FALSE, TRUE, "new.txt", 0);
    g_assert_true(!r.reused && r.count == 1);
    g_assert_cmpint(chmod("Branch", 0000), ==, 0);
    g_assert_true(reader_changed(reader));
    run(NULL, path, "new", FALSE, TRUE, NULL, EACCES);
    g_assert_cmpint(chmod("Branch", 0700), ==, 0);
    r = run(NULL, path, "", FALSE, TRUE, "new.txt", 0);
    g_assert_true(r.count == 1 && !r.reused);
    g_assert_cmpint(rename("Branch", "Gone"), ==, 0);
    g_assert_true(reader_changed(reader));
    run(NULL, path, "", FALSE, TRUE, NULL, ENOENT);
    g_assert_cmpint(symlink("Gone", "Branch"), ==, 0);
    run(NULL, path, "", FALSE, TRUE, NULL, ENOTDIR);
    g_print("PASS rename, search permission loss, ancestor denial, moved ancestor and symlink refusal\n");
}

static void limits(void)
{
    // Overflow the name cap by one. An incomplete index must never be reused.
    make_file(AT_FDCWD, "Names100000/extra");
    nfiles++;
    Result r = run("name-limit", folder, "extra", FALSE, TRUE, "extra", 0);
    g_assert_true(!r.indexed && !r.reused && r.count == 1);
    g_assert_cmpint(mkdir("Wide", 0700), ==, 0);
    int fd = open("Wide", O_RDONLY | O_DIRECTORY | O_NOFOLLOW);
    g_assert_cmpint(fd, >=, 0);
    for (unsigned i = 0; i < 18000; i++) {
        char name[256];
        g_snprintf(name, sizeof name, ".%0240u", i);
        make_file(fd, name);
    }
    make_file(fd, "visible");
    close(fd);
    r = run(NULL, "Wide", "", FALSE, TRUE, "visible", 0);
    g_assert_true(!r.indexed && !r.bytes && !r.truncated && r.count == 1);
    r = run(NULL, "Wide", "visible", TRUE, TRUE, "visible", 0);
    g_assert_true(!r.reused && r.count == 1 && !r.indexed);
    g_print("PASS 100001 names and >8 MiB discard, hidden rows do not consume cap\n");
}

int main(void)
{
    char *cmdline = NULL;
    g_assert_true(g_file_get_contents("/proc/cmdline", &cmdline, NULL, NULL));
    g_assert_nonnull(strstr(cmdline, "concordnt.d11=1"));
    g_free(cmdline);
    g_assert_cmpint(getuid(), ==, 1208);
    const char *root = "/home/a04/d11-fixtures";
    g_assert_cmpint(mkdir(root, 0700), ==, 0);
    g_assert_cmpint(chdir(root), ==, 0);
    reader = reader_new(root);
    g_print("names phase hits indexed bytes reused wall_us cpu_us rss_kib\n");
    for (unsigned count = 100; count <= INDEX_NAMES; count *= 10) {
        populate(count);
        profile();
    }
    cancellation();
    updates();
    limits();
    reader_stop(reader);
    g_print("D11 reader passed\n");
    return 0;
}

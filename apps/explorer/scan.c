// SPDX-License-Identifier: MIT
#define _GNU_SOURCE
#include "scan.h"
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <string.h>
#include <unistd.h>

#ifdef EXPLORER_LAB
int test_delay;
#endif

struct Reader {
    GMutex lock;
    GCond wake;
    GQueue ready;
    GThread *thread;
    char *root, *next;
    guint64 generation;
    gboolean stopping;
};

void entry_free(gpointer data)
{
    Entry *e = data;
    g_free(e->name);
    g_free(e->label);
    g_free(e->modified);
    g_free(e->type);
    g_free(e->size);
    g_free(e->key);
    g_free(e);
}

void batch_free(Batch *b)
{
    for (unsigned i = 0; i < b->count; i++) entry_free(b->rows[i]);
    g_free(b);
}

static Entry *inspect(int fd, const char *name)
{
    Entry *e = g_new0(Entry, 1);
    e->name = g_strdup(name);
    gboolean clean = g_utf8_validate(name, -1, NULL);
    for (const char *c = name; clean && *c; c = g_utf8_next_char(c)) {
        gunichar u = g_utf8_get_char(c);
        if (g_unichar_iscntrl(u) || g_unichar_type(u) == G_UNICODE_FORMAT)
            clean = FALSE;
    }
    e->label = clean ? g_strdup(name) : g_strescape(name, NULL);
    e->key = g_utf8_casefold(e->label, -1);
    e->valid = fstatat(fd, name, &e->info, AT_SYMLINK_NOFOLLOW) == 0;
    mode_t mode = e->info.st_mode;
    e->navigable = clean && e->valid && S_ISDIR(mode);
    const char *kind = !e->valid ? "Unavailable" : !clean ? "Escaped name" :
        S_ISDIR(mode) ? "File folder" : S_ISLNK(mode) ? "Symbolic link" :
        !S_ISREG(mode) ? "Special item" : g_str_has_suffix(e->key, ".txt") ? "Text document" :
        g_str_has_suffix(e->key, ".png") ? "PNG image" :
        g_str_has_suffix(e->key, ".pdf") ? "PDF document" : "File";
    e->type = g_strdup(kind);
    e->size = e->valid && S_ISREG(mode) ?
        g_strdup_printf("%" G_GINT64_FORMAT " KB", (gint64)e->info.st_size / 1024 +
                        (e->info.st_size % 1024 != 0)) : g_strdup("");
    GDateTime *dt = e->valid ? g_date_time_new_from_unix_local(e->info.st_mtime) : NULL;
    e->modified = dt ? g_date_time_format(dt, "%d/%m/%Y %H:%M") : g_strdup("");
    if (dt) g_date_time_unref(dt);
    return e;
}

static DIR *walk(int root, const char *path)
{
    const int flags = O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC;
    int fd = openat(root, ".", flags);
    if (fd < 0) return NULL;
    if (*path) {
        char **parts = g_strsplit(path, "/", MAX_DEPTH + 1);
        for (int i = 0; parts[i]; i++) {
            int next = -1;
            if (i >= MAX_DEPTH || !*parts[i] || !strcmp(parts[i], ".") ||
                !strcmp(parts[i], "..")) errno = EINVAL;
            else next = openat(fd, parts[i], flags);
            int saved = errno;
            close(fd);
            fd = next;
            errno = saved;
            if (fd < 0) break;
        }
        int saved = errno;
        g_strfreev(parts);
        errno = saved;
    }
    if (fd < 0) return NULL;
    DIR *dir = fdopendir(fd);
    if (!dir) {
        int saved = errno;
        close(fd);
        errno = saved;
    }
    return dir;
}

static gboolean publish(Reader *r, guint64 generation, Batch *batch)
{
    g_mutex_lock(&r->lock);
    while (generation == r->generation && r->ready.length >= 4)
        g_cond_wait(&r->wake, &r->lock);
    gboolean current = generation == r->generation;
    if (current) g_queue_push_tail(&r->ready, batch);
    g_mutex_unlock(&r->lock);
    if (!current) batch_free(batch);
    return current;
}

static void enumerate(Reader *r, guint64 generation, DIR *dir, int error)
{
    Batch *page = g_new0(Batch, 1);
    unsigned total = 0;
    page->error = error;
    while (dir) {
        g_mutex_lock(&r->lock);
        gboolean stale = generation != r->generation;
        g_mutex_unlock(&r->lock);
        if (stale) break;
        errno = 0;
        struct dirent *d = readdir(dir);
        if (!d) {
            page->error = errno;
            break;
        }
        if (!strcmp(d->d_name, ".") || !strcmp(d->d_name, "..")) continue;
        if (total == MAX_ROWS) {
            page->truncated = TRUE;
            break;
        }
        page->rows[page->count++] = inspect(dirfd(dir), d->d_name);
        total++;
        if (page->count == PAGE_ROWS) {
            if (!publish(r, generation, page)) return;
            page = g_new0(Batch, 1);
        }
    }
    page->last = TRUE;
    publish(r, generation, page);
}

static gpointer worker(gpointer data)
{
    Reader *r = data;
    int root = -1;
    g_mutex_lock(&r->lock);
    for (;;) {
        while (!r->next && !r->stopping) g_cond_wait(&r->wake, &r->lock);
        if (r->stopping) break;
        char *path = g_steal_pointer(&r->next);
        guint64 generation = r->generation;
        g_mutex_unlock(&r->lock);

        if (root < 0)
            root = open(r->root, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
        DIR *dir = root < 0 ? NULL : walk(root, path);
        int error = dir ? 0 : errno;
#ifdef EXPLORER_LAB
        // A cancellable delay in the test executable only.
        if (!strcmp(path, "Slow")) {
            g_atomic_int_set(&test_delay, TRUE);
            gint64 until = g_get_monotonic_time() + 35 * G_TIME_SPAN_SECOND;
            g_mutex_lock(&r->lock);
            while (generation == r->generation && g_cond_wait_until(&r->wake, &r->lock, until)) {}
            g_mutex_unlock(&r->lock);
        }
#endif
        enumerate(r, generation, dir, error);
        if (dir) closedir(dir);
        g_free(path);
        g_mutex_lock(&r->lock);
    }
    g_mutex_unlock(&r->lock);
    if (root >= 0) close(root);
    return NULL;
}

Reader *reader_new(const char *root)
{
    Reader *r = g_new0(Reader, 1);
    r->root = g_strdup(root);
    g_mutex_init(&r->lock);
    g_cond_init(&r->wake);
    r->thread = g_thread_new("directory", worker, r);
    return r;
}

// A navigation replaces the one waiting job and discards any undelivered pages.
// A NULL path cancels a hidden pane without submitting work.
void reader_request(Reader *r, const char *path)
{
    g_mutex_lock(&r->lock);
    r->generation++;
    g_free(r->next);
    r->next = g_strdup(path);
    while (!g_queue_is_empty(&r->ready)) batch_free(g_queue_pop_head(&r->ready));
    g_cond_signal(&r->wake);
    g_mutex_unlock(&r->lock);
}

Batch *reader_take(Reader *r)
{
    g_mutex_lock(&r->lock);
    Batch *page = g_queue_pop_head(&r->ready);
    if (page) g_cond_signal(&r->wake);
    g_mutex_unlock(&r->lock);
    return page;
}

void reader_stop(Reader *r)
{
    reader_request(r, NULL);
    g_mutex_lock(&r->lock);
    r->stopping = TRUE;
    g_cond_signal(&r->wake);
    g_mutex_unlock(&r->lock);
    g_thread_join(r->thread);
    g_mutex_clear(&r->lock);
    g_cond_clear(&r->wake);
    g_free(r->root);
    g_free(r);
}

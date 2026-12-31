// SPDX-License-Identifier: MIT
#define _GNU_SOURCE
#include "scan.h"
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <string.h>
#include <unistd.h>
#include <poll.h>
#include <sys/inotify.h>

#ifdef EXPLORER_LAB
int test_delay;
#endif

struct Reader {
    GMutex lock;
    GCond wake;
    GQueue ready;
    GThread *thread;
    char *root, *next, *query;
    guint64 generation, reset;
    int watch;
    gboolean hidden, index_names, pending, stopping;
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

static gboolean clean_name(const char *name)
{
    gboolean clean = g_utf8_validate(name, -1, NULL);
    for (const char *c = name; clean && *c; c = g_utf8_next_char(c)) {
        gunichar u = g_utf8_get_char(c);
        if (g_unichar_iscntrl(u) || g_unichar_type(u) == G_UNICODE_FORMAT)
            clean = FALSE;
    }
    return clean;
}

static char *name_key(const char *name)
{
    if (clean_name(name)) return g_utf8_casefold(name, -1);
    char *escaped = g_strescape(name, NULL);
    char *folded = g_utf8_casefold(escaped, -1);
    g_free(escaped);
    return folded;
}

static Entry *inspect(int fd, const char *name)
{
    Entry *e = g_new0(Entry, 1);
    e->name = g_strdup(name);
    gboolean clean = clean_name(name);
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

// Keep watches on the actual opened directories. A renamed ancestor or changed
// permissions can invalidate a path even when the leaf inode hasn't changed.
static void subscribe(int *watch, int fd, gboolean leaf)
{
    if (*watch < 0) return;
    char proc[64];
    g_snprintf(proc, sizeof proc, "/proc/self/fd/%d", fd);
    // Monitor removal and replacement before opening the next component, too.
    // Otherwise a rename between openat and subscribing to the child can be missed.
    uint32_t mask = IN_ONLYDIR | IN_MOVE_SELF | IN_DELETE_SELF | IN_ATTRIB | IN_DELETE | IN_MOVE;
    if (leaf) mask |= IN_CREATE | IN_MODIFY | IN_CLOSE_WRITE;
    if (inotify_add_watch(*watch, proc, mask) < 0) {
        close(*watch);
        *watch = -1;
    }
}

static gboolean dirty(int fd)
{
    struct pollfd p = { .fd = fd, .events = POLLIN };
    return fd >= 0 && poll(&p, 1, 0) != 0;
}

static DIR *walk(const char *root, const char *path, int *watch)
{
    const int flags = O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC;
    int fd = open(root, flags);
    if (fd < 0) return NULL;
    if (*path) {
        char **parts = g_strsplit(path, "/", MAX_DEPTH + 1);
        for (int i = 0; parts[i]; i++) {
            subscribe(watch, fd, FALSE);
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
    subscribe(watch, fd, TRUE);
    if (faccessat(fd, ".", X_OK, AT_EACCESS) < 0) {
        int saved = errno;
        close(fd);
        errno = saved;
        return NULL;
    }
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

// A worker owns a single optional name table. Each record is two NUL-terminated
// byte strings (literal basename, folded display key). No cached stat or content.
typedef struct {
    char *path, *data;
    unsigned count, used;
    int watch;
    guint64 reset;
    dev_t dev;
    ino_t ino;
} Index;

static void drop_index(Index *idx)
{
    if (idx->watch >= 0) close(idx->watch);
    g_free(idx->data);
    g_free(idx->path);
    *idx = (Index){ .watch = -1 };
}

static gboolean prepare(Index *idx, const char *path, guint64 reset, int fd, int watch)
{
    struct stat info;
    if (watch < 0 || fstat(fd, &info) < 0) {
        drop_index(idx);
        return FALSE;
    }
    if (idx->data && idx->reset == reset && !strcmp(idx->path, path) &&
        idx->dev == info.st_dev && idx->ino == info.st_ino && !dirty(idx->watch))
        return TRUE;
    drop_index(idx);
    idx->data = g_try_malloc(INDEX_BYTES);
    if (idx->data) {
        idx->path = g_strdup(path);
        idx->reset = reset;
        idx->dev = info.st_dev;
        idx->ino = info.st_ino;
    }
    return FALSE;
}

static void append(Index *idx, const char *name, const char *key)
{
    size_t n = strlen(name) + 1, k = strlen(key) + 1;
    if (idx->count == INDEX_NAMES || n + k > INDEX_BYTES - idx->used) {
        // A prefix could turn a real match into a false negative. Discard it.
        drop_index(idx);
        return;
    }
    memcpy(idx->data + idx->used, name, n);
    memcpy(idx->data + idx->used + n, key, k);
    idx->used += n + k;
    idx->count++;
}

typedef struct {
    guint64 generation;
    int fd;
    unsigned hits;
    Batch *page;
} Listing;

static gboolean offer(Reader *r, Listing *list, const char *name)
{
    if (list->hits == MAX_ROWS) {
        list->page->truncated = TRUE;
        return TRUE;
    }
    Batch *page = list->page;
    page->rows[page->count++] = inspect(list->fd, name);
    list->hits++;
    if (page->count < PAGE_ROWS) return TRUE;
    list->page = NULL;
    if (!publish(r, list->generation, page)) return FALSE;
    list->page = g_new0(Batch, 1);
    return TRUE;
}

static gboolean current(Reader *r, guint64 generation)
{
    g_mutex_lock(&r->lock);
    gboolean valid = generation == r->generation;
    g_mutex_unlock(&r->lock);
    return valid;
}

static void enumerate(Reader *r, guint64 generation, DIR *dir, const char *query,
                      gboolean hidden, Index *idx, gboolean reused, int watch)
{
    Listing list = { generation, dirfd(dir), 0, g_new0(Batch, 1) };
    GPtrArray *dots = g_ptr_array_new_with_free_func(g_free);
    unsigned seen = 0;
    const char *cursor = idx->data;
    gboolean complete = !*query;
    while (TRUE) {
        if (!current(r, generation)) goto cancelled;
        const char *name, *key = NULL;
        if (reused) {
            if (seen == idx->count) break;
            name = cursor;
            key = name + strlen(name) + 1;
            cursor = key + strlen(key) + 1;
        } else {
            errno = 0;
            struct dirent *d = readdir(dir);
            if (!d) {
                list.page->error = errno;
                break;
            }
            name = d->d_name;
            if (!strcmp(name, ".") || !strcmp(name, "..")) continue;
        }
        if (++seen > MAX_ROWS) complete = FALSE;
        // Once truncated, only an unfinished index needs the rest of this scan.
        if (list.page->truncated && (reused || !idx->data)) break;
        char *temporary = NULL;
        if (!reused && (idx->data || *query)) key = temporary = name_key(name);
        if (!reused && idx->data) append(idx, name, key);
        gboolean match = !*query || strstr(key, query);
        g_free(temporary);
        if (!hidden && name[0] == '.') {
            // Let a complete small view toggle hidden items synchronously. For
            // larger views no hidden row may consume a visible result slot.
            if (complete) g_ptr_array_add(dots, g_strdup(name));
        } else if (match && !offer(r, &list, name)) goto cancelled;
    }
    if (complete && !list.page->error) {
        for (unsigned i = 0; i < dots->len; i++) {
            if (!current(r, generation) || !offer(r, &list, dots->pdata[i])) goto cancelled;
        }
    }
    if (list.page->error || dirty(watch)) drop_index(idx);
    if (idx->data && !reused) {
        idx->watch = fcntl(watch, F_DUPFD_CLOEXEC, 0);
        if (idx->watch < 0) drop_index(idx);
    }
    list.page->complete = complete && !list.page->error;
    list.page->last = TRUE;
    list.page->reused = reused;
    list.page->indexed = idx->count;
    list.page->bytes = idx->used;
    g_ptr_array_unref(dots);
    if (!publish(r, generation, list.page) && !reused) drop_index(idx);
    return;

cancelled:
    if (!reused) drop_index(idx);
    g_ptr_array_unref(dots);
    if (list.page) batch_free(list.page);
}

static gpointer worker(gpointer data)
{
    Reader *r = data;
    Index idx = { .watch = -1 };
    g_mutex_lock(&r->lock);
    for (;;) {
        while (!r->pending && !r->stopping) g_cond_wait(&r->wake, &r->lock);
        if (r->stopping) break;
        char *path = g_steal_pointer(&r->next);
        char *query = g_steal_pointer(&r->query);
        guint64 generation = r->generation, reset = r->reset;
        gboolean hidden = r->hidden, index_names = r->index_names;
        r->pending = FALSE;
        g_mutex_unlock(&r->lock);

        if (!index_names || idx.reset != reset || !path) drop_index(&idx);
        if (path) {
            int watch = inotify_init1(IN_CLOEXEC | IN_NONBLOCK);
            DIR *dir = walk(r->root, path, &watch);
            if (!dir) {
                int error = errno;
                drop_index(&idx);
                Batch *failure = g_new0(Batch, 1);
                failure->error = error;
                failure->last = TRUE;
                publish(r, generation, failure);
            } else {
                g_mutex_lock(&r->lock);
                if (generation == r->generation && watch >= 0) {
                    r->watch = fcntl(watch, F_DUPFD_CLOEXEC, 0);
                    if (r->watch < 0) {
                        close(watch);
                        watch = -1;
                    }
                }
                g_mutex_unlock(&r->lock);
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
                gboolean reused = index_names && prepare(&idx, path, reset, dirfd(dir), watch);
                enumerate(r, generation, dir, query, hidden, &idx, reused, watch);
                closedir(dir);
            }
            if (watch >= 0) close(watch);
        }
        g_free(path);
        g_free(query);
        g_mutex_lock(&r->lock);
    }
    g_mutex_unlock(&r->lock);
    drop_index(&idx);
    return NULL;
}

Reader *reader_new(const char *root)
{
    Reader *r = g_new0(Reader, 1);
    r->root = g_strdup(root);
    r->watch = -1;
    g_mutex_init(&r->lock);
    g_cond_init(&r->wake);
    r->thread = g_thread_new("directory", worker, r);
    return r;
}

// A navigation replaces the one waiting job and discards any undelivered pages.
// A NULL path cancels a hidden pane without submitting work.
void reader_request(Reader *r, const char *path, const char *query,
                    gboolean hidden, gboolean index_names)
{
    g_mutex_lock(&r->lock);
    r->generation++;
    if (!path || !index_names) r->reset++;
    if (r->watch >= 0) close(r->watch);
    r->watch = -1;
    r->hidden = hidden;
    r->index_names = index_names;
    r->pending = TRUE;
    g_free(r->query);
    r->query = g_strdup(query ? query : "");
    g_free(r->next);
    r->next = g_strdup(path);
    while (!g_queue_is_empty(&r->ready)) batch_free(g_queue_pop_head(&r->ready));
    g_cond_signal(&r->wake);
    g_mutex_unlock(&r->lock);
}

int reader_watch(Reader *r)
{
    g_mutex_lock(&r->lock);
    int fd = r->watch;
    g_mutex_unlock(&r->lock);
    return fd;
}

gboolean reader_changed(Reader *r)
{
    return dirty(reader_watch(r));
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
    reader_request(r, NULL, NULL, FALSE, FALSE);
    g_mutex_lock(&r->lock);
    r->stopping = TRUE;
    g_cond_signal(&r->wake);
    g_mutex_unlock(&r->lock);
    g_thread_join(r->thread);
    g_mutex_clear(&r->lock);
    g_cond_clear(&r->wake);
    g_free(r->query);
    g_free(r->root);
    g_free(r);
}

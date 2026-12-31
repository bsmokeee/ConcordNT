// SPDX-License-Identifier: MIT
#pragma once
#include <glib.h>
#include <sys/stat.h>

#define PAGE_ROWS 64
#define MAX_ROWS 4096
#define MAX_DEPTH 32
#define INDEX_NAMES 100000
#define INDEX_BYTES (8u * 1024 * 1024)

typedef struct {
    char *name, *label, *key, *modified, *type, *size;
    struct stat info;
    gboolean valid, navigable;
} Entry;

typedef struct {
    Entry *rows[PAGE_ROWS];
    unsigned count;
    gboolean last, truncated, complete, reused;
    unsigned indexed, bytes;
    int error;
} Batch;

typedef struct Reader Reader;

// One reader per pane. Paths are relative to a fixed, trusted startup root.
Reader *reader_new(const char *root);
// A NULL path cancels without starting new work. Query is already case-folded.
void reader_request(Reader *reader, const char *path, const char *query,
                    gboolean hidden, gboolean index_names);
// Single consumer. The readiness descriptor is borrowed until the next request.
// Never drain it. Any pending event invalidates the entire generation.
int reader_watch(Reader *reader);
gboolean reader_changed(Reader *reader);
Batch *reader_take(Reader *reader);
void reader_stop(Reader *reader);
void entry_free(gpointer data);
void batch_free(Batch *batch);
gboolean clean_name(const char *name);

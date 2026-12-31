// SPDX-License-Identifier: MIT
#pragma once
#include <glib.h>
#include <sys/stat.h>

#define PAGE_ROWS 64
#define MAX_ROWS 4096
#define MAX_DEPTH 32

typedef struct {
    char *name, *label, *key, *modified, *type, *size;
    struct stat info;
    gboolean valid, navigable;
} Entry;

typedef struct {
    Entry *rows[PAGE_ROWS];
    unsigned count;
    gboolean last, truncated;
    int error;
} Batch;

typedef struct Reader Reader;

// One reader per pane. Paths are relative to a fixed, trusted startup root.
Reader *reader_new(const char *root);
void reader_request(Reader *reader, const char *path);
Batch *reader_take(Reader *reader);
void reader_stop(Reader *reader);
void entry_free(gpointer data);
void batch_free(Batch *batch);

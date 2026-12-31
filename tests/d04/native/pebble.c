// SPDX-License-Identifier: MIT
// One original GTK application for the private D04 desktop.
#include <gtk/gtk.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static GtkWindow *window;
static GMainLoop *loop;
static const char *waiting = "ready";

#ifdef D04_NOTE
// The desktop can request two fixed edits. No file content crosses the channel.
static GtkTextBuffer *draft;
static gboolean contents_changed;

static void changed(GtkTextBuffer *buffer, gpointer data)
{
    (void)buffer;
    (void)data;
    contents_changed = TRUE;
}

static void check_note(const char *expected, int offset)
{
    GtkTextIter start, end, caret;
    gtk_text_buffer_get_bounds(draft, &start, &end);
    char *text = gtk_text_buffer_get_text(draft, &start, &end, TRUE);
    gtk_text_buffer_get_iter_at_mark(draft, &caret, gtk_text_buffer_get_insert(draft));
    if (strcmp(text, expected) || !gtk_text_buffer_get_modified(draft) ||
        gtk_text_buffer_get_has_selection(draft) || gtk_text_iter_get_line(&caret) != 1 ||
        gtk_text_iter_get_line_offset(&caret) != offset) exit(6);
    g_free(text);
}

static void edit_note(gboolean resume)
{
    GtkWidget *child = gtk_window_get_child(window);
    if (!gtk_widget_get_mapped(child)) exit(6);
    GtkTextBuffer *current = gtk_text_view_get_buffer(GTK_TEXT_VIEW(child));
    const char *before = "Review\nCafé draft ready\nFinish";
    if (!resume) {
        if (draft || gtk_text_buffer_get_char_count(current)) exit(6);
        draft = g_object_ref(current);
        gtk_text_buffer_insert_at_cursor(draft, before, -1);
        GtkTextIter caret;
        gtk_text_buffer_get_iter_at_line_offset(draft, &caret, 1, 10);
        gtk_text_buffer_place_cursor(draft, &caret);
        check_note(before, 10);
        g_signal_connect(draft, "changed", G_CALLBACK(changed), NULL);
        waiting = "edited";
    } else {
        if (current != draft || contents_changed) exit(6);
        check_note(before, 10);
        gtk_text_buffer_insert_at_cursor(draft, "!", -1);
        check_note("Review\nCafé draft! ready\nFinish", 11);
        if (!contents_changed) exit(6);
        waiting = "continued";
    }
}
#endif

static gboolean done(GtkWindow *self, gpointer data)
{
    (void)self;
    (void)data;
    g_main_loop_quit(loop);
    return FALSE;
}

static gboolean requested(const char *file)
{
    if (unlink(file) == 0) return TRUE;
    if (errno != ENOENT) exit(4);
    return FALSE;
}

static gboolean tick(gpointer data)
{
    (void)data;
    GtkWidget *widget = GTK_WIDGET(window);
    if (requested("close")) {
        gtk_window_close(window);
        return G_SOURCE_REMOVE;
    }
#ifdef D04_ACTIVATE
    static unsigned focus_ticks;
    if (focus_ticks) {
        gboolean active = gtk_widget_get_mapped(widget) && gtk_window_is_active(window) &&
                          gtk_widget_has_focus(gtk_window_get_child(window));
        if (!active && --focus_ticks) return G_SOURCE_CONTINUE;
        focus_ticks = 0;
        FILE *ack = fopen(active ? "active" : "inactive", "wx");
        if (!ack || fclose(ack)) exit(5);
        return G_SOURCE_CONTINUE;
    }
#endif
    if (waiting) {
        gboolean hidden = !strcmp(waiting, "hidden");
        if (hidden ? gtk_widget_get_mapped(widget) :
            (!gtk_widget_get_mapped(widget) || gtk_widget_get_width(widget) <= 0 ||
             gtk_widget_get_height(widget) <= 0))
            return G_SOURCE_CONTINUE;
        FILE *ack = fopen(waiting, "wx");
        if (!ack || fclose(ack)) exit(5);
        g_print("Pebble GTK %s\n", waiting);
        waiting = NULL;
#ifdef D04_ACTIVATE
    } else if (requested("activate")) {
        if (gtk_widget_get_mapped(widget)) gtk_window_present(window);
        focus_ticks = 20;
#endif
    } else if (requested("hide")) {
        gtk_widget_set_visible(widget, FALSE);
        waiting = "hidden";
    } else if (requested("restore")) {
        gtk_window_present(window);
        waiting = "visible";
#ifdef D04_NOTE
    } else if (requested("edit")) {
        edit_note(FALSE);
    } else if (requested("continue")) {
        edit_note(TRUE);
#endif
    }
    return G_SOURCE_CONTINUE;
}

int main(int argc, char **argv)
{
    if (argc != 3 || strcmp(argv[1], "--taskbar") || strlen(argv[2]) != 16 ||
        strspn(argv[2], "0123456789abcdef") != 16 || geteuid() != 1208 ||
        g_strcmp0(g_getenv("D04_NATIVE"), "isolated") ||
        g_strcmp0(g_getenv("DISPLAY"), ":77")) return 2;
    char *directory = g_strconcat("/home/a04/winelab/d03/runtime/Pebble-", argv[2], NULL);
    int rc = chdir(directory);
    g_free(directory);
    if (rc || !gtk_init_check()) return 3;

    loop = g_main_loop_new(NULL, FALSE);
    window = GTK_WINDOW(gtk_window_new());
    gtk_window_set_title(window, "Pebble");
    gtk_window_set_default_size(window, 320, 160);
#ifdef D04_NOTE
    GtkWidget *editor = gtk_text_view_new();
    GtkTextBuffer *initial = gtk_text_view_get_buffer(GTK_TEXT_VIEW(editor));
    if (gtk_text_buffer_get_char_count(initial) || gtk_text_buffer_get_modified(initial)) exit(6);
    gtk_window_set_child(window, editor);
    g_print("Pebble fresh blank buffer\n");
#else
    gtk_window_set_child(window, gtk_label_new("Pebble is ready."));
#endif
    g_signal_connect(window, "close-request", G_CALLBACK(done), NULL);
    gtk_window_present(window);
    g_timeout_add(100, tick, NULL);
    g_main_loop_run(loop);
    g_main_loop_unref(loop);
#ifdef D04_NOTE
    g_clear_object(&draft);
#endif
    return 0;
}

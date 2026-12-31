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
    } else if (requested("hide")) {
        gtk_widget_set_visible(widget, FALSE);
        waiting = "hidden";
    } else if (requested("restore")) {
        gtk_window_present(window);
        waiting = "visible";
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
    gtk_window_set_child(window, gtk_label_new("Pebble is ready."));
    g_signal_connect(window, "close-request", G_CALLBACK(done), NULL);
    gtk_window_present(window);
    g_timeout_add(100, tick, NULL);
    g_main_loop_run(loop);
    g_main_loop_unref(loop);
    return 0;
}

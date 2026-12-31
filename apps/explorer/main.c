// SPDX-License-Identifier: MIT
#include "ui.h"
#include <stdio.h>
#include <sys/resource.h>
#include "style.h"

App app;
static gboolean measure;

void mark(const char *event, Pane *p)
{
    if (!measure) return;
    struct rusage u;
    if (getrusage(RUSAGE_SELF, &u)) return;
    long cpu = (u.ru_utime.tv_sec + u.ru_stime.tv_sec) * 1000000L +
               u.ru_utime.tv_usec + u.ru_stime.tv_usec;
    g_print("%s us=%" G_GINT64_FORMAT " cpu_us=%ld rss_peak_kib=%ld rows=%u cells=%u\n",
            event, g_get_monotonic_time() - app.start, cpu, u.ru_maxrss,
            p ? g_list_model_get_n_items(G_LIST_MODEL(p->selection)) : 0, app.live_cells);
}

static void painted(GdkFrameClock *clock, gpointer data)
{
    (void)data;
    static gboolean first;
    if (!first) {
        mark("first-paint", app.active);
        first = TRUE;
    }
    if (app.live_cells && g_list_model_get_n_items(G_LIST_MODEL(app.active->selection))) {
        mark("first-list-paint", app.active);
        g_signal_handlers_disconnect_by_func(clock, painted, NULL);
    }
}

static gboolean closing(GtkWindow *window, gpointer data)
{
    (void)window; (void)data;
    g_main_loop_quit(app.loop);
    return TRUE;
}

#ifdef EXPLORER_LAB
#include "drive.h"
#endif

int main(int argc, char **argv)
{
    app.start = g_get_monotonic_time();
    measure = argc == 3 && !strcmp(argv[1], "--measure");
    if ((!measure && argc != 2) || !g_path_is_absolute(argv[argc - 1])) {
        g_printerr("Usage: explorer [--measure] ABSOLUTE_ROOT\n");
        return 2;
    }
    g_set_prgname("concord-explorer");
    g_set_application_name("Concord Explorer");
    gtk_init();
    GtkCssProvider *style = gtk_css_provider_new();
    gtk_css_provider_load_from_string(style, (const char *)stylesheet);
    gtk_style_context_add_provider_for_display(gdk_display_get_default(),
        GTK_STYLE_PROVIDER(style), GTK_STYLE_PROVIDER_PRIORITY_APPLICATION);
    g_object_unref(style);
    app.loop = g_main_loop_new(NULL, FALSE);
    build_window(argv[argc - 1]);
    g_signal_connect(app.window, "close-request", G_CALLBACK(closing), NULL);
    if (measure)
        g_signal_connect(gtk_widget_get_frame_clock(app.window), "after-paint", G_CALLBACK(painted), NULL);
#ifdef EXPLORER_LAB
    g_timeout_add(90, drive, NULL);
#endif
    g_main_loop_run(app.loop);
    if (app.dialog) gtk_window_destroy(GTK_WINDOW(app.dialog));
    if (app.popup) gtk_widget_unparent(app.popup);
    gtk_window_destroy(GTK_WINDOW(app.window));
    for (int i = 0; i < 2; i++) pane_free(&app.panes[i]);
    g_object_unref(app.actions);
    g_main_loop_unref(app.loop);
    mark("exit", NULL);
    return 0;
}

// SPDX-License-Identifier: MIT
// The lab links this media source in place of media.c, with the same sidebar.
#include <errno.h>

static gboolean inserted = TRUE;

void media_start(void) {}
void media_stop(void) {}
void media_list(void)
{
    media_row("Volume", "Offline", NULL, "Not mounted");
    media_row("Mount", "External", "/home/a04/browser-other", NULL);
    media_row("Mount", "Network", NULL, "Remote location unavailable");
    if (inserted) {
        media_row("Removable drive", "USB", NULL, "See volumes");
        media_row("Mount", "USB Ω", "/home/a04/browser/Media", NULL);
    }
}

static GtkWidget *find_label(GtkWidget *w, const char *text)
{
    if (GTK_IS_LABEL(w) && !strcmp(gtk_label_get_text(GTK_LABEL(w)), text))
        return w;
    for (GtkWidget *c = gtk_widget_get_first_child(w); c; c = gtk_widget_get_next_sibling(c)) {
        GtkWidget *found = find_label(c, text);
        if (found) return found;
    }
    return NULL;
}

static GtkWidget *route(const char *title, const char *path)
{
    GtkWidget *label = find_label(app.tree, title);
    g_assert_nonnull(label);
    GtkWidget *w = gtk_widget_get_ancestor(label, GTK_TYPE_BUTTON);
    g_assert_nonnull(w);
    g_assert_true(gtk_widget_get_focusable(w));
    g_assert_cmpstr(g_object_get_data(G_OBJECT(w), "path"), ==, path);
    g_assert_null(gtk_test_accessible_check_property(GTK_ACCESSIBLE(w),
                  GTK_ACCESSIBLE_PROPERTY_LABEL, title));
    return w;
}

static gboolean drive(gpointer unused)
{
    (void)unused;
    static int phase;
    Pane *p = app.active;
    if (p->timer) return G_SOURCE_CONTINUE;
    const char *path = tab(p)->path;
    if (g_getenv("D12_MIME")) {
        g_assert_cmpstr(path, ==, "browser/Work Ω");
        g_assert_cmpint(p->error, ==, 0);
        g_assert_cmpuint(g_list_model_get_n_items(G_LIST_MODEL(p->items)), ==, 2);
        g_print("PASS desktop entry opens Work Ω\n");
        g_main_loop_quit(app.loop);
        return G_SOURCE_REMOVE;
    }
    unsigned n;
    Entry *e = selected(p, &n);
    switch (phase) {
    case 0: {
        g_assert_cmpstr(path, ==, "");
        route("Downloads", "Work Ω");
        // D09 has an ordinary Pictures directory under This PC. Only the
        // out-of-scope XDG shortcut must be absent from Quick access.
        GtkWidget *row = gtk_widget_get_first_child(app.tree);
        while (row && !GTK_IS_SEPARATOR(row)) {
            g_assert_null(find_label(row, "Pictures"));
            row = gtk_widget_get_next_sibling(row);
        }
        g_assert_nonnull(row);
        route("Pictures", "Pictures");
        g_assert_nonnull(find_label(app.tree, "Volume · Offline — Not mounted"));
        g_assert_nonnull(find_label(app.tree, "Mount · External — Outside scope"));
        g_assert_nonnull(find_label(app.tree, "Mount · Network — Remote location unavailable"));
        g_assert_nonnull(find_label(app.tree, "Removable drive · USB — See volumes"));
        GtkWidget *mount = route("Mount · USB Ω", "Media");
        g_assert_true(gtk_widget_grab_focus(mount));
        g_print("KEY mount\n");
        break;
    }
    case 1:
        if (strcmp(path, "Media")) return G_SOURCE_CONTINUE;
        g_assert_cmpint(p->error, ==, 0);
        inserted = FALSE;
        desktop_drives();
        g_assert_null(find_label(app.tree, "Mount · USB Ω"));
        g_assert_null(find_label(app.tree, "Removable drive · USB — See volumes"));
        g_print("PASS places, keyboard mount and removal\n");
        break;
    case 2:
        if (strcmp(path, "Work Ω")) return G_SOURCE_CONTINUE;
        g_assert_cmpint(p->error, ==, 0);
        g_assert_cmpuint(n, ==, 0);
        g_print("PASS folder opened\n");
        break;
    case 3:
        if (!e) return G_SOURCE_CONTINUE;
        g_assert_cmpuint(n, ==, 1);
        g_assert_cmpstr(path, ==, "Work Ω");
        g_assert_cmpstr(e->name, ==, "File #1 Ω.txt");
        g_print("PASS exact selection\n");
        break;
    case 4:
        if (!app.dialog) return G_SOURCE_CONTINUE;
        g_assert_nonnull(e);
        g_assert_cmpstr(e->name, ==, "File #1 Ω.txt");
        g_assert_cmpstr(gtk_window_get_title(GTK_WINDOW(app.dialog)), ==, "Properties");
        g_print("KEY escape\n");
        break;
    case 5:
        if (app.dialog) return G_SOURCE_CONTINUE;
        g_print("PASS properties dismissed\n");
        break;
    case 6:
        if (strcmp(path, "Denied")) return G_SOURCE_CONTINUE;
        g_assert_cmpint(p->error, ==, EACCES);
        g_assert_cmpuint(g_list_model_get_n_items(G_LIST_MODEL(p->items)), ==, 0);
        g_assert_true(gtk_widget_get_visible(p->notice));
        g_assert_cmpstr(gtk_label_get_text(GTK_LABEL(p->notice)), ==, g_strerror(EACCES));
        g_print("PASS permission error visible\n");
        break;
    case 7:
        if (strcmp(path, "Media")) return G_SOURCE_CONTINUE;
        g_assert_cmpint(p->error, ==, 0);
        g_print("PASS usable after refusals\n");
        break;
    default:
        break;
    }
    if (phase < 8) phase++;
    return G_SOURCE_CONTINUE;
}

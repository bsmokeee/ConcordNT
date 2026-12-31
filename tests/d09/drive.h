// SPDX-License-Identifier: MIT
// Compiled only into the offline driver. Sway sends keys to the actual window.
#include <errno.h>
extern int test_delay;

static gboolean fits(GtkWidget *w)
{
    graphene_rect_t r;
    return gtk_widget_get_mapped(w) && gtk_widget_compute_bounds(w, app.window, &r)
        && r.size.width > 0 && r.size.height > 0 && r.origin.x >= -1 && r.origin.y >= -1
        && r.origin.x + r.size.width <= gtk_widget_get_width(app.window) + 1
        && r.origin.y + r.size.height <= gtk_widget_get_height(app.window) + 1;
}

static gboolean scaled(void)
{
    GdkSurface *surface = gtk_native_get_surface(GTK_NATIVE(app.window));
    const char *value = g_getenv("D09_SCALE");
    g_assert_nonnull(value);
    double expected = g_ascii_strtod(value, NULL);
    return gdk_surface_get_scale(surface) == expected &&
           gtk_widget_get_width(app.window) == (expected == 2 ? 960 : 1280) &&
           gtk_widget_get_height(app.window) == (expected == 2 ? 540 : 720);
}

static void accessible(Pane *p)
{
    g_assert_true(scaled());
    g_assert_true(fits(app.search) && fits(p->grid) && fits(p->status));
    g_assert_true(gtk_test_accessible_has_role(GTK_ACCESSIBLE(p->grid), GTK_ACCESSIBLE_ROLE_TREE_GRID));
    g_assert_null(gtk_test_accessible_check_property(GTK_ACCESSIBLE(p->grid),
                  GTK_ACCESSIBLE_PROPERTY_LABEL, "Folder contents"));
    g_assert_null(gtk_test_accessible_check_property(GTK_ACCESSIBLE(app.search),
                  GTK_ACCESSIBLE_PROPERTY_LABEL, "Search current folder"));
    double scale = gdk_surface_get_scale(gtk_native_get_surface(GTK_NATIVE(app.window)));
    g_print("A11Y grid and search labels, grid role and bounds OK, scale=%.2f window=%dx%d\n",
            scale, gtk_widget_get_width(app.window), gtk_widget_get_height(app.window));
}

static gboolean drive(gpointer unused)
{
    (void)unused;
    static int stage;
    static unsigned beats;
    Pane *p = app.panes;
    const char *path = tab(p)->path;
    guint rows = g_list_model_get_n_items(G_LIST_MODEL(p->selection));
    switch (stage) {
    case 0:
        if (p->timer || !gtk_widget_get_width(p->grid) || !app.live_cells || !scaled()) break;
        accessible(p);
        g_assert_cmpuint(rows, ==, 11);
        g_print("KEY slow\n");
        stage++;
        break;
    case 1:
        if (strcmp(path, "Slow") || !g_atomic_int_get(&test_delay)) break;
        g_assert_true(p->timer && gtk_widget_get_visible(p->notice));
        if (++beats < 3) break;
        g_print("KEY new-tab\n");
        stage++;
        break;
    case 2:
        if (p->count != 2 || strcmp(path, "Documents") || p->timer) break;
        g_assert_cmpuint(p->current, ==, 1);
        g_assert_cmpuint(rows, ==, 4);
        g_assert_true(gtk_widget_get_mapped(app.tabs));
        g_print("KEY select\n");
        stage++;
        break;
    case 3: {
        unsigned n;
        Entry *e = selected(p, &n);
        if (!n) break;
        g_assert_cmpuint(n, ==, 1);
        g_assert_cmpstr(e->name, ==, "Projects");
        GtkWidget *focus = gtk_window_get_focus(GTK_WINDOW(app.window));
        g_assert_true(focus && (focus == p->grid || gtk_widget_is_ancestor(focus, p->grid)));
        g_print("KEY enter\n");
        stage++;
        break;
    }
    case 4:
        if (strcmp(path, "Documents/Projects") || p->timer) break;
        g_assert_cmpuint(rows, ==, 1);
        g_print("KEY up\n");
        stage++;
        break;
    case 5:
        if (strcmp(path, "Documents") || p->timer) break;
        g_assert_nonnull(selected(p, NULL));
        g_assert_cmpstr(selected(p, NULL)->name, ==, "Projects");
        g_print("KEY menu\n");
        stage = 50;
        break;
    case 50:
        if (!app.popup || !gtk_widget_get_mapped(app.popup)) break;
        g_print("KEY dismiss\n");
        stage++;
        break;
    case 51:
        if (gtk_widget_get_mapped(app.popup)) break;
        g_assert_nonnull(selected(p, NULL));
        g_assert_cmpstr(selected(p, NULL)->name, ==, "Projects");
        g_print("KEY properties\n");
        stage = 6;
        break;
    case 6:
        if (!app.dialog || !gtk_widget_get_mapped(app.dialog)) break;
        g_assert_true(gtk_window_get_modal(GTK_WINDOW(app.dialog)));
        g_print("KEY escape\n");
        stage++;
        break;
    case 7:
        if (app.dialog) break;
        g_print("KEY switch\n");
        stage++;
        break;
    case 8:
        if (p->current != 0 || strcmp(path, "Slow")) break;
        g_assert_cmpuint(p->count, ==, 2);
        invoke(CLOSE_TAB);
        g_assert_cmpuint(p->count, ==, 1);
        g_assert_cmpstr(tab(p)->path, ==, "Documents");
        stage++;
        break;
    case 9:
        if (p->timer) break;
        gtk_editable_set_text(GTK_EDITABLE(app.search), "report");
        g_assert_cmpuint(g_list_model_get_n_items(G_LIST_MODEL(p->selection)), ==, 1);
        gtk_editable_set_text(GTK_EDITABLE(app.search), "");
        invoke(HIDDEN);
        g_assert_cmpuint(g_list_model_get_n_items(G_LIST_MODEL(p->selection)), ==, 5);
        invoke(HIDDEN);
        invoke(SELECT_ALL);
        invoke(INVERT);
        g_assert_null(selected(p, NULL));
        invoke(SPLIT);
        stage++;
        break;
    case 10:
        if (app.panes[1].timer || !gtk_widget_get_width(app.panes[1].grid)) break;
        g_assert_true(fits(p->grid) && fits(app.panes[1].grid));
        invoke(OTHER);
        g_assert_true(app.active == &app.panes[1]);
        g_assert_cmpstr(tab(app.active)->path, ==, "");
        invoke(SPLIT);
        g_assert_true(!app.split && app.active == p);
        go(p, "Link");
        stage++;
        break;
    case 11:
        if (p->timer) break;
        g_assert_true(p->error != 0 && rows == 0 && gtk_widget_get_visible(p->notice));
        go(p, "Documents/../Large");
        stage = 60;
        break;
    case 60:
        if (p->timer) break;
        g_assert_cmpint(p->error, ==, EINVAL);
        g_assert_cmpuint(rows, ==, 0);
        go(p, "Missing");
        stage = 11;
        stage++;
        break;
    case 12:
        if (p->timer) break;
        g_assert_cmpint(p->error, ==, ENOENT);
        g_print("ERROR visible, root-relative symlink refused\n");
        go(p, "Large");
        beats = 0;
        stage++;
        break;
    case 13:
        if (p->timer) {
            if (rows && rows < MAX_ROWS) beats++;
            break;
        }
        g_assert_true(beats && p->truncated && rows == MAX_ROWS);
        g_assert_cmpuint(app.live_cells, >, 0);
        g_assert_cmpuint(app.live_cells, <, MAX_ROWS * 4);
        g_print("PROGRESS partial=%u rows=%u live-cells=%u\n", beats, rows, app.live_cells);
        invoke(CONTRAST);
        invoke(DETAILS);
        stage++;
        break;
    case 14:
        if (!gtk_widget_get_width(app.details)) break;
        accessible(p);
        g_assert_true(fits(app.details) && gtk_widget_has_css_class(app.window, "contrast"));
        g_print("D09 UI checks passed\n");
        invoke(QUIT);
        return G_SOURCE_REMOVE;
    }
    return G_SOURCE_CONTINUE;
}

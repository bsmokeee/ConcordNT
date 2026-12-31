// SPDX-License-Identifier: MIT
// Private guest driver. Only the outer fixture script changes synthetic files.
#include <errno.h>
#include <stdio.h>

static GtkWidget *control(GtkWidget *w, GType type, const char *label)
{
    if (g_type_is_a(G_OBJECT_TYPE(w), type)) {
        const char *s = GTK_IS_CHECK_BUTTON(w) ? gtk_check_button_get_label(GTK_CHECK_BUTTON(w))
                                             : gtk_button_get_label(GTK_BUTTON(w));
        if (g_strcmp0(s, label) == 0) return w;
    }
    for (GtkWidget *c = gtk_widget_get_first_child(w); c; c = gtk_widget_get_next_sibling(c)) {
        GtkWidget *found = control(c, type, label);
        if (found) return found;
    }
    return NULL;
}

static void toggle_index(gboolean on)
{
    GtkWidget *view = control(app.window, GTK_TYPE_TOGGLE_BUTTON, "View");
    g_assert_nonnull(view);
    gtk_toggle_button_set_active(GTK_TOGGLE_BUTTON(view), TRUE);
    GtkWidget *check = control(app.ribbon, GTK_TYPE_CHECK_BUTTON, "Index names");
    g_assert_nonnull(check);
    gtk_check_button_set_active(GTK_CHECK_BUTTON(check), on);
    g_assert_cmpint(app.index_names, ==, on);
}

static Entry *item(Pane *p, unsigned i)
{
    GObject *obj = g_list_model_get_item(G_LIST_MODEL(p->selection), i);
    g_assert_nonnull(obj);
    Entry *entry = g_object_get_data(obj, "entry");
    g_object_unref(obj);
    return entry;
}

static gboolean drive(gpointer unused)
{
    (void)unused;
    static unsigned stage;
    static char wanted[32];
    Pane *p = app.active;
    unsigned n = g_list_model_get_n_items(G_LIST_MODEL(p->selection));
    if (p->timer) return G_SOURCE_CONTINUE;
    switch (stage) {
    case 0:
        g_assert_false(app.index_names);
        g_assert_cmpint(p->error, ==, 0);
        go(p, "Names10000");
        break;
    case 1: {
        g_assert_true(p->truncated && n == MAX_ROWS && !p->indexed);
        gboolean shown[10000] = {0};
        for (unsigned i = 0; i < n; i++) {
            unsigned id;
            g_assert_cmpint(sscanf(item(p, i)->name, "Part-%u", &id), ==, 1);
            g_assert_cmpuint(id, <, G_N_ELEMENTS(shown));
            shown[id] = TRUE;
        }
        unsigned missing = 0;
        while (missing < G_N_ELEMENTS(shown) && shown[missing]) ++missing;
        g_assert_cmpuint(missing, <, G_N_ELEMENTS(shown));
        g_snprintf(wanted, sizeof wanted, "Part-%06u.dat", missing);
        gtk_editable_set_text(GTK_EDITABLE(app.search), wanted);
        break;
    }
    case 2:
        g_assert_true(n == 1 && !p->indexed && !p->truncated);
        g_assert_cmpstr(item(p, 0)->name, ==, wanted);
        toggle_index(TRUE);
        break;
    case 3:
        g_assert_true(n == 1 && p->indexed == 10000 && p->monitor);
        g_assert_cmpstr(item(p, 0)->name, ==, wanted);
        g_print("PASS UI beyond display cap, case folding and index opt-in\n");
        gtk_editable_set_text(GTK_EDITABLE(app.search), "new-item");
        break;
    case 4:
        g_assert_true(!n && p->monitor && p->indexed == 10000);
        g_print("CHANGE create\n");
        break;
    case 5:
        if (!n) return G_SOURCE_CONTINUE;
        g_assert_true(n == 1 && p->indexed == 10001);
        g_assert_cmpstr(item(p, 0)->name, ==, "new-item");
        g_assert_cmpint(item(p, 0)->info.st_size, ==, 3);
        g_print("CHANGE append\n");
        break;
    case 6:
        if (!n || item(p, 0)->info.st_size == 3) return G_SOURCE_CONTINUE;
        g_assert_cmpint(item(p, 0)->info.st_size, ==, 6);
        g_print("CHANGE rename\n");
        break;
    case 7:
        if (n) return G_SOURCE_CONTINUE;
        g_assert_true(p->monitor && p->indexed == 10001);
        gtk_editable_set_text(GTK_EDITABLE(app.search), "renamed");
        break;
    case 8:
        g_assert_cmpuint(n, ==, 1);
        g_assert_cmpstr(item(p, 0)->name, ==, "renamed");
        g_print("CHANGE delete\n");
        break;
    case 9:
        if (n) return G_SOURCE_CONTINUE;
        g_assert_true(p->indexed == 10000 && p->monitor);
        g_print("PASS UI live creation, metadata, rename and deletion\n");
        gtk_editable_set_text(GTK_EDITABLE(app.search), wanted);
        break;
    case 10:
        g_assert_true(n == 1 && p->indexed == 10000);
        g_print("CHANGE deny\n");
        break;
    case 11:
        if (!p->error) return G_SOURCE_CONTINUE;
        g_assert_cmpint(p->error, ==, EACCES);
        g_assert_true(!n && !p->indexed && !p->monitor);
        g_assert_true(gtk_widget_get_visible(p->notice));
        g_print("CHANGE restore\n");
        break;
    case 12:
        if (p->error) return G_SOURCE_CONTINUE; // Explicit F5 from guest seat.
        g_assert_true(n == 1 && p->monitor && p->indexed == 10000);
        g_assert_cmpstr(item(p, 0)->name, ==, wanted);
        toggle_index(FALSE);
        break;
    case 13:
        g_assert_true(n == 1 && p->monitor && !p->indexed);
        g_assert_cmpstr(item(p, 0)->name, ==, wanted);
        g_print("PASS UI permission withdrawal, F5 recheck and opt-out\n");
        invoke(QUIT);
        return G_SOURCE_REMOVE;
    }
    stage++;
    return G_SOURCE_CONTINUE;
}

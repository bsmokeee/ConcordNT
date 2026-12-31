// SPDX-License-Identifier: MIT
// Test-only hook in the existing GTK Explorer. Keep the real scanner and sidebar.
static gboolean drive(gpointer unused)
{
    (void)unused;
    static unsigned tries;
    Pane *p = app.active;
    g_assert_cmpuint(++tries, <, 180);
    if (p->timer || !gtk_widget_get_mapped(app.window) || !app.live_cells)
        return G_SOURCE_CONTINUE;
    g_assert_cmpint(p->error, ==, 0);
    g_assert_true(p->complete);
    g_assert_cmpstr(tab(p)->path, ==, "");
    g_assert_true(gtk_widget_get_mapped(p->grid));
    g_assert_nonnull(gtk_window_get_focus(GTK_WINDOW(app.window)));
    GListModel *rows = G_LIST_MODEL(p->selection);
    gboolean marker = FALSE;
    for (guint i = 0; i < g_list_model_get_n_items(rows); ++i) {
        g_autoptr(GObject) obj = g_list_model_get_item(rows, i);
        Entry *e = g_object_get_data(obj, "entry");
        if (e->navigable && !strcmp(e->name, "Home marker")) marker = TRUE;
    }
    g_assert_true(marker);
    g_print("D04 mapped Explorer with Home marker and GTK focus\n");
    gtk_window_close(GTK_WINDOW(app.window));
    return G_SOURCE_REMOVE;
}

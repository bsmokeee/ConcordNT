// SPDX-License-Identifier: MIT
#include "ui.h"
#include <glib-unix.h>

static Entry *row(gpointer object)
{
    return g_object_get_data(G_OBJECT(object), "entry");
}

static Entry *at(Pane *p, guint index)
{
    GObject *item = g_list_model_get_item(G_LIST_MODEL(p->selection), index);
    if (!item) return NULL;
    Entry *e = row(item);
    g_object_unref(item);
    return e; // Borrowed until the backing store changes.
}

Entry *selected(Pane *p, unsigned *count)
{
    GtkBitset *set = gtk_selection_model_get_selection(GTK_SELECTION_MODEL(p->selection));
    unsigned n = gtk_bitset_get_size(set);
    Entry *e = n ? at(p, gtk_bitset_get_minimum(set)) : NULL;
    gtk_bitset_unref(set);
    if (count) *count = n;
    return e;
}

static gboolean matches(gpointer item, gpointer data)
{
    Entry *e = row(item);
    Pane *p = data;
    return (app.hidden || e->name[0] != '.') && (!p->query || strstr(e->key, p->query));
}

static int compare(gconstpointer a, gconstpointer b, gpointer data)
{
    Entry *x = row((gpointer)a), *y = row((gpointer)b);
    if (x->navigable != y->navigable) return x->navigable ? -1 : 1;
    switch (GPOINTER_TO_INT(data)) {
    case 1:
        if (x->info.st_mtime != y->info.st_mtime)
            return x->info.st_mtime < y->info.st_mtime ? -1 : 1;
        break;
    case 2: {
        int order = strcmp(x->type, y->type);
        if (order) return order;
        break;
    }
    case 3:
        if (x->info.st_size != y->info.st_size)
            return x->info.st_size < y->info.st_size ? -1 : 1;
        break;
    }
    int order = strcmp(x->key, y->key);
    return order ? order : strcmp(x->name, y->name);
}

static void context(GtkGestureClick *click, int times, double x, double y, gpointer data)
{
    (void)times;
    GtkWidget *w = gtk_event_controller_get_widget(GTK_EVENT_CONTROLLER(click));
    Pane *p = g_object_get_data(G_OBJECT(w), "pane");
    activate(p);
    if (data) {
        guint pos = gtk_list_item_get_position(data);
        if (pos == GTK_INVALID_LIST_POSITION) return;
        GtkSelectionModel *sel = GTK_SELECTION_MODEL(p->selection);
        if (!gtk_selection_model_is_selected(sel, pos))
            gtk_selection_model_select_item(sel, pos, TRUE);
    } else {
        gtk_selection_model_unselect_all(GTK_SELECTION_MODEL(p->selection));
    }
    gtk_gesture_set_state(GTK_GESTURE(click), GTK_EVENT_SEQUENCE_CLAIMED);
    popup(p, w, x, y, data != NULL);
}

static void context_target(GtkWidget *w, Pane *p, GtkListItem *item)
{
    GtkGesture *click = gtk_gesture_click_new();
    gtk_gesture_single_set_button(GTK_GESTURE_SINGLE(click), GDK_BUTTON_SECONDARY);
    g_object_set_data(G_OBJECT(w), "pane", p);
    g_signal_connect(click, "pressed", G_CALLBACK(context), item);
    gtk_widget_add_controller(w, GTK_EVENT_CONTROLLER(click));
}

static void setup(GtkSignalListItemFactory *factory, GtkListItem *item, gpointer data)
{
    GtkWidget *cell = box(GTK_ORIENTATION_HORIZONTAL, 6);
    if (!data) add(cell, icon("file", 16));
    GtkWidget *name = label("");
    gtk_widget_set_hexpand(name, TRUE);
    if (GPOINTER_TO_INT(data) == 3) gtk_label_set_xalign(GTK_LABEL(name), 1);
    add(cell, name);
    context_target(cell, g_object_get_data(G_OBJECT(factory), "pane"), item);
    gtk_list_item_set_child(item, cell);
    app.live_cells++;
}

static void teardown(GtkSignalListItemFactory *factory, GtkListItem *item, gpointer data)
{
    (void)factory; (void)item; (void)data;
    app.live_cells--;
}

static void bind_cell(GtkSignalListItemFactory *factory, GtkListItem *item, gpointer data)
{
    (void)factory;
    Entry *e = row(gtk_list_item_get_item(item));
    GtkWidget *cell = gtk_list_item_get_child(item);
    const char *fields[] = {e->label, e->modified, e->type, e->size};
    const char *value = fields[GPOINTER_TO_INT(data)];
    if (!data) {
        GtkWidget *pic = gtk_widget_get_first_child(cell);
        g_object_set_data(G_OBJECT(pic), "kind", e->navigable ? "folder" :
                          S_ISLNK(e->info.st_mode) ? "link" : "file");
        gtk_widget_queue_draw(pic);
    }
    gtk_label_set_text(GTK_LABEL(gtk_widget_get_last_child(cell)), value);
    gtk_widget_set_tooltip_text(cell, value);
}

void select_status(Pane *p)
{
    unsigned n;
    Entry *e = selected(p, &n);
    unsigned shown = g_list_model_get_n_items(G_LIST_MODEL(p->selection));
    char text[180];
    const char *state = p->timer || p->error ? "" : !p->monitor ? "    |    Manual refresh (F5)" :
        !app.index_names ? "" : p->indexed ? "    |    Names indexed" : "    |    Live search";
    g_snprintf(text, sizeof text, "%u item%s%s    |    %u selected%s%s", shown,
               shown == 1 ? "" : "s", p->timer ? "    Loading…" : "", n,
               p->truncated ? "    |    First 4,096 matches only" : "", state);
    gtk_label_set_text(GTK_LABEL(p->status), text);
    const char *note = p->error ? g_strerror(p->error) : p->timer ? "Loading…" :
        shown ? "" : p->query && *p->query ? "No items match your search." : "This folder is empty.";
    gtk_label_set_text(GTK_LABEL(p->notice), note);
    gtk_widget_set_visible(p->notice, p->error || !shown);
    if (app.active != p) return;
    gtk_label_set_text(GTK_LABEL(app.detail_title), n == 1 ? e->label : leaf(tab(p)->path));
    char *description = n == 1 ? g_strdup_printf("%s\n%s\n%s", e->type, e->modified, e->size) :
        g_strdup(n ? text : "Select an item to see its details.");
    gtk_label_set_text(GTK_LABEL(app.detail_text), description);
    g_free(description);
    enable_commands();
}

static void changed(GtkSelectionModel *model, guint start, guint len, gpointer data)
{
    (void)model; (void)start; (void)len;
    select_status(data);
}

static void activated_row(GtkColumnView *grid, guint position, gpointer data)
{
    (void)grid;
    Pane *p = data;
    activate(p);
    gtk_selection_model_select_item(GTK_SELECTION_MODEL(p->selection), position, TRUE);
    invoke(OPEN);
}

static void focus_in(GtkEventControllerFocus *ctrl, gpointer data)
{
    (void)ctrl;
    activate(data);
}

static void stop_sources(Pane *p)
{
    desktop_finish(p, FALSE);
    if (p->monitor) g_source_remove(p->monitor);
    if (p->timer) g_source_remove(p->timer);
    p->monitor = p->timer = 0;
}

void pause_pane(Pane *p)
{
    stop_sources(p);
    reader_request(p->reader, NULL, NULL, FALSE, FALSE);
    p->complete = p->truncated = FALSE;
    p->indexed = 0;
    g_list_store_remove_all(p->items);
}

static gboolean restart(gpointer data)
{
    Pane *p = data;
    p->timer = 0;
    rescan(p);
    return G_SOURCE_REMOVE;
}

// Treat a whole burst (including overflow or watch loss) as one invalidation.
// Withdraw old rows immediately, then let writes settle before resubscribing.
static void invalidate(Pane *p)
{
    pause_pane(p);
    p->timer = g_timeout_add(90, restart, p);
    if (p == app.active) refresh_tree();
    select_status(p);
}

static gboolean changed_folder(int fd, GIOCondition condition, gpointer data)
{
    (void)fd; (void)condition;
    invalidate(data);
    return G_SOURCE_REMOVE;
}

gboolean select_name(Pane *p, const char *name)
{
    GListModel *model = G_LIST_MODEL(p->selection);
    for (unsigned i = 0, n = g_list_model_get_n_items(model); i < n; ++i) {
        if (strcmp(at(p, i)->name, name)) continue;
        gtk_selection_model_select_item(GTK_SELECTION_MODEL(p->selection), i, TRUE);
        gtk_column_view_scroll_to(GTK_COLUMN_VIEW(p->grid), i, NULL, GTK_LIST_SCROLL_NONE, NULL);
        return gtk_selection_model_is_selected(GTK_SELECTION_MODEL(p->selection), i);
    }
    return FALSE;
}

static gboolean deliver(gpointer data)
{
    Pane *p = data;
    Batch *b = reader_take(p->reader);
    if (reader_changed(p->reader)) {
        if (b) batch_free(b);
        invalidate(p);
        return G_SOURCE_REMOVE;
    }
    if (!b) return G_SOURCE_CONTINUE;
    guint before = g_list_model_get_n_items(G_LIST_MODEL(p->items));
    gpointer objects[PAGE_ROWS];
    for (unsigned i = 0; i < b->count; i++) {
        objects[i] = gtk_string_object_new(b->rows[i]->label);
        g_object_set_data_full(objects[i], "entry", b->rows[i], entry_free);
    }
    g_list_store_splice(p->items, before, 0, objects, b->count);
    for (unsigned i = 0; i < b->count; i++) g_object_unref(objects[i]);
    if (!before && b->count) {
        mark("rows", p);
        GtkWidget *focus = gtk_window_get_focus(GTK_WINDOW(app.window));
        if (app.active == p && !app.dialog && (!focus || focus == p->grid ||
            gtk_widget_is_ancestor(focus, p->grid)) &&
            g_list_model_get_n_items(G_LIST_MODEL(p->selection)))
            gtk_column_view_scroll_to(GTK_COLUMN_VIEW(p->grid), 0, NULL,
                                      GTK_LIST_SCROLL_FOCUS, NULL);
    }
    gboolean done = b->last;
    if (done) {
        p->timer = 0;
        p->error = b->error;
        p->truncated = b->truncated;
        p->complete = b->complete;
        p->indexed = b->indexed;
        int fd = reader_watch(p->reader);
        if (p->error) g_list_store_remove_all(p->items);
        if (fd >= 0 && !p->error)
            p->monitor = g_unix_fd_add(fd, G_IO_IN | G_IO_HUP | G_IO_ERR | G_IO_NVAL,
                                       changed_folder, p);
        if (p->restore) {
            select_name(p, p->restore);
            g_clear_pointer(&p->restore, g_free);
        }
        if (p == app.active) refresh_tree();
    }
    g_free(b); // Ownership of every row moved into the store.
    select_status(p);
    if (done) {
        desktop_finish(p, TRUE);
        mark("settled", p);
    }
    return !done;
}

void rescan(Pane *p)
{
    stop_sources(p);
    p->error = 0;
    p->indexed = 0;
    p->complete = p->truncated = FALSE;
    reader_request(p->reader, tab(p)->path, p->query, app.hidden, app.index_names);
    p->timer = g_timeout_add(16, deliver, p);
    g_list_store_remove_all(p->items);
    gtk_adjustment_set_value(gtk_scrolled_window_get_vadjustment(GTK_SCROLLED_WINDOW(p->scroll)), 0);
    if (app.active == p && app.children) refresh_tree();
    select_status(p);
    mark("load", p);
}

void load(Pane *p)
{
    g_clear_pointer(&p->query, g_free);
    rescan(p);
    if (app.active == p) chrome();
}

void activate(Pane *p)
{
    if (app.active == p) return;
    desktop_finish(app.active, FALSE);
    app.active = p;
    chrome();
    select_status(p);
}

static void remember(GQueue *q, char *path)
{
    if (q->length == MAX_HISTORY) g_free(g_queue_pop_head(q));
    g_queue_push_tail(q, path);
}

void go(Pane *p, const char *path)
{
    Tab *t = tab(p);
    if (!strcmp(path, t->path)) return;
    char *next = g_strdup(path);
    g_clear_pointer(&p->restore, g_free);
    remember(&t->back, t->path);
    g_queue_clear_full(&t->forward, g_free);
    t->path = next;
    load(p);
    gtk_widget_grab_focus(p->grid);
}

void switch_tab(Pane *p, unsigned index)
{
    if (index >= p->count) return;
    g_clear_pointer(&p->restore, g_free);
    p->current = index;
    load(p);
    gtk_widget_grab_focus(p->grid);
}

static void free_tab(Tab *t)
{
    g_free(t->path);
    g_queue_clear_full(&t->back, g_free);
    g_queue_clear_full(&t->forward, g_free);
}

void history(Pane *p, Command cmd)
{
    Tab *t = tab(p);
    if (cmd == BACK || cmd == FORWARD) {
        GQueue *from = cmd == BACK ? &t->back : &t->forward;
        if (g_queue_is_empty(from)) return;
        remember(cmd == BACK ? &t->forward : &t->back, t->path);
        t->path = g_queue_pop_tail(from);
        switch_tab(p, p->current);
    } else if (cmd == CLOSE_TAB && p->count > 1) {
        free_tab(t);
        p->count--;
        memmove(t, t + 1, (p->count - p->current) * sizeof *t);
        p->tabs[p->count] = (Tab){0};
        switch_tab(p, MIN(p->current, p->count - 1));
    } else if ((cmd == NEW_TAB || cmd == FOLDER_TAB) && p->count < MAX_TABS) {
        Entry *e = selected(p, NULL);
        char *path = cmd == FOLDER_TAB && e && e->navigable ?
            g_build_filename(t->path, e->name, NULL) : g_strdup(t->path);
        p->tabs[p->count++].path = path;
        switch_tab(p, p->count - 1);
    }
}

void pane_init(Pane *p, const char *root, const char *name)
{
    p->count = 1;
    p->tabs[0].path = g_strdup("");
    p->reader = reader_new(root);
    p->box = box(GTK_ORIENTATION_VERTICAL, 0);
    p->caption = styled(label(""), "caption");
    add(p->box, p->caption);
    p->items = g_list_store_new(GTK_TYPE_STRING_OBJECT);
    p->filter = gtk_custom_filter_new(matches, p, NULL);
    GtkFilterListModel *filtered = gtk_filter_list_model_new(G_LIST_MODEL(p->items),
                                                            GTK_FILTER(p->filter));
    GtkSortListModel *sorted = gtk_sort_list_model_new(G_LIST_MODEL(filtered), NULL);
    p->selection = gtk_multi_selection_new(G_LIST_MODEL(sorted));
    p->grid = gtk_column_view_new(GTK_SELECTION_MODEL(p->selection));
    named(p->grid, name);
    context_target(p->grid, p, NULL);
    const char *titles[] = {"Name", "Date modified", "Type", "Size"};
    int widths[] = {220, 172, 150, 94};
    for (int i = 0; i < 4; i++) {
        GtkListItemFactory *factory = gtk_signal_list_item_factory_new();
        g_object_set_data(G_OBJECT(factory), "pane", p);
        g_signal_connect(factory, "setup", G_CALLBACK(setup), GINT_TO_POINTER(i));
        g_signal_connect(factory, "bind", G_CALLBACK(bind_cell), GINT_TO_POINTER(i));
        g_signal_connect(factory, "teardown", G_CALLBACK(teardown), NULL);
        GtkColumnViewColumn *col = gtk_column_view_column_new(titles[i], factory);
        p->cols[i] = col;
        GtkSorter *sorter = GTK_SORTER(gtk_custom_sorter_new(compare, GINT_TO_POINTER(i), NULL));
        gtk_column_view_column_set_sorter(col, sorter);
        g_object_unref(sorter);
        gtk_column_view_column_set_fixed_width(col, widths[i]);
        gtk_column_view_column_set_resizable(col, TRUE);
        gtk_column_view_column_set_expand(col, !i);
        gtk_column_view_append_column(GTK_COLUMN_VIEW(p->grid), col);
        g_object_unref(col);
    }
    gtk_sort_list_model_set_sorter(sorted, gtk_column_view_get_sorter(GTK_COLUMN_VIEW(p->grid)));
    gtk_column_view_sort_by_column(GTK_COLUMN_VIEW(p->grid), p->cols[0], GTK_SORT_ASCENDING);
    g_signal_connect(p->grid, "activate", G_CALLBACK(activated_row), p);
    g_signal_connect(p->selection, "selection-changed", G_CALLBACK(changed), p);
    GtkEventController *focus = gtk_event_controller_focus_new();
    g_signal_connect(focus, "enter", G_CALLBACK(focus_in), p);
    gtk_widget_add_controller(p->grid, focus);
    p->scroll = gtk_scrolled_window_new();
    gtk_widget_set_hexpand(p->scroll, TRUE);
    gtk_widget_set_vexpand(p->scroll, TRUE);
    gtk_scrolled_window_set_child(GTK_SCROLLED_WINDOW(p->scroll), p->grid);
    p->notice = styled(label(""), "notice");
    add(p->box, p->notice);
    add(p->box, p->scroll);
    p->status = styled(label(""), "status");
    add(p->box, p->status);
}

void pane_free(Pane *p)
{
    stop_sources(p);
    reader_stop(p->reader);
    for (unsigned i = 0; i < p->count; i++) free_tab(&p->tabs[i]);
    g_free(p->query);
    g_free(p->restore);
}

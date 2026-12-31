// SPDX-License-Identifier: MIT
#include "ui.h"

static const char *ids[] = {
    "back", "forward", "up", "refresh", "root", "open", "tab", "folder-tab", "close",
    "split", "other", "details", "properties", "copy-path", "address", "search", "hidden",
    "all", "none", "invert", "name", "date", "type", "size", "contrast", "ribbon",
    "quit", "unavailable", "open-with"
};
G_STATIC_ASSERT(G_N_ELEMENTS(ids) == COMMAND_COUNT);

static const char *action_name(Command command)
{
    static char names[COMMAND_COUNT][40];
    if (!names[command][0])
        g_snprintf(names[command], sizeof names[command], "files.%s", ids[command]);
    return names[command];
}

GtkWidget *button(const char *text, const char *tip, Command cmd)
{
    GtkWidget *w = gtk_button_new_with_label(text);
    gtk_widget_set_tooltip_text(w, cmd == BLOCKED ? "Unavailable in the read-only browser" : tip);
    named(w, tip);
    gtk_actionable_set_action_name(GTK_ACTIONABLE(w), action_name(cmd));
    return w;
}

static GSimpleAction *action(Command cmd)
{
    return G_SIMPLE_ACTION(g_action_map_lookup_action(G_ACTION_MAP(app.actions), ids[cmd]));
}

void enable_commands(void)
{
    Pane *p = app.active;
    Tab *t = tab(p);
    unsigned n;
    Entry *e = selected(p, &n);
    unsigned rows = g_list_model_get_n_items(G_LIST_MODEL(p->selection));
    g_simple_action_set_enabled(action(BACK), t->back.length > 0);
    g_simple_action_set_enabled(action(FORWARD), t->forward.length > 0);
    g_simple_action_set_enabled(action(UP), *t->path != 0);
    gboolean file = n == 1 && !e->navigable && app.routes;
    g_simple_action_set_enabled(action(OPEN), file || (n == 1 && e->navigable));
    g_simple_action_set_enabled(action(OPEN_WITH), file);
    g_simple_action_set_enabled(action(NEW_TAB), p->count < MAX_TABS);
    g_simple_action_set_enabled(action(FOLDER_TAB), n == 1 && e->navigable && p->count < MAX_TABS);
    g_simple_action_set_enabled(action(COPY_PATH), n <= 1 && (!e || !strcmp(e->label, e->name)));
    g_simple_action_set_enabled(action(OTHER), app.split);
    g_simple_action_set_enabled(action(SELECT_ALL), rows > n);
    g_simple_action_set_enabled(action(SELECT_NONE), n > 0);
    g_simple_action_set_enabled(action(INVERT), rows > 0);
    g_simple_action_set_enabled(action(BLOCKED), FALSE);
}

void apply_filter(Pane *p)
{
    if (!gtk_widget_get_visible(p->box)) return;
    if (!p->complete || app.index_names || !p->monitor || reader_changed(p->reader)) {
        rescan(p);
    } else {
        gtk_filter_changed(GTK_FILTER(p->filter), GTK_FILTER_CHANGE_DIFFERENT);
        select_status(p);
    }
}

void navigate_text(void)
{
    const char *typed = gtk_editable_get_text(GTK_EDITABLE(app.address));
    if (*typed == '/') typed++;
    char *path = g_strdup(typed);
    gsize len = strlen(path);
    if (len && path[len - 1] == '/') path[len - 1] = 0;
    edit_address(FALSE);
    go(app.active, path);
    g_free(path);
}

static void set_split(void)
{
    app.split = !app.split;
    Pane *other = app.panes + 1;
    gtk_widget_set_visible(other->box, app.split);
    if (app.split) {
        load(other);
    } else {
        activate(app.panes);
        pause_pane(other);
    }
    chrome();
    enable_commands();
}

static void change_selection(Pane *p, Command cmd)
{
    GtkSelectionModel *m = GTK_SELECTION_MODEL(p->selection);
    guint n = g_list_model_get_n_items(G_LIST_MODEL(m));
    GtkBitset *mask = gtk_bitset_new_range(0, n);
    GtkBitset *bits = gtk_bitset_new_empty();
    if (cmd != SELECT_NONE) gtk_bitset_union(bits, mask);
    if (cmd == INVERT) {
        GtkBitset *old = gtk_selection_model_get_selection(m);
        gtk_bitset_subtract(bits, old);
        gtk_bitset_unref(old);
    }
    gtk_selection_model_set_selection(m, bits, mask);
    gtk_bitset_unref(bits);
    gtk_bitset_unref(mask);
}

void invoke(Command cmd)
{
    if (app.dispatching || !g_action_get_enabled(G_ACTION(action(cmd)))) return;
    Pane *p = app.active;
    Entry *e = selected(p, NULL);
    Tab *t = tab(p);
    switch (cmd) {
    case ROOT: go(p, ""); break;
    case OPEN_WITH: open_file(p, e, TRUE); break;
    case OPEN: {
        if (!e->navigable) {
            open_file(p, e, FALSE);
            break;
        }
        char *to = g_build_filename(t->path, e->name, NULL);
        go(p, to);
        g_free(to);
        break;
    }
    case UP: {
        char *parent = g_path_get_dirname(t->path);
        char *child = g_path_get_basename(t->path);
        go(p, !strcmp(parent, ".") ? "" : parent);
        g_free(parent);
        g_free(p->restore);
        p->restore = child;
        break;
    }
    case RELOAD:
        pause_pane(p);
        rescan(p);
        break;
    case CLOSE_TAB:
        if (p->count == 1) {
            if (app.split) set_split();
            else g_main_loop_quit(app.loop);
            break;
        }
        G_GNUC_FALLTHROUGH;
    case BACK: case FORWARD: case NEW_TAB: case FOLDER_TAB: history(p, cmd); break;
    case SPLIT: set_split(); break;
    case OTHER: activate(&app.panes[p == app.panes]); gtk_widget_grab_focus(app.active->grid); break;
    case DETAILS: case RIBBON: {
        GtkWidget *what = cmd == DETAILS ? app.details : app.ribbon;
        gtk_widget_set_visible(what, !gtk_widget_get_visible(what));
        break;
    }
    case COPY_PATH: {
        char *path = g_build_filename("/", t->path, e ? e->name : NULL, NULL);
        gdk_clipboard_set_text(gtk_widget_get_clipboard(app.window), path);
        g_free(path);
        break;
    }
    case HIDDEN:
        app.hidden = !app.hidden;
        apply_filter(app.panes);
        apply_filter(app.panes + 1);
        break;
    case ADDRESS: edit_address(TRUE); break;
    case FIND:
        gtk_widget_grab_focus(app.search);
        gtk_editable_select_region(GTK_EDITABLE(app.search), 0, -1);
        break;
    case SELECT_ALL: case SELECT_NONE: case INVERT: change_selection(p, cmd); break;
    case SORT_NAME: case SORT_DATE: case SORT_TYPE: case SORT_SIZE:
        gtk_column_view_sort_by_column(GTK_COLUMN_VIEW(p->grid), p->cols[cmd - SORT_NAME],
                                      GTK_SORT_ASCENDING);
        break;
    case PROPERTIES: show_properties(); break;
    case CONTRAST: set_contrast(!gtk_widget_has_css_class(app.window, "contrast")); break;
    case QUIT: g_main_loop_quit(app.loop); break;
    default: break;
    }
}

static void activated(GSimpleAction *a, GVariant *parameter, gpointer data)
{
    (void)a; (void)parameter;
    invoke(GPOINTER_TO_INT(data));
}

static GMenu *section(GMenu *menu)
{
    GMenu *group = g_menu_new();
    g_menu_append_section(menu, NULL, G_MENU_MODEL(group));
    g_object_unref(group);
    return group;
}

static void append(GMenu *m, const char *title, Command cmd)
{
    g_menu_append(m, title, action_name(cmd));
}

static void views(GMenu *menu)
{
    GMenu *sort = g_menu_new();
    append(sort, "Name", SORT_NAME);
    append(sort, "Date modified", SORT_DATE);
    append(sort, "Type", SORT_TYPE);
    append(sort, "Size", SORT_SIZE);
    g_menu_append_submenu(menu, "Sort by", G_MENU_MODEL(sort));
    g_object_unref(sort);
    append(menu, "Details pane", DETAILS);
    append(menu, app.hidden ? "Hide hidden items" : "Show hidden items", HIDDEN);
    append(menu, app.split ? "Single pane" : "Dual pane", SPLIT);
}

GtkWidget *file_menu(void)
{
    GtkWidget *w = gtk_menu_button_new();
    gtk_menu_button_set_label(GTK_MENU_BUTTON(w), "File");
    gtk_menu_button_set_always_show_arrow(GTK_MENU_BUTTON(w), FALSE);
    GMenu *m = g_menu_new();
    append(m, "New tab     Ctrl+T", NEW_TAB);
    append(m, app.routes ? "Open" : "Open selected folder", OPEN);
    if (app.routes) append(m, "Open with…", OPEN_WITH);
    append(m, "Close tab or pane     Ctrl+W", CLOSE_TAB);
    append(m, "Properties     Alt+Enter", PROPERTIES);
    append(m, "High contrast", CONTRAST);
    append(m, "Exit", QUIT);
    gtk_menu_button_set_menu_model(GTK_MENU_BUTTON(w), G_MENU_MODEL(m));
    g_object_unref(m);
    return styled(w, "file");
}

void popup(Pane *p, GtkWidget *relative, double x, double y, gboolean item)
{
    activate(p);
    GMenu *m = g_menu_new();
    GMenu *group = section(m);
    if (item) {
        append(group, "Open", OPEN);
        append(group, "Open in new tab", FOLDER_TAB);
        append(group, "Open with…", OPEN_WITH);
        append(group, "Pin to Quick access", BLOCKED);
        group = section(m);
        append(group, "Share", BLOCKED);
        append(group, "Give access to", BLOCKED);
        append(group, "Restore previous versions", BLOCKED);
        append(group, "Send to", BLOCKED);
        group = section(m);
        append(group, "Cut", BLOCKED);
        append(group, "Copy", BLOCKED);
        append(group, "Copy as path", COPY_PATH);
        group = section(m);
        append(group, "Create shortcut", BLOCKED);
        append(group, "Delete", BLOCKED);
        append(group, "Rename", BLOCKED);
    } else {
        views(group);
        append(group, "Group by", BLOCKED);
        append(group, "Refresh", RELOAD);
        group = section(m);
        append(group, "Paste", BLOCKED);
        append(group, "Paste shortcut", BLOCKED);
        append(group, "Undo", BLOCKED);
        append(group, "New", BLOCKED);
    }
    append(section(m), "Properties", PROPERTIES);
    if (!app.popup) {
        app.popup = gtk_popover_menu_new_from_model(G_MENU_MODEL(m));
        gtk_popover_set_has_arrow(GTK_POPOVER(app.popup), FALSE);
        gtk_widget_set_parent(app.popup, app.window);
    } else gtk_popover_menu_set_menu_model(GTK_POPOVER_MENU(app.popup), G_MENU_MODEL(m));
    g_object_unref(m);
    graphene_point_t src = GRAPHENE_POINT_INIT(x, y), dest;
    if (!gtk_widget_compute_point(relative, app.window, &src, &dest)) return;
    GdkRectangle rect = {(int)dest.x, (int)dest.y, 1, 1};
    gtk_popover_set_pointing_to(GTK_POPOVER(app.popup), &rect);
    gtk_popover_popup(GTK_POPOVER(app.popup));
}

static gboolean keys(GtkEventControllerKey *controller, guint key, guint code,
                     GdkModifierType mod, gpointer data)
{
    (void)controller; (void)code; (void)data;
    if (app.popup && gtk_widget_get_visible(app.popup)) return FALSE;
    Pane *p = app.active;
    GtkWidget *focus = gtk_window_get_focus(GTK_WINDOW(app.window));
    gboolean edit = focus && (GTK_IS_EDITABLE(focus) || gtk_widget_is_ancestor(focus, app.search)
                              || gtk_widget_is_ancestor(focus, app.address));
    key = gdk_keyval_to_lower(key);
    gboolean ctrl = mod & GDK_CONTROL_MASK, alt = mod & GDK_ALT_MASK, shift = mod & GDK_SHIFT_MASK;
    if (ctrl && (key == GDK_KEY_Tab || key == GDK_KEY_ISO_Left_Tab)) {
        switch_tab(p, (p->current + (shift ? p->count - 1 : 1)) % p->count);
    } else if (ctrl && key == GDK_KEY_t) invoke(NEW_TAB);
    else if (ctrl && key == GDK_KEY_w) invoke(CLOSE_TAB);
    else if (ctrl && key == GDK_KEY_l) invoke(ADDRESS);
    else if (ctrl && (key == GDK_KEY_f || key == GDK_KEY_e)) invoke(FIND);
    else if (ctrl && key == GDK_KEY_a && !edit) invoke(SELECT_ALL);
    else if (ctrl && key == GDK_KEY_h && !edit) invoke(HIDDEN);
    else if (ctrl && key == GDK_KEY_F1) invoke(RIBBON);
    else if (alt && key == GDK_KEY_d) invoke(ADDRESS);
    else if (alt && key == GDK_KEY_Left) invoke(BACK);
    else if (alt && key == GDK_KEY_Right) invoke(FORWARD);
    else if (alt && key == GDK_KEY_Up) invoke(UP);
    else if (alt && key == GDK_KEY_Return) invoke(PROPERTIES);
    else if (key == GDK_KEY_F5) invoke(RELOAD);
    else if (key == GDK_KEY_F6 && app.split) invoke(OTHER);
    else if (key == GDK_KEY_F6) {
        if (edit) gtk_widget_grab_focus(p->grid);
        else invoke(ADDRESS);
    } else if (key == GDK_KEY_Escape) {
        if (app.editing) edit_address(FALSE);
        else if (*gtk_editable_get_text(GTK_EDITABLE(app.search))) gtk_editable_set_text(GTK_EDITABLE(app.search), "");
        else invoke(SELECT_NONE);
        gtk_widget_grab_focus(p->grid);
    } else if (edit) return FALSE;
    else if (key == GDK_KEY_Menu || (shift && key == GDK_KEY_F10))
        popup(p, p->grid, 44, 28, selected(p, NULL) != NULL);
    else if ((key == GDK_KEY_Home || key == GDK_KEY_End) && !ctrl && !alt && !shift &&
             focus && (focus == p->grid || gtk_widget_is_ancestor(focus, p->grid))) {
        unsigned count = g_list_model_get_n_items(G_LIST_MODEL(p->selection));
        if (count)
            gtk_column_view_scroll_to(GTK_COLUMN_VIEW(p->grid), key == GDK_KEY_Home ? 0 : count - 1,
                                      NULL, GTK_LIST_SCROLL_FOCUS | GTK_LIST_SCROLL_SELECT, NULL);
    } else if (key == GDK_KEY_BackSpace) invoke(BACK);
    else if (key == GDK_KEY_F3) invoke(FIND);
    else return FALSE;
    return TRUE;
}

void actions_init(void)
{
    app.actions = g_simple_action_group_new();
    for (int i = 0; i < COMMAND_COUNT; i++) {
        GSimpleAction *a = g_simple_action_new(ids[i], NULL);
        g_signal_connect(a, "activate", G_CALLBACK(activated), GINT_TO_POINTER(i));
        g_action_map_add_action(G_ACTION_MAP(app.actions), G_ACTION(a));
        g_object_unref(a);
    }
    gtk_widget_insert_action_group(app.window, "files", G_ACTION_GROUP(app.actions));
    GtkEventController *c = gtk_event_controller_key_new();
    gtk_event_controller_set_propagation_phase(c, GTK_PHASE_CAPTURE);
    g_signal_connect(c, "key-pressed", G_CALLBACK(keys), NULL);
    gtk_widget_add_controller(app.window, c);
}

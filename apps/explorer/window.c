// SPDX-License-Identifier: MIT
#include "ui.h"

static void draw(GtkDrawingArea *area, cairo_t *cr, int w, int h, gpointer data)
{
    (void)data;
    const char *k = g_object_get_data(G_OBJECT(area), "kind");
    cairo_scale(cr, w / 24., h / 24.);
    cairo_set_line_width(cr, 1.6);
    cairo_set_source_rgb(cr, .06, .39, .74);
    if (!strcmp(k, "folder") || !strcmp(k, "open")) {
        cairo_set_source_rgb(cr, .9, .61, .1);
        cairo_rectangle(cr, 1, 3, 9, 5);
        cairo_rectangle(cr, 1, 6, 22, 15);
        cairo_fill(cr);
        cairo_set_source_rgb(cr, 1, .94, .66);
        cairo_rectangle(cr, 3, 7, 18, 5);
        cairo_fill(cr);
        cairo_set_source_rgb(cr, 1, .8, .32);
        cairo_rectangle(cr, 1, 9, 22, 11);
        cairo_fill(cr);
    } else if (!strcmp(k, "split") || !strcmp(k, "pc") || !strcmp(k, "details")) {
        cairo_rectangle(cr, 2, 4, 20, 14);
        cairo_stroke(cr);
        cairo_rectangle(cr, 4, 6, !strcmp(k, "pc") ? 16 : 7, 10);
        cairo_fill(cr);
        cairo_move_to(cr, 8, 21);
        cairo_line_to(cr, 16, 21);
        cairo_stroke(cr);
    } else if (!strcmp(k, "delete")) {
        cairo_set_source_rgb(cr, .78, .19, .14);
        cairo_set_line_width(cr, 3.2);
        cairo_move_to(cr, 4, 4);
        cairo_line_to(cr, 20, 20);
        cairo_move_to(cr, 4, 20);
        cairo_line_to(cr, 20, 4);
        cairo_stroke(cr);
    } else if (!strcmp(k, "paste")) {
        cairo_set_source_rgb(cr, .82, .58, .24);
        cairo_rectangle(cr, 3, 3, 17, 19);
        cairo_fill(cr);
        cairo_set_source_rgb(cr, .99, .99, .99);
        cairo_rectangle(cr, 5, 6, 13, 14);
        cairo_fill(cr);
        cairo_set_source_rgb(cr, .28, .4, .53);
        cairo_rectangle(cr, 7, 1, 9, 5);
        cairo_fill(cr);
        for (int y = 10; y <= 16; y += 3) {
            cairo_move_to(cr, 7, y);
            cairo_line_to(cr, 16, y);
        }
        cairo_stroke(cr);
    } else if (!strcmp(k, "rename")) {
        cairo_rectangle(cr, 1, 7, 22, 10);
        cairo_stroke(cr);
        cairo_set_source_rgb(cr, .2, .2, .2);
        cairo_move_to(cr, 14, 4);
        cairo_line_to(cr, 18, 4);
        cairo_move_to(cr, 16, 4);
        cairo_line_to(cr, 16, 20);
        cairo_move_to(cr, 14, 20);
        cairo_line_to(cr, 18, 20);
        cairo_stroke(cr);
    } else if (!strcmp(k, "star")) {
        cairo_move_to(cr, 12, 1);
        const double xy[] = {15,8,23,9,17,14,19,22,12,18,5,22,7,14,1,9,9,8};
        for (unsigned i = 0; i < G_N_ELEMENTS(xy); i += 2) cairo_line_to(cr, xy[i], xy[i+1]);
        cairo_fill(cr);
    } else {
        if (!strcmp(k, "copy")) {
            cairo_rectangle(cr, 2, 2, 13, 16);
            cairo_stroke(cr);
            cairo_translate(cr, 3, 1);
        }
        cairo_set_source_rgb(cr, 1, 1, 1);
        cairo_rectangle(cr, 5, 3, 14, 18);
        cairo_fill_preserve(cr);
        cairo_set_source_rgb(cr, .37, .51, .63);
        cairo_stroke(cr);
        if (!strcmp(k, "check") || !strcmp(k, "properties")) {
            cairo_set_source_rgb(cr, .07, .55, .22);
            cairo_set_line_width(cr, 2.3);
            cairo_move_to(cr, 7, 12);
            cairo_line_to(cr, 11, 16);
            cairo_line_to(cr, 17, 8);
        } else {
            for (int y = 8; y < 18; y += 4) {
                cairo_move_to(cr, 8, y);
                cairo_line_to(cr, 16, y);
            }
        }
        cairo_stroke(cr);
        if (!strcmp(k, "link")) {
            cairo_move_to(cr, 0, 19);
            cairo_line_to(cr, 9, 10);
            cairo_line_to(cr, 9, 16);
            cairo_stroke(cr);
        }
    }
}

GtkWidget *icon(const char *kind, int size)
{
    GtkWidget *w = gtk_drawing_area_new();
    gtk_widget_set_size_request(w, size, size);
    gtk_widget_set_halign(w, GTK_ALIGN_CENTER);
    gtk_widget_set_valign(w, GTK_ALIGN_CENTER);
    g_object_set_data(G_OBJECT(w), "kind", (gpointer)kind);
    gtk_drawing_area_set_draw_func(GTK_DRAWING_AREA(w), draw, NULL, NULL);
    return w;
}

void set_contrast(gboolean on)
{
    if (on) gtk_widget_add_css_class(app.window, "contrast");
    else gtk_widget_remove_css_class(app.window, "contrast");
}

static void clear(GtkWidget *w)
{
    GtkWidget *child;
    while ((child = gtk_widget_get_first_child(w))) gtk_box_remove(GTK_BOX(w), child);
}

static GtkWidget *rail(GtkWidget *w)
{
    GtkWidget *scroll = gtk_scrolled_window_new();
    gtk_scrolled_window_set_policy(GTK_SCROLLED_WINDOW(scroll), GTK_POLICY_AUTOMATIC, GTK_POLICY_NEVER);
    gtk_scrolled_window_set_child(GTK_SCROLLED_WINDOW(scroll), w);
    gtk_scrolled_window_set_propagate_natural_height(GTK_SCROLLED_WINDOW(scroll), TRUE);
    gtk_widget_set_hexpand(scroll, TRUE);
    return scroll;
}

static void jump(GtkButton *b, gpointer unused)
{
    (void)unused;
    go(app.active, g_object_get_data(G_OBJECT(b), "path"));
}

GtkWidget *destination(const char *path, const char *title, const char *kind)
{
    GtkWidget *b = gtk_button_new();
    GtkWidget *line = box(GTK_ORIENTATION_HORIZONTAL, 7);
    if (kind) add(line, icon(kind, 16));
    GtkWidget *name = label(title);
    gtk_label_set_max_width_chars(GTK_LABEL(name), 24);
    add(line, name);
    gtk_button_set_child(GTK_BUTTON(b), line);
    named(b, title);
    gtk_widget_set_tooltip_text(b, title);
    g_object_set_data_full(G_OBJECT(b), "path", g_strdup(path), g_free);
    g_signal_connect(b, "clicked", G_CALLBACK(jump), NULL);
    return b;
}

static void tab_clicked(GtkButton *w, gpointer data)
{
    (void)w;
    switch_tab(app.active, GPOINTER_TO_UINT(data));
}

void edit_address(gboolean editing)
{
    app.editing = editing;
    gtk_widget_set_visible(app.crumbs, !editing);
    gtk_widget_set_visible(app.address, editing);
    if (editing) {
        char *path = g_strconcat("/", tab(app.active)->path, NULL);
        gtk_editable_set_text(GTK_EDITABLE(app.address), path);
        g_free(path);
        gtk_widget_grab_focus(app.address);
        gtk_editable_select_region(GTK_EDITABLE(app.address), 0, -1);
    }
}

void refresh_tree(void)
{
    Pane *p = app.active;
    const char *path = tab(p)->path;
    clear(app.children);
    unsigned dirs = 0;
    for (guint i = 0; i < g_list_model_get_n_items(G_LIST_MODEL(p->items)) && dirs < 24; ++i) {
        GObject *obj = g_list_model_get_item(G_LIST_MODEL(p->items), i);
        Entry *e = g_object_get_data(obj, "entry");
        if (e->navigable && e->name[0] != '.') {
            char *to = g_build_filename(path, e->name, NULL);
            GtkWidget *b = styled(destination(to, e->label, "folder"), "child");
            unsigned depth = *path ? 1 : 0;
            for (const char *c = path; *c; ++c) if (*c == '/') depth++;
            gtk_widget_set_margin_start(b, MIN(depth, 4u) * 14);
            add(app.children, b);
            g_free(to);
            dirs++;
        }
        g_object_unref(obj);
    }
}

void chrome(void)
{
    Pane *p = app.active;
    const char *path = tab(p)->path;
    app.syncing = TRUE;
    char *title = g_strdup_printf("%s   —   Concord Explorer", leaf(path));
    gtk_label_set_text(GTK_LABEL(app.title), title);
    g_free(title);
    char *where = g_strdup_printf("Search %s", leaf(path));
    gtk_entry_set_placeholder_text(GTK_ENTRY(app.search), where);
    g_free(where);
    gtk_editable_set_text(GTK_EDITABLE(app.search), p->query ? p->query : "");
    edit_address(FALSE);
    clear(app.crumbs);
    clear(app.tabs);
    clear(app.tree);
    add(app.tree, destination("", "Quick access", "star"));
    if (!desktop_places()) {
        const char *places[] = {"Desktop", "Downloads", "Documents", "Pictures", "Music", "Videos"};
        for (unsigned i = 0; i < G_N_ELEMENTS(places); i++) {
            add(app.tree, styled(destination(places[i], places[i], "folder"), "child"));
        }
    }
    add(app.tree, gtk_separator_new(GTK_ORIENTATION_HORIZONTAL));
    GtkWidget *pc = destination("", "This PC", "pc");
    if (!*path) styled(pc, "active");
    add(app.tree, pc);
    add(app.crumbs, destination("", "This PC", "pc"));
    char **parts = g_strsplit(path, "/", MAX_DEPTH + 1);
    GString *sofar = g_string_new(NULL);
    for (unsigned i = 0; parts[i]; i++) {
        if (i) g_string_append_c(sofar, '/');
        g_string_append(sofar, parts[i]);
        GtkWidget *b = destination(sofar->str, parts[i], "folder");
        styled(b, "child");
        gtk_widget_set_margin_start(b, MIN(i, 4u) * 14);
        if (!parts[i+1]) styled(b, "active");
        add(app.tree, b);
        if (i == 0 && g_strv_length(parts) > 3) add(app.crumbs, gtk_label_new("…"));
        if (g_strv_length(parts) - i <= 3) {
            add(app.crumbs, gtk_label_new("›"));
            add(app.crumbs, destination(sofar->str, parts[i], NULL));
        }
    }
    g_string_free(sofar, TRUE);
    g_strfreev(parts);
    GtkWidget *blank = button("", "Edit address (Alt+D)", ADDRESS);
    gtk_widget_set_hexpand(blank, TRUE);
    add(app.crumbs, blank);

    app.children = box(GTK_ORIENTATION_VERTICAL, 0);
    add(app.tree, app.children);
    refresh_tree();
    desktop_drives();
    for (unsigned i = 0; i < p->count; i++) {
        const char *text = leaf(p->tabs[i].path);
        GtkWidget *b = gtk_button_new();
        GtkWidget *name = label(text);
        gtk_label_set_max_width_chars(GTK_LABEL(name), 19);
        gtk_button_set_child(GTK_BUTTON(b), name);
        named(b, text);
        g_signal_connect(b, "clicked", G_CALLBACK(tab_clicked), GUINT_TO_POINTER(i));
        if (i == p->current) styled(b, "active");
        add(app.tabs, b);
    }
    add(app.tabs, button("+", "New tab (Ctrl+T)", NEW_TAB));
    add(app.tabs, button("×", "Close tab (Ctrl+W)", CLOSE_TAB));
    gtk_widget_set_visible(gtk_widget_get_parent(gtk_widget_get_parent(app.tabs)), p->count > 1);
    for (unsigned i = 0; i < 2; i++) {
        Pane *each = &app.panes[i];
        gtk_label_set_text(GTK_LABEL(each->caption), leaf(tab(each)->path));
        gtk_widget_set_visible(each->caption, app.split);
        if (each == p) styled(each->caption, "active");
        else gtk_widget_remove_css_class(each->caption, "active");
    }
    app.syncing = FALSE;
}

typedef struct {
    const char *section, *group, *text, *icon;
    Command cmd;
} Tool;

static const Tool tools[] = {
    {"Home","Clipboard","Copy","copy",BLOCKED}, {"Home","Clipboard","Paste","paste",BLOCKED},
    {"Home","Clipboard","Copy path","link",COPY_PATH}, {"Home","Organize","Move to","folder",BLOCKED},
    {"Home","Organize","Delete","delete",BLOCKED}, {"Home","Organize","Rename","rename",BLOCKED},
    {"Home","New","New folder","folder",BLOCKED}, {"Home","Open","Properties","properties",PROPERTIES},
    {"Home","Open","Open","open",OPEN}, {"Home","Open","New tab","copy",NEW_TAB},
    {"Home","Select","Select all","check",SELECT_ALL}, {"Home","Select","Select none","file",SELECT_NONE},
    {"Home","Select","Invert selection","check",INVERT},
    {"Share","Send","Share","link",BLOCKED}, {"Share","Send","Email","file",BLOCKED},
    {"Share","Send","Zip","folder",BLOCKED}, {"Share","Send","Print","file",BLOCKED},
    {"Share","Share with","Specific people","pc",BLOCKED}, {"Share","Share with","Remove access","file",BLOCKED},
    {"View","Panes","Details pane","details",DETAILS}, {"View","Panes","Dual pane","split",SPLIT},
    {"View","Panes","Switch pane","pc",OTHER}, {"View","Sort by","Name","file",SORT_NAME},
    {"View","Sort by","Date","file",SORT_DATE}, {"View","Sort by","Type","file",SORT_TYPE},
    {"View","Sort by","Size","file",SORT_SIZE}, {"View","Show / hide","Hidden items","check",HIDDEN},
    {"View","Show / hide","High contrast","pc",CONTRAST}
};

static void change_index(GtkCheckButton *choice, gpointer unused)
{
    (void)unused;
    app.index_names = gtk_check_button_get_active(choice);
    rescan(app.panes);
    if (app.split) rescan(app.panes + 1);
}

static void ribbon_page(GtkToggleButton *toggle, gpointer data)
{
    if (!gtk_toggle_button_get_active(toggle)) return;
    const char *last = "";
    GtkWidget *line = NULL;
    GtkWidget *bar = gtk_viewport_get_child(GTK_VIEWPORT(gtk_scrolled_window_get_child(GTK_SCROLLED_WINDOW(app.ribbon))));
    clear(bar);
    for (unsigned i = 0; i < G_N_ELEMENTS(tools); i++) {
        Tool t = tools[i];
        if (strcmp(data, t.section)) continue;
        if (strcmp(last, t.group)) {
            GtkWidget *group = styled(box(GTK_ORIENTATION_VERTICAL, 2), "group");
            line = box(GTK_ORIENTATION_HORIZONTAL, 1);
            add(group, line);
            add(group, styled(gtk_label_new(t.group), "groupname"));
            add(bar, group);
            last = t.group;
        }
        GtkWidget *b = styled(button(t.text, t.text, t.cmd), "command");
        GtkWidget *stack = box(GTK_ORIENTATION_VERTICAL, 4);
        add(stack, icon(t.icon, 27));
        add(stack, gtk_label_new(t.text));
        gtk_button_set_child(GTK_BUTTON(b), stack);
        add(line, b);
    }
    if (!strcmp(data, "View")) {
        GtkWidget *check = gtk_check_button_new_with_label("Index names");
        gtk_widget_set_tooltip_text(check,
            "Keep a temporary list of names for each open folder in memory. Clear to forget.");
        gtk_check_button_set_active(GTK_CHECK_BUTTON(check), app.index_names);
        g_signal_connect(check, "toggled", G_CALLBACK(change_index), NULL);
        add(bar, check);
    }
    gtk_widget_set_visible(app.ribbon, TRUE);
}

static void search_changed(GtkEditable *edit, gpointer data)
{
    (void)data;
    if (app.syncing) return;
    Pane *p = app.active;
    g_free(p->query);
    p->query = g_utf8_casefold(gtk_editable_get_text(edit), -1);
    apply_filter(p);
}

static void maximize(void)
{
    if (gtk_window_is_maximized(GTK_WINDOW(app.window))) gtk_window_unmaximize(GTK_WINDOW(app.window));
    else gtk_window_maximize(GTK_WINDOW(app.window));
}

static void close_dialog(void)
{
    if (app.dialog) gtk_window_destroy(GTK_WINDOW(app.dialog));
}

static gboolean close_key(GtkEventControllerKey *c, guint key, guint code, GdkModifierType state, gpointer data)
{
    (void)c; (void)code; (void)state; (void)data;
    if (key != GDK_KEY_Escape && key != GDK_KEY_Return) return FALSE;
    close_dialog();
    return TRUE;
}

static GtkWidget *page(GtkWidget *book, const char *name)
{
    GtkWidget *body = styled(box(GTK_ORIENTATION_VERTICAL, 11), "property");
    gtk_notebook_append_page(GTK_NOTEBOOK(book), body, gtk_label_new(name));
    return body;
}

static void field(GtkWidget *body, const char *key, const char *value)
{
    GtkWidget *line = box(GTK_ORIENTATION_HORIZONTAL, 8);
    GtkWidget *k = label(key);
    gtk_widget_set_size_request(k, 108, -1);
    add(line, k);
    GtkWidget *v = label(value);
    gtk_widget_set_hexpand(v, TRUE);
    gtk_label_set_selectable(GTK_LABEL(v), TRUE);
    gtk_widget_set_tooltip_text(v, value);
    add(line, v);
    add(body, line);
}

void show_properties(void)
{
    if (app.dialog) return;
    Pane *p = app.active;
    unsigned n;
    Entry *e = selected(p, &n);
    const char *title = n == 1 ? e->label : n ? "Multiple items" : leaf(tab(p)->path);
    app.dialog = gtk_window_new();
    g_object_add_weak_pointer(G_OBJECT(app.dialog), (gpointer *)&app.dialog);
    if (gtk_widget_has_css_class(app.window, "contrast")) styled(app.dialog, "contrast");
    GtkWindow *w = GTK_WINDOW(app.dialog);
    gtk_window_set_title(w, "Properties");
    gtk_window_set_modal(w, TRUE);
    gtk_window_set_transient_for(w, GTK_WINDOW(app.window));
    gtk_window_set_default_size(w, 412, 355);
    GtkWidget *panel = styled(box(GTK_ORIENTATION_VERTICAL, 12), "property");
    gtk_window_set_child(w, panel);
    GtkWidget *book = gtk_notebook_new();
    gtk_widget_set_vexpand(book, TRUE);
    add(panel, book);
    GtkWidget *general = page(book, "General");
    char *path = g_strconcat("/", tab(p)->path, NULL);
    field(general, "Name", title);
    field(general, "Location", path);
    g_free(path);
    field(general, "Type", n == 1 ? e->type : n ? "Selection" : p->error ? "Unavailable" : "Folder");
    char *size = n == 1 && e->valid && S_ISREG(e->info.st_mode) ?
        g_strdup_printf("%" G_GINT64_FORMAT " bytes", (gint64)e->info.st_size) : g_strdup("—");
    field(general, "Size", size);
    g_free(size);
    GtkWidget *security = page(book, "Security");
    GtkWidget *detail = page(book, "Details");
    if (n == 1 && e->valid) {
        char *mode = g_strdup_printf("%04o", (unsigned)e->info.st_mode & 07777);
        field(security, "Linux mode", mode);
        g_free(mode);
        field(detail, "Modified", e->modified);
        field(detail, "Name", e->label);
    } else {
        field(security, "Linux mode", "Unavailable");
        field(detail, "Items", gtk_label_get_text(GTK_LABEL(p->status)));
    }
    add(security, gtk_label_new("Permission editing is unavailable."));
    GtkWidget *ok = gtk_button_new_with_label("OK");
    gtk_widget_set_halign(ok, GTK_ALIGN_END);
    g_signal_connect(ok, "clicked", G_CALLBACK(close_dialog), NULL);
    add(panel, ok);
    GtkEventController *key = gtk_event_controller_key_new();
    g_signal_connect(key, "key-pressed", G_CALLBACK(close_key), NULL);
    gtk_widget_add_controller(app.dialog, key);
    gtk_window_present(w);
}

void build_window(const char *root)
{
    app.window = gtk_window_new();
    gtk_window_set_title(GTK_WINDOW(app.window), "Concord Explorer");
    gtk_window_set_default_size(GTK_WINDOW(app.window), 1080, 680);
    gtk_window_set_decorated(GTK_WINDOW(app.window), FALSE);
    actions_init();
    GtkWidget *body = box(GTK_ORIENTATION_VERTICAL, 0);
    gtk_window_set_child(GTK_WINDOW(app.window), body);

    GtkWidget *title = styled(box(GTK_ORIENTATION_HORIZONTAL, 6), "title");
    GtkWidget *handle = gtk_window_handle_new();
    gtk_window_handle_set_child(GTK_WINDOW_HANDLE(handle), title);
    add(body, handle);
    add(title, icon("folder", 18));
    app.title = label("Concord Explorer");
    gtk_widget_set_hexpand(app.title, TRUE);
    add(title, app.title);
    GtkWidget *min = gtk_button_new_with_label("−");
    GtkWidget *max = gtk_button_new_with_label("□");
    named(min, "Minimize");
    named(max, "Maximize or restore");
    g_signal_connect_swapped(min, "clicked", G_CALLBACK(gtk_window_minimize), app.window);
    g_signal_connect(max, "clicked", G_CALLBACK(maximize), NULL);
    add(title, min);
    add(title, max);
    add(title, styled(button("×", "Close", QUIT), "close"));

    GtkWidget *sections = box(GTK_ORIENTATION_HORIZONTAL, 0);
    add(body, sections);
    add(sections, file_menu());
    app.ribbon = rail(styled(box(GTK_ORIENTATION_HORIZONTAL, 0), "ribbon"));
    GtkToggleButton *home = NULL;
    const char *pages[] = {"Home", "Share", "View"};
    for (unsigned i = 0; i < G_N_ELEMENTS(pages); i++) {
        GtkWidget *b = styled(gtk_toggle_button_new_with_label(pages[i]), "section");
        if (home) gtk_toggle_button_set_group(GTK_TOGGLE_BUTTON(b), home);
        else home = GTK_TOGGLE_BUTTON(b);
        g_signal_connect(b, "toggled", G_CALLBACK(ribbon_page), (gpointer)pages[i]);
        add(sections, b);
    }
    gtk_toggle_button_set_active(home, TRUE);
    GtkWidget *info = label("Read-only");
    gtk_label_set_xalign(GTK_LABEL(info), 1);
    gtk_widget_set_hexpand(info, TRUE);
    add(sections, info);
    add(sections, button("⌃", "Toggle ribbon (Ctrl+F1)", RIBBON));
    add(body, app.ribbon);

    GtkWidget *route = styled(box(GTK_ORIENTATION_HORIZONTAL, 3), "route");
    add(body, route);
    add(route, button("←", "Back (Alt+Left)", BACK));
    add(route, button("→", "Forward (Alt+Right)", FORWARD));
    add(route, button("↑", "Up (Alt+Up)", UP));
    app.crumbs = styled(box(GTK_ORIENTATION_HORIZONTAL, 0), "crumbs");
    gtk_widget_set_hexpand(app.crumbs, TRUE);
    add(route, app.crumbs);
    app.address = gtk_entry_new();
    gtk_entry_set_max_length(GTK_ENTRY(app.address), 4096);
    named(app.address, "Address relative to This PC");
    gtk_widget_set_hexpand(app.address, TRUE);
    g_signal_connect(app.address, "activate", G_CALLBACK(navigate_text), NULL);
    add(route, app.address);
    add(route, button("↻", "Refresh (F5)", RELOAD));
    app.search = gtk_entry_new();
    gtk_entry_set_max_length(GTK_ENTRY(app.search), 128);
    named(app.search, "Search current folder");
    gtk_widget_set_size_request(app.search, 190, -1);
    g_signal_connect(app.search, "changed", G_CALLBACK(search_changed), NULL);
    add(route, app.search);

    app.tabs = box(GTK_ORIENTATION_HORIZONTAL, 0);
    add(body, rail(app.tabs));
    GtkWidget *content = box(GTK_ORIENTATION_HORIZONTAL, 0);
    gtk_widget_set_vexpand(content, TRUE);
    add(body, content);
    GtkWidget *sidebar = gtk_scrolled_window_new();
    gtk_widget_set_size_request(sidebar, 186, -1);
    gtk_scrolled_window_set_policy(GTK_SCROLLED_WINDOW(sidebar), GTK_POLICY_NEVER, GTK_POLICY_AUTOMATIC);
    app.tree = styled(box(GTK_ORIENTATION_VERTICAL, 0), "tree");
    gtk_scrolled_window_set_child(GTK_SCROLLED_WINDOW(sidebar), app.tree);
    add(content, sidebar);
    GtkWidget *both = box(GTK_ORIENTATION_HORIZONTAL, 0);
    gtk_box_set_homogeneous(GTK_BOX(both), TRUE);
    add(content, both);
    for (unsigned i = 0; i < 2; i++) {
        Pane *p = &app.panes[i];
        pane_init(p, root, i ? "Right folder contents" : "Folder contents");
        add(both, p->box);
        gtk_widget_set_visible(p->box, !i);
    }
    app.details = styled(box(GTK_ORIENTATION_VERTICAL, 12), "details");
    gtk_widget_set_size_request(app.details, 174, -1);
    app.detail_title = styled(label(""), "heading");
    app.detail_text = label("");
    add(app.details, icon("file", 42));
    add(app.details, app.detail_title);
    add(app.details, app.detail_text);
    add(content, app.details);
    gtk_widget_set_visible(app.details, FALSE);
    app.active = app.panes;
    load(app.active);
    gtk_window_present(GTK_WINDOW(app.window));
}

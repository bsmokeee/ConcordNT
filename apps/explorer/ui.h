// SPDX-License-Identifier: MIT
#pragma once
#include <gtk/gtk.h>
#include "scan.h"

#define MAX_TABS 8
#define MAX_HISTORY 32
typedef enum {
    BACK, FORWARD, UP, RELOAD, ROOT, OPEN, NEW_TAB, FOLDER_TAB, CLOSE_TAB,
    SPLIT, OTHER, DETAILS, PROPERTIES, COPY_PATH, ADDRESS, FIND, HIDDEN,
    SELECT_ALL, SELECT_NONE, INVERT, SORT_NAME, SORT_DATE, SORT_TYPE, SORT_SIZE,
    CONTRAST, RIBBON, QUIT, BLOCKED, OPEN_WITH, COMMAND_COUNT
} Command;

typedef struct {
    char *path;
    GQueue back, forward;
} Tab;

typedef struct {
    GtkWidget *box, *grid, *caption, *status, *notice, *scroll;
    GListStore *items;
    GtkMultiSelection *selection;
    GtkCustomFilter *filter;
    GtkColumnViewColumn *cols[4];
    Reader *reader;
    Tab tabs[MAX_TABS];
    unsigned current, count, timer, monitor, indexed;
    gboolean truncated, complete;
    int error;
    char *query, *restore;
} Pane;

typedef struct {
    GMainLoop *loop;
    GKeyFile *routes;
    char *root;
    gboolean dispatching;
    GtkWidget *window, *title, *address, *search, *tree, *tabs, *ribbon, *crumbs;
    GtkWidget *details, *detail_title, *detail_text, *popup, *dialog, *children;
    GSimpleActionGroup *actions;
    Pane panes[2], *active;
    gboolean split, hidden, syncing, editing, index_names;
    gint64 start;
    unsigned live_cells;
} App;
extern App app;

static inline Tab *tab(Pane *p) { return &p->tabs[p->current]; }
static inline const char *leaf(const char *path)
{
    const char *s = strrchr(path, '/');
    return !*path ? "This PC" : s ? s + 1 : path;
}
static inline GtkWidget *box(GtkOrientation dir, int space) { return gtk_box_new(dir, space); }
static inline void add(GtkWidget *to, GtkWidget *child) { gtk_box_append(GTK_BOX(to), child); }
static inline void named(GtkWidget *w, const char *text)
{
    gtk_accessible_update_property(GTK_ACCESSIBLE(w), GTK_ACCESSIBLE_PROPERTY_LABEL, text, -1);
}
static inline GtkWidget *styled(GtkWidget *w, const char *css)
{
    gtk_widget_add_css_class(w, css);
    return w;
}
static inline GtkWidget *label(const char *text)
{
    GtkWidget *w = gtk_label_new(text);
    gtk_label_set_xalign(GTK_LABEL(w), 0);
    gtk_label_set_ellipsize(GTK_LABEL(w), PANGO_ELLIPSIZE_END);
    return w;
}

GtkWidget *icon(const char *kind, int size);
GtkWidget *button(const char *text, const char *tip, Command cmd);
void enable_commands(void);
void actions_init(void);
void edit_address(gboolean editing);
void navigate_text(void);
void apply_filter(Pane *p);
GtkWidget *file_menu(void);
void set_contrast(gboolean on);
void invoke(Command cmd);
void popup(Pane *p, GtkWidget *relative, double x, double y, gboolean item);
void pane_init(Pane *p, const char *root, const char *name);
void pane_free(Pane *p);
void load(Pane *p);
void rescan(Pane *p);
void pause_pane(Pane *p);
void history(Pane *p, Command cmd);
void activate(Pane *p);
void go(Pane *p, const char *path);
void switch_tab(Pane *p, unsigned index);
void select_status(Pane *p);
void chrome(void);
void refresh_tree(void);
void build_window(const char *root);
void show_properties(void);
gboolean load_routes(const char *root);
void open_file(Pane *p, Entry *entry, gboolean choose);
gboolean select_name(Pane *p, const char *name);
GtkWidget *destination(const char *path, const char *title, const char *kind);

// Desktop integration is explicit. Ordinary scoped windows keep their old sidebar.
gboolean desktop_start(const char *root, gboolean serve);
void desktop_stop(void);
char *desktop_path(const char *value, gboolean uri_only);
void desktop_finish(Pane *p, gboolean delivered);
gboolean desktop_places(void);
void desktop_drives(void);
void media_start(void);
void media_stop(void);
void media_list(void);
void media_row(const char *kind, const char *name, const char *path, const char *reason);
Entry *selected(Pane *p, unsigned *count);
void mark(const char *event, Pane *p);

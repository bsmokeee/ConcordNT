// SPDX-License-Identifier: MIT
// Private test build only. Synthesize a double click on our isolated Xvfb seat.
// No host input, screen recording or global pointer query.
#include <unistd.h>
#include <glib/gstdio.h>
typedef struct _XDisplay Display;
extern Display *XOpenDisplay(const char *);
extern int XCloseDisplay(Display *);
extern unsigned long XDefaultRootWindow(Display *);
extern unsigned long gdk_x11_surface_get_xid(GdkSurface *);
extern int XTranslateCoordinates(Display *, unsigned long, unsigned long,
                                 int, int, int *, int *, unsigned long *);
extern int XTestFakeMotionEvent(Display *, int, int, int, unsigned long);
extern int XTestFakeButtonEvent(Display *, unsigned, int, unsigned long);

static GtkWidget *find(GtkWidget *widget, const char *text)
{
    if (GTK_IS_LABEL(widget) && !strcmp(gtk_label_get_text(GTK_LABEL(widget)), text))
        return widget;
    for (GtkWidget *c = gtk_widget_get_first_child(widget); c; c = gtk_widget_get_next_sibling(c)) {
        GtkWidget *found = find(c, text);
        if (found) return found;
    }
    return NULL;
}

#define DOC "Lab $ Ω.TXT"
#define MSI "Orbit Setup.msi"
#define EXE "Sprout Setup.exe"
#define OUT "/home/a04/winelab/Saved/"
#define FINISHED "Application finished."
#define INSTALLED "Installation confirmed."

static void double_click(GtkWidget *cell)
{
    char *cmdline = NULL;
    g_assert_true(g_file_get_contents("/proc/cmdline", &cmdline, NULL, NULL));
    g_assert_nonnull(strstr(cmdline, "concordnt.d13=1"));
    g_free(cmdline);
    g_assert_cmpint(geteuid(), ==, 1208);
    g_assert_cmpstr(g_getenv("D13_GUEST"), ==, "isolated");
    g_assert_cmpstr(g_getenv("DISPLAY"), ==, ":77");
    g_assert_true(gtk_widget_get_mapped(cell));
    graphene_rect_t bounds;
    g_assert_true(gtk_widget_compute_bounds(cell, app.window, &bounds));
    Display *display = XOpenDisplay(":77");
    g_assert_nonnull(display);
    GdkSurface *surface = gtk_native_get_surface(GTK_NATIVE(app.window));
    int x, y;
    unsigned long child;
    g_assert_true(XTranslateCoordinates(display, gdk_x11_surface_get_xid(surface),
                  XDefaultRootWindow(display), (int)bounds.origin.x + 10,
                  (int)(bounds.origin.y + bounds.size.height / 2), &x, &y, &child));
    g_assert_true(XTestFakeMotionEvent(display, -1, x, y, 0));
    for (int i = 0; i < 2; i++) {
        g_assert_true(XTestFakeButtonEvent(display, 1, TRUE, 30));
        g_assert_true(XTestFakeButtonEvent(display, 1, FALSE, 30));
    }
    XCloseDisplay(display);
}

static GtkWidget *button_named(const char *text)
{
    GtkWidget *label = find(app.dialog, text);
    g_assert_nonnull(label);
    GtkWidget *w = gtk_widget_get_ancestor(label, GTK_TYPE_BUTTON);
    g_assert_nonnull(w);
    g_assert_true(gtk_widget_get_sensitive(w));
    g_assert_true(gtk_widget_get_focusable(w));
    return w;
}

enum Route { DOUBLE, OPEN_MENU, CHOOSE, STALE };
static const struct {
    enum Route route;
    const char *name, *action, *message;
} cases[] = {
    { DOUBLE, DOC, "Open with Native Notes", FINISHED },
    { OPEN_MENU, "Denied Ω.TXT", NULL, "Access denied. Check your permissions." },
    { OPEN_MENU, "Unknown.xyz", NULL, "Unsupported file. No approved route." },
    { OPEN_MENU, "Link", NULL, "Unsupported location or item. Choose a reviewed file in the root folder." },
    { CHOOSE, MSI, NULL, "Open with is for documents. Use Open to review this program." },
    { OPEN_MENU, MSI, "Install Orbit", NULL },
    { OPEN_MENU, EXE, "Install Sprout", NULL },
    { STALE, EXE, "Install Sprout", "The selection or handler changed. Choose the file again." },
    { OPEN_MENU, "Console with spaces.elf", "Run Linux console", FINISHED },
    { CHOOSE, DOC, "Open with Windows Notes", FINISHED },
    { CHOOSE, DOC, "Open with Windows Notes", FINISHED },
    { OPEN_MENU, "Console with spaces.exe", "Run Windows console", FINISHED },
    { DOUBLE, MSI, "Install Orbit", INSTALLED },
    { OPEN_MENU, EXE, "Install Sprout", INSTALLED },
    { OPEN_MENU, DOC, "Open with Native Notes", NULL }
};

static gboolean drive(gpointer unused)
{
    (void)unused;
    static unsigned index, phase, delay;
    Pane *p = app.active;
    if (app.dispatching) return G_SOURCE_CONTINUE;
    g_assert_cmpuint(++delay, <, 185);
    if (p->timer) return G_SOURCE_CONTINUE;
    g_assert_cmpint(p->error, ==, 0);
    if (index == G_N_ELEMENTS(cases)) {
        g_print("D13 UI checks passed\n");
        g_main_loop_quit(app.loop);
        return G_SOURCE_REMOVE;
    }
    const char *name = cases[index].name;
    const char *action = cases[index].action;
    const char *message = cases[index].message;
    enum Route route = cases[index].route;
    if (!phase) {
        if (app.dialog) return G_SOURCE_CONTINUE;
        g_assert_cmpstr(g_getenv("LC_ALL"), ==, "C.UTF-8");
        g_print("BEGIN %u %s\n", index, name);
        fflush(stdout);
        if (route == DOUBLE) {
            GtkWidget *cell = find(p->grid, name);
            if (!cell || !gtk_widget_get_mapped(cell) || gtk_widget_get_height(cell) < 1)
                return G_SOURCE_CONTINUE;
            double_click(cell);
        } else {
            g_assert_true(select_name(p, name));
            g_assert_true(gtk_widget_activate_action(app.window,
                          route == CHOOSE ? "files.open-with" : "files.open", NULL));
        }
        phase++;
        return G_SOURCE_CONTINUE;
    }
    if (!app.dialog) return G_SOURCE_CONTINUE;
    if (phase == 1 && action) {
        GtkWidget *cancel = button_named("Cancel");
        g_assert_true(gtk_window_get_focus(GTK_WINDOW(app.dialog)) == cancel);
        GtkWidget *choice = button_named(action);
        if (route == CHOOSE) button_named("Open with Native Notes");
        if (g_str_has_prefix(action, "Install "))
            g_assert_nonnull(find(app.dialog, "Install for this user? This changes the application profile."));
        if (route == STALE) g_assert_true(select_name(p, DOC));
        g_signal_emit_by_name(message ? choice : cancel, "clicked");
        if (message) {
            phase++;
            return G_SOURCE_CONTINUE;
        }
    }
    if (message) {
        g_assert_nonnull(find(app.dialog, message));
        g_signal_emit_by_name(button_named("Close"), "clicked");
    }
    if (route == STALE)
        g_assert_false(g_file_test("/home/a04/winelab/.concordnt-apps", G_FILE_TEST_EXISTS));
    if (index == 9) g_assert_cmpint(g_rename(OUT "Windows Ω.TXT", OUT "First Ω.TXT"), ==, 0);
    g_print("PASS %u %s %s\n", index,
            route == DOUBLE ? "double-click" : route == CHOOSE ? "Open with" : "Open",
            message ? message : "Cancel");
    fflush(stdout);
    index++;
    phase = delay = 0;
    return G_SOURCE_CONTINUE;
}

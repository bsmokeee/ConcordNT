// SPDX-License-Identifier: MIT
#include "ui.h"

#define MANAGER "org.freedesktop.FileManager1"
#define METHOD(name) "<method name='" name "'><arg type='as' direction='in'/>" \
                     "<arg type='s' direction='in'/></method>"
static const char contract[] =
    "<node><interface name='" MANAGER "'>"
    METHOD("ShowFolders") METHOD("ShowItems") METHOD("ShowItemProperties")
    "</interface></node>";

static char *scope;
static GDBusConnection *bus;
static guint registration;
static GtkWidget *devices;

// Describe one request at a time. The pane cancels it whenever its reader
// generation is superseded, including on filesystem notification.
static GDBusMethodInvocation *request;
static Pane *target;
static char *item;
static gboolean properties;
static guint deadline;

static gboolean ordinary(const char *path)
{
    if (!path || path[0] != '/' || strlen(path) >= 4096 || !clean_name(path)) return FALSE;
    for (const char *p = path + 1; *p;) {
        size_t len = strcspn(p, "/");
        if (!len || (len == 1 && *p == '.') || (len == 2 && !strncmp(p, "..", 2)))
            return FALSE;
        p += len;
        if (*p) p++;
    }
    return TRUE;
}

// Startup root and mount topology are trusted, as in the scoped reader.
// Convert only syntax here. The worker still opens every component no-follow.
char *desktop_path(const char *value, gboolean uri_only)
{
    if (!scope || !value || strlen(value) > 12296) return NULL;
    char *path = NULL;
    if (g_str_has_prefix(value, "file:///") && !strpbrk(value, "?#"))
        path = g_filename_from_uri(value, NULL, NULL);
    else if (!uri_only && *value == '/')
        path = g_strdup(value);
    if (!ordinary(path)) {
        g_free(path);
        return NULL;
    }
    size_t n = strlen(path), len = strlen(scope);
    if (n > 1 && path[n-1] == '/') path[n-1] = 0;
    const char *relative = NULL;
    if (len == 1) relative = path + 1;
    else if (!strcmp(path, scope)) relative = "";
    else if (!strncmp(path, scope, len) && path[len] == '/') relative = path + len + 1;
    char *result = g_strdup(relative);
    g_free(path);
    return result;
}

static void refuse(GDBusMethodInvocation *call)
{
    g_dbus_method_invocation_return_error_literal(call, G_DBUS_ERROR, G_DBUS_ERROR_FAILED,
                                                 "Cannot show this location in Explorer.");
}

void desktop_finish(Pane *p, gboolean delivered)
{
    if (!request || p != target) return;
    GDBusMethodInvocation *call = g_steal_pointer(&request);
    if (deadline) g_source_remove(deadline);
    deadline = 0;
    target = NULL;
    gboolean ok = delivered && p == app.active && !p->error && !app.dialog &&
                  !reader_changed(p->reader);
    if (ok && item) {
        ok = select_name(p, item);
        Entry *e = selected(p, NULL);
        ok = ok && e && e->valid && !strcmp(e->name, item);
    }
    g_clear_pointer(&item, g_free);
    if (!ok) {
        refuse(call);
        return;
    }
    gtk_window_present(GTK_WINDOW(app.window));
    gtk_widget_grab_focus(p->grid);
    if (properties) show_properties();
    g_dbus_method_invocation_return_value(call, NULL);
}

static gboolean expired(gpointer data)
{
    deadline = 0;
    desktop_finish(data, FALSE);
    return G_SOURCE_REMOVE;
}

static void handle(GDBusConnection *connection, const char *sender, const char *object,
                   const char *interface, const char *method, GVariant *params,
                   GDBusMethodInvocation *call, gpointer data)
{
    (void)connection; (void)sender; (void)object; (void)interface; (void)data;
    GVariant *uris = g_variant_get_child_value(params, 0);
    if (g_variant_n_children(uris) != 1) {
        g_variant_unref(uris);
        g_dbus_method_invocation_return_error_literal(call, G_DBUS_ERROR, G_DBUS_ERROR_NOT_SUPPORTED,
                                                     "Provide one local URI.");
        return;
    }
    const char *uri;
    g_variant_get_child(uris, 0, "&s", &uri);
    char *path = desktop_path(uri, TRUE);
    g_variant_unref(uris);
    gboolean folder = !strcmp(method, "ShowFolders");
    if (!path || (!folder && !*path) || !app.active || app.dialog || request ||
        (!app.hidden && (*path == '.' || strstr(path, "/.")))) {
        g_free(path);
        refuse(call);
        return;
    }
    if (!folder) {
        char *slash = strrchr(path, '/');
        item = g_strdup(slash ? slash + 1 : path);
        if (slash) *slash = 0;
        else *path = 0;
    }
    Pane *p = app.active;
    g_clear_pointer(&p->restore, g_free);
    if (!strcmp(tab(p)->path, path)) load(p);
    else go(p, path);
    g_free(path);
    properties = !strcmp(method, "ShowItemProperties");
    target = p;
    request = call;
    deadline = g_timeout_add_seconds(10, expired, p);
}

static gboolean serve_manager(void)
{
    // Register before requesting the name. Never replace another provider or
    // remain queued after a conflict. This startup check precedes the GTK loop.
    static const GDBusInterfaceVTable table = { .method_call = handle };
    GDBusNodeInfo *node = g_dbus_node_info_new_for_xml(contract, NULL);
    if (!node) return FALSE;
    bus = g_bus_get_sync(G_BUS_TYPE_SESSION, NULL, NULL);
    if (bus)
        registration = g_dbus_connection_register_object(bus, "/org/freedesktop/FileManager1",
                           node->interfaces[0], &table, NULL, NULL, NULL);
    g_dbus_node_info_unref(node);
    if (!registration) return FALSE;
    GVariant *reply = g_dbus_connection_call_sync(bus, "org.freedesktop.DBus", "/org/freedesktop/DBus",
        "org.freedesktop.DBus", "RequestName", g_variant_new("(su)", MANAGER, 4u), // DO_NOT_QUEUE
        G_VARIANT_TYPE("(u)"), G_DBUS_CALL_FLAGS_NONE, 3000, NULL, NULL);
    if (!reply) return FALSE;
    guint result;
    g_variant_get(reply, "(u)", &result);
    g_variant_unref(reply);
    return result == 1; // PRIMARY_OWNER
}

gboolean desktop_start(const char *root, gboolean serve)
{
    if (!ordinary(root)) return FALSE;
    scope = g_strdup(root);
    size_t n = strlen(scope);
    if (n > 1 && scope[n-1] == '/') scope[n-1] = 0;
    if (serve && !serve_manager()) {
        desktop_stop();
        return FALSE;
    }
    media_start();
    return TRUE;
}

void desktop_stop(void)
{
    if (!scope) return;
    desktop_finish(target, FALSE);
    if (registration) g_dbus_connection_unregister_object(bus, registration);
    registration = 0;
    g_clear_object(&bus); // Session connection ends with the window process.
    media_stop();
    g_clear_object(&devices);
    g_clear_pointer(&scope, g_free);
}

gboolean desktop_places(void)
{
    if (!scope) return FALSE;
    static const struct { GUserDirectory dir; const char *label; } places[] = {
        { G_USER_DIRECTORY_DESKTOP, "Desktop" }, { G_USER_DIRECTORY_DOWNLOAD, "Downloads" },
        { G_USER_DIRECTORY_DOCUMENTS, "Documents" }, { G_USER_DIRECTORY_PICTURES, "Pictures" },
        { G_USER_DIRECTORY_MUSIC, "Music" }, { G_USER_DIRECTORY_VIDEOS, "Videos" }
    };
    for (unsigned i = 0; i < G_N_ELEMENTS(places); i++) {
        char *path = desktop_path(g_get_user_special_dir(places[i].dir), FALSE);
        if (path && *path)
            add(app.tree, styled(destination(path, places[i].label, "folder"), "child"));
        g_free(path);
    }
    return TRUE;
}

void media_row(const char *kind, const char *name, const char *path, const char *reason)
{
    char *relative = desktop_path(path, FALSE);
    char *title = g_strdup_printf("%s · %s", kind,
                                  name && *name && clean_name(name) ? name : "Unnamed");
    if (relative) {
        add(devices, destination(relative, title, "folder"));
    } else {
        char *note = g_strdup_printf("%s — %s", title, reason ? reason : "Outside scope");
        GtkWidget *row = label(note);
        named(row, note);
        gtk_widget_set_tooltip_text(row, note);
        add(devices, row);
        g_free(note);
    }
    g_free(relative);
    g_free(title);
}

void desktop_drives(void)
{
    if (!scope || !app.tree) return;
    if (!devices) devices = g_object_ref_sink(box(GTK_ORIENTATION_VERTICAL, 0));
    if (!gtk_widget_get_parent(devices)) add(app.tree, devices);
    GtkWidget *child;
    while ((child = gtk_widget_get_first_child(devices)))
        gtk_box_remove(GTK_BOX(devices), child);
    add(devices, gtk_separator_new(GTK_ORIENTATION_HORIZONTAL));
    add(devices, label("Devices and drives"));
    media_list();
}

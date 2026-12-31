// SPDX-License-Identifier: MIT
#define _GNU_SOURCE
#include "ui.h"
#include <glib/gstdio.h>
#include <unistd.h>

// A separate, reviewed per-user application service must be present. A file in
// the browsing root cannot supply either the policy path or an Exec line.
#define PROVIDER "/usr/libexec/concordnt/explorer-dispatch"

gboolean load_routes(const char *root)
{
    if (geteuid() == 0 || access(PROVIDER, X_OK)) return FALSE;
    char *policy = g_build_filename(g_get_user_config_dir(), "concordnt", "explorer.ini", NULL);
    GKeyFile *routes = g_key_file_new();
    gboolean ok = g_key_file_load_from_file(routes, policy, G_KEY_FILE_NONE, NULL);
    g_free(policy);
    char *scope = g_key_file_get_string(routes, "Session", "Root", NULL);
    if (!ok || g_strcmp0(scope, root) || !clean_name(root)) {
        g_key_file_unref(routes);
        g_free(scope);
        return FALSE;
    }
    app.routes = routes;
    app.root = scope;
    return TRUE;
}

typedef struct {
    Pane *pane;
    struct stat info;
    char *name, *path, *mime, *verb;
    gboolean choose;
    GtkWidget *message, *buttons, *cancel;
} Prompt;

static void release(gpointer data)
{
    Prompt *p = data;
    g_free(p->name);
    g_free(p->path);
    g_free(p->mime);
    g_free(p->verb);
    g_free(p);
}

static gboolean cancel(GtkWindow *window, gpointer data)
{
    (void)window; (void)data;
    return app.dispatching;
}

static gboolean escape(GtkEventControllerKey *key, guint symbol, guint code,
                       GdkModifierType state, gpointer data)
{
    (void)key; (void)code; (void)state;
    if (symbol != GDK_KEY_Escape) return FALSE;
    gtk_window_close(GTK_WINDOW(data));
    return TRUE;
}

static void result(Prompt *p, const char *message)
{
    app.dispatching = FALSE;
    gtk_label_set_text(GTK_LABEL(p->message), message);
    gtk_widget_set_visible(p->buttons, FALSE);
    gtk_button_set_label(GTK_BUTTON(p->cancel), "Close");
    gtk_widget_set_sensitive(p->cancel, TRUE);
    gtk_widget_grab_focus(p->cancel);
}

static void finished(GObject *source, GAsyncResult *res, gpointer data)
{
    Prompt *p = data;
    GSubprocess *child = G_SUBPROCESS(source);
    gboolean ok = g_subprocess_wait_check_finish(child, res, NULL);
    if (ok)
        result(p, !strcmp(p->verb, "Install") ? "Installation confirmed." : "Application finished.");
    else if (g_subprocess_get_if_exited(child) && g_subprocess_get_exit_status(child) == 13)
        result(p, "Access denied. Check your permissions.");
    else
        result(p, "Operation failed. Check the application and profile before trying again.");
}

static gboolean current(Prompt *p)
{
    unsigned n;
    Entry *e = selected(p->pane, &n);
    struct stat now;
    return app.active == p->pane && !*tab(p->pane)->path && !p->pane->timer &&
           !reader_changed(p->pane->reader) && n == 1 && !strcmp(e->name, p->name) &&
           !g_lstat(p->path, &now) && S_ISREG(now.st_mode) &&
           now.st_dev == p->info.st_dev && now.st_ino == p->info.st_ino &&
           now.st_ctim.tv_sec == p->info.st_ctim.tv_sec &&
           now.st_ctim.tv_nsec == p->info.st_ctim.tv_nsec;
}

// GIO determines the chosen association. Only the installed service can map
// the approved ID to a launch command. No command strings cross this boundary.
static gboolean permitted(Prompt *p, const char *id)
{
    if (!id) return FALSE;
    char **ids = g_key_file_get_string_list(app.routes, p->name, "Handlers", NULL, NULL);
    gboolean ok = ids && g_strv_contains((const char * const *)ids, id);
    g_strfreev(ids);
    return ok && g_key_file_has_key(app.routes, "Names", id, NULL);
}

static gboolean registered(Prompt *p, const char *id)
{
    if (!permitted(p, id)) return FALSE;
    GList *apps = p->choose ? g_app_info_get_all_for_type(p->mime) : NULL;
    if (!p->choose) {
        GAppInfo *choice = g_app_info_get_default_for_type(p->mime, FALSE);
        if (choice) apps = g_list_prepend(NULL, choice);
    }
    gboolean found = FALSE;
    for (GList *l = apps; l; l = l->next)
        if (!g_strcmp0(g_app_info_get_id(l->data), id)) found = TRUE;
    g_list_free_full(apps, g_object_unref);
    return found;
}

static void approve(GtkButton *button, gpointer data)
{
    Prompt *p = data;
    const char *id = g_object_get_data(G_OBJECT(button), "handler");
    if (app.dispatching || !gtk_widget_get_visible(p->buttons)) return;
    if (!current(p) || !registered(p, id)) {
        result(p, "The selection or handler changed. Choose the file again.");
        return;
    }
    GSubprocess *child = g_subprocess_new(G_SUBPROCESS_FLAGS_NONE, NULL,
                                          PROVIDER, p->verb, id, p->path, NULL);
    if (!child) {
        result(p, "Application service unavailable.");
        return;
    }
    app.dispatching = TRUE;
    gtk_label_set_text(GTK_LABEL(p->message), "Working…");
    gtk_widget_set_visible(p->buttons, FALSE);
    gtk_widget_set_sensitive(p->cancel, FALSE);
    g_subprocess_wait_check_async(child, NULL, finished, p);
    g_object_unref(child);
}

static gboolean option(Prompt *p, GAppInfo *handler)
{
    const char *id = g_app_info_get_id(handler);
    if (!permitted(p, id)) return FALSE;
    char *name = g_key_file_get_string(app.routes, "Names", id, NULL);
    if (!name || !*name || !clean_name(name)) {
        g_free(name);
        return FALSE;
    }
    char *text = g_strdup_printf("%s %s", !strcmp(p->verb, "Open") ? "Open with" : p->verb, name);
    GtkWidget *button = gtk_button_new_with_label(text);
    g_object_set_data_full(G_OBJECT(button), "handler", g_strdup(id), g_free);
    g_signal_connect(button, "clicked", G_CALLBACK(approve), p);
    add(p->buttons, button);
    g_free(text);
    g_free(name);
    return TRUE;
}

static void choices(Prompt *p)
{
    p->mime = g_key_file_get_string(app.routes, p->name, "Type", NULL);
    p->verb = g_key_file_get_string(app.routes, p->name, "Verb", NULL);
    gboolean open = !g_strcmp0(p->verb, "Open");
    gboolean install = !g_strcmp0(p->verb, "Install");
    if (!p->mime || !*p->mime || (!open && !install && g_strcmp0(p->verb, "Run"))) {
        result(p, "Unsupported file. No approved route.");
        return;
    }
    if (p->choose && !open) {
        result(p, "Open with is for documents. Use Open to review this program.");
        return;
    }
    const char *warning = install ? "Install for this user? This changes the application profile." :
                          open ? "Open this document once? Your default will stay the same." :
                                 "Run this application with your permissions?";
    gtk_label_set_text(GTK_LABEL(p->message), warning);
    gboolean offered = FALSE;
    if (p->choose) {
        GList *apps = g_app_info_get_all_for_type(p->mime);
        for (GList *l = apps; l; l = l->next) offered |= option(p, l->data);
        g_list_free_full(apps, g_object_unref);
    } else {
        GAppInfo *handler = g_app_info_get_default_for_type(p->mime, FALSE);
        if (handler) offered = option(p, handler);
        g_clear_object(&handler);
    }
    if (!offered) result(p, "No approved handler for this choice.");
}

void open_file(Pane *pane, Entry *entry, gboolean choose)
{
    if (!app.routes || app.dialog || !entry || app.dispatching) return;
    Prompt *p = g_new0(Prompt, 1);
    p->pane = pane;
    p->name = g_strdup(entry->name);
    p->info = entry->info;
    p->path = g_build_filename(app.root, p->name, NULL);
    p->choose = choose;
    app.dialog = gtk_window_new();
    GtkWindow *w = GTK_WINDOW(app.dialog);
    g_object_add_weak_pointer(G_OBJECT(w), (gpointer *)&app.dialog);
    g_object_set_data_full(G_OBJECT(w), "route", p, release);
    gtk_window_set_title(w, choose ? "Open with" : "Open");
    gtk_window_set_modal(w, TRUE);
    gtk_window_set_transient_for(w, GTK_WINDOW(app.window));
    gtk_window_set_default_size(w, 420, -1);
    g_signal_connect(w, "close-request", G_CALLBACK(cancel), NULL);
    GtkEventController *keys = gtk_event_controller_key_new();
    g_signal_connect(keys, "key-pressed", G_CALLBACK(escape), w);
    gtk_widget_add_controller(app.dialog, keys);
    if (gtk_widget_has_css_class(app.window, "contrast")) styled(app.dialog, "contrast");
    GtkWidget *body = styled(box(GTK_ORIENTATION_VERTICAL, 12), "property");
    gtk_window_set_child(w, body);
    GtkWidget *file = gtk_label_new(entry->label);
    gtk_label_set_wrap(GTK_LABEL(file), TRUE);
    gtk_label_set_wrap_mode(GTK_LABEL(file), PANGO_WRAP_WORD_CHAR);
    gtk_label_set_xalign(GTK_LABEL(file), 0);
    add(body, file);
    p->message = gtk_label_new(NULL);
    gtk_label_set_wrap(GTK_LABEL(p->message), TRUE);
    gtk_label_set_xalign(GTK_LABEL(p->message), 0);
    add(body, p->message);
    p->buttons = box(GTK_ORIENTATION_VERTICAL, 6);
    add(body, p->buttons);
    p->cancel = gtk_button_new_with_label("Cancel");
    g_signal_connect_swapped(p->cancel, "clicked", G_CALLBACK(gtk_window_close), w);
    add(body, p->cancel);
    if (!entry->valid || !S_ISREG(p->info.st_mode) || !clean_name(p->name) || *tab(pane)->path)
        result(p, "Unsupported location or item. Choose a reviewed file in the root folder.");
    else if (!current(p))
        result(p, "The selection changed. Choose the file again.");
    else if (access(p->path, R_OK))
        result(p, "Access denied. Check your permissions.");
    else
        choices(p);
    gtk_window_set_focus(w, p->cancel);
    gtk_window_present(w);
}

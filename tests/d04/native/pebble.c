// SPDX-License-Identifier: MIT
// One original GTK application for the private D04 desktop.
#include <gtk/gtk.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static GtkWindow *window;
static GMainLoop *loop;
static const char *waiting = "ready";

#if defined(D04_NOTE) && defined(D04_ACTIVATE)
static GtkWidget *content(void)
{
    GtkWidget *frame = gtk_window_get_child(window);
    GtkWidget *view = gtk_widget_get_last_child(frame);
    if (!GTK_IS_TEXT_VIEW(view)) exit(6);
    return view;
}

static gboolean taskbar_key(GtkEventControllerKey *controller, guint key, guint code,
                            GdkModifierType state, gpointer data)
{
    (void)controller;
    (void)code;
    (void)data;
    if ((key != GDK_KEY_t && key != GDK_KEY_T) ||
        (state & gtk_accelerator_get_default_mod_mask()) != GDK_SUPER_MASK ||
        !gtk_window_is_active(window) || !gtk_widget_has_focus(content()))
        return FALSE;

    // The shell decides whether this private task still owns focus.
    // Send no text, key data, window ID or command.
    FILE *signal = fopen("taskbar", "wx");
    if (signal) {
        if (fclose(signal)) g_warning("Taskbar request incomplete");
    } else if (errno != EEXIST) g_warning("Taskbar request unavailable");
    return TRUE;
}

static void frame_note(GtkWidget *view)
{
    GtkCssProvider *style = gtk_css_provider_new();
    gtk_css_provider_load_from_string(style,
        ".pebble-frame { background: white; border: 1px solid #666666; }"
        ".pebble-frame:focus-within { border-color: #005a9e; }"
        ".pebble-title { color: #202020; padding: 0 10px; min-height: 28px;"
        " border-bottom: 1px solid #dddddd; }");
    gtk_style_context_add_provider_for_display(gtk_widget_get_display(view),
        GTK_STYLE_PROVIDER(style), GTK_STYLE_PROVIDER_PRIORITY_APPLICATION);
    g_object_unref(style);

    GtkWidget *frame = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
    GtkWidget *title = gtk_label_new(gtk_window_get_title(window));
    gtk_widget_add_css_class(frame, "pebble-frame");
    gtk_widget_add_css_class(title, "pebble-title");
    gtk_label_set_xalign(GTK_LABEL(title), 0);
    gtk_widget_set_vexpand(view, TRUE);
    gtk_accessible_update_property(GTK_ACCESSIBLE(view),
        GTK_ACCESSIBLE_PROPERTY_LABEL, "Pebble note", -1);
    gtk_box_append(GTK_BOX(frame), title);
    gtk_box_append(GTK_BOX(frame), view);
    gtk_window_set_child(window, frame);
    gtk_window_set_focus(window, view);
    GtkEventController *keys = gtk_event_controller_key_new();
    gtk_event_controller_set_propagation_phase(keys, GTK_PHASE_CAPTURE);
    g_signal_connect(keys, "key-pressed", G_CALLBACK(taskbar_key), NULL);
    gtk_widget_add_controller(view, keys);
}

static void check_frame(void)
{
    GtkWidget *view = content();
    GtkWidget *title = gtk_widget_get_first_child(gtk_window_get_child(window));
    if (!GTK_IS_LABEL(title) || strcmp(gtk_label_get_text(GTK_LABEL(title)), "Pebble") ||
        !gtk_widget_get_mapped(title) || gtk_widget_get_focusable(title) ||
        gtk_widget_get_height(title) < 28 || !gtk_widget_get_mapped(view) ||
        gtk_widget_get_height(view) <= 0 || gtk_window_get_focus(window) != view) exit(6);
    g_print("Pebble GTK frame mapped, Pebble title and note focus\n");
}
#elif defined(D04_NOTE) || defined(D04_ACTIVATE)
static GtkWidget *content(void)
{
    return gtk_window_get_child(window);
}
#endif

#ifdef D04_NOTE
// Only fixed test text lives here. No note content crosses the channel.
static GtkTextBuffer *draft;
static unsigned changes;
static const char initial_note[] = "Review\nCafé draft ready\nFinish";
#ifdef D04_ACTIVATE
static gboolean typing;
static unsigned checked;
#endif
static GtkWindow *question;
static GtkWidget *keep, *discard;
static gboolean taskbar_close, announced;
static unsigned decision;

static void changed(GtkTextBuffer *buffer, gpointer data)
{
    (void)buffer;
    (void)data;
    changes++;
}

static void check_note(const char *expected, int offset)
{
    GtkTextIter start, end, caret;
    gtk_text_buffer_get_bounds(draft, &start, &end);
    char *text = gtk_text_buffer_get_text(draft, &start, &end, TRUE);
    gtk_text_buffer_get_iter_at_mark(draft, &caret, gtk_text_buffer_get_insert(draft));
    if (strcmp(text, expected) || !gtk_text_buffer_get_modified(draft) ||
        gtk_text_buffer_get_has_selection(draft) || gtk_text_iter_get_line(&caret) != 1 ||
        gtk_text_iter_get_line_offset(&caret) != offset) exit(6);
    g_free(text);
}

static void edit_note(gboolean resume)
{
    GtkWidget *child = content();
    if (!gtk_widget_get_mapped(child)) exit(6);
    GtkTextBuffer *current = gtk_text_view_get_buffer(GTK_TEXT_VIEW(child));
    if (!resume) {
        if (draft || gtk_text_buffer_get_char_count(current)) exit(6);
        draft = g_object_ref(current);
        gtk_text_buffer_insert_at_cursor(draft, initial_note, -1);
        GtkTextIter caret;
        gtk_text_buffer_get_iter_at_line_offset(draft, &caret, 1, 10);
        gtk_text_buffer_place_cursor(draft, &caret);
        check_note(initial_note, 10);
        g_signal_connect(draft, "changed", G_CALLBACK(changed), NULL);
        waiting = "edited";
    } else {
        if (current != draft || changes) exit(6);
        check_note(initial_note, 10);
#ifdef D04_ACTIVATE
        if (typing || !gtk_window_is_active(window) || !gtk_widget_has_focus(child)) exit(6);
        typing = TRUE;
        waiting = "typing";
#else
        gtk_text_buffer_insert_at_cursor(draft, "!", -1);
        check_note("Review\nCafé draft! ready\nFinish", 11);
        if (changes != 1) exit(6);
        waiting = "continued";
#endif
    }
}

#ifdef D04_ACTIVATE
// Wait for each real GtkTextView edit before the driver sends another key.
// A duplicate change, moved cursor or edit to another buffer fails the run.
static void check_typing(void)
{
    GtkWidget *child = content();
    if (!gtk_window_is_active(window) || !gtk_widget_has_focus(child) ||
        gtk_text_view_get_buffer(GTK_TEXT_VIEW(child)) != draft) exit(6);
    if (changes == checked) return;
    if (changes != checked + 1 || changes > 3) exit(6);
    checked = changes;
    if (checked == 2) {
        check_note(initial_note, 10);
        waiting = "erased";
    } else {
        check_note("Review\nCafé drafts ready\nFinish", 11);
        waiting = checked == 1 ? "typed" : "continued";
        if (checked == 3) typing = FALSE;
    }
}
#endif

#ifdef D04_ACTIVATE
static gboolean return_to_editor(gpointer data)
{
    (void)data;
    if (question || g_strcmp0(waiting, "kept")) return G_SOURCE_REMOVE;
    gtk_window_present(window);
    gtk_widget_grab_focus(content());
    GdkSurface *surface = gtk_native_get_surface(GTK_NATIVE(window));
    if (!surface || !GDK_IS_TOPLEVEL(surface)) exit(6);
    gdk_toplevel_focus(GDK_TOPLEVEL(surface), GDK_CURRENT_TIME);
    return G_SOURCE_REMOVE;
}
#endif

static gboolean keep_draft(GtkWindow *dialog, gpointer data)
{
    (void)dialog;
    (void)data;
    question = NULL;
#ifdef D04_ACTIVATE
    if (taskbar_close) {
        // Let GTK destroy the modal before returning focus once.
        g_idle_add(return_to_editor, NULL);
    } else
#endif
    {
        gtk_window_present(window);
        gtk_widget_grab_focus(content());
    }
    if (taskbar_close) waiting = "kept";
    taskbar_close = FALSE;
    return FALSE;
}

static void choose(GtkButton *button, gpointer data)
{
    (void)data;
    if (GTK_WIDGET(button) == keep) {
        if (draft && taskbar_close) g_print("Pebble GTK chose Keep editing\n");
        gtk_window_close(question);
        return;
    }
    if (GTK_WIDGET(button) == discard) {
        if (draft && taskbar_close) g_print("Pebble GTK chose Discard\n");
        gtk_window_destroy(question);
        question = NULL;
        gtk_window_destroy(window);
        g_main_loop_quit(loop);
    }
}

static gboolean question_key(GtkEventControllerKey *controller, guint key, guint code,
                             GdkModifierType state, gpointer data)
{
    (void)controller;
    (void)code;
    (void)data;
    if (state & gtk_accelerator_get_default_mod_mask()) return FALSE;
    if (draft && taskbar_close && announced) {
        GtkWidget *focus = gtk_window_get_focus(question);
        if (focus != keep && focus != discard) exit(6);
        const char *name = NULL;
        if (key == GDK_KEY_Escape) name = "Escape";
        else if (key == GDK_KEY_Return) name = "Enter";
        else if (key == GDK_KEY_space) name = "Space";
        if (name) g_print("Pebble GTK %s on %s\n", name,
                          focus == keep ? "Keep editing" : "Discard");
    }
    if (key != GDK_KEY_Escape) return FALSE;
    gtk_window_close(question);
    return TRUE;
}

static void confirm_close(void)
{
    if (question) {
        gtk_window_present(question);
        return;
    }
    question = GTK_WINDOW(gtk_window_new());
    gtk_window_set_title(question, "Pebble - Unsaved note");
    gtk_window_set_transient_for(question, window);
    gtk_window_set_modal(question, TRUE);
    GtkWidget *box = gtk_box_new(GTK_ORIENTATION_VERTICAL, 12);
    gtk_window_set_child(question, box);
    gtk_widget_set_margin_top(box, 16);
    gtk_widget_set_margin_bottom(box, 16);
    gtk_widget_set_margin_start(box, 16);
    gtk_widget_set_margin_end(box, 16);
    gtk_box_append(GTK_BOX(box), gtk_label_new("Discard unsaved changes to this note?"));
    GtkWidget *actions = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 8);
    gtk_box_append(GTK_BOX(box), actions);
    keep = gtk_button_new_with_label("Keep editing");
    discard = gtk_button_new_with_label("Discard");
    gtk_box_append(GTK_BOX(actions), keep);
    gtk_box_append(GTK_BOX(actions), discard);
    g_signal_connect(keep, "clicked", G_CALLBACK(choose), NULL);
    g_signal_connect(discard, "clicked", G_CALLBACK(choose), NULL);
    g_signal_connect(question, "close-request", G_CALLBACK(keep_draft), NULL);
    GtkEventController *keys = gtk_event_controller_key_new();
    gtk_event_controller_set_propagation_phase(keys, GTK_PHASE_CAPTURE);
    g_signal_connect(keys, "key-pressed", G_CALLBACK(question_key), NULL);
    gtk_widget_add_controller(GTK_WIDGET(question), keys);
    gtk_window_set_default_widget(question, keep);
    gtk_window_set_focus(question, keep);
    announced = FALSE;
    decision++;
    gtk_window_present(question);
}
#endif

static gboolean done(GtkWindow *self, gpointer data)
{
    (void)self;
    (void)data;
#ifdef D04_NOTE
    GtkTextView *editor = GTK_TEXT_VIEW(content());
    if (gtk_text_buffer_get_modified(gtk_text_view_get_buffer(editor))) {
        confirm_close();
        return TRUE;
    }
#endif
    g_main_loop_quit(loop);
    return FALSE;
}

static gboolean requested(const char *file)
{
    if (unlink(file) == 0) return TRUE;
    if (errno != ENOENT) exit(4);
    return FALSE;
}

#ifdef D04_NOTE
// Announce each mapped question once for this guest's fixed edit.
static void drive_question(void)
{
    if (!draft || !taskbar_close || !gtk_widget_get_mapped(GTK_WIDGET(question))) return;
    if (!announced) {
        if (!gtk_window_get_modal(question) || gtk_window_get_transient_for(question) != window ||
            gtk_window_get_default_widget(question) != keep || gtk_window_get_focus(question) != keep ||
            !gtk_widget_get_mapped(keep) || !gtk_widget_get_mapped(discard)) exit(6);
        g_autofree char *name = g_strdup_printf("question-%u", decision);
        FILE *ack = fopen(name, "wx");
        if (!ack || fclose(ack)) exit(5);
        announced = TRUE;
        g_print("Pebble GTK question %u, Keep editing focused\n", decision);
        return;
    }
#ifndef D04_ACTIVATE
    // Earlier note-only guests have no paired desktop focus driver.
    g_autofree char *dismiss = g_strdup_printf("dismiss-%u", decision);
    g_autofree char *stay = g_strdup_printf("keep-%u", decision);
    g_autofree char *drop = g_strdup_printf("discard-%u", decision);
    if (requested(dismiss)) gtk_window_close(question);
    else if (requested(stay)) g_signal_emit_by_name(keep, "clicked");
    else if (requested(drop)) g_signal_emit_by_name(discard, "clicked");
#endif
}
#endif

static gboolean tick(gpointer data)
{
    (void)data;
    GtkWidget *widget = GTK_WIDGET(window);
    if (requested("close")) {
#ifdef D04_NOTE
        taskbar_close = TRUE;
#endif
        gtk_window_close(window);
#ifdef D04_NOTE
        if (question) return G_SOURCE_CONTINUE;
#endif
        return G_SOURCE_REMOVE;
    }
#ifdef D04_NOTE
    if (question) {
        drive_question();
        return G_SOURCE_CONTINUE;
    }
#endif
#ifdef D04_ACTIVATE
    static unsigned focus_ticks;
#ifdef D04_NOTE
    if (typing && !waiting) {
        check_typing();
        if (!waiting) return G_SOURCE_CONTINUE;
    }
#endif
    if (focus_ticks) {
        gboolean active = gtk_widget_get_mapped(widget) && gtk_window_is_active(window) &&
                          gtk_widget_has_focus(content());
        if (!active && --focus_ticks) return G_SOURCE_CONTINUE;
        focus_ticks = 0;
        FILE *ack = fopen(active ? "active" : "inactive", "wx");
        if (!ack || fclose(ack)) exit(5);
        return G_SOURCE_CONTINUE;
    }
#endif
    if (waiting) {
        gboolean hidden = !strcmp(waiting, "hidden");
        if (hidden ? gtk_widget_get_mapped(widget) :
            (!gtk_widget_get_mapped(widget) || gtk_widget_get_width(widget) <= 0 ||
             gtk_widget_get_height(widget) <= 0))
            return G_SOURCE_CONTINUE;
#ifdef D04_NOTE
#ifdef D04_ACTIVATE
        if (!strcmp(waiting, "ready")) check_frame();
#endif
        if (!strcmp(waiting, "kept")) {
            GtkWidget *child = content();
            if (!gtk_widget_get_mapped(child) || gtk_window_get_focus(window) != child) exit(6);
#ifdef D04_ACTIVATE
            static unsigned ticks;
            if (!gtk_window_is_active(window) || !gtk_widget_has_focus(child)) {
                if (++ticks >= 20) exit(6);
                return G_SOURCE_CONTINUE;
            }
            ticks = 0;
            if (draft && !changes) {
                if (gtk_text_view_get_buffer(GTK_TEXT_VIEW(child)) != draft) exit(6);
                check_note(initial_note, 10);
                g_print("Pebble GTK returned to line 2 offset 10\n");
            }
#endif
        }
#endif
        FILE *ack = fopen(waiting, "wx");
        if (!ack || fclose(ack)) exit(5);
        g_print("Pebble GTK %s\n", waiting);
        waiting = NULL;
#ifdef D04_ACTIVATE
    } else if (requested("activate")) {
        if (gtk_widget_get_mapped(widget)) gtk_window_present(window);
        focus_ticks = 20;
#endif
    } else if (requested("hide")) {
        gtk_widget_set_visible(widget, FALSE);
        waiting = "hidden";
    } else if (requested("restore")) {
        gtk_window_present(window);
        waiting = "visible";
#ifdef D04_NOTE
    } else if (requested("edit")) {
        edit_note(FALSE);
    } else if (requested("continue")) {
        edit_note(TRUE);
#endif
    }
    return G_SOURCE_CONTINUE;
}

int main(int argc, char **argv)
{
    if (argc != 3 || strcmp(argv[1], "--taskbar") || strlen(argv[2]) != 16 ||
        strspn(argv[2], "0123456789abcdef") != 16 || geteuid() != 1208 ||
        g_strcmp0(g_getenv("D04_NATIVE"), "isolated") ||
        g_strcmp0(g_getenv("DISPLAY"), ":77")) return 2;
    char *directory = g_strconcat("/home/a04/winelab/d03/runtime/Pebble-", argv[2], NULL);
    int rc = chdir(directory);
    g_free(directory);
    if (rc || !gtk_init_check()) return 3;

    loop = g_main_loop_new(NULL, FALSE);
    window = GTK_WINDOW(gtk_window_new());
    gtk_window_set_title(window, "Pebble");
    gtk_window_set_default_size(window, 320, 160);
#ifdef D04_NOTE
    GtkWidget *editor = gtk_text_view_new();
    GtkTextBuffer *initial = gtk_text_view_get_buffer(GTK_TEXT_VIEW(editor));
    if (gtk_text_buffer_get_char_count(initial) || gtk_text_buffer_get_modified(initial)) exit(6);
#ifdef D04_ACTIVATE
    frame_note(editor);
#else
    gtk_window_set_child(window, editor);
#endif
    g_print("Pebble fresh blank buffer\n");
#else
    gtk_window_set_child(window, gtk_label_new("Pebble is ready."));
#endif
    g_signal_connect(window, "close-request", G_CALLBACK(done), NULL);
    gtk_window_present(window);
    g_timeout_add(100, tick, NULL);
    g_main_loop_run(loop);
    g_main_loop_unref(loop);
#ifdef D04_NOTE
    g_clear_object(&draft);
#endif
    return 0;
}

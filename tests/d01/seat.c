/* SPDX-License-Identifier: MIT */
/* Disposable headless guest only. Advance a fixed script, one line at a time. */
#define _GNU_SOURCE
#include <linux/input-event-codes.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
#include <wayland-client.h>
#include <xkbcommon/xkbcommon.h>
#include "keyboard.h"
#include "pointer.h"

static struct wl_seat *seat;
static struct zwp_virtual_keyboard_manager_v1 *km;
static struct zwlr_virtual_pointer_manager_v1 *pm;

static void bind_one(void *data, struct wl_registry *r, uint32_t id,
                     const char *name, uint32_t version)
{
    (void)data;
    (void)version;
    if (!strcmp(name, wl_seat_interface.name)) {
        if (seat) exit(2);
        seat = wl_registry_bind(r, id, &wl_seat_interface, 1);
    } else if (!strcmp(name, zwp_virtual_keyboard_manager_v1_interface.name)) {
        km = wl_registry_bind(r, id, &zwp_virtual_keyboard_manager_v1_interface, 1);
    } else if (!strcmp(name, zwlr_virtual_pointer_manager_v1_interface.name)) {
        pm = wl_registry_bind(r, id, &zwlr_virtual_pointer_manager_v1_interface, 1);
    }
}

static void removed(void *data, struct wl_registry *r, uint32_t id)
{
    (void)data;
    (void)r;
    (void)id;
}

static uint32_t now(void)
{
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts)) exit(3);
    return ts.tv_sec * 1000 + ts.tv_nsec / 1000000;
}

int main(void)
{
    const char *backend = getenv("WLR_BACKENDS");
    const char *runtime = getenv("XDG_RUNTIME_DIR");
    if (getuid() != 1208 || !backend || strcmp(backend, "headless") ||
        !runtime || strcmp(runtime, "/home/a04/desktop")) return 4;
    struct wl_display *d = wl_display_connect(NULL);
    if (!d) return 5;
    struct wl_registry *r = wl_display_get_registry(d);
    static const struct wl_registry_listener listener = {bind_one, removed};
    wl_registry_add_listener(r, &listener, NULL);
    if (wl_display_roundtrip(d) < 0 || !seat || !km || !pm) return 6;
    struct zwp_virtual_keyboard_v1 *k =
        zwp_virtual_keyboard_manager_v1_create_virtual_keyboard(km, seat);
    struct zwlr_virtual_pointer_v1 *p =
        zwlr_virtual_pointer_manager_v1_create_virtual_pointer(pm, seat);
    struct xkb_context *ctx = xkb_context_new(XKB_CONTEXT_NO_FLAGS);
    struct xkb_rule_names rules = {.layout = "us"};
    struct xkb_keymap *map = ctx ? xkb_keymap_new_from_names(ctx, &rules, 0) : NULL;
    char *text = map ? xkb_keymap_get_as_string(map, XKB_KEYMAP_FORMAT_TEXT_V1) : NULL;
    if (!text) return 7;
    size_t size = strlen(text) + 1;
    int fd = memfd_create("d01", MFD_CLOEXEC);
    if (fd < 0 || write(fd, text, size) != (ssize_t)size) return 8;
    zwp_virtual_keyboard_v1_keymap(k, WL_KEYBOARD_KEYMAP_FORMAT_XKB_V1, fd, size);
    close(fd);
    free(text);
#ifdef D04_SWITCH
    xkb_mod_index_t alt = xkb_keymap_mod_get_index(map, XKB_MOD_NAME_ALT);
    if (alt >= 32) return 11;
#endif
    xkb_keymap_unref(map);
    xkb_context_unref(ctx);

#ifdef D04_SWITCH
    const unsigned int script[] = {KEY_F1, KEY_TAB, KEY_F1, KEY_F2, KEY_TAB, KEY_F2, KEY_TAB};
#else
    const unsigned int script[] = {BTN_LEFT, KEY_F1, BTN_LEFT, KEY_F1, KEY_F2, KEY_F2};
#endif
    for (size_t i = 0; i <= sizeof(script)/sizeof(script[0]); ++i) {
        if (wl_display_roundtrip(d) < 0) return 9;
        puts("ready");
        fflush(stdout);
        if (getchar() != '\n') return 10;
        if (i == sizeof(script)/sizeof(script[0])) break;
#ifdef D04_SWITCH
        if (script[i] == KEY_TAB) {
            zwp_virtual_keyboard_v1_key(k, now(), KEY_LEFTALT, WL_KEYBOARD_KEY_STATE_PRESSED);
            zwp_virtual_keyboard_v1_modifiers(k, 1u << alt, 0, 0, 0);
            zwp_virtual_keyboard_v1_key(k, now(), KEY_TAB, WL_KEYBOARD_KEY_STATE_PRESSED);
            zwp_virtual_keyboard_v1_key(k, now(), KEY_TAB, WL_KEYBOARD_KEY_STATE_RELEASED);
            zwp_virtual_keyboard_v1_key(k, now(), KEY_LEFTALT, WL_KEYBOARD_KEY_STATE_RELEASED);
            zwp_virtual_keyboard_v1_modifiers(k, 0, 0, 0, 0);
            continue;
        }
#endif
        if (script[i] == BTN_LEFT) {
            zwlr_virtual_pointer_v1_motion_absolute(p, now(), i == 0 ? 1 : 3, 1, 4, 6);
            zwlr_virtual_pointer_v1_frame(p);
            if (wl_display_roundtrip(d) < 0) return 9;
            usleep(100000);
            /* Send an in-window motion after the cross-surface enter. */
            zwlr_virtual_pointer_v1_motion_absolute(p, now(), i == 0 ? 321 : 961, 134, 1280, 800);
            zwlr_virtual_pointer_v1_frame(p);
            if (wl_display_roundtrip(d) < 0) return 9;
            usleep(150000);
            zwlr_virtual_pointer_v1_button(p, now(), BTN_LEFT, WL_POINTER_BUTTON_STATE_PRESSED);
            zwlr_virtual_pointer_v1_frame(p);
            if (wl_display_roundtrip(d) < 0) return 9;
            usleep(75000);
            zwlr_virtual_pointer_v1_button(p, now(), BTN_LEFT, WL_POINTER_BUTTON_STATE_RELEASED);
            zwlr_virtual_pointer_v1_frame(p);
        } else {
            zwp_virtual_keyboard_v1_key(k, now(), script[i], WL_KEYBOARD_KEY_STATE_PRESSED);
            zwp_virtual_keyboard_v1_key(k, now(), script[i], WL_KEYBOARD_KEY_STATE_RELEASED);
        }
    }
    wl_display_disconnect(d);
    return 0;
}

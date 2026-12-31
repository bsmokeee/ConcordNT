// SPDX-License-Identifier: MIT
#include "ui.h"

// GVolumeMonitor belongs on the main thread. List what the user's session
// supplies. Never request a mount, poll a drive, open a device or eject it.
static GVolumeMonitor *monitor;

static void changed(GVolumeMonitor *self, GObject *device, gpointer data)
{
    (void)self; (void)device; (void)data;
    desktop_drives();
}

void media_start(void)
{
    static const char *events[] = {
        "drive-connected", "drive-changed", "drive-disconnected",
        "volume-added", "volume-changed", "volume-removed",
        "mount-added", "mount-changed", "mount-removed"
    };
    monitor = g_volume_monitor_get();
    for (unsigned i = 0; i < G_N_ELEMENTS(events); i++)
        g_signal_connect(monitor, events[i], G_CALLBACK(changed), NULL);
}

void media_stop(void)
{
    if (monitor) g_signal_handlers_disconnect_by_func(monitor, changed, NULL);
    g_clear_object(&monitor);
}

void media_list(void)
{
    GList *drives = g_volume_monitor_get_connected_drives(monitor);
    for (GList *l = drives; l; l = l->next) {
        GDrive *drive = l->data;
        char *name = g_drive_get_name(drive);
        media_row(g_drive_is_removable(drive) ? "Removable drive" : "Drive", name, NULL,
                  g_drive_has_volumes(drive) ? "See volumes" : "No available volume");
        g_free(name);
    }
    g_list_free_full(drives, g_object_unref);

    GList *volumes = g_volume_monitor_get_volumes(monitor);
    for (GList *l = volumes; l; l = l->next) {
        GVolume *volume = l->data;
        GMount *mount = g_volume_get_mount(volume);
        if (!mount) {
            char *name = g_volume_get_name(volume);
            media_row("Volume", name, NULL, "Not mounted");
            g_free(name);
        }
        g_clear_object(&mount);
    }
    g_list_free_full(volumes, g_object_unref);

    GList *mounts = g_volume_monitor_get_mounts(monitor);
    for (GList *l = mounts; l; l = l->next) {
        GMount *mount = l->data;
        if (g_mount_is_shadowed(mount)) continue;
        GFile *root = g_mount_get_root(mount);
        char *name = g_mount_get_name(mount);
        char *path = g_file_is_native(root) ? g_file_get_path(root) : NULL;
        media_row("Mount", name, path, path ? NULL : "Remote location unavailable");
        g_free(path);
        g_free(name);
        g_object_unref(root);
    }
    g_list_free_full(mounts, g_object_unref);
}

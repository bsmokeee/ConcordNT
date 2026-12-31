// SPDX-License-Identifier: MIT
// D04 guest only. Recheck preference and effective handler in a fresh process.
#include <gio/gio.h>
#include <unistd.h>

#define EXPLORER "org.concordnt.Explorer.desktop"

int main(int argc, char **argv)
{
    (void)argv;
    if (argc != 1 || geteuid() != 1208 ||
        g_strcmp0(g_getenv("D13_GUEST"), "isolated") ||
        g_strcmp0(g_get_home_dir(), "/home/a04/winelab")) return 2;

    // GIO can fall back to another registered handler. Require explicit choice too.
    g_autofree char *path = g_build_filename(g_get_user_config_dir(), "mimeapps.list", NULL);
    g_autoptr(GKeyFile) prefs = g_key_file_new();
    if (!g_key_file_load_from_file(prefs, path, G_KEY_FILE_NONE, NULL)) return 3;
    gsize count = 0;
    g_auto(GStrv) ids = g_key_file_get_string_list(prefs, "Default Applications",
                                                   "inode/directory", &count, NULL);
    if (!ids || count != 1 || g_strcmp0(ids[0], EXPLORER)) return 3;
    g_autoptr(GAppInfo) app = g_app_info_get_default_for_type("inode/directory", FALSE);
    if (!app || g_strcmp0(g_app_info_get_id(app), EXPLORER) ||
        g_strcmp0(g_app_info_get_commandline(app), "concord-explorer --desktop %u"))
        return 4;
    execl("/home/a04/build/concord-explorer", "concord-explorer", "--desktop", (char *)NULL);
    return 4;
}

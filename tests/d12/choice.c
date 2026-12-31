// SPDX-License-Identifier: MIT
#include <gio/gio.h>

int main(void)
{
    const char *type = "inode/directory";
    GAppInfo *choice = g_app_info_get_default_for_type(type, FALSE);
    g_assert_nonnull(choice);
    g_assert_cmpstr(g_app_info_get_id(choice), ==, "original.desktop");
    g_object_unref(choice);

    GList *apps = g_app_info_get_all_for_type(type);
    GAppInfo *explorer = NULL;
    for (GList *l = apps; l; l = l->next) {
        if (!g_strcmp0(g_app_info_get_id(l->data), "org.concordnt.Explorer.desktop"))
            explorer = l->data;
    }
    g_assert_nonnull(explorer);
    g_assert_true(g_app_info_supports_uris(explorer));
    char *uri = g_filename_to_uri("/home/a04/browser/Work Ω", NULL, NULL);
    GList *uris = g_list_prepend(NULL, uri);
    g_assert_true(g_app_info_launch_uris(explorer, uris, NULL, NULL));
    g_list_free_full(uris, g_free);
    g_list_free_full(apps, g_object_unref);
    return 0;
}

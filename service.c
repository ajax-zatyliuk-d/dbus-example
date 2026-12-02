#include "task-dbus.h"

#include <stdlib.h>

static void on_name_acquired(GDBusConnection *connection, const gchar *name, gpointer user_data)
{
    (void)connection;
    (void)user_data;
    g_print("Service get name: %s\n", name);
}

static void on_name_lost(GDBusConnection *connection, const gchar *name, gpointer user_data)
{
    (void)connection;
    (void)user_data;
    g_printerr("Service lost name: %s\n", name);
    exit(EXIT_FAILURE);
}

static void on_bus_acquired(GDBusConnection *connection, const gchar *name, gpointer user_data)
{
    (void)name;
    GError *error = NULL;
    GDBusInterfaceSkeleton *skeleton = G_DBUS_INTERFACE_SKELETON(user_data);

    const gboolean result = g_dbus_interface_skeleton_export(skeleton, connection, "/com/example/Tasks", &error);
    if (!result) {
        g_printerr("error: %s\n", error->message);
        g_clear_error(&error);
        exit(EXIT_FAILURE);
    }

    g_print("Export /com/example/Tasks is successfull\n");
}

static gboolean on_handle_add_task(DemoTaskManager *object, GDBusMethodInvocation *invocation, const gchar *title, gpointer user_data)
{
    guint *next_id = user_data;
    const guint id = *next_id;
    ++(*next_id);

    g_print("AddTask: title=%s, id=%u\n", title, id);
    demo_task_manager_complete_add_task(object, invocation, id);

    return TRUE;
}

int main(void)
{
    guint next_id = 1;

    GMainLoop *loop = g_main_loop_new(NULL, FALSE);
    DemoTaskManager *skeleton = demo_task_manager_skeleton_new();

    guint owner_id = g_bus_own_name(G_BUS_TYPE_SESSION, "com.example.Tasks", G_BUS_NAME_OWNER_FLAGS_DO_NOT_QUEUE, on_bus_acquired,
        on_name_acquired, on_name_lost, skeleton, NULL);
    g_signal_connect(skeleton, "handle-add-task", G_CALLBACK(on_handle_add_task), &next_id);

    g_main_loop_run(loop);

    g_bus_unown_name(owner_id);
    g_object_unref(skeleton);
    g_main_loop_unref(loop);

    return 0;
}

#include "task-dbus.h"

int main(int argc, char *argv[])
{
    if (argc != 2) {
        g_printerr("Use ./client \"command_name\"\n");
        return 1;
    }

    g_print("Command name: %s\n", argv[1]);

    GError *error = NULL;
    DemoTaskManager *proxy = demo_task_manager_proxy_new_for_bus_sync(
        G_BUS_TYPE_SESSION, G_DBUS_PROXY_FLAGS_NONE, "com.example.Tasks", "/com/example/Tasks", NULL, &error);

    if (proxy == NULL) {
        g_printerr("error: %s\n", error->message);
        g_clear_error(&error);

        return 1;
    }

    g_print("Proxy created\n");

    guint id;
    gboolean result = demo_task_manager_call_add_task_sync(proxy, argv[1], &id, NULL, &error);
    if (!result) {
        g_printerr("error: %s\n", error->message);
        g_clear_error(&error);
        g_object_unref(proxy);

        return 1;
    }

    g_print("Id of task: %u\n", id);
    g_object_unref(proxy);

    return 0;
}

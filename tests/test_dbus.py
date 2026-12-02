"""Check the XML contract and both processes; run on a private bus with make test."""

from contextlib import contextmanager
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
BUS_NAME = "com.example.Tasks"
OBJECT_PATH = "/com/example/Tasks"


def run(*args):
    return subprocess.run(
        args, cwd=ROOT, text=True, capture_output=True, timeout=10
    )


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


class DBusExampleTest(unittest.TestCase):
    @contextmanager
    def running_service(self):
        with tempfile.TemporaryFile(mode="w+", encoding="utf-8") as log:
            service = subprocess.Popen(
                [str(ROOT / "service")],
                cwd=ROOT,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
            try:
                ready = run(
                    "gdbus", "wait", "--session", "--timeout=5", BUS_NAME
                )
                log.seek(0)
                self.assertEqual(ready.returncode, 0, ready.stderr + log.read())
                self.assertIsNone(service.poll(), "Service exited during startup")
                yield service, log
            finally:
                stop(service)

    def test_generated_code_matches_xml(self):
        with tempfile.TemporaryDirectory(prefix="task-dbus-codegen-") as output:
            generated = run(
                "gdbus-codegen",
                "--interface-prefix", "com.example.",
                "--c-namespace", "Demo",
                "--generate-c-code", "task-dbus",
                "--output-directory", output,
                str(ROOT / "task-manager.xml"),
            )
            self.assertEqual(generated.returncode, 0, generated.stderr)
            for filename in ("task-dbus.h", "task-dbus.c"):
                with self.subTest(file=filename):
                    self.assertEqual(
                        (Path(output) / filename).read_bytes(),
                        (ROOT / filename).read_bytes(),
                        "Generated files are stale; run make generate",
                    )

    def test_client_requires_one_title(self):
        for arguments in ((), ("one", "two")):
            with self.subTest(arguments=arguments):
                result = run(str(ROOT / "client"), *arguments)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn("Use ./client", result.stderr)
                self.assertNotIn("Id of task:", result.stdout)

    def test_add_task_lifecycle(self):
        with self.running_service() as (service, log):
            introspection = run(
                "gdbus", "introspect", "--session",
                "--dest", BUS_NAME, "--object-path", OBJECT_PATH,
            )
            self.assertEqual(introspection.returncode, 0, introspection.stderr)
            self.assertIn("interface com.example.TaskManager", introspection.stdout)
            self.assertIn("AddTask(in  s title,", introspection.stdout)
            self.assertIn("out u id);", introspection.stdout)

            duplicate = run(str(ROOT / "service"))
            self.assertEqual(duplicate.returncode, 1, duplicate.stdout + duplicate.stderr)
            self.assertIn("Service lost name:", duplicate.stderr)

            for expected_id in (1, 2):
                response = run(
                    "gdbus", "call", "--session",
                    "--dest", BUS_NAME, "--object-path", OBJECT_PATH,
                    "--method", "com.example.TaskManager.AddTask", "Read GDBus docs",
                )
                self.assertEqual(response.returncode, 0, response.stderr)
                self.assertEqual(response.stdout.strip(), f"(uint32 {expected_id},)")

            client = run(str(ROOT / "client"), "Learn D-Bus")
            self.assertEqual(client.returncode, 0, client.stderr)
            self.assertIn("Id of task: 3\n", client.stdout)

            stop(service)
            log.seek(0)
            messages = log.read()
            for title, task_id in (
                ("Read GDBus docs", 1),
                ("Read GDBus docs", 2),
                ("Learn D-Bus", 3),
            ):
                self.assertIn(f"AddTask: title={title}, id={task_id}\n", messages)

        unavailable = run(str(ROOT / "client"), "Service is stopped")
        self.assertEqual(unavailable.returncode, 1, unavailable.stdout + unavailable.stderr)
        self.assertIn("ServiceUnknown", unavailable.stderr)
        self.assertNotIn("Id of task:", unavailable.stdout)

        with self.running_service():
            restarted = run(str(ROOT / "client"), "Вивчити D-Bus")
            self.assertEqual(restarted.returncode, 0, restarted.stderr)
            self.assertIn("Id of task: 1\n", restarted.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)

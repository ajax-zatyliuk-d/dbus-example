#!/usr/bin/env python3
"""Generate a compilation database for C editor tooling."""
import json
import os
from pathlib import Path
import shlex
import subprocess

root = Path(__file__).resolve().parent
pkg_config = shlex.split(os.environ.get("PKG_CONFIG", "pkg-config"))
flags = subprocess.check_output([*pkg_config, "--cflags", "gio-2.0"], text=True)
compiler = shlex.split(os.environ.get("CC", "cc"))
options = shlex.split(os.environ.get("CPPFLAGS", "")) + shlex.split(flags)
options += shlex.split(os.environ.get("CFLAGS", "-std=c11 -Wall -Wextra -g"))
entries = [
    {"directory": str(root), "file": str(root / source),
     "arguments": [*compiler, *options, "-c", str(root / source)]}
    for source in ("service.c", "client.c", "task-dbus.c")
]
(root / "compile_commands.json").write_text(json.dumps(entries, indent=2) + "\n")

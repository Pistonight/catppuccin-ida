"""
Install the built plugin into an IDA user directory.

    uv run scripts/install.py              # %APPDATA%\\Hex-Rays\\IDA Pro (or ~/.idapro)
    uv run scripts/install.py <dir>        # another IDA user directory

Copies dist/catppuccin-ida/ to plugins/<name>/ (name from ida-plugin.json,
where hcli installs it too), replacing any previous install. The theme is
not copied: the plugin copies its theme/ to themes/catppuccin/ when it
loads. Build first with `task build`.
"""

import shutil
import sys
from pathlib import Path

from _paths_ida import ida_user_dir
from common.config import load_plugin_name
from common.errors import ScriptError, run
from common.paths import DIST_IDA


def main():
    if len(sys.argv) > 2:
        raise ScriptError("usage: task install [-- IDA_USER_DIR]")
    target = Path(sys.argv[1]).resolve() if len(sys.argv) == 2 else ida_user_dir()
    if not (DIST_IDA / "ida-plugin.json").is_file():
        raise ScriptError(f"{DIST_IDA} has no build; run `task build` first")

    dst = target / "plugins" / load_plugin_name()
    if dst.exists():
        shutil.rmtree(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(DIST_IDA, dst)
    print(f"installed {dst}")


if __name__ == "__main__":
    run(main)

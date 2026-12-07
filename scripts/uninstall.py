"""
Remove the plugin and theme from an IDA user directory.

    uv run scripts/uninstall.py            # %APPDATA%\\Hex-Rays\\IDA Pro (or ~/.idapro)
    uv run scripts/uninstall.py <dir>      # another IDA user directory

Removes plugins/<name>/ (name from ida-plugin.json) and the theme the
plugin copied to themes/catppuccin/. Nothing else is touched.
"""

import shutil
import sys
from pathlib import Path

from _paths_ida import ida_user_dir
from common.config import load_plugin_name
from common.errors import ScriptError, run


def main():
    if len(sys.argv) > 2:
        raise ScriptError("usage: uv run scripts/uninstall.py [IDA_USER_DIR]")
    target = Path(sys.argv[1]).resolve() if len(sys.argv) == 2 else ida_user_dir()
    items = [
        Path("plugins", load_plugin_name()),
        Path("themes", "catppuccin"),  # copied there by the plugin
    ]
    removed = 0
    for item in items:
        path = target / item
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()
        else:
            continue
        removed += 1
        print(f"removed {path}")
    if not removed:
        print(f"nothing installed in {target}")


if __name__ == "__main__":
    run(main)

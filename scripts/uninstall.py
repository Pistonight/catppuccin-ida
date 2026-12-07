"""
Remove the theme and plugin from an IDA user directory.

    uv run scripts/uninstall.py            # %APPDATA%\\Hex-Rays\\IDA Pro (or ~/.idapro)
    uv run scripts/uninstall.py <dir>      # another IDA user directory

Removes plugins/catppuccin.py and themes/catppuccin/. Nothing else is
touched.
"""

import shutil
import sys
from pathlib import Path

from common.errors import ScriptError, run
from _paths_ida import ida_user_dir

UNINSTALL_ITEMS = [
    # theme dir
    Path("themes", "catppuccin"),
    # new plugin path
    Path("plugins", "catppuccin"),
]


def main():
    if len(sys.argv) > 2:
        raise ScriptError("usage: task uninstall [-- IDA_USER_DIR]")
    target = (
        Path(sys.argv[1]).resolve() if len(sys.argv) == 2 else ida_user_dir()
    )
    removed = 0
    for item in UNINSTALL_ITEMS:
        path = target / item
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()
        else:
            continue
        removed += 1
        print("removed %s" % path)
    if not removed:
        print("nothing installed in %s" % target)


if __name__ == "__main__":
    run(main)

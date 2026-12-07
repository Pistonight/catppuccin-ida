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

# pyright: reportImplicitRelativeImport=false
from common.errors import ScriptError, run
from common.paths import default_ida_user_dir

UNINSTALL_ITEMS = [
    # theme dir
    Path("themes", "catppuccin"),
    # old plugin path
    Path("plugins", "catppuccin.py"),
    # new plugin path
    Path("plugins", "catppuccin"),
]


def main():
    if len(sys.argv) > 2:
        raise ScriptError("usage: ./x uninstall [IDA_USER_DIR]")
    target = (
        Path(sys.argv[1]).resolve() if len(sys.argv) == 2 else default_ida_user_dir()
    )
    if not target.is_dir():
        raise ScriptError(
            "%s does not exist (is IDA installed? or pass the directory)" % target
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

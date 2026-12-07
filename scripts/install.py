"""
Install the built theme and plugin into an IDA user directory.

    uv run scripts/install.py              # %APPDATA%\\Hex-Rays\\IDA Pro (or ~/.idapro)
    uv run scripts/install.py <dir>        # another IDA user directory

Copies dist/catppuccin-ida/plugins/catppuccin.py and themes/catppuccin/ (replacing
any previous install). Build first with ./x build.
"""

import shutil
import sys
from pathlib import Path

# pyright: reportImplicitRelativeImport=false
from common.errors import ScriptError, run
from common.paths import DIST_IDA, default_ida_user_dir

CLEAN_ITEMS = [
    # old plugin path
    Path("plugins", "catppuccin.py"),
]
INSTALL_ITEMS = [
    # theme dir
    Path("themes", "catppuccin"),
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

    for item in CLEAN_ITEMS:
        path = target / item
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()
        else:
            continue
        print("removed %s" % path)

    for item in INSTALL_ITEMS:
        src, dst = DIST_IDA / item, target / item
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)
        print("installed %s" % dst)


if __name__ == "__main__":
    run(main)

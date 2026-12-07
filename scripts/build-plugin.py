"""
Copy the plugin sources in src/ into the IDA build.

    ./x build-plugin    -> dist/catppuccin-ida/plugins/catppuccin/

Copies the entry points (catppuccin_ida.py, catppuccin_ida_gui.py) and the
common/ and ida/ packages as they are, and writes ida-plugin.json with the
version from VERSION. IDA puts the plugin folder on sys.path, so src/ modules
import each other absolutely (`from ida.chrome import Chrome`, `from
common.perf import perf`), never relatively.

(The theme CSS is built by scripts/build-css.py.)
"""

import json
import shutil

from common.config import load_version
from common.errors import run
from common.paths import DIST_IDA, ROOT, SRC

ENTRY_POINTS = ("catppuccin_ida_main.py", "catppuccin_ida_gui.py")
PACKAGES = ("catppuccin_common", "catppuccin_ida")


def build_plugin():
    build_plugin_ida()


def build_plugin_ida():
    plugin_dist_dir = DIST_IDA / "plugins" / "catppuccin"
    plugin_dist_dir.mkdir(parents=True, exist_ok=True)

    entry = "catppuccin_ida_main.py"
    (SRC / entry).copy_into(plugin_dist_dir)
    print(f"copied {entry}")

    for package in ("catppuccin_common", "catppuccin_ida"):
        dest = plugin_dist_dir / package
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(
            SRC / package,
            dest,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.yaml"),
        )
        print(f"copied {package}/")

    version = load_version()
    ida_plugin_manifest = json.loads((ROOT / "ida-plugin.json").read_text())  # pyright: ignore[reportAny]
    ida_plugin_manifest["plugin"]["version"] = version
    (plugin_dist_dir / "ida-plugin.json").write_text(
        json.dumps(ida_plugin_manifest, indent=2, ensure_ascii=True), newline="\n"
    )
    print("built ida-plugin.json")


if __name__ == "__main__":
    run(build_plugin)

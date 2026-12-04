"""
Bundle the plugin sources in src/ into a single file.

    uv run scripts/build-py.py    -> dist/catppuccin-ida/plugins/catppuccin.py

(The theme CSS is built by scripts/build-css.py.)

src/main_ida.py is the entry point; tools/python_bundler.py inlines the src
modules it imports (src/ida/<name>.py is `ida.<name>`). Rules for src/, so the
flattened file behaves like the modules did:
- import src modules as `from module import name`, absolute (`from ida.chrome
  import Chrome`) or relative (`from .chrome import Chrome`), never
  `import module`
- top-level names must be unique across all src modules
"""

import json

# pyright: reportImplicitRelativeImport=false
from common.errors import run
from common.paths import rel, DIST_IDA, SRC, ROOT
from common.config import load_version
from tools.python_bundler import bundle_python_modules

# pyright: reportAny=false
def _missing_hint(module: str):
    if module.endswith("_gen"):
        return "missing generated module: src/%s.py; run ./x build-css and ./x build-icons first" % module.replace(".", "/")
    return None


def build_plugin():
    ida_gui_bundle = bundle_python_modules(SRC / "catppuccin_ida_gui.py", "", _missing_hint)
    plugin_dist_dir = DIST_IDA / "plugins" / "catppuccin"
    plugin_dist_dir.mkdir(parents=True, exist_ok=True)
    (plugin_dist_dir / "catppuccin_ida_gui.py").write_text(ida_gui_bundle.source, encoding="utf-8", newline="\n")
    print("built catppuccin_ida_gui.py from %s" % (", ".join(rel(p) for p in ida_gui_bundle.modules)))

    (SRC / "catppuccin_ida.py").copy_into(plugin_dist_dir)
    print("copied catppuccin_ida.py")

    version = load_version();
    ida_plugin_manifest = json.loads((ROOT / "ida-plugin.json").read_text())
    ida_plugin_manifest["plugin"]["version"] = version
    (plugin_dist_dir / "ida-plugin.json").write_text(json.dumps(ida_plugin_manifest, indent=2, ensure_ascii=True), newline='\n')
    print("built ida-plugin.json")


if __name__ == "__main__":
    run(build_plugin)

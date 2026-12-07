"""
Every path the scripts use: the repository, the build output, the cache
"""

from pathlib import Path

from .errors import ScriptError

# --------------------------------------------------------------------------
# Repository

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
DIST = ROOT / "dist"

# Colour palette and role mappings (see common/config.py)
CONFIG_FILE = ROOT / "config.yaml"
# IDA icon -> codicon mapping (see scripts/build-icons.py)
ICON_CONFIG_FILE = ROOT / "config-icons-ida.yaml"
# CSS files to bundle, in order (see tools/css_bundler.py)
STYLES_LIST = SRC / "styles.txt"
# Badge overlays, from extract-modifiers (modifier_file())
MODIFIERS_DIR = SRC / "icons"
# Generated plugin modules
COLOR_GEN = SRC / "catppuccin_common" / "color_gen.py"
# The icons IDA's actions show (from dump-icons), and the part the plugin needs
ICON_META_FILE = SRC / "catppuccin_ida" / "icon_meta.yaml"
ICON_META_GEN = SRC / "catppuccin_ida" / "icon_meta_gen.py"
# Dock window icons by title, from config-icons-ida.yaml `windows`
WINDOW_ICONS_GEN = SRC / "catppuccin_ida" / "window_icons_gen.py"
# @vscode/codicons, installed with pnpm (codicon_file())
CODICONS_DIR = ROOT / "node_modules" / "@vscode" / "codicons" / "src" / "icons"
# Run inside IDA (headless) by dump-icons
IDA_DUMP_SCRIPT = ROOT / "scripts" / "ida" / "dump_icons.py"

# --------------------------------------------------------------------------
# Build output, one folder per target under dist/

# The IDA plugin: ida-plugin.json, the Python sources and the theme. Installed
# as IDA's plugins/<name>/ (name from ida-plugin.json), by hcli or `task install`;
# the plugin copies theme/ to IDA's themes/catppuccin/ when it loads.
DIST_IDA = DIST / "catppuccin-ida"
# The theme, as IDA's themes/catppuccin/ will hold it
DIST_THEME = DIST_IDA / "theme"
THEME_CSS = DIST_THEME / "theme.css"
ICONS_DIR = DIST_THEME / "icons"
RENDER_ICONS_PAGE = DIST / "test_icons.html"

# --------------------------------------------------------------------------
# Cache

CACHE = ROOT / ".cache"
# The IDA install the user typed in, when ida_dir() could not find one
CODICON_PREVIEW = CACHE / "ida_codicon.html"
# Written by scripts/ida/dump_icons.py (its own copy of this path)
ICON_DUMP_DIR = CACHE / "ida-icon-dump"
# Original vs themed action icons (test-icons-ida)
IDA_ICON_TEST_PAGE = CACHE / "ida_icon_test.html"
DUMP_ICONS_WORK_DIR = CACHE / "dump-icons"


def rel(path: str | Path):
    """`path` relative to the repository root, with forward slashes (as is if
    it is outside the repository)."""
    path = Path(path)
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)


def file_url(path: str | Path):
    """A file:/// URL for `path`, which terminals can open with a click."""
    return Path(path).resolve().as_uri()


def modifier_file(name: str):
    """src/icons/modifier-<name>.svg"""
    return MODIFIERS_DIR / (f"modifier-{name}.svg")


def codicon_file(name: str):
    """The SVG of the codicon `name`; raises ScriptError if there is none."""
    path = CODICONS_DIR / (name + ".svg")
    if not CODICONS_DIR.is_dir():
        raise ScriptError(f"{rel(CODICONS_DIR)} not found; run `pnpm install`")
    if not path.is_file():
        raise ScriptError(f"no codicon named {name!r} ({rel(path)})")
    return path


def list_file_entries(path, what, hint=""):
    """(line number, entry) for the non-blank, non-# lines of a list file;
    raises ScriptError if it is missing or lists no `what`."""
    if not path.is_file():
        raise ScriptError(f"missing {rel(path)}{hint}")
    entries = []
    with path.open(encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            entry = line.strip()
            if entry and not entry.startswith("#"):
                entries.append((lineno, entry))
    if not entries:
        raise ScriptError(f"{rel(path)} lists no {what}{hint}")
    return entries

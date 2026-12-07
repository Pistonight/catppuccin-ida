"""
Install the theme the plugin ships (theme/, next to ida-plugin.json) into
IDA's themes folder, so installing the plugin (hcli, or by hand) is enough.

IDA reads themes from <user dir>/themes/<name>/, where the user dir is
ida_diskio.get_user_idadir(): the first entry of $IDAUSR if set, else
%APPDATA%\\Hex-Rays\\IDA Pro on Windows or ~/.idapro elsewhere.

Version tracking: the installed theme holds a stamp file with the plugin
version it was copied from (`version` in the plugin's ida-plugin.json). The
copy is redone whenever that differs from the plugin's version.

The new copy is built next to the old one and swapped in by renaming, so a
failure (e.g. a file in the old one held open, on Windows) leaves the old
theme in place; the next start tries again.

IDA loads the theme before plugins, so a copied theme only shows after IDA
restarts (and, the first time, once it is picked in Options > Colors).
"""

import json
import os
import shutil
from enum import Enum
from pathlib import Path

import ida_diskio

from catppuccin_common.perf import Perf

PERF = Perf(__name__)

THEME_NAME = "catppuccin"
PLUGIN_DIR = Path(__file__).resolve().parent.parent
# The theme as the plugin ships it: <plugin>/theme/
SHIPPED_THEME_DIR = PLUGIN_DIR / "theme"
# In the installed theme: the plugin version it was copied from
STAMP_FILE = ".catppuccin-theme-version"


class CopyResult(Enum):
    CURRENT = "current"  # already up to date
    INSTALLED = "installed"  # copied, no theme there before
    UPDATED = "updated"  # replaced a copy from another version
    NO_THEME = "no theme"  # the plugin ships no theme/ (e.g. a source checkout)
    FAILED = "failed"  # see the message printed


def installed_theme_dir() -> Path:
    return Path(ida_diskio.get_user_idadir()) / "themes" / THEME_NAME


def plugin_version() -> str:
    """`version` in the plugin's ida-plugin.json, or "" if unreadable."""
    try:
        manifest = json.loads(
            (PLUGIN_DIR / "ida-plugin.json").read_text(encoding="utf-8")
        )  # pyright: ignore[reportAny]
        return str(manifest["plugin"]["version"])  # pyright: ignore[reportAny]
    except OSError, ValueError, KeyError, TypeError:
        return ""


def _read_stamp(directory: Path) -> str | None:
    try:
        return (directory / STAMP_FILE).read_text(encoding="utf-8").strip()
    except OSError:
        return None


def copy_theme(
    source: Path = SHIPPED_THEME_DIR,
    dest: Path | None = None,
    version: str | None = None,
) -> CopyResult:
    """Copy the shipped theme to IDA's themes folder unless the installed
    copy is from the same plugin version."""
    dest = dest if dest is not None else installed_theme_dir()
    version = version if version is not None else plugin_version()
    if not source.is_dir():
        return CopyResult.NO_THEME
    if version and dest.is_dir() and _read_stamp(dest) == version:
        return CopyResult.CURRENT

    existed = dest.exists()
    staging = dest.with_name(f".{dest.name}-new-{os.getpid()}")
    retired = dest.with_name(f".{dest.name}-old-{os.getpid()}")
    try:
        with PERF.measure("copy theme", report=True):
            dest.parent.mkdir(parents=True, exist_ok=True)
            # left behind by a copy that was interrupted
            for leftover in dest.parent.glob(f".{dest.name}-*-*"):
                shutil.rmtree(leftover, ignore_errors=True)
            shutil.copytree(source, staging)
            (staging / STAMP_FILE).write_text(version + "\n", encoding="utf-8")
            if existed:
                os.replace(dest, retired)
            try:
                os.replace(staging, dest)
            except OSError:
                if existed:
                    os.replace(retired, dest)  # put the old theme back
                raise
    except OSError as e:
        print(f"catppuccin: could not copy the theme to {dest}: {e}")
        shutil.rmtree(staging, ignore_errors=True)
        return CopyResult.FAILED
    shutil.rmtree(retired, ignore_errors=True)
    return CopyResult.UPDATED if existed else CopyResult.INSTALLED

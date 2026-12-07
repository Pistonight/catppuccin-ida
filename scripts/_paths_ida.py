import functools
import json
import os
import re
import sys
from pathlib import Path

# pyright: reportImplicitRelativeImport=false
from common.errors import ScriptError
from common.paths import CACHE

IDA_LOCATION_FILE = CACHE / "ida_location.txt"


def ida_user_dir():
    """%APPDATA%\\Hex-Rays\\IDA Pro, or ~/.idapro."""
    if sys.platform != "win32":
        return Path.home() / ".idapro"
    appdata = os.environ.get("APPDATA")
    if not appdata:
        raise ScriptError("APPDATA is not set; pass the IDA user directory explicitly")
    return Path(appdata, "Hex-Rays", "IDA Pro")


def ida_exe(the_ida_dir: Path | None = None):
    """The IDA GUI executable of an install."""
    the_ida_dir = the_ida_dir if the_ida_dir is not None else ida_dir()
    exe = the_ida_dir / ("ida.exe" if sys.platform == "win32" else "ida")
    if not exe.is_file():
        raise ScriptError("%s not found" % exe)
    return exe


def ida_python_dir(the_ida_dir: Path | None = None):
    """The install's IDAPython dir; raises ScriptError if it is not usable."""
    the_ida_dir = the_ida_dir if the_ida_dir is not None else ida_dir()
    if not (the_ida_dir / "ida.dll").is_file():
        raise ScriptError("%s is not a usable IDA install (missing ida.dll)" % ida_dir)
    # 9.0 keeps the modules in python/3/, later versions in python/
    for python_dir in (the_ida_dir / "python", the_ida_dir / "python" / "3"):
        if (python_dir / "ida_idaapi.py").is_file():
            return python_dir
    raise ScriptError(
        "%s is not a usable IDA install (no IDAPython modules in python/)" % ida_dir
    )


@functools.cache
def ida_dir() -> Path:
    """The IDA install, checked to be usable. In order:
    1. Paths.ida-install-dir in IDA's ida-config.json (IDA writes it): if
       set, always this one, and IDA_LOCATION_FILE is not used
    2. the install recorded in IDA_LOCATION_FILE, if still usable
    3. the highest-versioned IDA Professional under Program Files
    4. asks for it, and records the answer in IDA_LOCATION_FILE"""
    location = _configured_ida_install() or _cached_ida_install()
    if location is None:
        found = _newest_ida_install()
        if found is not None and _is_ida_install(found):
            location = found
        else:
            location = _ask_ida_install()
    return location


def _configured_ida_install():
    """Paths.ida-install-dir from IDA's ida-config.json, or None."""
    try:
        config = ida_user_dir() / "ida-config.json"
    except ScriptError:
        return None
    if not config.is_file():
        return None
    try:
        data = json.loads(config.read_text(encoding="utf-8"))  # pyright: ignore[reportAny]
    except (OSError, ValueError) as e:
        raise ScriptError("%s: cannot read it: %s" % (config, e))
    paths = data.get("Paths") if isinstance(data, dict) else None  # pyright: ignore[reportUnknownVariableType, reportUnknownMemberType]
    location = paths.get("ida-install-dir") if isinstance(paths, dict) else None  # pyright: ignore[reportUnknownVariableType, reportUnknownMemberType]
    if not location:
        return None
    location = Path(location)  # pyright: ignore[reportUnknownArgumentType]
    try:
        ida_python_dir(location)
    except ScriptError as e:
        raise ScriptError("%s (from Paths.ida-install-dir in %s)" % (e, config))
    return location


def _cached_ida_install():
    """The install in IDA_LOCATION_FILE, if that names a usable one."""
    if not IDA_LOCATION_FILE.is_file():
        return None
    location = Path(IDA_LOCATION_FILE.read_text(encoding="utf-8").strip())
    if not _is_ida_install(location):
        print(f"{location!s} is no longer a valid IDA install!")
        return None
    return location


def _newest_ida_install() -> Path | None:
    """The highest-versioned IDA Professional under Program Files, or None."""
    IDA_INSTALL_RE = re.compile(r"IDA Professional (\d+(?:\.\d+)*)$")
    program_files = Path(os.environ.get("SYSTEMDRIVE", "C:") + os.sep, "Program Files")
    try:
        entries = list(program_files.iterdir())
    except OSError:
        return None
    found: list[tuple[tuple[int, ...], Path]] = []
    for path in entries:
        m = IDA_INSTALL_RE.match(path.name)
        if m and path.is_dir():
            version_tuple = tuple(int(p) for p in m.group(1).split("."))
            found.append((version_tuple, path))
    return max(found)[1] if found else None


def _is_ida_install(location: Path):
    try:
        ida_python_dir(location)
    except ScriptError:
        return False
    return True


def _ask_ida_install():
    """Ask for the install dir until it is a usable one; records it in
    IDA_LOCATION_FILE."""
    print(
        "Cannot automatically find IDA. Please manually enter the IDA install path (the directory containing ida.exe)"
    )
    while True:
        try:
            answer = (
                input("Enter IDA install path (empty to cancel): ").strip().strip('"')
            )
        except EOFError:
            answer = ""
        if not answer:
            raise ScriptError("IDA install directory unknown")
        location = Path(answer).resolve()
        try:
            ida_python_dir(location)
        except ScriptError as e:
            print(e)
            continue
        IDA_LOCATION_FILE.parent.mkdir(parents=True, exist_ok=True)
        IDA_LOCATION_FILE.write_text("%s\n" % location, encoding="utf-8")
        return location

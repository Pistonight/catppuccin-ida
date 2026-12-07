"""
Writes ida.pth (untracked, so the install path stays out of the repo) in the
venv's site-packages, pointing at <ida>/python, so editors and type checkers
see the ida_* modules. The install comes from common.paths.ida_dir().
"""

import sysconfig
from pathlib import Path

from _paths_ida import ida_python_dir

# pyright: reportImplicitRelativeImport=false
from common.errors import run


def main():
    python_dir = ida_python_dir()
    pth = Path(sysconfig.get_path("purelib"), "ida.pth")
    pth.write_text(f"{python_dir}\n", encoding="utf-8")
    print(f"wrote {pth} -> {python_dir}")


if __name__ == "__main__":
    run(main)

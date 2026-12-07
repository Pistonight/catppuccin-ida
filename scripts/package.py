"""
Build extra package files and zip the package
"""

import zipfile

from common.config import load_version

# pyright: reportImplicitRelativeImport=false
from common.errors import run
from common.paths import DIST, DIST_IDA, ROOT


def main():
    version = load_version()
    zip_name = f"catppuccin-ida-v{version}.zip"
    zip_out_path = DIST / zip_name
    files = sorted(p for p in DIST_IDA.rglob("*") if p.is_file())
    with zipfile.ZipFile(zip_out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for file in ("README.md", "screenshot_.png"):
            zf.write(ROOT / file, file)
        for path in files:
            zf.write(path, path.relative_to(DIST_IDA).as_posix())
    print(f"packaged {len(files) + 1} files into {zip_name}")


if __name__ == "__main__":
    run(main)

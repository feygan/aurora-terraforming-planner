"""Assemble the portable Windows x64 release from the checked-out sources."""

import argparse
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parent
APP = "Aurora-Terraforming-Planner"
VERSION = "v1.1.1"
GUIDE_NAME = f"{APP}-{VERSION}-User-Guide.pdf"
ARCHIVE_NAME = f"{APP}-{VERSION}-Windows-x64.zip"


def bundle_python(target):
    source = Path(sys.base_prefix)
    (target / "DLLs").mkdir(parents=True)
    for name in ("python.exe", "python3.dll", "python312.dll", "vcruntime140.dll",
                 "vcruntime140_1.dll", "LICENSE.txt"):
        shutil.copy2(source / name, target / name)
    for name in ("_sqlite3.pyd", "sqlite3.dll", "_decimal.pyd", "unicodedata.pyd"):
        shutil.copy2(source / "DLLs" / name, target / "DLLs" / name)
    (target / "python312._pth").write_text("python312.zip\nDLLs\n.\n", encoding="ascii")
    lib = source / "Lib"
    files = list(lib.glob("*.py"))
    for package in ("collections", "encodings", "importlib", "json", "re", "sqlite3"):
        files.extend((lib / package).rglob("*.py"))
    files.extend((lib / "urllib" / name) for name in ("__init__.py", "parse.py"))
    with zipfile.ZipFile(target / "python312.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(files):
            archive.write(file, file.relative_to(lib))


def copy_sources(stage):
    for directory in ("backend", "ui", "source"):
        shutil.copytree(ROOT / directory, stage / directory,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copy2(ROOT / "Start-here.txt", stage / "Start-here.txt")


def build(guide):
    if sys.platform != "win32" or sys.version_info[:2] != (3, 12) or struct.calcsize("P") != 8:
        raise SystemExit("Run this build with 64-bit CPython 3.12 on Windows.")
    if not guide.is_file():
        raise SystemExit(f"User guide missing at {guide}. Pass --guide with its local path.")
    compiler = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    if not compiler.is_file():
        raise SystemExit(f"The Windows .NET Framework C# compiler was not found at {compiler}.")
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dist) as workspace:
        stage = Path(workspace) / APP
        stage.mkdir()
        copy_sources(stage)
        bundle_python(stage / "runtime")
        shutil.copy2(guide, stage / GUIDE_NAME)
        subprocess.run([str(compiler), "/nologo", "/optimize+", "/platform:x64", "/target:winexe",
                        "/reference:System.Windows.Forms.dll", "/reference:System.Web.Extensions.dll",
                        f"/win32icon:{stage / 'ui/planner.ico'}", f"/out:{stage / 'AuroraTerraforming.exe'}",
                        str(stage / "source/Launcher.cs")], check=True)
        output = Path(workspace) / ARCHIVE_NAME
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for file in sorted(stage.rglob("*")):
                if file.is_file():
                    archive.write(file, file.relative_to(stage.parent))
        with zipfile.ZipFile(output) as archive:
            corrupt = archive.testzip()
            if corrupt:
                raise ValueError(f"The packaged file failed its integrity check: {corrupt}")
        output.replace(dist / ARCHIVE_NAME)
    print(dist / ARCHIVE_NAME)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", type=Path, default=ROOT / "downloads" / GUIDE_NAME)
    build(parser.parse_args().guide)

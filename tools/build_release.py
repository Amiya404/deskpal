"""Build a distributable Windows folder + zip for DeskPal.

The player needs a Python 3 runtime with Pillow. This script copies a local
Python installation, prunes it down to what DeskPal uses, and zips the result.

Usage:
    python tools/build_release.py --python-dir "C:\\Path\\To\\Python"
    python tools/build_release.py            # auto-detect from the running interpreter

Output: dist/DeskPal/ and dist/DeskPal-<version>-win64.zip
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
APP = os.path.join(DIST, "DeskPal")
VERSION = "1.0.3"

# stdlib packages DeskPal never imports; dropping them saves ~40 MB
DROP_STDLIB = [
    "test",
    "idlelib",
    "tkinter",
    "turtledemo",
    "ensurepip",
    "lib2to3",
    "pydoc_data",
    "distutils",
    "asyncio",
    "multiprocessing",
    "concurrent",
    "xmlrpc",
    "pydoc.py",
    "turtle.py",
]

KEEP_SITE_PACKAGES = ("PIL",)


def prune_runtime(python_dir: str, target: str) -> None:
    if os.path.isdir(target):
        shutil.rmtree(target)
    os.makedirs(target, exist_ok=True)

    for name in (
        "python.exe",
        "pythonw.exe",
        "python3.dll",
        "python3%d.dll" % sys.version_info.minor,
        "vcruntime140.dll",
        "vcruntime140_1.dll",
    ):
        src = os.path.join(python_dir, name)
        if os.path.isfile(src):
            shutil.copy2(src, target)

    for folder in ("DLLs", "Lib"):
        src = os.path.join(python_dir, folder)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(target, folder), ignore=shutil.ignore_patterns("__pycache__"))

    lib = os.path.join(target, "Lib")
    for name in DROP_STDLIB:
        path = os.path.join(lib, name)
        if os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)
        elif os.path.isfile(path):
            os.remove(path)

    site = os.path.join(lib, "site-packages")
    if os.path.isdir(site):
        for name in os.listdir(site):
            if not name.startswith(KEEP_SITE_PACKAGES) and not name.lower().startswith("pillow"):
                path = os.path.join(site, name)
                shutil.rmtree(path, ignore_errors=True) if os.path.isdir(path) else os.remove(path)


def build(python_dir: str) -> str:
    if os.path.isdir(APP):
        shutil.rmtree(APP)
    os.makedirs(APP, exist_ok=True)

    for mod in ("pet.py", "recruit.py", "infopanel.py", "screensaver.py", "data_updater.py", "achpanel.py"):
        src = os.path.join(ROOT, mod)
        if os.path.isfile(src):
            shutil.copy2(src, APP)
    shutil.copy2(os.path.join(ROOT, "start-deskpal.cmd"), APP)
    for doc in ("README.md", "LICENSE", "NOTICE.md", "VERSION"):
        path = os.path.join(ROOT, doc)
        if os.path.isfile(path):
            shutil.copy2(path, APP)

    data_dir = os.path.join(ROOT, "data")
    if os.path.isdir(data_dir):
        shutil.copytree(data_dir, os.path.join(APP, "data"))

    shutil.copytree(os.path.join(ROOT, "skins"), os.path.join(APP, "skins"))
    prune_runtime(python_dir, os.path.join(APP, "runtime"))

    zip_path = os.path.join(DIST, "DeskPal-%s-win64.zip" % VERSION)
    if os.path.isfile(zip_path):
        os.remove(zip_path)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for base_dir, _dirs, files in os.walk(APP):
            for name in files:
                full = os.path.join(base_dir, name)
                rel = os.path.relpath(full, os.path.dirname(APP))
                archive.write(full, rel)

    size = os.path.getsize(zip_path) / (1024 * 1024)
    print("built %s (%.1f MB)" % (zip_path, size))
    return zip_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--python-dir", default=os.path.dirname(os.path.abspath(sys.executable)))
    args = parser.parse_args()
    build(args.python_dir)


if __name__ == "__main__":
    main()

"""Build the x64 Windows folder with python -X utf8 tools/build-windows.py.

First build the native panel with tools/build-panel.ps1. Use --offline to reuse
the project-local build environment without checking for packages on PyPI.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import venv


ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "work/winbuild"
ENV = BUILD / "venv"
PY = ENV / "Scripts/python.exe"
DEST = BUILD / "dist/StickerDock"
PUBLIC = [
    "index.html", "panel.html", "LICENSE",
    "app/submissions.js", "app/submissions.css",
    "app/clarity.js", "app/logo.svg", "app/packs.css", "app/packs.js",
    "app/panel.css", "app/panel.js", "app/search.js", "app/ui.css", "app/ui.js",
    "app/panel/StickerDockPanel.exe", "app/panel/WebView2Loader.dll",
    "app/panel/Microsoft.Web.WebView2.Core.dll", "app/panel/Microsoft.Web.WebView2.WinForms.dll",
    "app/panel/LICENSE.txt", "app/panel/NOTICE.txt",
]


def copy_assets(folder):
    # Never include user/, data/, work/, models, imported assets or developer configuration.
    for rel in PUBLIC:
        target = folder / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, target)
    licenses = folder / "licenses"
    licenses.mkdir()
    base = subprocess.check_output([PY, "-I", "-X", "utf8", "-c", "import sys;print(sys.base_prefix)"])
    shutil.copyfile(Path(base.decode("utf8").strip()) / "LICENSE.txt", licenses / "Python.txt")
    packages = ENV / "Lib/site-packages"
    for name in ("numpy", "pillow", "pywin32", "pyinstaller"):
        info, = packages.glob(name + "-*.dist-info")
        if (info / "licenses").is_dir():
            shutil.copytree(info / "licenses", licenses / name)
        else:
            shutil.copyfile(next(info.glob("LICENSE*")), licenses / (name + ".txt"))


def smoke_test(folder, staging):
    # Run in a disposable copy, with a different working directory and no system Python on PATH.
    test_dir = staging / "测试 安装"
    shutil.copytree(folder, test_dir)
    env = dict(os.environ, PATH=os.path.join(os.environ["WINDIR"], "System32"))
    result = subprocess.run([test_dir / "StickerDock.exe", "--check"], env=env, cwd=staging, timeout=40)
    if result.returncode:
        log = test_dir / "work/windows.log"
        if log.is_file():
            print(log.read_text("utf8"), file=sys.stderr)
        result.check_returncode()
    if json.loads((test_dir / "data/library.json").read_text("utf8")) != [] or not (test_dir / "user").is_dir():
        raise RuntimeError("Unexpected first-run data")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    if sys.platform != "win32" or sys.maxsize < 2**32 or "amd64" not in sys.version.lower():
        raise SystemExit("Use 64-bit Windows Python (AMD64).")
    for rel in PUBLIC:
        if not (ROOT / rel).is_file():
            raise SystemExit(f"Missing {rel}. Fetch the panel dependencies and rebuild the panel first.")
    if DEST.exists() and any(p.name not in {"StickerDock.exe", "_internal", "licenses", "app",
                                            "index.html", "panel.html", "LICENSE"} for p in DEST.iterdir()):
        raise SystemExit(f"Move the existing build with runtime or user files out of {DEST} first.")
    BUILD.mkdir(parents=True, exist_ok=True)
    if not args.offline:
        if not PY.is_file():
            venv.EnvBuilder(with_pip=True).create(ENV)
        subprocess.run([PY, "-I", "-m", "pip", "--disable-pip-version-check", "install",
                        "--require-virtualenv", "--no-cache-dir", "--only-binary=:all:",
                        "-r", ROOT / "requirements.txt", "pyinstaller==6.22.3"], check=True)
    icon = ROOT / "app/panel/panel.ico"
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        staging = Path(tmp)
        subprocess.run([
            PY, "-I", "-m", "PyInstaller", "--onedir", "--windowed", "--noupx", "--log-level", "WARN",
            "--icon", icon if icon.is_file() else "NONE", "--name", "StickerDock",
            "--paths", ROOT / "app", "--specpath", BUILD, "--workpath", BUILD / "build",
            "--distpath", staging, ROOT / "tools/windows_entry.py",
        ], check=True, cwd=BUILD, env=dict(os.environ, PYINSTALLER_CONFIG_DIR=str(BUILD / "cache")))
        folder = staging / "StickerDock"
        copy_assets(folder)
        smoke_test(folder, staging)
        DEST.parent.mkdir(exist_ok=True)
        if DEST.is_dir():
            DEST.rename(staging / "old")
        folder.rename(DEST)
    print("Windows x64 smoke test passed:", DEST)


if __name__ == "__main__":
    main()

"""Build StickerDock-Setup-x64.exe from the clean output of build-windows.py."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "work/winbuild"
DIST = BUILD / "dist/StickerDock"


def compiler():
    nsis = os.getenv("MAKENSIS") or shutil.which("makensis")
    if nsis:
        return nsis
    cache = Path(os.environ["LOCALAPPDATA"]) / "electron-builder/Cache"
    nsis = next(cache.glob("nsis-*/**/Bin/makensis.exe"), None)
    if not nsis:
        raise SystemExit("Install NSIS 3 or set MAKENSIS to the full path to makensis.exe.")
    return nsis


def test_panel():
    # Only this test binary redirects the shell folders into its private test root.
    subprocess.run(["powershell.exe", "-NoProfile", "-File", ROOT / "tools/build-panel.ps1",
                    "-TestLinks"], check=True)


def build(test=False):
    expected = {"StickerDock.exe", "app", "_internal", "licenses", "index.html", "panel.html", "LICENSE"}
    if not DIST.is_dir() or {f.name for f in DIST.iterdir()} != expected:
        raise SystemExit("Rebuild the clean, empty app with tools/build-windows.py first.")
    files = []
    folders = []
    for p in sorted(DIST.rglob("*")):
        path = str(p.relative_to(DIST))
        if "$" in path or p.is_symlink() or p.suffix.lower() in {".lnk", ".key", ".sqlite", ".webp", ".gif", ".jpg", ".png", ".onnx"}:
            raise SystemExit(f"Unexpected distribution file: {path}")
        if p.is_dir():
            folders.append(path)
        else:
            files.append(path)
    # Remove only files shipped by this installer. RMDir only touches empty folders.
    lines = [f'Delete "$INSTDIR\\{p}"' for p in files]
    lines += [f'RMDir "$INSTDIR\\{p}"' for p in reversed(folders)]
    (BUILD / "files.nsh").write_text("\n".join(lines) + "\n", "utf-8-sig")
    flags = ["/DTEST_BUILD"] if test else []
    if test:
        test_panel()
    subprocess.run([compiler(), "/V2", "/NOCD", "/INPUTCHARSET", "UTF8", *flags,
                    ROOT / "tools/windows.nsi"], cwd=BUILD, check=True)
    output = BUILD / ("TestSetup.exe" if test else "StickerDock-Setup-x64.exe")
    print(len(files), "files", output, hashlib.sha256(output.read_bytes()).hexdigest())
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true", help="Isolate install dir, shell folders and uninstall registration")
    if sys.platform != "win32":
        raise SystemExit("Use Windows to build the installer.")
    build(parser.parse_args().test)

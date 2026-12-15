"""Exercise only the redirected TestSetup.exe built by build-installer.py --test."""
from pathlib import Path
import os
import time
import shutil
import subprocess
import tempfile
import win32com.client


BUILD = Path(__file__).resolve().parents[1] / "work/winbuild"


def run(args, expected=0):
    code = subprocess.run(args, timeout=90, cwd=args[0].parent).returncode
    print(args[0].name, *args[1:], code, flush=True)
    if code != expected:
        raise AssertionError((args, code, expected))


def check(folder):
    setup = folder / "TestSetup.exe"
    shutil.copyfile(BUILD / setup.name, setup)
    root = folder / "TestApp"
    panel = root / "app/panel/StickerDockPanel.exe"
    shortcut = root / "test-shell"
    shell = win32com.client.Dispatch("WScript.Shell")
    hotkey = root / "user/hotkey.txt"
    desktop = shortcut / "DesktopDirectory/StickerDock.lnk"
    menu = shortcut / "Programs/StickerDock.lnk"
    login = shortcut / "Startup/StickerDock.lnk"
    run([setup, "/S"])
    assert panel.read_bytes() == (BUILD / "testpanel/StickerDockPanel.exe").read_bytes()
    assert not login.exists() and desktop.exists() and menu.exists() and not hotkey.exists()
    run([panel, "--link-state"], 6)
    run([panel, "--set-links", "7", "2"])
    run([panel, "--link-state"], 7)
    for path in (desktop, menu, login):
        link = shell.CreateShortcut(str(path))
        assert Path(link.TargetPath).samefile(root / "StickerDock.exe")
        assert Path(link.WorkingDirectory).samefile(root)
        assert link.Arguments == ("--tray" if path == login else "")
        del link
    run([panel, "--set-links", "5", "0"])
    assert not desktop.exists()
    other = shell.CreateShortcut(str(desktop))
    other.TargetPath = str(Path(os.environ["WINDIR"]) / "System32/notepad.exe")
    other.Save()
    del other
    foreign = desktop.read_bytes()
    run([panel, "--set-links", "7", "0"], 2)
    assert desktop.read_bytes() == foreign
    saved = [root / "user/photo.txt", root / "data/library.json", root / "app/keep.txt"]
    for path in saved:
        path.parent.mkdir(exist_ok=True)
        path.write_text("[]", "utf8")
    run([setup, "/S"])
    run([panel, "--link-state"], 5)
    assert hotkey.read_text("utf8") == "F8"
    # NSIS hands off to a temporary copy and exits before uninstall finishes.
    run([root / "Uninstall.exe", "/S"])
    for _ in range(900):
        if not (root / "Uninstall.exe").exists():
            break
        time.sleep(.1)
    else:
        raise AssertionError("Uninstall did not finish")
    assert all(p.read_text("utf8") == "[]" for p in saved)
    assert hotkey.read_text("utf8") == "F8"
    for p in (panel, root / "StickerDock.exe", login, menu):
        assert not p.exists(), p
    assert desktop.read_bytes() == foreign
    print("PASS: defaults, all shell links, hotkey, conflicts, upgrade, uninstall and retained files")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O.")
    with tempfile.TemporaryDirectory(dir=BUILD, prefix="安装 测试 ") as temp:
        check(Path(temp))

"""Windowed launcher. Keep writable files alongside the executable, never in _internal."""
import ctypes
import http.client
import json
import os
from pathlib import Path
import sys
import threading
import traceback
import urllib.request


FROZEN = getattr(sys, "frozen", False)
ROOT = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parents[1]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def reuse(server, url, mode):
    """Use only a StickerDock server started in this installation directory."""
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        with client.open(url + "api/id", timeout=1) as r:
            if json.loads(r.read(128)) != server.session_id(ROOT):
                return False
    except (OSError, ValueError, http.client.HTTPException):
        return False
    if mode == "--gallery":
        os.startfile(url)
    elif mode != "--tray":
        with client.open(url + "api/boot", timeout=5) as r:
            token = json.load(r)["token"]
        request = urllib.request.Request(url + "api/panel", data=b"{}", headers={
            "Origin": url[:-1], "Content-Type": "application/json", "X-Gallery": token,
        })
        client.open(request, timeout=5).close()
    return True


def launch(server, mode):
    import win32event
    # Serialize startup only. A double click during Gallery() must not bind a second port.
    mutex = win32event.CreateMutex(None, False, "Local\\StickerDock-" + server.session_id(ROOT))
    if win32event.WaitForSingleObject(mutex, 30000) == win32event.WAIT_TIMEOUT:
        raise TimeoutError("另一个图库进程还在启动，请稍后再试")
    try:
        for port in range(17632, 17642):
            url = f"http://127.0.0.1:{port}/"
            try:
                srv = server.make(port)
                break
            except OSError as exc:
                if getattr(exc, "winerror", None) not in (10048, 10013):
                    raise
                if reuse(server, url, mode):
                    return
        else:
            raise RuntimeError("本地端口均被占用")
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        panel = server.start_panel(srv.host, mode in ("--gallery", "--tray"))
    finally:
        win32event.ReleaseMutex(mutex)
        mutex.Close()
    try:
        if mode == "--gallery":
            os.startfile(url)
        if panel.wait():
            raise RuntimeError("面板退出异常，请检查 WebView2 运行环境")
    finally:
        srv.shutdown()
        srv.server_close()


def main(mode):
    os.chdir(ROOT)
    (ROOT / "work").mkdir(exist_ok=True)
    if not sys.stderr:
        sys.stderr = sys.stdout = (ROOT / "work/windows.log").open("a", encoding="utf8")
    if not FROZEN:
        sys.path.insert(0, str(ROOT / "app"))
    import media
    media.ROOT = ROOT
    import server
    if mode == "--check":
        import win32clipboard, win32event, win32gui, win32process
        if not server.PANEL.is_file():
            raise FileNotFoundError(server.PANEL)
        server.check()
    else:
        launch(server, mode)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        main(mode)
    except Exception as exc:
        if sys.stderr:
            traceback.print_exc()
        if mode not in ("--check", "--tray"):
            ctypes.windll.user32.MessageBoxW(None, str(exc), "StickerDock 启动失败", 16)
        sys.exit(1)

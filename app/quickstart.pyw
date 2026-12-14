"""Local quick picker with tray lifetime. No autostart or machine-wide changes."""
from pathlib import Path
import ctypes,os,sys,traceback
root=Path(__file__).resolve().parents[1]
os.chdir(root)
(root/'work').mkdir(exist_ok=True)
with (root/'work'/'panel-startup.log').open('a',encoding='utf8') as log:
    sys.stdout=sys.stderr=log
    try:
        import server
        server.run(quick=True,tray='--tray' in sys.argv)
    except Exception as err:
        traceback.print_exc()
        log.flush()
        ctypes.windll.user32.MessageBoxW(None,'请使用「启动图库.cmd」打开完整版，查看 work/panel-startup.log。\n'+str(err)[:200],'聊天面板启动失败',0x10)

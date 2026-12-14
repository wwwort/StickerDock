"""Run after tools/demo.py in a clean test checkout. Simulates all user state."""
import os,threading,sys,tempfile,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'app'))
import server
if __name__=='__main__':
    (ROOT/'work').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT/'work') as td:
        gallery=server.Gallery(Path(td).relative_to(ROOT),use_model=False)
        assert len(gallery.rows)==4 and all(r['source']=='StickerDock 示例' for r in gallery.rows),'Use a clean demo checkout'
        events=[]
        server.clipboard=lambda *args:events.append('copy') or 0
        server.locate=lambda *args:events.append('locate')
        svc=server.make(app=gallery)
        threading.Thread(target=svc.serve_forever,daemon=True).start()
        try:
            subprocess.run(['node','tests/browser.cjs','http://'+svc.host+'/'],cwd=ROOT,check=True)
            assert not events and not gallery.packs()
            assert sum(bool(v.get('fav')) for v in gallery.getstate().values())==1
        finally:svc.shutdown();svc.server_close()

"""Explicitly fetch only the toolchain requested by the user. No installation."""
from pathlib import Path
import io,zipfile,urllib.request,hashlib,base64,argparse
ROOT=Path(__file__).resolve().parents[1]

def fetch(url,sha,b64=False):
    print('Downloading',url,flush=True)
    with urllib.request.urlopen(url,timeout=120) as response:data=response.read()
    if b64:data=base64.b64decode(data)
    if hashlib.sha256(data).hexdigest()!=sha:raise RuntimeError('SHA-256 mismatch: '+url)
    return data
def panel():
    folder=ROOT/'app/panel'
    version='1.0.3351.48'
    data=fetch('https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/'+version+'/microsoft.web.webview2.'+version+'.nupkg',
        'ad98e9d951361e62b6edc137273ec1787242c5c28539c1a101f98a1e07d060f9')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for path in ['LICENSE.txt','NOTICE.txt','lib/net462/Microsoft.Web.WebView2.Core.dll','lib/net462/Microsoft.Web.WebView2.WinForms.dll','runtimes/win-x64/native/WebView2Loader.dll']:
            (folder/Path(path).name).write_bytes(z.read(path))
def android():
    folder=ROOT/'work/android-tools';folder.mkdir(parents=True,exist_ok=True)
    base='https://dl.google.com/dl/android/maven2/com/android/tools/'
    path='https://android.googlesource.com/platform/prebuilts/sdk/+/refs/heads/main/35/public/android.jar?format=TEXT'
    (folder/'android.jar').write_bytes(fetch(path,'ee568219aa3754977207a8fd849fdbf3a299658dd26dd0907d39ca830587f8aa',True))
    for name,rel,sha in [
      ('aapt2','build/aapt2/8.13.2-14304508/aapt2-8.13.2-14304508-windows.jar','5dc730c3dc454b76d779a46036c06fd9c874039a31e22214434ecdbe64c3300a'),
      ('apksig','build/apksig/8.13.2/apksig-8.13.2.jar','c070ed1394629d74641aa0906f60b2ffa1ee77e6366a1f93437f59717b1aeb89'),
      ('r8','r8/8.13.25/r8-8.13.25.jar','0d4f2f68c4fcbc9434eff122f41feb6fb1d98efd2faa530cec1abacab1cea03d')]:
        data=fetch(base+rel,sha)
        (folder/(name+'.jar')).write_bytes(data)
        if name=='aapt2':
            with zipfile.ZipFile(io.BytesIO(data)) as z:(folder/'aapt2.exe').write_bytes(z.read('aapt2.exe'))
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('target',choices=['android','panel'])
    {'android':android,'panel':panel}[ap.parse_args().target]()

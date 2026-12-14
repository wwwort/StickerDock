"""User-started, temporary transfer of exactly one APK. No other gallery endpoints."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import socket,ipaddress,threading,time,secrets,sys,hashlib,urllib.request,urllib.error
import cv2
ROOT=Path(__file__).resolve().parents[1]
APK=ROOT/'手机版/StickerDock.apk'
PRIVATE=tuple(ipaddress.ip_network(n) for n in ('10.0.0.0/8','192.168.0.0/16','172.16.0.0/12'))

def local_ips():
    guesses=[]
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.connect(('192.0.2.1',9)) # route lookup only, no datagrams sent
            guesses.append(s.getsockname()[0])
    except OSError:pass
    try:guesses.extend(socket.gethostbyname_ex(socket.gethostname())[2])
    except OSError:pass
    return list(dict.fromkeys(ip for ip in guesses if any(ipaddress.ip_address(ip) in network for network in PRIVATE)))

def verify():
    expected=(APK.parent/'SHA256.txt').read_text('ascii').split()[0]
    with APK.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=expected:raise ValueError('安装包与校验记录不符，已停止')
    return expected

class Download(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_HEAD(self):self.transfer(False)
    def do_GET(self):self.transfer(True)
    def transfer(self,send):
        srv=self.server
        if self.headers.get('Host')!=srv.address or not secrets.compare_digest(self.path.encode(),srv.link.encode()) or time.monotonic()>srv.end:
            self.send_error(404);return
        size=APK.stat().st_size
        start,end=0,size-1
        raw=self.headers.get('Range','')
        if raw:
            import re
            m=re.fullmatch(r'bytes=(\d{1,12})-(\d{0,12})',raw)
            if not m:self.send_error(416);return
            start=int(m[1]);end=min(end,int(m[2])) if m[2] else end
            if start>end:self.send_error(416);return
        self.send_response(206 if raw else 200)
        if raw:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
        self.send_header('Accept-Ranges','bytes')
        self.send_header('Content-Type','application/vnd.android.package-archive')
        self.send_header('Content-Disposition','attachment; filename="StickerDock.apk"')
        self.send_header('Content-Length',str(end-start+1))
        self.send_header('Cache-Control','private, no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        if not send:return
        self.connection.settimeout(12)
        try:
            with APK.open('rb') as f:
                f.seek(start)
                while f.tell()<=end and not srv.closed.is_set():
                    block=f.read(min(256*1024,end+1-f.tell()))
                    if not block:return
                    self.wfile.write(block)
                    srv.progress=f.tell()/size
        except OSError:pass

class Service(ThreadingHTTPServer):
    allow_reuse_address=False
    def __init__(self,ip):
        super().__init__((ip,0),Download)
        self.address=ip+':'+str(self.server_port)
        self.link='/'+secrets.token_hex(18)+'/'+APK.name
        self.url='http://'+self.address+self.link
        self.end=time.monotonic()+600
        self.closed=threading.Event()
        self.progress=0
        threading.Thread(target=self.serve_forever,kwargs={'poll_interval':.15},daemon=True).start()
    def stop(self):
        self.closed.set()
        self.shutdown();self.server_close()

def qr(url):
    raw=cv2.QRCodeEncoder_create().encode(url)
    raw=cv2.copyMakeBorder(raw,4,4,4,4,cv2.BORDER_CONSTANT,value=255)
    return cv2.resize(raw,None,fx=6,fy=6,interpolation=cv2.INTER_NEAREST)
def check():
    digest=verify()
    svc=Service('127.0.0.1')
    try:
        assert cv2.QRCodeDetector().detectAndDecode(qr(svc.url))[0]==svc.url
        op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for bad in ['/','/user/marks.json','/StickerDock.apk',svc.link+'?extra']:
            try:op.open('http://'+svc.address+bad,timeout=3)
            except urllib.error.HTTPError as e:assert e.code==404
            else:raise AssertionError('Unexpected file served')
        with op.open(urllib.request.Request(svc.url,headers={'Range':'bytes=0-15'}),timeout=5) as f:
            assert f.status==206 and len(f.read())==16
        with op.open(svc.url,timeout=10) as f:
            result=hashlib.sha256()
            for chunk in iter(lambda:f.read(1048576),b''):result.update(chunk)
            assert result.hexdigest()==digest
        svc.end=0
        try:op.open(svc.url,timeout=3)
        except urllib.error.HTTPError as e:assert e.code==404
        else:raise AssertionError('Expired path served')
        print('Loopback QR, private path, range, timeout and complete APK hash OK')
    finally:svc.stop()

def show():
    import tkinter as tk
    from tkinter import ttk,messagebox
    import base64
    stamp=verify()
    choices=local_ips()
    root=tk.Tk();root.title('StickerDock · 安卓手机安装');root.configure(bg='white')
    if not choices:
        messagebox.showinfo('暂时无法扫码','没有找到局域网地址。可将手机版目录里的 StickerDock.apk 用 USB 复制到手机。')
        root.destroy();return
    def label(s='',size=11,color='#615571',weight='normal'):
        item=tk.Label(root,text=s,font=('Microsoft YaHei UI',size,weight),bg='white',fg=color)
        item.pack(padx=18,pady=4)
        return item
    label('手机和电脑连同一个可信 Wi-Fi',15,'#32263a','bold')
    label('用系统相机或浏览器扫码下载，再打开 APK 安装。')
    picker=ttk.Combobox(root,values=choices,state='readonly',width=24);picker.current(0);picker.pack(pady=5)
    image=label()
    status=label('生成中',12,'#c42b60')
    label('只提供这一个安装包。不要把二维码转发给别人。',10)
    label('普通局域网 HTTP 传输，扫码失败也可通过 USB 拷贝。',10)
    label('SHA-256   '+stamp[:12]+' … '+stamp[-12:],9)
    svc=None
    def start(event=None):
        nonlocal svc
        if svc:svc.stop();svc=None
        try:
            svc=Service(picker.get())
            pic=tk.PhotoImage(data=base64.b64encode(cv2.imencode('.png',qr(svc.url))[1].tobytes()).decode('ascii'))
            image.configure(image=pic);image.photo=pic
        except Exception:
            if svc:svc.stop();svc=None
            image.configure(image='',text='启动失败，请换一个地址或用 USB 拷贝')
    def tick():
        if svc:
            seconds=max(0,int(svc.end-time.monotonic()))
            if not seconds:root.destroy();return
            msg='等待扫码' if not svc.progress else ('下载已传完，可关闭' if svc.progress>=1 else '传输中 %d%%'%round(100*svc.progress))
            status.configure(text=msg+'   ·   剩余 %02d:%02d'%divmod(seconds,60))
        root.after(500,tick)
    picker.bind('<<ComboboxSelected>>',start)
    tk.Button(root,text='关闭传输',command=root.destroy,padx=20,pady=6,bg='#ffedf3',fg='#b42054',relief='flat').pack(pady=12)
    try:start();tick();root.mainloop()
    finally:
        if svc:svc.stop()
if __name__=='__main__':
    if '--check' in sys.argv:check()
    else:show()

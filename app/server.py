"""Local only. Run via 启动图库.cmd. Serves an allowlist of public files, no network dependencies."""
import os,sys,threading,subprocess,struct,base64,io,mimetypes,webbrowser,urllib.request
import hashlib,secrets,time,traceback
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,unquote
from catalog import *
from media import *
import collections_store

def session_id(root):
    return 'dock-'+hashlib.sha256(str(root).encode()).hexdigest()[:12]

class Gallery:
    def __init__(self,user='user',use_model=True):
        init_data()
        self.user=ROOT/user
        self.user.mkdir(exist_ok=True,parents=True)
        self.imports=load(self.user/'imports.json',[])
        self.people=load(ROOT/'data/people.json',[])
        self.rows=load(ROOT/'data/library.json')+self.imports
        self.lock=threading.RLock()
        self.hd={}
        self.hd_hashes={}
        self.prefer_hd=load(self.user/'quality.json',{}).get('hd',True) is True
        records={r['id']:r for r in self.rows}
        for version in load(ROOT/'data/clarity.json',[]):
            key=version['id']
            row=records.get(key)
            if not row or row['frames']!=1 or row['sha256']!=version['source_sha256']:continue
            if not re.fullmatch(r'BD-[0-9a-f]{12}',key):continue
            hd='hd/'+key+'.png'
            thumb='hd/preview/'+key+'.webp'
            if version['path']!=hd or version['preview']!=thumb:continue
            if (ROOT/hd).is_file() and (ROOT/hd).stat().st_size==version['bytes'] and (ROOT/thumb).is_file():
                self.hd[key]=(hd,thumb)
                self.hd_hashes[version['sha256']]=row
        self.model=None
        if use_model and (ROOT/'model/model_quantized.onnx').is_file() and (ROOT/'model/tokenizer.json').is_file():
            try:
                from semantics import Index
                self.model=Index()
                self.model.refresh(self.rows,ROOT/'data/bge.npz' if not self.imports else self.user/'bge.npz')
            except Exception:
                traceback.print_exc()
                self.model=None
        self.index()
    def index(self):
        self.byid={r['id']:r for r in self.rows}
        self.assets={r[k] for r in self.rows for k in ('path','preview','export') if k in r}
        self.assets.update(p for pair in self.hd.values() for p in pair)
    def select_copy(self,row,prefer):
        choice=self.hd.get(row['id'])
        if prefer is True and choice and (ROOT/choice[0]).is_file():
            return dict(row,export=choice[0])
        return row
    def quality(self,flag):
        if type(flag) is not bool:raise ValueError('请选择高清或原版')
        with self.lock:
            save(self.user/'quality.json',{'hd':flag})
            self.prefer_hd=flag
            return dict(hd=flag)
    def getstate(self):
        return load(self.user/'marks.json',{})
    def packs(self,request=None):
        with self.lock:
            path=self.user/'packs.json'
            if request is None:return load(path,[])
            return collections_store.change(path,self.byid,request)
    def mark(self,key,op):
        with self.lock:
            if key not in self.byid or op not in ('fav','pin','use'):raise ValueError('无效操作')
            marks=self.getstate()
            row=marks.setdefault(key,{})
            if op=='use':row.update(count=row.get('count',0)+1,last=int(time.time()*1000))
            else:row[op]=not row.get(op,False)
            save(self.user/'marks.json',marks)
            return row
    def add_pack(self,p):
        from community_pack import unpack
        rows=unpack(base64.b64decode(p['data'],validate=True))
        with self.lock:
            pending={}
            for fields,raw,meta in rows:
                self.add(fields,(raw,meta),pending)
            if pending:self.commit_imports(list(pending.values()))
            return dict(group=rows[0][0]['group'],items=[site_record(r) for r in pending.values()],
                        skipped=len(rows)-len(pending))
    def add(self,p,prepared=None,pending=None):
        # File names and paths are assigned from decoded bytes, never from browser paths.
        raw=prepared[0] if prepared else base64.b64decode(p['data'],validate=True)
        if not raw or len(raw)>15*1024**2:raise ValueError('文件为空或超过 15 MB')
        digest=hashlib.sha256(raw).hexdigest()
        with self.lock:
            exact=self.hd_hashes.get(digest) or next((r for r in self.rows if r['sha256']==digest),None)
            if exact:return dict(status='duplicate',item=site_record(exact))
            if prepared:
                if digest in pending:return
                meta=prepared[1]
            else:meta,_=info(io.BytesIO(raw),True)
            near=[r for r in self.rows if distance(r['phash'],meta['phash'])<=9]
            if near and not prepared and p.get('confirm')!=digest:
                return dict(status='similar',hash=digest,items=[site_record(r) for r in sorted(near,key=lambda r:distance(r['phash'],meta['phash']))[:6]])
            def field(k,default='',cap=180):
                return str(p.get(k,'')).strip()[:cap] or default
            def words(k):
                if prepared:return p[k]
                return list(dict.fromkeys(x for x in re.split('[,，/、 ]+',field(k)) if x))[:10]
            tags=words('tags')
            if not tags or not field('scene') or not field('description'):raise ValueError('请填写情绪、画面和对话场景')
            who=words('characters') or ['未知']
            characters=[];bands=[];aliases=[]
            for name in who:
                match=next((z for z in self.people if name in [z['name']]+z['aliases']),None)
                if match:
                    characters.append(match['name']);aliases+=match['aliases'];bands.append(match['band'])
                else:characters.append(name)
            if field('band'):bands=[field('band')]
            page=field('page','',600)
            if page and urlsplit(page).scheme not in ('http','https'):raise ValueError('来源需填写 http 或 https 网址')
            key='BD-'+digest[:12]
            if key in self.byid or (prepared and any(x['id']==key for x in pending.values())):raise ValueError('编号冲突，请重新选择文件')
            path=self.user/(key+'.'+meta['format'].lower())
            rel=path.relative_to(ROOT).as_posix()
            meta.update(id=key,key=key,sha256=digest,path=rel,preview=rel,score=max(1,min(10,int(field('score','8')))),
                intensity=max(1,min(5,int(field('intensity','3')))),tags=tags,emotion=tags[0],category=category(tags),pick=0,
                description=field('description'),scene=field('scene'),text=field('text'),characters=characters,aliases=aliases,
                bands=list(dict.fromkeys(bands or ['未知'])),kind='自己导入',stage=99,title=field('name'),url='',page=page,
                source='个人导入',group=field('group','个人导入',36),author=field('author','未知'),filename=clean(tags[0]+'-'+characters[0])+'-'+path.name)
            if prepared:
                for k in ('source','author','license','credit','description','scene','text'):
                    meta[k]=p[k]
                meta.update(kind='社区贴纸',pick=int(p.get('pick',False)),bands=p['bands'] or bands or [p['group']],
                            aliases=list(dict.fromkeys(aliases+p['aliases'])))
            if path.exists() and sha(path)!=digest:raise ValueError('原件已存在且内容不同')
            if not path.exists():path.write_bytes(raw)
            if meta['frames']==1 and meta['width']>520:
                pre=self.user/(key+'-preview.webp');preview(path,pre)
                meta['preview']=pre.relative_to(ROOT).as_posix()
            if meta['frames']==1 and meta['format']=='WEBP':
                export=self.user/(key+'.png')
                with Image.open(path) as im:im.convert('RGBA').save(export)
                meta['export']=export.relative_to(ROOT).as_posix()
                meta['filename']=meta['filename'][:-4]+'png'
            if prepared:
                pending[digest]=meta
                return
            self.commit_imports([meta])
            return dict(status='ok',item=site_record(meta))
    def commit_imports(self,rows):
        save(self.user/'imports.json',self.imports+rows)
        self.imports.extend(rows);self.rows.extend(rows);self.index()
        if self.model:
            try:self.model.refresh(self.rows,self.user/'bge.npz')
            except Exception:traceback.print_exc();self.model=None
def clipboard_formats(row,file_only=False):
    path=(ROOT/row.get('export',row['path'])).resolve()
    data={'files':struct.pack('<IiiII',20,0,0,0,1)+(str(path)+'\0\0').encode('utf-16-le')}
    # Keep animation as a file. Chat clients can otherwise choose the first frame.
    if row['frames']==1 and not file_only:
        with Image.open(path) as im:
            a=ImageOps.exif_transpose(im).convert('RGBA')
            png=io.BytesIO();a.save(png,format='PNG')
            rgb=Image.new('RGB',a.size,'white');rgb.paste(a,mask=a.getchannel('A'))
            bmp=io.BytesIO();rgb.save(bmp,format='BMP')
            data.update(png=png.getvalue(),dib=bmp.getvalue()[14:])
    return data
def clipboard_payload(row,mode='auto'):
    if mode not in ('auto','image','file'):raise ValueError('未知复制方式')
    parts=clipboard_formats(row,mode=='file')
    if mode=='file' or row['frames']>1:return {'files':parts['files']}
    if mode=='image':parts.pop('files',None)
    return parts
def clipboard(row,mode='auto',backend=None):
    import win32gui
    if backend is None:
        import win32clipboard as backend
    cb=backend
    data=clipboard_payload(row,mode)
    # Associate the immediate-render data with a message-only window on this thread.
    owner=win32gui.CreateWindowEx(0,'STATIC','',0,0,0,0,0,-3,0,0,None)
    try:
        for i in range(5):
            try:cb.OpenClipboard(owner);break
            except Exception:
                if i==4:raise
                time.sleep(.06)
        try:
            cb.EmptyClipboard()
            if 'png' in data:
                cb.SetClipboardData(cb.RegisterClipboardFormat('PNG'),data['png'])
                cb.SetClipboardData(8,data['dib'])
            if 'files' in data:cb.SetClipboardData(15,data['files'])
        finally:cb.CloseClipboard()
        # Closing a CF_DIB write can publish synthesized formats and advance the
        # sequence. Sample only after close, while our owner window still exists.
        seq=cb.GetClipboardSequenceNumber()
        if not seq or cb.GetClipboardOwner()!=owner or cb.GetClipboardSequenceNumber()!=seq:
            return 0
        return seq
    finally:win32gui.DestroyWindow(owner)
PANEL=ROOT/'app'/'panel'/'StickerDockPanel.exe'
def active_shortcut(host):
    try:
        panel,owner,key,url=(ROOT/'work/panel-ready.txt').read_text('utf-8-sig').strip().split('|')
        if owner==str(os.getpid()) and url=='http://'+host+'/' and os.name=='nt':
            import win32gui,win32process
            hwnd=win32gui.FindWindow(None,'StickerDock · 聊天选图 '+owner)
            if hwnd and win32process.GetWindowThreadProcessId(hwnd)[1]==int(panel):return key
    except (OSError,ValueError,ImportError):pass
    return ''
def start_panel(host,tray=False):
    if not PANEL.is_file():raise ValueError('缺少聊天面板，请检查 app/panel 文件夹')
    cmd=[str(PANEL),'http://'+host+'/',str(os.getpid())]
    if tray:cmd.append('--tray')
    env=os.environ.copy()
    if getattr(sys,'frozen',False):
        env.pop('STICKER_PYTHONW',None)
    else:
        env['STICKER_PYTHONW']=str(Path(sys.executable).with_name('pythonw.exe'))
    return subprocess.Popen(cmd,cwd=ROOT,env=env)
def locate(row):
    subprocess.Popen([str(Path(os.environ['WINDIR'])/'explorer.exe'),'/select,',str(ROOT/row['path'])])
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*_):pass
    def handle_error(self):self.reply({'error':'请求不合法'},400)
    def reply(self,val,status=200):
        b=json.dumps(val,ensure_ascii=False).encode()
        self.headers_for(b,'application/json; charset=utf-8',status)
    def headers_for(self,b,mime,status=200,cache=False):
        self.send_response(status)
        self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(b)))
        self.send_header('Cache-Control','private, max-age=86400' if cache else 'no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.send_header('Referrer-Policy','no-referrer')
        self.end_headers()
        try:self.wfile.write(b)
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
    def valid(self):
        return self.headers.get('Host')==self.server.host
    def do_GET(self):
        if not self.valid():return self.reply({},403)
        a=self.server.app
        name=unquote(urlsplit(self.path).path[1:]) or 'index.html'
        if name=='api/id':return self.reply(session_id(ROOT))
        if name=='api/boot':return self.reply(dict(token=self.server.token,model=bool(a.model),marks=a.getstate(),packs=a.packs(),panel=PANEL.is_file(),shortcut=active_shortcut(self.server.host),hd=a.prefer_hd,hdIds=list(a.hd),extra=[site_record(x) for x in a.imports]))
        if name not in {'index.html','app/ui.css','app/search.js','app/ui.js','data/offline.js','data/clarity.js','app/clarity.js','app/packs.js','app/packs.css','app/submissions.js','app/submissions.css','app/logo.svg','panel.html','app/panel.css','app/panel.js'} and name not in a.assets:
            return self.reply({},404)
        path=(ROOT/name).resolve()
        if ROOT not in path.parents or not path.is_file():return self.reply({},404)
        mime={'.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.html':'text/html; charset=utf-8'}.get(path.suffix,mimetypes.guess_type(str(path))[0] or 'application/octet-stream')
        self.headers_for(path.read_bytes(),mime,cache=name in a.assets)
    def do_POST(self):
        if not self.valid() or self.headers.get('Origin')!='http://'+self.server.host or self.headers.get('X-Gallery')!=self.server.token:
            return self.reply({},403)
        a=self.server.app
        try:
            n=int(self.headers.get('Content-Length','0'))
            if n<1 or n>22*1024**2:return self.reply({'error':'请求过大'},413)
            p=json.loads(self.rfile.read(n));op=self.path
            if op=='/api/search':
                return self.reply(a.model.search(str(p['query'])[:240]) if a.model else {})
            if op=='/api/community':return self.reply(a.add_pack(p))
            if op=='/api/import':return self.reply(a.add(p))
            if op=='/api/panel':
                start_panel(self.server.host,p.get('tray') is True)
                return self.reply(True)
            if op=='/api/quality':return self.reply(a.quality(p.get('hd')))
            if op=='/api/submission':
                import submissions
                return self.reply(submissions.handle(ROOT,a,p))
            if op=='/api/packs':return self.reply(a.packs(p))
            row=a.byid[p['id']]
            if op=='/api/mark':return self.reply(a.mark(row['id'],p['action']))
            if op=='/api/copy':clipboard(a.select_copy(row,p.get('hd',a.prefer_hd)));return self.reply(a.mark(row['id'],'use'))
            if op=='/api/quickcopy':
                sequence=clipboard(a.select_copy(row,p.get('hd',a.prefer_hd)),p.get('mode','image'))
                return self.reply(dict(mark=a.mark(row['id'],'use'),sequence=sequence))
            if op=='/api/locate':locate(row);return self.reply(True)
            self.reply({},404)
        except (ValueError,KeyError,TypeError,Image.DecompressionBombError) as e:self.reply({'error':str(e)[:132]},400)
        except Exception:traceback.print_exc();self.reply({'error':'本机操作失败，请检查文件或改用保存'},500)
class LocalHTTPServer(ThreadingHTTPServer):
    allow_reuse_address=False
def make(port=0,app=None):
    s=LocalHTTPServer(('127.0.0.1',port),Handler)
    s.host='127.0.0.1:'+str(s.server_port);s.token=secrets.token_hex(24)
    s.app=app or Gallery()
    return s
def run(quick=False,tray=False):
    for port in range(17632,17642):
        url=f'http://127.0.0.1:{port}/'
        try:s=make(port);break
        except OSError as err:
            if getattr(err,'winerror',None) not in (10048,10013) and err.errno not in (98,10048):raise
            try:
                op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
                with op.open(url+'api/id',timeout=.6) as r:
                    if json.load(r)==session_id(ROOT):
                        if quick:
                            token=json.load(op.open(url+'api/boot',timeout=3))['token']
                            req=urllib.request.Request(url+'api/panel',data=json.dumps({'tray':tray}).encode(),headers={'Origin':url[:-1],'X-Gallery':token,'Content-Type':'application/json'})
                            op.open(req,timeout=3).close()
                        else:webbrowser.open(url)
                        return
            except Exception:continue
    else:raise RuntimeError('本地端口均被占用')
    if quick:
        thread=threading.Thread(target=s.serve_forever,daemon=True)
        thread.start()
        try:
            if start_panel(s.host,tray).wait():raise RuntimeError('面板退出异常，请检查 WebView2 运行环境')
        finally:s.shutdown();s.server_close()
        return
    print('StickerDock  '+url+'\n关闭此窗口即可退出。',flush=True)
    if '--no-browser' not in sys.argv:webbrowser.open(url)
    try:s.serve_forever()
    except KeyboardInterrupt:pass
    finally:s.server_close()
def check():
    srv=make()
    runner=threading.Thread(target=srv.serve_forever,daemon=True);runner.start()
    try:
        req=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        base='http://'+srv.host+'/'
        boot=json.load(req.open(base+'api/boot',timeout=10))
        assert 'StickerDock'.encode('utf-8') in req.open(base,timeout=10).read()
        for row in srv.app.rows:
            assert (ROOT/row['path']).is_file()
        print('启动检查通过',len(srv.app.rows),'本地语义检索' if boot['model'] else '本地词表检索')
    finally:
        srv.shutdown();srv.server_close()
if __name__=='__main__':
    if '--check' in sys.argv:check()
    else:run()

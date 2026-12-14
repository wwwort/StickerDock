"""Project-local Android packaging. All private keys stay off the phone."""
import os,sys,pathlib,json,subprocess,secrets,shutil,hashlib,zipfile,struct
from pathlib import Path

SRC=Path(__file__).resolve().parent
ROOT=SRC.parent
TOOLS=ROOT/'work/android-tools'
BUILD=ROOT/'work/mobile-build'
SITE=BUILD/'site'
OUT=ROOT/'手机版'
JDK=Path(os.getenv('POCKET_JDK',r'C:\Program Files\Java\jdk-21'))/'bin'
PRIVATE=SRC/'private'
DIGESTS={
    'aapt2.exe':'1f02121ed78cf80865c1dfae460d227021bc64338f307591a6a8686f0e100233',
    'android.jar':'ee568219aa3754977207a8fd849fdbf3a299658dd26dd0907d39ca830587f8aa',
    'apksig.jar':'c070ed1394629d74641aa0906f60b2ffa1ee77e6366a1f93437f59717b1aeb89',
    'r8.jar':'0d4f2f68c4fcbc9434eff122f41feb6fb1d98efd2faa530cec1abacab1cea03d'}
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(*args,env=None):
    # Windows aapt2 accepts the project-relative UTF-8 paths on non-ASCII desktops.
    subprocess.run([str(v).replace(str(ROOT)+os.sep,'') for v in args],check=True,cwd=ROOT,env=env)
def data(file):
    return json.loads((ROOT/'data'/file).read_text('utf8'))
def site():
    import re
    SITE.mkdir(exist_ok=True,parents=True)
    media={}
    def add(rel,path):
        p=ROOT/path
        if p.resolve().parent not in [ROOT/x for x in ('originals','compat','hd','previews')]:raise ValueError(path)
        if not p.is_file():raise FileNotFoundError(p)
        to=SITE/rel
        to.parent.mkdir(exist_ok=True)
        if not to.exists() or not os.path.samefile(p,to):
            if to.exists():to.unlink()
            try:os.link(p,to)
            except OSError:shutil.copyfile(p,to)
        media[rel]=p
    hd={v['id']:v for v in data('clarity.json')} if (ROOT/'data/clarity.json').exists() else {}
    cards=[]
    for r in data('library.json'):
        key=r['id']
        assert re.fullmatch('BD-[a-f0-9]{12}',key)
        assert digest(ROOT/r['path'])==r['sha256']
        item={k:r[k] for k in ('key','id','characters','aliases','bands','tags','emotion','text','category','scene','description','author','kind','source','credit','publisher','pick','alpha','frames','series','score','intensity','format') if k in r}
        item['group']=r.get('group','内置图库')
        original=r.get('export',r['path'])
        ext=Path(original).suffix.lower()
        assert ext in ('.png','.gif','.jpg')
        item['lo']=key+ext
        add('media/'+item['lo'],original)
        if r['preview']!=r['path'] and r['preview'].endswith('.webp'):
            item['thumb']=key+'.webp'
            add('thumb/'+item['thumb'],r['preview'])
        if key in hd:
            v=hd[key]
            assert r['frames']==1 and v['source_sha256']==r['sha256'] and digest(ROOT/v['path'])==v['sha256']
            item['hi']=key+'-hd.png'
            add('media/'+item['hi'],v['path'])
        cards.append(item)
    for f in [SRC/'web'/n for n in ['app.js','app.css','index.html']]+[ROOT/'app/search.js',ROOT/'app/logo.svg',ROOT/'app/packs.js',ROOT/'app/packs.css']:
        if f.name=='search.js':
            # Android 10's earliest WebView predates optional chaining.
            (SITE/f.name).write_text(f.read_text('utf8').replace('scored[0]?.[0]', '(scored[0]||[])[0]'),'utf8')
        else:shutil.copyfile(f,SITE/f.name)
        media[f.name]=SITE/f.name
    g=SITE/'gallery.js'
    g.write_text('window.BANDORI='+json.dumps(cards,ensure_ascii=False,separators=(',',':'))+';','utf8')
    media[g.name]=g
    print('Gallery',len(cards),'HD',len(hd),'GIF',sum(r['frames']>1 for r in cards),flush=True)
    return media

def create_key():
    PRIVATE.mkdir(exist_ok=True)
    passwd=PRIVATE/'local-pass.txt'
    key=PRIVATE/'personal.p12'
    if not passwd.exists():
        if key.exists():raise RuntimeError('Missing signing password')
        with passwd.open('x') as f:f.write(secrets.token_hex(28))
    env={**os.environ,'POCKET_SIGNING':passwd.read_text().strip()}
    if not key.exists():
        if (OUT/'StickerDock.apk').exists():raise RuntimeError('Do not replace the existing signing identity')
        run(JDK/'keytool.exe','-genkeypair','-keystore',key,'-storetype','PKCS12','-storepass:env','POCKET_SIGNING',
            '-alias','personal','-keyalg','RSA','-keysize',3072,'-sigalg','SHA256withRSA','-validity','11000','-dname','CN=StickerDock Local',env=env)
    return key,env

def build():
    for name,val in DIGESTS.items():
        if digest(TOOLS/name)!=val:raise RuntimeError('Unexpected tool '+name)
    assets=site()
    OUT.mkdir(exist_ok=True)
    tmp=BUILD/('run-'+secrets.token_hex(5))
    tmp.mkdir()
    for part in ['gen','java','dex','sign']:(tmp/part).mkdir()
    aapt=TOOLS/'aapt2.exe'
    sdk=TOOLS/'android.jar'
    apk=tmp/'base.apk'
    run(aapt,'compile','--dir',SRC/'res','-o',tmp/'res.zip')
    run(aapt,'link','-I',sdk,'--manifest',SRC/'AndroidManifest.xml','--java',tmp/'gen','-o',apk,tmp/'res.zip')
    run(JDK/'javac.exe','--release',8,'-Xlint:-options','-encoding','utf8','-cp',sdk,'-d',tmp/'java',
        *sorted((SRC/'src').glob('*.java')),*sorted((tmp/'gen').rglob('R.java')))
    run(JDK/'java.exe','-cp',TOOLS/'r8.jar','com.android.tools.r8.D8','--release','--min-api',29,'--lib',sdk,
        '--output',tmp/'dex',*sorted((tmp/'java').rglob('*.class')))
    with zipfile.ZipFile(apk,'a') as z:
        z.write(tmp/'dex/classes.dex','classes.dex')
        for rel,p in assets.items():
            z.write(p,'assets/'+rel,zipfile.ZIP_STORED if '/' in rel else zipfile.ZIP_DEFLATED)
    run(JDK/'javac.exe','-encoding','utf8','-cp',TOOLS/'apksig.jar','-d',tmp/'sign',SRC/'Sign.java')
    key,env=create_key()
    staged=tmp/'ready.apk'
    run(JDK/'java.exe','-cp',str(tmp/'sign')+';'+str(TOOLS/'apksig.jar'),'Sign',staged,apk,key,env=env)
    with zipfile.ZipFile(staged) as z:
        assert not z.testzip()
        assert set(i for i in z.namelist() if i.startswith('assets/'))=={'assets/'+k for k in assets}
        for rel,p in assets.items():
            entry=z.getinfo('assets/'+rel)
            assert hashlib.sha256(z.read(entry)).hexdigest()==digest(p)
            if rel.startswith('media/'):assert not entry.compress_type
        i=z.getinfo('resources.arsc')
        with staged.open('rb') as f:
            f.seek(i.header_offset+26);a,b=struct.unpack('<HH',f.read(4))
            assert (i.header_offset+30+a+b)%4==0 and not i.compress_type
    final=OUT/'StickerDock.apk'
    staged.replace(final)
    (OUT/'SHA256.txt').write_text(digest(final)+'  '+final.name+'\n','ascii')
    apk.unlink()
    print(final.name,round(final.stat().st_size/2**20,1),'MiB',digest(final))
if __name__=='__main__':
    if '--site' in sys.argv:site()
    else:build()

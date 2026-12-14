"""Offline anime sticker upscaling. Derived files only. Run from the gallery root."""
import argparse,hashlib,json,os,shutil,subprocess,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from media import ROOT,Image,ImageOps,np,sha
from catalog import load,save

CACHE=ROOT/'work/superres'
BIN=ROOT/'model/anime-sr'
TOOL=BIN/'realesrgan-ncnn-vulkan.exe'
MODEL='realesrgan-x4plus-anime'
DEST=ROOT/'hd'
CHECKSUMS={
'realesrgan-ncnn-vulkan.exe':'07e49f7cbb4ede01ae4dd4c399d3a7e5846e3d2085c3128eff881e55cb7b1a0c',
'vcomp140.dll':'8f72ef2e483465444b2059fc6744d6cb22cd8d8a27f6fa56befd2a42dcd0f78b',
'models/realesrgan-x4plus-anime.bin':'fe01c269cfd10cdef8e018ab66ebe750cf79c7af4d1f9c16c737e1295229bacc',
'models/realesrgan-x4plus-anime.param':'2b8fb6e0ae4d2d85704ca08c119a2f5ea40add4f2ecd512eb7f4cd44b6127ed4'}
def verify_runner():
    for name,digest in CHECKSUMS.items():
        if sha(BIN/name)!=digest:raise ValueError('Unexpected tool version: '+name)
def rgb_bleed(im):
    # Discard palette matte colours. Continue the colour of the nearest real pixel.
    import cv2
    pix=np.array(im)
    gap=pix[:,:,3]<32
    if not gap.all() and gap.any():
        _,labels=cv2.distanceTransformWithLabels(gap.astype('uint8'),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
        lut=np.zeros((int(labels.max())+1,3),np.uint8)
        lut[labels[~gap]]=pix[~gap,:3]
        pix[gap,:3]=lut[labels[gap]]
    return Image.fromarray(pix[:,:,:3])
def read_source(r):
    f=ROOT/r['path']
    if sha(f)!=r['sha256']:raise RuntimeError('Unexpected original: '+r['id'])
    with Image.open(f) as im:
        if getattr(im,'n_frames',1)!=1:raise ValueError('No animation allowed')
        return ImageOps.exif_transpose(im).convert('RGBA')
def input_size(r):
    # Some community WebP files are already pixel-doubled. Suppress those steps
    # before inference instead of turning them into conspicuous ink lines.
    if r['width']==r['height']==512 and r.get('antialias') is True:
        side=320
        return side,side
    return r['width'],r['height']
def paths(r):
    stem=r['id']+('-antialias' if input_size(r)!=(r['width'],r['height']) else '')
    return [stem+'.png']+([stem+'-a.png'] if r['alpha'] else [])
def prepare(r):
    im=read_source(r).resize(input_size(r),Image.Resampling.LANCZOS)
    rgba=rgb_bleed(im)
    rgba.save(CACHE/'input'/paths(r)[0],compress_level=2)
    if r['alpha']:im.getchannel('A').convert('RGB').save(CACHE/'input'/paths(r)[1],compress_level=2)
def valid(r):
    for name in paths(r):
        path=CACHE/'raw'/name
        if not path.exists():return False
        try:
            with Image.open(path) as out:
                if out.size!=tuple(n*4 for n in input_size(r)):return False
                out.verify()
        except Exception:return False
    return True
def run_batch(rows,gpu):
    verify_runner()
    for k in ['input','raw','runs']:(CACHE/k).mkdir(exist_ok=True,parents=True)
    jobs=[r for r in rows if not valid(r)]
    start=time.time()
    for offset in range(0,len(jobs),36):
        batch=jobs[offset:offset+36]
        folder=CACHE/'runs'/str(time.time_ns())
        folder.mkdir()
        for r in batch:
            prepare(r)
            for f in paths(r):
                try:os.link(CACHE/'input'/f,folder/f)
                except OSError:shutil.copyfile(CACHE/'input'/f,folder/f)
        cmd=[str(TOOL),'-i',str(folder),'-o',str(CACHE/'raw'),'-m',str(BIN/'models'),'-n',MODEL,'-g',str(gpu),'-f','png','-s','4','-t','256','-j','1:1:2','-v']
        with (CACHE/'run.log').open('ab') as log:
            subprocess.run(cmd,cwd=BIN,check=True,stdin=subprocess.DEVNULL,stdout=log,stderr=log,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=600)
        missing=[r['key'] for r in batch if not valid(r)]
        if missing:raise RuntimeError('Incomplete SR outputs: '+str(missing[:6]))
        print('Model:',offset+len(batch),'/',len(jobs),round(time.time()-start,1),'s',flush=True)
def selected(row):
    return row['frames']==1 and (max(row['width'],row['height'])<=320 or input_size(row)!=(row['width'],row['height']))
def reusable(r,v):
    # Reuse the published copies even after removing the inference scratch files.
    if not v or v['model']!=MODEL or v['source_sha256']!=r['sha256']:return False
    png=DEST/(r['id']+'.png')
    webp=DEST/'preview'/(r['id']+'.webp')
    if png.relative_to(ROOT).as_posix()!=v['path'] or webp.relative_to(ROOT).as_posix()!=v['preview']:return False
    if not png.is_file() or not webp.is_file() or sha(png)!=v['sha256']:return False
    if sha(ROOT/r['path'])!=r['sha256']:raise ValueError('Original changed: '+r['key'])
    try:
        with Image.open(webp) as im:im.load()
    except OSError:return False
    return True
def clip(x):return np.rint(np.clip(x,0,255)).astype('uint8')
def finish(r,folder,save_thumb=True):
    import cv2
    src=read_source(r)
    w,h=src.size
    small=max(w,h)<=320
    scale=4 if small else 1.5
    size=(int(w*scale),int(h*scale))
    def output(k,mode):
        with Image.open(CACHE/'raw'/paths(r)[k]) as im:
            return np.asarray(im.convert(mode).resize(size,Image.Resampling.LANCZOS),dtype=np.float32)
    def up(data):return cv2.resize(data,size,interpolation=cv2.INTER_CUBIC)
    def down(data):return cv2.resize(data,src.size,interpolation=cv2.INTER_AREA)
    # Correct local colour drift using source-scale residuals. Protect the
    # original strokes in patches that the model changed most strongly.
    smooth=input_size(r)!=src.size
    rgb=np.asarray(rgb_bleed(src),dtype=np.float32)
    sr=output(0,'RGB')
    residual=rgb-down(sr)
    err=np.max(np.abs(residual),axis=2)
    risk=up(cv2.GaussianBlur(np.clip((err-12)/38,0,1),(3,3),.6))
    mix=np.clip(risk*(.31 if smooth else .56)+(.075 if smooth else .09),.06,.72)[:,:,None]
    if smooth:residual=cv2.GaussianBlur(residual,(5,5),.82)
    sr+=np.clip(up(residual),-27,27)*(.40 if smooth else .50)
    final=clip(sr*(1-mix)+np.clip(up(rgb),0,255)*mix)
    img=Image.fromarray(final)
    aerr=0.
    if r['alpha']:
        a=np.asarray(src.getchannel('A'),dtype=np.float32)
        base=np.clip(up(a),0,255)
        mask=output(1,'L')
        # Bound the change at the contour. Flat clear/opaque areas stay exact.
        m=base+.88*np.clip(mask-base,-155,155)
        m+=.20*np.clip(up(a-down(m)),-55,55)
        envelope=np.ones((3,3),dtype=np.uint8)
        m=np.maximum(m,cv2.resize(cv2.erode(a,envelope),size,interpolation=cv2.INTER_NEAREST))
        m=np.minimum(m,cv2.resize(cv2.dilate(a,envelope),size,interpolation=cv2.INTER_NEAREST))
        m[m<5]=0;m[m>250]=255
        aerr=float(np.abs(down(m)-a).mean())
        if aerr>5.5:m=base
        alpha=clip(m)
        aerr=float(np.abs(down(alpha.astype(np.float32))-a).mean())
        final[alpha==0]=0
        img=Image.fromarray(final);img.putalpha(Image.fromarray(alpha))
    path=folder/(r['id']+'.png')
    temp=path.with_suffix('.tmp')
    img.save(temp,format='PNG',compress_level=4)
    temp.replace(path)
    def flat(im,bg):
        tmp=Image.new('RGB',im.size,(bg,bg,bg))
        tmp.paste(im,mask=im.getchannel('A') if 'A' in im.getbands() else None)
        return np.asarray(tmp,dtype=np.float32)
    delta=np.abs(down(flat(img,235))-flat(src,235))
    if save_thumb:
        thumb=folder/'preview'/(r['id']+'.webp')
        tmp=img.copy();tmp.thumbnail((496,440),Image.Resampling.LANCZOS)
        tmp.save(thumb,'WEBP',lossless=True,method=3)
    return dict(key=r['key'],id=r['id'],source_sha256=r['sha256'],sha256=sha(path),
        width=size[0],height=size[1],scale=scale,model=MODEL,path='hd/'+path.name,
        preview='hd/preview/'+r['id']+'.webp',bytes=path.stat().st_size,
        alpha_mae=round(aerr,3),rgb_mae=round(float(delta.mean()),3),p99=round(float(np.percentile(delta,99)),2))
def publish(rows,sample,existing):
    from concurrent.futures import ThreadPoolExecutor
    import cv2
    cv2.setNumThreads(1)
    dest=CACHE/'samples' if sample else DEST
    (dest/'preview').mkdir(exist_ok=True,parents=True)
    print('Rendering',len(rows)-len(existing),'reusing',len(existing),flush=True)
    with ThreadPoolExecutor(3) as pool:
        records=list(pool.map(lambda r:existing.get(r['id']) or finish(r,dest,not sample),rows))
    save(CACHE/('samples.json' if sample else 'metrics.json'),records)
    if not sample:
        outliers=[r['key'] for r in records if r['rgb_mae']>6 or r['alpha_mae']>5 or r['bytes']>4*1024**2]
        if outliers:raise ValueError('Review before publishing: '+str(outliers))
        save(ROOT/'data/clarity.json',records)
        public={a['id']:{k:a[k] for k in ('width','height','path','preview')} for a in records}
        p=ROOT/'data/clarity.js'
        p.with_suffix('.tmp').write_text('window.BANDORI_HD='+json.dumps(public,separators=(',',':'))+';','utf8')
        p.with_suffix('.tmp').replace(p)
    print('Complete',len(records),'max error',max(r['rgb_mae'] for r in records),flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--sample',action='store_true')
    ap.add_argument('--render-all',action='store_true',help='Re-render previously published HD copies')
    ap.add_argument('--gpu',type=int,default=0)
    opt=ap.parse_args()
    rows=load(ROOT/'data/library.json')
    rows=[r for r in rows if selected(r)]
    if opt.sample:rows=rows[:8]
    if not rows:raise SystemExit('No small stickers found')
    print('Candidates',len(rows),flush=True)
    old={} if opt.sample or opt.render_all else {x['id']:x for x in load(ROOT/'data/clarity.json',[])}
    keep={r['id']:old[r['id']] for r in rows if reusable(r,old.get(r['id']))}
    run_batch([r for r in rows if r['id'] not in keep],opt.gpu)
    publish(rows,opt.sample,keep)

"""Content fingerprints and previews. Never rewrite an original."""
import hashlib, math, warnings
from pathlib import Path
from PIL import Image, ImageOps
import numpy as np
warnings.filterwarnings('ignore',message='Palette images with Transparency expressed in bytes.*')
ROOT=Path(__file__).resolve().parents[1]
def composite(im):
    m=im.convert('RGBA')
    bg=Image.new('RGB',m.size,(241,242,247))
    bg.paste(m,mask=m.getchannel('A'))
    return bg
C=np.cos(np.pi/32*np.outer(np.arange(8),np.arange(32)+.5))
def hashes(im):
    pic=composite(im)
    x=np.asarray(pic.convert('L').resize((32,32),Image.Resampling.LANCZOS),dtype=float)
    low=(C@x@C.T).flatten()
    return np.packbits(low>np.median(low[1:])).tobytes().hex(),np.asarray(pic.resize((12,12),Image.Resampling.BILINEAR)).flatten()
def info(path,full=False):
    with Image.open(path) as im:
        n=getattr(im,'n_frames',1)
        if im.format not in ['PNG','JPEG','WEBP','GIF'] or im.width*im.height>18000000 or n>600 or n*im.width*im.height>180000000:
            raise ValueError('仅支持常见尺寸的 PNG、JPG、GIF 或 WebP')
        mode=im.format.lower().replace('jpeg','jpg')
        ph,vec=hashes(im)
        m={'format':mode.upper(),'width':im.width,'height':im.height,'frames':n,'type':'动态' if n>1 else '静态','alpha':im.convert('RGBA').getextrema()[3][0]<255,'phash':ph}
        if n>1 and full:
            times=[];fh=[]
            for i in range(n):
                im.seek(i);im.load();times.append(im.info.get('duration',0))
                if i in (0,n//3,n*2//3,n-1):fh.append(hashes(im)[0])
            m.update(duration_ms=sum(times),motion=fh)
        return m,vec
def distance(a,b):return (int(a,16)^int(b,16)).bit_count()
def preview(src,dst):
    with Image.open(src) as im:
        if getattr(im,'n_frames',1)>1: raise ValueError('动图直接使用原件')
        rgba=ImageOps.exif_transpose(im).convert('RGBA')
        rgba.thumbnail((520,390),Image.Resampling.LANCZOS)
        rgba.save(dst,'WEBP',quality=91,method=4)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

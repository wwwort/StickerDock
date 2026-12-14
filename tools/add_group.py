"""Add a local folder to the shared built-in catalog. Never change input files."""
import argparse,json,sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from media import ROOT,Image,info,sha,preview,distance
from catalog import load,save,site_record,clean,category,init_data

def words(value,default):
    if isinstance(value,str):value=[value]
    if not isinstance(value,list):raise ValueError('需要字符串或数组')
    return list(dict.fromkeys(v.strip()[:64] for v in value if isinstance(v,str) and v.strip()))[:20] or default

def install(folder,name,root=ROOT):
    folder=Path(folder).resolve(strict=True)
    if not folder.is_dir():raise ValueError('请选择图片目录')
    manifest=load(folder/'group.json',{})
    group=(name or manifest.get('group') or folder.name).strip()
    if not group or len(group)>36 or not group.isprintable():raise ValueError('来源分组名应为 1 至 36 个字符')
    for part in ('data','originals','previews','compat'):
        (root/part).mkdir(exist_ok=True)
    path=root/'data/library.json'
    rows=load(path,[])
    known={r['sha256'] for r in rows}|{v['sha256'] for v in load(root/'data/clarity.json',[])}
    ids={r['id'] for r in rows}
    added=duplicate=0
    for src in sorted(folder.iterdir()):
        if src.is_symlink() or not src.is_file() or src.suffix.lower() not in ('.png','.jpg','.jpeg','.webp','.gif'):continue
        if src.stat().st_size>15*1024**2:raise ValueError('文件超过 15 MiB '+src.name)
        h=sha(src)
        if h in known:
            duplicate+=1;continue
        key='BD-'+h[:12]
        if key in ids:raise ValueError('编号冲突 '+key)
        m,_=info(src,True)
        if m['format']=='WEBP' and m['frames']>1:raise ValueError('请先将动态 WebP 另存为 GIF，再导入 '+src.name)
        details=manifest.get('items',{}).get(src.name,{})
        def field(k,d='',size=240):
            v=details.get(k,manifest.get(k,d))
            return str(v).strip()[:size] if v else d
        stem=src.stem[:64]
        tags=words(details.get('tags',manifest.get('tags',[])),[stem])
        who=words(details.get('characters',manifest.get('characters',[])),['未知'])
        bands=words(details.get('bands',manifest.get('bands',[])),[group])
        page=field('page','',600)
        if page and not page.lower().startswith(('https://','http://')):raise ValueError('来源地址须为网页')
        dest=root/'originals'/(key+'.'+m['format'].lower())
        rel=lambda f:f.relative_to(root).as_posix()
        m.update(id=key,sha256=h,key=key,title=stem,path=rel(dest),preview=rel(dest),characters=who,
                 group=group,bands=bands,aliases=words(details.get('aliases',[]),[]),tags=tags,
                 emotion=tags[0],category=category(tags),kind='分组导入',author=field('author','未知'),source=field('source',group),
                 page=page,url='',text=field('text'),description=field('description',stem),scene=field('scene',stem),
                 score=8,intensity=3,pick=int(bool(details.get('pick',False))),credit=field('credit'))
        near=next((x for x in rows if distance(x['phash'],m['phash'])<=7),None)
        if near:print('近似，按不同文件保留，请复核',src.name,near['id'])
        if not dest.exists():
            raw=src.read_bytes()
            if hashlib.sha256(raw).hexdigest()!=h:raise ValueError('导入期间文件已变化')
            with dest.open('xb') as out:out.write(raw)
        if sha(dest)!=h:raise ValueError('已存在同名不同内容的目标 '+key)
        if m['frames']==1 and m['width']>520:
            small=root/'previews'/(key+'.webp')
            if not small.exists():preview(dest,small)
            m['preview']=rel(small)
        if m['format']=='WEBP':
            out=root/'compat'/(key+'.png')
            if not out.exists():
                with Image.open(dest) as im:im.convert('RGBA').save(out)
            m['export']=rel(out)
        m['filename']=clean(stem)+'-'+Path(m.get('export',m['path'])).name
        ids.add(key);known.add(h);rows.append(m);added+=1
    if added:save(path,rows)
    js=root/'data/offline.js'
    tmp=js.with_suffix('.tmp')
    tmp.write_text('window.BANDORI='+json.dumps([site_record(x) for x in rows],ensure_ascii=False,separators=(',',':'))+';','utf8')
    tmp.replace(js)
    print(group,'新增',added,'相同文件跳过',duplicate,'内置总数',len(rows))
    return rows
if __name__=='__main__':
    init_data()
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('--name')
    args=parser.parse_args()
    install(args.folder,args.name)

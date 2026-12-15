'use strict';
const $=id=>document.getElementById(id), icon=(name,cls='')=>'<svg viewBox="0 0 24 24" class="'+cls+'" aria-hidden="true">'+({
 grid:'<rect x="3" y="3" width="7" height="7" rx="1.4"/><rect x="14" y="3" width="7" height="7" rx="1.4"/><rect x="3" y="14" width="7" height="7" rx="1.4"/><rect x="14" y="14" width="7" height="7" rx="1.4"/>',
 small:'<path stroke-width="4" stroke-dasharray=".1 7" d="M5 5H20M5 12H20M5 19H20"/>',
 heart:'<path d="M12 21 3.6 12.5C-1 7 6.6 0 12 6.5 17.4 0 25 7 20.4 12.5Z"/>',
 star:'<path d="m12 2 3.1 6.6 7.1.9-5.2 5 1.4 7-6.4-3.4-6.4 3.4 1.4-7-5.2-5 7.1-.9Z"/>',
 sparkle:'<path d="M10 3q0 9-8 9 8 0 8 10 0-10 8-10-8 0-8-9ZM19 2v6m-3-3h6M20 16v5m-2.5-2.5h5"/>',
 recent:'<path d="M3 10a9 9 0 1 1 1.5 7M3 4v6h6M12 7v6l3 2"/>',
 copy:'<rect x="8" y="8" width="13" height="13" rx="2.5"/><path d="M15 5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2"/>',
 folder:'<path d="M3 7a2 2 0 0 1 2-2h5l3 3h6a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
 info:'<circle cx="12" cy="12" r="9"/><path d="M9 9a3 3 0 1 1 4.5 2.5Q12 12.5 12 14M12 17h.01"/>',
 search:'<circle cx="10.5" cy="10.5" r="7.3"/><path d="m16 16 5 5"/>',
 chat:'<path d="M20 14a4 4 0 0 1-4 4H9l-6 4V7a4 4 0 0 1 4-4h9a4 4 0 0 1 4 4Z"/><path d="M7 9h.01M15 9h.01M8 12q3.5 3.5 7 0"/>',
 fan:'<path d="m5 15 11-11a3 3 0 0 1 4 4L9 19l-6 2zM14 6l4 4M5 15l4 4M4 4v5m-2.5-2.5h5"/>',
 plus:'<path d="M12 4v16M4 12h16"/>',
 save:'<path d="M12 3v12m-5-5 5 5 5-5M4 16v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/>',
 upload:'<path d="M12 16V3m-5 5 5-5 5 5M4 16v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/>'
}[name]||'')+'</svg>';
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const groups={'正向交流':'#ff9c5b','认知反应':'#8f8aee','群聊斗图':'#f27291','精神状态':'#679be4','社交互动':'#4dbba6','兴奋庆祝':'#f0b638','作品梗':'#c184e1','日常生活':'#93bc70'};
const sections=[['all','全部表情','grid'],['picks','精选合集','sparkle'],['fan','社区二创','fan'],['fav','我的收藏','heart'],['pin','常用表情','star'],['recent','最近使用','recent'],['own','我的导入','folder']];
const all=window.BANDORI||[],vals=['band','character','emotion','format'];
let marks={},token='',model=false,view='all',results=[],selected,shown=0,seq=0,timer,notice,cacheQ='',scores={},order='relevance',compact=false,importUrl='',confirmHash='';
const mark=r=>marks[r.id]||{},pinned=r=>!!(mark(r).pin||mark(r).count>=3);
const matches=(r,x)=>({all:true,picks:!!r.pick,fan:r.series==='社区扩展'||['社区动图','社区贴纸'].includes(r.kind),fav:!!mark(r).fav,pin:pinned(r),recent:!!mark(r).last,own:['自己导入','社区贴纸'].includes(r.kind)}[x]??(r.category===x));
function toast(msg){
 const t=$('toast');clearTimeout(notice);
 (document.querySelector('dialog[open]')||document.body).append(t);t.textContent=msg;t.hidden=false;
 notice=setTimeout(()=>t.hidden=true,2600);
}
async function post(op,body){
 const r=await fetch('api/'+op,{method:'POST',headers:{'X-Gallery':token,'Content-Type':'application/json'},body:JSON.stringify(body)});
 const ans=await r.json();if(!r.ok)throw Error(ans.error||'本机服务没有响应');return ans;
}
const unique=arr=>[...new Set(arr)].sort((a,b)=>a.localeCompare(b,'zh-CN'));
function options(name,label,values){
 const el=$(name),old=el.value;el.replaceChildren(new Option(label,''));
 for(let s of values)el.add(new Option(s,s));
 if(values.includes(old))el.value=old;
}
function filters(){
 const bands=unique(all.flatMap(r=>r.bands)),chars=unique(all.flatMap(r=>r.characters));
 options('band','全部系列',bands);
 options('character','全部角色',unique(all.filter(r=>!$('band').value||r.bands.includes($('band').value)).flatMap(r=>r.characters)));
 options('format','全部格式',['动态','静态','有高清版','透明背景','GIF','PNG','JPG','WEBP','动画截图','无字','玩家改图','表情特写','字幕二创','社区贴纸','社区动图']);
 const tags=all.flatMap(r=>r.tags),count={};tags.forEach(t=>count[t]=(count[t]||0)+1);
 options('emotion','全部情绪',unique(tags).sort((a,b)=>count[b]-count[a]));
 $('people').innerHTML=chars.map(t=>'<option>'+esc(t)+'</option>').join('');
 $('bands').innerHTML=bands.map(t=>'<option>'+esc(t)+'</option>').join('');
 $('sources').innerHTML=unique(all.map(Packs.group)).map(t=>'<option>'+esc(t)+'</option>').join('');
}
function nav(){
 const sec=sections.concat(Object.keys(groups).map(x=>[x,x,'']));
 const b=([x,t,i],small=false)=>'<button class="'+(x===view?'active':'')+'" data-view="'+x+'">'+(!small?(i?icon(i,i==='heart'?'like':''):'<i class="dot" style="background:'+groups[x]+'"></i>'):'')+t+(!small?'<b>'+all.filter(r=>matches(r,x)).length+'</b>':'')+'</button>';
 $('nav').innerHTML=sections.map(x=>b(x)).join('');
 $('categories').innerHTML=sec.slice(sections.length).map(x=>b(x)).join('');
 $('mobileNav').innerHTML=sec.map(x=>b(x,true)).join('');
}
const copyTitle=(r,prefer=Clarity.enabled)=>r.frames>1?'复制动图文件':Clarity.active(r,prefer)?'复制高清图':'复制图片';
function repaintQuality(){
 document.querySelectorAll('article.card').forEach((el,i)=>{
   const r=results[i];
   if(!r||!Clarity.variant(r))return;
   el.querySelector('.artwork img').src=Clarity.preview(r);
   const b=el.querySelector('.copy');b.title=copyTitle(r);b.setAttribute('aria-label',b.title);
 });
}
function appendCards(){
 const batch=results.slice(shown,shown+60);
 $('grid').insertAdjacentHTML('beforeend',batch.map(r=>'<article class="card" data-id="'+r.id+'">'+
 '<button data-act="pack" class="intoPack'+(Packs.inAny(r)?' packed':'')+'" title="加入或移出表情包" aria-label="加入或移出表情包">'+(Packs.inAny(r)?'✓':'＋')+'</button>'+
 '<button class="artwork '+(r.alpha?'':'frame')+'" data-act="open" title="'+esc(r.scene)+'"><img src="'+esc(Clarity.preview(r))+'" loading="lazy" decoding="async" alt="'+esc(r.characters.join('、')+' · '+r.emotion+' '+r.text)+'">'+(r.frames>1?'<span class="gif">'+r.format+'</span>':'')+'</button>'+
 '<button title="'+(mark(r).fav?'取消收藏':'收藏')+'" aria-label="收藏" aria-pressed="'+!!mark(r).fav+'" class="heart '+(mark(r).fav?'active':'')+'" data-act="fav">'+icon('heart','like')+'</button>'+
 '<div class="line"><button class="meta" data-act="open"><strong>'+esc(r.emotion)+'</strong><span>'+esc(r.characters.join(' · '))+'</span></button><button class="copy" data-act="copy" title="'+copyTitle(r)+'" aria-label="'+copyTitle(r)+'">'+icon('copy')+'</button></div></article>').join(''));
 shown+=batch.length;
 $('more').innerHTML=shown<results.length?'<button>再看一批 ↓</button>':(shown>25?'已经到底啦 · '+shown+' 张':'');
}
function display(){
 const q=$('query').value.trim(),[band,who,mood,fmt]=vals.map(id=>$(id).value);
 for(const id of vals)$(id).classList.toggle('isOn',!!$(id).value);
 let rows=all.filter(r=>Packs.matches(r)&&matches(r,view)&&(!band||r.bands.includes(band))&&(!who||r.characters.includes(who))&&(!mood||r.tags.includes(mood))&&(!fmt||fmt===r.format||fmt===r.type||fmt===r.kind||(fmt==='有高清版'&&Clarity.variant(r))||(fmt==='透明背景'&&r.alpha)||(fmt==='无字'&&!r.text)));
 results=rank(rows,q,q===cacheQ?scores:{});
 if(order==='uses'||(order==='relevance'&&view==='pin'&&!q))results.sort((a,b)=>+!!mark(b).pin-(+!!mark(a).pin)||(mark(b).count||0)-(mark(a).count||0));
 else if(order==='score')results.sort((a,b)=>b.score-a.score);
 else if(order==='intense'||order==='quiet')results.sort((a,b)=>(a.intensity-b.intensity)*(order==='quiet'?1:-1));
 else if(!q&&view==='recent')results.sort((a,b)=>mark(b).last-mark(a).last);
 else if(!q&&view==='fan')results.sort((a,b)=>Number(!!b.series)-Number(!!a.series));
 else if(!q&&view==='own')results.reverse();
 $('grid').replaceChildren();shown=0;appendCards();
 $('title').textContent=q&&view==='all'?'搜索结果':(sections.find(x=>x[0]===view)?.[1]||view);
 $('count').textContent=results.length+' 张';$('empty').hidden=!!results.length;
 $('staticAlt').hidden=!!results.length||!(/gif|动图|会动|动态/i.test(q)||['动态','GIF'].includes(fmt));
 $('reset').hidden=!(q||band||who||mood||fmt||order!=='relevance'||view!=='all'||Packs.scoped);
 $('starter').hidden=!!all.length||!token;
 $('emptyClear').hidden=!all.length;
 $('empty').querySelector('h2').textContent=all.length?'没找到合适的表情':token?'从第一张表情开始':'请运行启动图库.cmd 导入图片';
 $('empty').querySelector('p').textContent=all.length?'试试换个说法，或者减少筛选条件。':'可以添加自己的图片，也可以下载社区包，一次导入整组。';
 $('clearQ').hidden=!q;nav();
}
function search(now=false){
 clearTimeout(timer);const id=++seq,q=$('query').value.trim();
 const run=async()=>{
   if(q&&model&&q!==cacheQ){
      try{const v=await post('search',{query:q});if(id!==seq)return;scores=v;cacheQ=q}
      catch{if(id!==seq)return;model=false;statusLabel();toast('语义服务不可用，已启用本地词表')}
   }
   if(id===seq)display();
 };
 if(now||!q)run();else timer=setTimeout(run,145);
}
function reset(x='all',q=''){
 view=x;vals.forEach(id=>$(id).value='');$('query').value=q;$('sort').value=order='relevance';
 filters();search(true);window.scrollTo(0,0);
}
function highlight(r){
 const card=document.querySelector('[data-id="'+r.id+'"] .heart');
 if(card){card.classList.toggle('active',!!mark(r).fav);card.title=mark(r).fav?'取消收藏':'收藏';card.setAttribute('aria-pressed',!!mark(r).fav)}
 nav();if($('detail').open)openDetail(r);
 if(['fav','pin','recent'].includes(view)&&!$('detail').open)display();
}
async function setMark(r,action){
 if(token)marks[r.id]=await post('mark',{id:r.id,action});
 else{
  const m=marks[r.id]??={};if(action==='use'){m.count=(m.count||0)+1;m.last=Date.now()}else m[action]=!m[action];
  try{localStorage.setItem('stickerdock-v1',JSON.stringify(marks))}catch{toast('浏览器未允许保存标记')}
 }
 highlight(r);
}
function saveFile(r,prefer){
 const a=document.createElement('a');a.href=Clarity.file(r,prefer);
 a.download=Clarity.active(r,prefer)?r.filename.replace(/\.[^.]+$/,'-高清.png'):r.filename;
 document.body.append(a);a.click();a.remove();
 return setMark(r,'use');
}
async function copy(r,prefer){
 const hd=Clarity.active(r,prefer),label=hd?'已复制高清图':'已复制图片';
 if(token){marks[r.id]=await post('copy',{id:r.id,hd});highlight(r);toast(r.credit?'已复制。'+r.credit:r.frames>1?'已复制动图文件，可直接粘贴':label);return}
 if(r.frames>1){await saveFile(r);toast('已保存原动图。使用启动脚本可复制动图文件');return}
 try{
   const promise=new Promise((resolve,reject)=>{const img=new Image();img.onload=()=>{try{
     const c=document.createElement('canvas');c.width=img.naturalWidth;c.height=img.naturalHeight;c.getContext('2d').drawImage(img,0,0);c.toBlob(b=>b?resolve(b):reject(),'image/png')
   }catch(e){reject(e)}};img.onerror=reject;img.src=hd?Clarity.file(r,true):r.path});
   await navigator.clipboard.write([new ClipboardItem({'image/png':promise})]);await setMark(r,'use');toast(label)
 }catch{await saveFile(r,prefer);toast('浏览器不允许复制，已改为保存当前版本')}
}
let detailHD=false;
function openDetail(r,prefer=$('detail').open&&selected===r?detailHD:Clarity.enabled){
 selected=r;detailHD=Clarity.active(r,prefer);
 const hd=Clarity.variant(r);
 const versions=hd?'<div class="qualitypick" role="group" aria-label="当前图片版本"><button data-act="original" aria-pressed="'+!detailHD+'">原版 '+r.width+' × '+r.height+'</button><button data-act="enhanced" aria-pressed="'+detailHD+'">高清 '+hd.width+' × '+hd.height+'</button></div>':'';
 const pos=results.indexOf(r),m=mark(r),animated=r.frames>1;
 const item=(k,v)=>'<dt>'+k+'</dt><dd>'+esc(v)+'</dd>';
 const btn=(a,k,t,c='plain',active=false)=>'<button data-act="'+a+'" class="'+c+(active?' active':'')+'">'+icon(k,k==='heart'?'like':'starred')+t+'</button>';
 const link=(u,t)=>/^https?:\/\//i.test(u)?'<a href="'+esc(u)+'" target="_blank" rel="noopener noreferrer">'+t+' ↗</a>':'';
 $('details').innerHTML='<button class="close" aria-label="关闭">×</button><div class="large">'+versions+'<img src="'+esc(detailHD?hd.path:r.path)+'" class="'+(r.alpha?'alpha':'')+'" alt="'+esc(r.description)+'"><div class="turn"><button data-act="prev" aria-label="上一张">‹</button>'+(pos+1)+' / '+results.length+'<button data-act="next" aria-label="下一张">›</button></div></div>'+
 '<div class="info"><h2>'+esc(r.emotion)+'</h2><p class="who">'+esc(r.characters.join('、'))+' · '+esc(r.bands.join(' / '))+'</p><div class="tags">'+r.tags.map(t=>'<button class="tag" data-tag="'+esc(t)+'">'+esc(t)+'</button>').join('')+'</div>'+
 '<p class="scene">'+esc(r.scene)+'</p><dl>'+item('画面',r.description)+item('文字',r.text||'无字')+(r.speaker?item('说话人',r.speaker+' · '+r.source_note):'')+item('情绪','强度 '+r.intensity+'/5　 实用性 '+r.score+'/10')+item('原件',r.format+' · '+r.width+' × '+r.height+(r.alpha?' · 透明':'')+(animated?' · '+r.frames+' 帧 · '+(r.duration_ms/1000).toFixed(2)+' s':''))+'</dl>'+
 (hd?'<div class="qualitynote">本地动漫超分可能微调线条和小字。复制和保存使用当前版本。</div>':'')+
 '<div class="actions">'+btn('copy','copy',copyTitle(r,detailHD),'strong')+btn('save','save',detailHD?'保存高清图':r.export?'保存 PNG':'保存原图')+btn('locate','folder',token?'定位原件':'打开原件')+'</div>'+
 '<div class="actions">'+btn('fav','heart',m.fav?'已收藏':'收藏','plain',m.fav)+btn('pin','star',m.pin?'已标常用':'标为常用','plain',m.pin)+btn('pack','plus','加包')+'<span class="muted" style="align-self:center">已用 '+(m.count||0)+' 次</span></div>'+
 '<div class="credit muted">'+(r.credit?'<b>'+esc(r.credit)+'</b><br>':'')+esc(r.source)+' · 作者 '+esc(r.author)+(r.license?' · 许可 '+esc(r.license):'')+'<br>'+link(r.page,'来源页')+link(r.url,'原图地址')+esc(r.key)+' · '+r.id+'</div></div>';
 if(!$('detail').open)$('detail').showModal();
}
function turn(by){if(results.length)openDetail(results[(results.indexOf(selected)+by+results.length)%results.length])}
async function act(a,r){
 if(!r)return;
 const prefer=$('detail').open&&selected===r?detailHD:Clarity.enabled;
 if(a==='original'||a==='enhanced')openDetail(r,a==='enhanced');
 if(a==='open')openDetail(r);
 if(a==='pack')Packs.open(r);
 if(a==='fav'||a==='pin')await setMark(r,a);
 if(a==='copy')await copy(r,prefer);
 if(a==='save'){await saveFile(r,prefer);if(r.credit)toast(r.credit)}
 if(a==='locate'){if(token)await post('locate',{id:r.id});else window.open(r.path,'_blank','noopener')}
 if(a==='prev'||a==='next')turn(a==='next'?1:-1);
}
function size(){
 $('sizes').innerHTML='<button class="'+(!compact?'active':'')+'" title="大图">'+icon('grid')+'</button><button title="紧凑" class="'+(compact?'active':'')+'">'+icon('small')+'</button>';
 document.documentElement.style.setProperty('--tile',compact?'144px':'');
}
function openImport(){
 if(!token){toast('请通过 StickerDock 或启动图库.cmd 导入');return}
 $('zipStatus').hidden=true;
 $('importer').showModal();
}
function readFile(file){
 return new Promise((resolve,reject)=>{
  const reader=new FileReader();
  reader.onload=()=>resolve(reader.result.split(',')[1]);
  reader.onerror=()=>reject(Error('无法读取文件'));
  reader.readAsDataURL(file);
 });
}
$('chooseZip').onclick=()=>$('communityZip').click();
$('communityZip').onchange=async ev=>{
 const file=ev.target.files[0],status=$('zipStatus');
 ev.target.value='';
 if(!file)return;
 $('chooseZip').disabled=$('submit').disabled=true;
 status.hidden=false;status.textContent='正在检查社区包…';
 try{
  if(file.size>15*1024*1024)throw Error('请选择不超过 15 MiB 的社区 ZIP');
  const result=await post('community',{data:await readFile(file)});
  for(const r of result.items)if(!all.some(x=>x.id===r.id))all.push(r);
  cacheQ='';Packs.clear();reset('own');
  const message=result.group+' · 新增 '+result.items.length+' 张，跳过重复 '+result.skipped+' 张';
  status.textContent=message;
  if(!$('importForm').elements.file.files.length&&result.items.length){
   $('importer').close();status.hidden=true;
  }
  setTimeout(()=>toast(message),80);
 }catch(e){status.textContent=e.message||'导入失败'}
 finally{$('chooseZip').disabled=$('submit').disabled=false}
};
function importReset(){
 if(importUrl)URL.revokeObjectURL(importUrl);
 $('localPreview').hidden=true;$('similar').textContent='';confirmHash='';$('submit').textContent='保存并加入图库';
}
$('importForm').elements.file.onchange=ev=>{
 importReset();const f=ev.target.files[0];if(!f)return;
 importUrl=URL.createObjectURL(f);$('localPreview').src=importUrl;$('localPreview').hidden=false;
};
$('importForm').onsubmit=async ev=>{
 ev.preventDefault();const p=Object.fromEntries(new FormData(ev.target)),f=p.file;delete p.file;
 if(f.size>15*1024*1024){toast('每张图片不能超过 15 MB');return}
 $('submit').disabled=true;
 try{
  const ans=await post('import',{...p,data:await readFile(f),name:f.name,confirm:confirmHash});
  if(ans.status==='similar'){
   confirmHash=ans.hash;
   $('similar').innerHTML='<p>发现近似图。确认字幕或用途不同时再保留。</p>'+ans.items.map(x=>'<img src="'+esc(x.preview)+'" title="'+esc(x.text)+'">').join('');
   $('submit').textContent='仍然保留这个版本';return;
  }
  $('importer').close();$('importForm').reset();importReset();
  Packs.clear();
  if(ans.status==='duplicate'){reset('all',ans.item.id);toast('图库已有相同文件，未重复保存');return}
  all.push(ans.item);reset('own');toast('已导入并更新索引');
 }catch(e){toast(e.message||'导入失败')}finally{$('submit').disabled=false}
};
function statusLabel(){
 $('status').textContent=model?'本地语义检索':token?'本地词表检索':'轻量离线版';
 $('status').classList.toggle('basic',!model);
}
function panelButton(key){
  const button=$('panelOpen');
  button.innerHTML=icon('chat')+'聊天面板';
  if(key){const k=document.createElement('kbd');k.textContent=key.replaceAll(' ','');button.appendChild(k)}
}
async function boot(){
 let start;
 if(/^https?:/.test(location.protocol))try{const a=await (await fetch('api/boot')).json();token=a.token;model=a.model;marks=a.marks;all.push(...a.extra);panelButton(a.shortcut);Clarity.sync(a);start=a}catch{}
 Packs.init({button:$('packOpen'),rows:()=>all,post:token?post:null,share:token?(packs,id)=>Submissions.open(all,packs,id,post):null,data:start?.packs,changed:scope=>{
   if(scope){reset();return}
   if(Packs.scoped){display();return}
   document.querySelectorAll('article.card').forEach((card,i)=>{
    const btn=card.querySelector('.intoPack'),on=Packs.inAny(results[i]);btn.textContent=on?'✓':'＋';btn.classList.toggle('packed',on)
   })
 }});
 if(!token)Clarity.sync();
 $('quality').onclick=async()=>{
   try{
     await Clarity.toggle(token?post:null);repaintQuality();
     toast(Clarity.enabled?'优先使用高清图，动图保持原版':'已切回原版图片')
   }catch{toast('切换未成功，请刷新图库重试')}
 };
 if(!token)try{marks=JSON.parse(localStorage.getItem('stickerdock-v1'))||{}}catch{}
 for(const [id,key,i] of [['heroA','',0],['heroB','',1]]){
   const r=all[i];
   if(r)$(id).src=r.preview;else $(id).hidden=true
 }
 $('searchIcon').innerHTML=icon('search');$('importOpen').innerHTML=icon('plus')+'导入表情';$('helpOpen').innerHTML=icon('info')+'使用说明';
 $('suggest').innerHTML=['累到不想动','好有道理','悄悄吃瓜','鼓励一下','委婉地阴阳一下'].map(q=>'<button data-query="'+q+'">'+q+'</button>').join('');
 filters();statusLabel();size();display();
 if(token){
   $('panelOpen').hidden=!start?.panel;
   $('panelOpen').onclick=async()=>{try{await post('panel',{});toast('请在聊天框中按面板所示的快捷键呼出')}catch(e){toast(e.message)}};
   window.addEventListener('focus',async()=>{
     try{
       const b=await (await fetch('api/boot')).json();
       if(b.token!==token)return;
       panelButton(b.shortcut);
       if(Clarity.sync(b))repaintQuality();
       const packChange=Packs.sync(b.packs);
       marks=b.marks;
       const extra=b.extra.filter(x=>!all.some(r=>r.id===x.id));
       if(extra.length){all.push(...extra);filters();cacheQ=''}
       nav();if(packChange||['recent','pin','fav'].includes(view)||extra.length)search(true);
       else document.querySelectorAll('article').forEach(el=>{
         const fav=!!marks[el.dataset.id]?.fav,heart=el.querySelector('.heart');
         heart.classList.toggle('active',fav);heart.setAttribute('aria-pressed',String(fav));heart.title=fav?'取消收藏':'收藏'
       });
       if($('detail').open)openDetail(selected)
     }catch{}
   });
 }
 document.addEventListener('click',async e=>{
   const b=e.target.closest('button');if(!b)return;
   try{
    if(b.classList.contains('close'))b.closest('dialog').close();
    if(b.dataset.view)reset(b.dataset.view);
    if(b.dataset.query)reset('all',b.dataset.query);
    if(b.dataset.tag){$('detail').close();reset();$('emotion').value=b.dataset.tag;display()}
    if(b.dataset.act){const id=b.closest('article')?.dataset.id;await act(b.dataset.act,id?all.find(r=>r.id===id):selected)}
   }catch(err){toast(err.message||'操作失败，请用启动脚本重新打开')}
 });
 for(let id of ['reset','emptyClear'])$(id).onclick=()=>{Packs.clear();reset()};
 $('staticAlt').onclick=()=>{$('query').value=$('query').value.replace(/gif|动图|会动|动态/ig,'');$('format').value='静态';search(true)};
 for(let id of ['helpOpen','mobileHelp'])$(id).onclick=()=>$('help').showModal();
 for(let id of ['importOpen','mobileAdd','addFirst'])$(id).onclick=openImport;
 $('sizes').onclick=e=>{const b=e.target.closest('button');if(b){compact=b.title==='紧凑';size()}};
 $('clearQ').onclick=()=>{$('query').value='';search(true);$('query').focus()};
 $('query').oninput=()=>search();
 $('sort').onchange=e=>{order=e.target.value;display()};
 for(const id of vals)$(id).onchange=()=>{if(id==='band')filters();display()};
 $('more').onclick=appendCards;
 new IntersectionObserver(items=>{if(items[0].isIntersecting&&shown<results.length)appendCards()},{rootMargin:'350px'}).observe($('more'));
 for(const d of document.querySelectorAll('dialog:not(.packDialog)')){
   d.onclick=e=>{if(e.target===d)d.close()};
   d.onclose=()=>{document.body.append($('toast'));$('toast').hidden=true;if(d.id==='detail'&&['fav','pin','recent'].includes(view))display()};
 }
 document.addEventListener('keydown',e=>{
   if(e.isComposing||Packs.visible)return;
   if($('detail').open){if(e.key==='ArrowRight')turn(1);if(e.key==='ArrowLeft')turn(-1);return}
   if(document.querySelector('dialog[open]'))return;
   if(e.key==='/'&&e.target.tagName!=='INPUT'){e.preventDefault();$('query').focus();$('query').select()}
   if(e.key==='Enter'&&e.target===$('query'))search(true);
 });
}
boot();

'use strict';
const $=s=>document.getElementById(s),bridge=window.chrome?.webview;
const send=s=>bridge?.postMessage(s);
const tabs={all:'全部',fan:'二创',picks:'精选',fav:'收藏',pin:'常用',recent:'最近',gif:'动图'};
const base=window.BANDORI.slice();
let rows=base, marks={}, list=[], token='', model=false, view='all', pos=0, shown=0;
let pending=false, seq=0, timer, typing=false, busy=false, target='', drag=null, notice=0;
let session='', preferPaste=true, enter=null, route='chat';
const guarded=()=>target==='QQ'&&route!=='chat';
function status(s,ms=0){
  $('note').classList.toggle('warn',!!ms);
  $('note').textContent=s;
  if(ms){clearTimeout(notice);notice=setTimeout(()=>{notice=0;hint()},ms)}
}
function hint(){
  if(notice)return;
  const r=list[pos];
  status(r?(r.credit||r.characters.join('、')+' · '+(r.text?'「'+r.text+'」 ':'')+r.scene):'在聊天输入框按面板顶部的快捷键，再点击图片。')
}
function mode(){
  const paste=$('paste');
  paste.disabled=!target||guarded()||$('mode').value!=='image';
  paste.checked=!paste.disabled&&preferPaste;
  $('target').textContent=target==='QQ'&&route==='phone'?'QQ · 我的手机':target||'通用';
  $('target').classList.toggle('transfer',guarded());
  $('pasteLabel').hidden=guarded();
  $('qqTip').hidden=!guarded();
  $('qqTip').textContent=route==='phone'?'点图仅复制。想配文字？点自己的头像 → 发消息，再按 Ctrl + V。':
    route==='checking'?'正在识别 QQ 输入区…':'未能识别 QQ 输入区，本次仅复制。请在聊天框中重新呼出。';
  $('keys').textContent=guarded()?'右键收藏':paste.checked?'Ctrl + 点图仅复制 · 右键收藏':'右键收藏 · 按住拖图';
}
function instruction(){
  if(guarded())return route==='checking'?'正在检查 QQ 窗口…':'选图后回到 QQ，不触发发送确认框。';
  if(target==='QQ'&&$('paste').checked)return '点图插入 QQ 输入框，可继续打字。';
  if($('paste').checked)return '点图粘贴到 '+target+'，由你确认发送。';
  return target?'点图后回到 '+target+'，按 Ctrl + V 粘贴。':'点图后按 Ctrl + V 粘贴，或将图片拖进聊天框。'
}
async function post(op,data){
  const res=await fetch('api/'+op,{method:'POST',headers:{'Content-Type':'application/json','X-Gallery':token},body:JSON.stringify(data)});
  if(!res.ok)throw Error('请求失败');
  return res.json()
}
function include(r){
  const m=marks[r.id]||{};
  return {all:true,fan:r.series==='社区扩展'||['社区动图','社区贴纸'].includes(r.kind),picks:!!r.pick,
    fav:m.fav,pin:m.pin||m.count>=3,recent:m.last,gif:r.frames>1}[view]
}
const fav=r=>marks[r.id]?.fav;
function makeCard(r,i){
  const el=document.createElement('button');
  el.className='card';el.dataset.idx=i;el.tabIndex=-1;
  el.title=[r.characters.join(' · '),r.text,r.description,r.scene,r.credit||r.author].filter(Boolean).join('\n');
  const img=new Image();img.src=Clarity.preview(r);img.alt='';img.draggable=false;img.loading='lazy';img.decoding='async';el.appendChild(img);
  function add(tag,t){const e=document.createElement(tag);e.textContent=t;el.appendChild(e)}
  add('span',r.emotion);
  if(r.frames>1)add('small',r.format);
  if(fav(r))add('em','♥');
  el.addEventListener('mouseenter',()=>choose(i,false));
  const morePack=document.createElement('span');morePack.className='panelPack';morePack.title='加入或移出表情包';morePack.textContent=Packs.inAny(r)?'✓':'＋';
  morePack.onpointerdown=e=>e.stopPropagation();morePack.onclick=e=>{e.stopPropagation();Packs.open(r)};el.appendChild(morePack);
  el.addEventListener('click',e=>{if(e.detail<2&&!Packs.visible)use(r,e.shiftKey,e.ctrlKey)});
  el.addEventListener('contextmenu',async e=>{
    e.preventDefault();
    if(e.shiftKey){Packs.open(r);return}
    try{
      marks[r.id]=await post('mark',{action:'fav',id:r.id});
      if(view==='fav')search(true);else{el.replaceWith(makeCard(r,i));choose(i,false)}
      status(fav(r)?'已加入收藏':'已取消收藏',1100)
    }catch{status('收藏失败，请重新打开助手',2400)}
  });
  el.addEventListener('pointerdown',e=>{
    if(e.button!==0||!bridge)return;
    drag={x:e.clientX,y:e.clientY,r};el.setPointerCapture(e.pointerId)
  });
  el.addEventListener('pointermove',e=>{
    if(!drag||e.buttons!==1||drag.r!==r||Math.hypot(e.clientX-drag.x,e.clientY-drag.y)<7)return;
    drag=null;el.releasePointerCapture(e.pointerId);
    busy=true;
    send('drag|'+r.id+'|'+Clarity.file(r))
  });
  el.addEventListener('pointercancel',()=>drag=null);
  el.addEventListener('pointerup',()=>drag=null);
  return el
}
function more(){
  const a=document.createDocumentFragment();
  const end=Math.min(list.length,shown+45);
  for(;shown<end;shown++)a.appendChild(makeCard(list[shown],shown));
  $('grid').appendChild(a);$('more').hidden=shown===list.length
}
function choose(i,scroll){
  if(!list.length)return;
  pos=Math.max(0,Math.min(list.length-1,i));
  if(pos>=shown)more();
  $('grid').querySelector('.on')?.classList.remove('on');
  const t=$('grid').children[pos];t?.classList.add('on');
  if(scroll)t?.scrollIntoView({block:'nearest'});
  hint()
}
function search(now=false){
  clearTimeout(timer);
  const q=$('q').value.trim(),id=++seq;
  pending=true;
  async function render(){
    let scores={};
    if(q&&model)try{scores=await post('search',{query:q})}catch{model=false}
    if(id!==seq)return;
    let group=rows.filter(r=>Packs.matches(r)&&include(r));
    if(!q&&view==='fan')group.sort((a,b)=>Number(!!b.series)-Number(!!a.series));
    if(!q&&view==='recent')group.sort((a,b)=>marks[b.id].last-marks[a.id].last);
    if(!q&&view==='pin')group.sort((a,b)=>Number(!!marks[b.id].pin)-Number(!!marks[a.id].pin)||(marks[b.id].count||0)-(marks[a.id].count||0));
    if(!q&&view==='all')group.sort((a,b)=>Number(!!marks[b.id]?.pin)-Number(!!marks[a.id]?.pin)||(marks[b.id]?.count||0)-(marks[a.id]?.count||0));
    list=rank(group,q,scores);
    $('total').textContent=list.length+' 张';
    $('empty').hidden=!!list.length;
    $('empty').textContent=!rows.length?'点右上角「完整图库」，导入自己的图片或社区 ZIP。':!q&&view==='fav'?'右键点一张喜欢的图，就能在这里找到它。':!q&&view==='pin'?'在完整图库标为常用，或使用同一张图片三次。':!q&&view==='recent'?'复制或拖出图片后会出现在这里。':'没找到合适的图，换个说法试试。';
    $('grid').replaceChildren();$('list').scrollTop=0;pos=shown=0;more();choose(0,false);hint();pending=false
  }
  if(!q||now)return render();
  timer=setTimeout(render,100)
}
async function use(r,byFile=false,copyOnly=false){
  if(!r||busy||typing||pending)return;
  busy=true;
  const origin=session,manualFile=byFile||$('mode').value==='file',asFile=manualFile||r.frames>1;
  if(!manualFile&&!copyOnly&&target==='QQ'){
    for(let n=0;n<100&&route==='checking'&&session===origin;n++)await new Promise(resolve=>setTimeout(resolve,20));
    if(session!==origin){busy=false;return}
  }
  const gif=r.frames>1&&r.format==='GIF';
  const paste=!copyOnly&&!manualFile&&(!asFile||gif)&&!!target&&!$('paste').disabled&&$('paste').checked;
  const kind=paste?(gif?(r.credit?'gif-credit':'gif'):'image'):r.credit?'credit':asFile?'file':'image';
  try{
    const a=await post('quickcopy',{id:r.id,mode:asFile?'file':'image',hd:Clarity.active(r)});
    marks[r.id]=a.mark;
    if(origin!==session)return;
    if(bridge)send([paste&&$('paste').checked?'paste':'copy',a.sequence,kind,origin].join('|'));
    status(r.credit||(paste?'已复制，正在返回 '+target:asFile?'已复制文件，请在聊天框按 Ctrl + V':'已复制图片，请在聊天框按 Ctrl + V'),2200)
  }catch{status('复制未成功，请重试或从完整图库保存原图',3200)}
  finally{busy=false}
}
async function refresh(){
  const origin=session;
  $('q').focus();$('q').select();
  try{
    const b=await (await fetch('api/boot')).json();
    if(session!==origin)return;
    token=b.token;model=b.model;marks=b.marks;Clarity.sync(b);
    rows=base.concat(b.extra);window.BANDORI=rows;Packs.sync(b.packs);
    await search(true)
  }catch{status('本地图库已退出，请重新启动聊天助手',4500)}
}
Packs.init({button:$('packOpen'),rows:()=>rows,post,data:[],changed:scope=>{
  if(scope){$('q').value='';$('tabs').firstChild.click()}else search(true)
}});
for(const [k,label] of Object.entries(tabs)){
  const b=document.createElement('button');b.textContent=label;b.dataset.view=k;
  b.setAttribute('aria-pressed',String(k===view));
  b.onclick=()=>{view=k;for(let el of $('tabs').children)el.setAttribute('aria-pressed',String(el===b));search(true);$('q').focus()};
  $('tabs').appendChild(b)
}
$('q').oninput=()=>search();
$('q').oncompositionstart=()=>typing=true;
$('q').oncompositionend=()=>{typing=false;search()};
$('hide').onclick=()=>send('hide');
$('quality').onclick=async()=>{
  try{
    await Clarity.toggle(post);
    for(const el of $('grid').children){
      const r=list[el.dataset.idx];
      if(Clarity.variant(r))el.querySelector('img').src=Clarity.preview(r)
    }
    status(Clarity.enabled?'优先使用高清图，动图保持原版':'已切回原版图片',1900);
    $('q').focus()
  }catch{status('切换未成功，请重新打开助手',2400)}
};
$('top').onmousedown=e=>{if(e.button===0&&!e.target.closest('button'))send('move')};
$('library').onclick=()=>{if(bridge)send('library');else window.open('/','_blank','noopener')};
$('mode').onchange=()=>{mode();status(instruction(),2300)};
$('paste').onchange=()=>{
  if($('paste').disabled)return;
  preferPaste=$('paste').checked;
  send('auto|'+session+'|'+(preferPaste?'on':'off'));
  mode();status(instruction(),2300)
};
$('more').onclick=more;
new IntersectionObserver(e=>{if(e[0].isIntersecting&&shown<list.length)more()},{root:$('list'),rootMargin:'150px'}).observe($('more'));
document.addEventListener('keydown',e=>{
  if(Packs.visible)return;
  if(e.isComposing||typing||e.keyCode===229)return;
  if(e.key==='Escape'){e.preventDefault();send('hide');return}
  if(e.target.closest('select')||e.target.type==='checkbox')return;
  if(e.key==='Enter'&&e.target.tagName!=='BUTTON'){
    e.preventDefault();if(!e.repeat&&!pending)enter={row:list[pos],shift:e.shiftKey,ctrl:e.ctrlKey,origin:session};return
  }
  const cols=getComputedStyle($('grid')).gridTemplateColumns.split(' ').length;
  if(e.key==='ArrowUp'||e.key==='ArrowDown'||((e.key==='ArrowLeft'||e.key==='ArrowRight')&&(e.altKey||!$('q').value||e.target!==$('q')))){
    e.preventDefault();choose(pos+({ArrowUp:-cols,ArrowDown:cols,ArrowLeft:-1,ArrowRight:1}[e.key]),true)
  }
});
document.addEventListener('keyup',e=>{
  if(e.key!=='Enter'||!enter)return;
  const a=enter;enter=null;
  if(!e.isComposing&&a.origin===session&&a.row===list[pos])use(a.row,a.shift,a.ctrl)
});
window.addEventListener('blur',()=>{enter=null});
if(bridge)bridge.addEventListener('message',async({data})=>{
  const [cmd,x,key,id,pref,path]=data.split('|');
  if(cmd==='key')$('shortcut').textContent=key;
  if(cmd==='route'&&session===x&&target==='QQ'){
    route=key;mode();status(instruction(),2300)
  }
  if(cmd==='lost'){
    target='';session=id;route='chat';enter=null;mode();
    status('已切换窗口。回到聊天框重新按快捷键，才能自动粘贴。',3400)
  }
  if(cmd==='show'){
    Packs.close();
    target=x;session=id;route=path||'chat';preferPaste=pref!=='off';enter=null;
    $('shortcut').textContent=key;mode();drag=null;
    await refresh();
    if(session===id)status(instruction(),2300)
  }
  if(cmd==='dragged'){
    drag=null;
    if(x)try{marks[x]=await post('mark',{id:x,action:'use'})}catch{}
    setTimeout(()=>busy=false,180)
  }
});
mode();refresh().then(()=>send('ready'));

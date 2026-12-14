'use strict';
const pocket=(()=>{
 const $=id=>document.getElementById(id), api=window.Pocket, kind=api.kind(), ime=kind==='ime';
 document.body.className=kind;
 const rows=window.BANDORI,byId=new Map(rows.map(r=>[r.id,r]));
 const tabs={hot:'常用',fav:'收藏',recent:'最近',fan:'二创',gif:'动图',all:'全部'};
 let tab='hot',filter='',who='',session=-1,formats=[],mode='save',page=[],shown=0,locals={},recent=[],detail=null;
 let blocked=false,pending=false,tipTimer,searchTimer,phase='',frame,held=false,touch=null;
 const esc=s=>String(s||'').replace(/[&<>"']/g,c=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&#39;'}[c]));
 const b=(id,label,cls='')=>'<button data-do="'+id+'" class="'+cls+'">'+label+'</button>';
 const byKeys=ids=>ids.map(id=>byId.get(id)).filter(Boolean);
 const unique=rs=>Array.from(new Set(rs));
 const active=r=>locals.hd!==false&&r.hi;
 const file=r=>active(r)||r.lo;
 const accept=f=>formats.includes(f.split('.').pop());
 const favorite=r=>locals.fav.includes(r.id);
 const recentList=()=>api.recents().split(',').filter(id=>byId.has(id));
 const save=()=>api.store(JSON.stringify(locals));
 const media=f=>'media/'+f;
 function note(text){clearTimeout(tipTimer);$('toast').textContent=text;$('toast').hidden=false;tipTimer=setTimeout(()=>$('toast').hidden=true,2700)}
 function quality(){
   const hd=locals.hd!==false;
   $('quality').classList.toggle('on',hd);$('quality').textContent=hd?'高清':'原版';
   $('quality').title=hd?'优先高清，点此切回原版':'点此优先使用高清图';
 }
 function modes(){
   $('tip').textContent=mode==='insert'?'长按可预览 · 插入前会确认，由聊天软件处理':
    mode==='copy'?'长按预览收藏 · 复制后在聊天框长按粘贴':
    mode==='share'?'长按预览收藏 · 点图后选择分享对象':
    ime?(formats.length?'存入相册后切回打字 · 长按看大图或收藏':'这里未开放插图 · 点图后去聊天相册选最近一张'):
    kind==='sheet'?'点图存好后返回聊天，在相册里选最近一张':'点图存入「StickerDock」相册 · 长按预览、收藏';
   for(const el of document.querySelectorAll('[data-mode]')){
     let m=el.dataset.mode;
     el.hidden=m==='insert'?(!ime||!formats.length):m==='share'&&ime;
     el.classList.toggle('on',m===mode);el.setAttribute('aria-pressed',String(m===mode));
   }
 }
 function source(){
   switch(tab){
     case 'hot':return unique([...byKeys(recent.slice(0,10)),...byKeys(locals.fav),...rows.filter(r=>r.pick),...rows]);
     case 'recent':return byKeys(recent);
     case 'fav':return byKeys(locals.fav);
     case 'gif':return rows.filter(r=>r.frames>1);
     case 'fan':return rows.filter(r=>r.series==='社区扩展'||['社区动图','社区贴纸'].includes(r.kind));
     default:return rows;
   }
 }
 function thumb(r){
   if(r.frames>1)return media(r.lo);
   if(r.thumb)return 'thumb/'+r.thumb;
   return media(r.lo);
 }
 function append(){
   const next=page.slice(shown,shown+48);
   $('grid').insertAdjacentHTML('beforeend',next.map(r=>
    '<button class="card" data-id="'+r.id+'" aria-label="'+esc([r.emotion,...r.characters,r.text].join(' '))+'"><span class="frame">'+
    '<img alt="" draggable="false" decoding="async" loading="lazy" '+(r.frames>1?'data-gif':'src')+'="'+thumb(r)+'"></span>'+
    (r.frames>1?'<em>GIF</em>':'')+(favorite(r)?'<b>♥</b>':'')+'<small>'+esc(r.emotion)+'</small></button>').join(''));
   shown+=next.length;$('more').hidden=shown>=page.length;
   document.querySelectorAll('[data-gif]:not([data-seen])').forEach(el=>{el.dataset.seen=1;gifs.observe(el)});
 }
 const gifs=new IntersectionObserver(events=>events.forEach(e=>{
   const img=e.target;
   if(e.isIntersecting)img.src=img.dataset.gif;else img.removeAttribute('src');
 }),{root:$('list')});
 new IntersectionObserver(entries=>{if(entries[0].isIntersecting&&shown<page.length)append()},{root:$('list'),rootMargin:'180px'}).observe($('more'));
 function render(keep=false){
   if(blocked)return;
   clearTimeout(searchTimer);
   const last=$('list').scrollTop,prev=shown,q=$('q').value.trim();
   for(const el of $('tabs').children)el.classList.toggle('on',tab===el.dataset.tab);
   for(const el of $('chips').children)el.classList.toggle('on',filter===el.dataset.chip);
   $('people').textContent=who||'角色';$('people').classList.toggle('on',!!who);
   $('clear').hidden=!q;
   let group=source().filter(Packs.matches);
   if(who)group=group.filter(r=>r.characters.includes(who)||r.bands.includes(who));
   if(filter)group=rank(group,filter);
   page=q?rank(group,q):group;
   $('count').textContent=page.length+' 张';$('empty').hidden=!!page.length;
   $('empty').querySelector('p').textContent=q||filter||who?'没有符合条件的图，试试清空筛选':tab==='fav'?'长按一张喜欢的图，再点收藏':'用过的图会出现在这里';
   gifs.disconnect();$('grid').innerHTML='';shown=0;append();
   if(keep){while(shown<prev&&shown<page.length)append();$('list').scrollTop=last}
   else $('list').scrollTop=0;
 }
 function reset(){
   who=filter=$('q').value='';tab='hot';$('chips').scrollLeft=$('tabs').scrollLeft=0;render()
 }
 function drawer(html,type){
   phase=type;$('inside').innerHTML=html;$('cover').hidden=false;$('drawer').scrollTop=0;
   $('close').hidden=blocked;
 }
 function close(){
   if(blocked)return;
   phase='';detail=null;$('cover').hidden=true;$('inside').innerHTML=''
 }
 function people(){
   let bands=unique(rows.flatMap(r=>r.bands)),html='<h2>角色与系列</h2>'+b('allWho','全部角色',who?'':'picked');
   for(const band of bands){
     const chars=unique(rows.filter(r=>r.bands.includes(band)).flatMap(r=>r.characters));
     const pick=k=>'<button class="who '+(who===k?'picked':'')+'" data-name="'+esc(k)+'">'+esc(k)+'</button>';
     html+='<h3>'+pick(band)+'</h3>'+chars.map(pick).join('');
   }
   drawer(html,'who')
 }
 function setup(){
   if(ime){
    drawer('<h2>表情键盘</h2><p>长按图片预览或收藏。点图默认保存后切回打字，回到聊天用相册选刚存的图。复制能否粘贴由聊天软件决定。</p><p>只有输入框声明接收图片时才出现「插入」，每次需确认。完整搜索用下拉面板。</p><div class="row">'+b('quality',locals.hd===false?'使用高清':'使用原版')+b('picker','换输入法')+b('switch','切回打字','primary')+'</div>','help');
    return
   }
   drawer('<h2>聊天时怎么选图</h2><h3>用下拉快捷面板</h3><p>保留原输入法。下拉手机快捷面板，点「StickerDock 选图」，找图后点一下保存。回到聊天相册，选刚存的图。</p>'+
     '<div class="row">'+b('tile','添加「StickerDock 选图」','primary')+'</div><p>系统没有弹窗时，点快捷面板的编辑按钮，手动添加磁贴。</p>'+
     '<h3>在聊天框里切换表情键盘</h3><p>先在系统设置中开启「StickerDock 表情键盘」。聊天时点系统的输入法切换按钮选它，点「切回打字」即可返回。只能选图，不能输入文字。</p>'+
     '<div class="row">'+b('enable','开启键盘')+b('picker','选择输入法')+'</div>'+
     '<h3>点图的动作由你选</h3><p>长按查看大图、收藏和切换单张版本。存相册兼容性更好，复制需接收方支持图片粘贴。「插入」只有键盘检测到支持时才可用，应用收到后可能直接发送。</p>'+
     '<p>内置 '+rows.length+' 张，含 '+rows.filter(r=>r.hi).length+' 张本地超分图。轻微线条变化可切原版。离线检索，收藏与最近记录仅在这台手机保存。键盘不读取聊天文字。仅供个人使用。</p>','help')
 }
 function preview(r,hi=!!active(r)){
    detail={r,hi};
    const f=hi?r.hi:r.lo;
    drawer('<h2>'+esc(r.emotion)+' · '+esc(r.characters.join('、'))+'</h2><img class="preview" src="'+media(f)+'" alt="'+esc(r.description)+'">'+
      '<div class="row">'+b('fav',favorite(r)?'♥ 已收藏':'♡ 收藏',favorite(r)?'on':'')+b('pack',Packs.inAny(r)?'✓ 加包':'＋ 加包')+(r.hi?b('version',hi?'高清 · 切原版':'原版 · 切高清'):'')+
      (ime&&accept(f)?b('insert','插入'):!ime?b('share','分享'):'')+b('copy','复制')+b('save','存相册','primary')+'</div>'+
      (r.credit?'<p class="credit">'+esc(r.credit)+'</p>':'')+'<p>'+esc(r.scene)+'</p><p>'+esc(r.source)+' · '+esc(r.author)+' · '+esc(r.key)+'</p>','detail')
 }
 function perform(op,r,hi,confirmed=false){
    if(blocked||pending||!r)return;
    const f=hi?r.hi:r.lo;
    if(op==='insert'&&!accept(f)){preview(r,hi);note('这里不接收这种图片，请存相册或复制');return}
    if(!confirmed&&op==='insert'){
       detail={r,hi};
       drawer('<h2>把图片交给当前应用？</h2><img class="preview" src="'+media(f)+'" alt=""><p class="credit">聊天软件可能直接发送，也可能先显示预览。请确认当前会话。</p>'+(r.credit?'<p>'+esc(r.credit)+'</p>':'')+'<div class="row">'+b('cancel','取消')+b('save','改存相册')+b('confirm','确认插入','primary')+'</div>','confirm');return;
    }
    pending=true;
    api.use(op,f,session)
 }
 function finish(ok,message){
    pending=false;
    if(ok){recent=recentList();close();if(tab==='hot'||tab==='recent')render(true)}
    note(message)
 }
 function open(n,exts,privateMode){
    session=n;formats=exts.split(',').filter(Boolean);blocked=privateMode;pending=false;
    Packs.sync();
    if(blocked)Packs.close();
    try{locals=JSON.parse(api.read())}catch{locals={}}
    if(!Array.isArray(locals.fav))locals.fav=[];
    recent=recentList();
    if(blocked){
      $('grid').innerHTML='';
      drawer('<h2>私密输入框</h2><p>此处已停用表情键盘。</p><div class="row">'+b('switch','切回打字','primary')+b('picker','选择输入法')+'</div>','private');return
    }
    if(ime||phase==='private')close();
    mode=['copy','save'].includes(locals.mode)?locals.mode:'save';
    if(kind==='home'&&locals.home==='share')mode='share';
    quality();modes();
    if(ime)reset();else render(true)
 }
 function hide(){session=-1;Packs.close();pending=false;clearTimeout(frame);touch=null;$('toast').hidden=true;gifs.disconnect();$('grid').innerHTML='';if(!blocked)close()}
 function back(){
    if(Packs.close())return true;
    if(phase){close();return true}
    if(who||filter||$('q').value||tab!=='hot'||Packs.scoped){Packs.clear();reset();return true}
    return false
 }
 $('inside').onclick=e=>{
   const el=e.target.closest('button');if(!el||pending)return;
   const op=el.dataset.do;
   if(el.dataset.name||op==='allWho'){who=el.dataset.name||'';close();render();return}
   if(op==='quality'){$('quality').click();close();return}
   if(op==='cancel'){close();return}
   if(['enable','tile','picker','switch'].includes(op)){api.command(op==='picker'&&!ime?'switch':op);return}
   if(!detail)return;
   const {r,hi}=detail;
   if(op==='pack'){Packs.open(r);return}
   if(op==='fav'){
     locals.fav=favorite(r)?locals.fav.filter(id=>id!==r.id):[r.id,...locals.fav];save();render(true);preview(r,hi);return
   }
   if(op==='version'){preview(r,!hi);return}
   if(op==='confirm'){perform('insert',r,hi,true);return}
   if(['insert','copy','save','share'].includes(op))perform(op,r,hi)
 };
 for(const [id,label] of Object.entries(tabs)){
   const el=document.createElement('button');el.dataset.tab=id;el.textContent=label;
   el.onclick=()=>{tab=id;filter='';$('chips').scrollLeft=0;render()};$('tabs').appendChild(el)
 }
 for(const item of ['','好耶','疑惑','好累','吃瓜','赞同','贴贴','阴阳','笑死','震惊','感谢','收到','晚安','典','急了','发癫','无语','委屈','加油','抱歉','经典台词']){
   const el=document.createElement('button');el.dataset.chip=item;el.textContent=item||'不限';
   el.onclick=()=>{filter=filter===item?'':item;render()};$('chips').appendChild(el)
 }
 $('modes').onclick=e=>{
   const el=e.target.closest('[data-mode]');if(!el||el.hidden)return;
   mode=el.dataset.mode;
   if(mode==='copy'||mode==='save')locals.mode=mode;
   if(kind==='home')locals.home=mode;save();modes();
 };
 const rowAt=e=>{const card=e.target.closest('.card');return card&&byId.get(card.dataset.id)};
 $('grid').addEventListener('pointerdown',e=>{
    held=false;clearTimeout(frame);
    const r=rowAt(e);if(!r)return;
    touch={x:e.clientX,y:e.clientY};
    frame=setTimeout(()=>{held=true;touch=null;preview(r)},430);
 });
 $('grid').addEventListener('pointermove',e=>{
   if(touch&&Math.hypot(touch.x-e.clientX,touch.y-e.clientY)>9){clearTimeout(frame);touch=null;held=true}
 });
 for(const ev of ['pointerup','pointercancel','pointerleave'])$('grid').addEventListener(ev,()=>{clearTimeout(frame);touch=null});
 $('grid').oncontextmenu=e=>{e.preventDefault();const r=rowAt(e);if(r&&!held){held=true;clearTimeout(frame);preview(r)}};
 $('grid').onclick=e=>{
   const r=rowAt(e);if(held||!r||phase||pending)return;
   if(r.credit)preview(r);else perform(mode,r,!!active(r))
 };
 $('setup').onclick=$('help').onclick=setup;
 $('return').onclick=()=>api.command('switch');
 $('dismiss').onclick=()=>api.command('close');
 $('people').onclick=people;
 $('cover').onclick=e=>{if(e.target===$('cover'))close()};
 $('close').onclick=close;
 document.body.onclick=e=>{if(kind==='sheet'&&e.target===document.body)api.command('close')};
 $('more').onclick=append;
 $('empty').querySelector('button').onclick=()=>{Packs.clear();reset()};
 $('clear').onclick=()=>{$('q').value='';render();$('q').focus()};
 $('q').oninput=()=>{clearTimeout(searchTimer);searchTimer=setTimeout(()=>render(),115)};
 $('q').onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing){e.preventDefault();$('q').blur();render()}};
 $('quality').onclick=()=>{locals.hd=locals.hd===false;save();quality();note(locals.hd?'优先使用高清图':'已切换原版')};
 Packs.init({button:$('packOpen'),rows:()=>rows,native:api,ime,changed:scope=>{
    if(blocked||session<0)return;
    if(scope)reset();else{render(true);if(detail&&phase==='detail')preview(detail.r,detail.hi)}
 }});
 return {open,hide,finish,back,note};
})();

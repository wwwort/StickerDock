'use strict';
// Shared by the desktop gallery, quick picker, Android app, tile and IME.
const Packs=(()=>{
 const key='stickerdock-packs-v1',dlg=document.createElement('dialog');
 dlg.className='packDialog';document.body.appendChild(dlg);
 let records=[],scope='',members=new Set(),opt,editing=null,waiting=false,dirty=false;
 const el=(tag,c,txt)=>{const e=document.createElement(tag);e.className=c;if(txt!=null)e.textContent=txt;return e};
 const group=r=>r.group||(r.kind==='自己导入'?'个人导入':'内置图库');
 const local=()=>opt.native?opt.native.readPacks():(localStorage.getItem(key)||'[]');
 const find=id=>records.find(p=>p.id===id);
 const current=()=>scope.startsWith('p:')&&find(scope.slice(2));
 function matches(r){
   if(!scope)return true;
   if(scope.startsWith('g:'))return group(r)===scope.slice(2);
   if(scope.startsWith('b:'))return r.bands.includes(scope.slice(2));
   return members.has(r.id)
 }
 function inAny(r){return records.some(p=>p.ids.includes(r.id))}
 function paint(){
   if(scope.startsWith('p:')&&!current())scope='';
   members=new Set(current()?current().ids:[]);
   const text=current()?current().name:scope.slice(2);
   opt.button.textContent=text||'分组与包';
   opt.button.title=text?'当前范围 · '+text+'，点击切换':'按来源分组，或创建自己的包';
   opt.button.classList.toggle('picked',!!scope);
   opt.button.setAttribute('aria-label',opt.button.title);
 }
 function sync(data){
   const before=JSON.stringify(records);
   try{records=Array.isArray(data)?data:JSON.parse(local())}catch{records=[]}
   paint();return before!==JSON.stringify(records)
 }
 function init(o){
   opt=o;opt.button.onclick=()=>open();sync(o.data);
   if(!o.native&&!o.post)window.addEventListener('storage',e=>{if(e.key===key&&sync())opt.changed(false)});
 }
 function clear(){scope='';paint()}
 function setScope(value){
   scope=value;paint();dirty=false;dlg.close();opt.changed(true)
 }
 function updateLocal(a){
   const text=local(),list=JSON.parse(text),p=list.find(x=>x.id===a.id);
   if(!p&&a.op!=='create')throw Error('包已删除，请重新打开');
   if(a.name&&list.some(x=>x!==p&&x.name.toLowerCase()===a.name.toLowerCase()))throw Error('这个包名已存在');
   if(a.op==='create'){
     if(list.length>=200)throw Error('最多 200 个包');
     const rand=Array.from(crypto.getRandomValues(new Uint8Array(8)),x=>x.toString(16).padStart(2,'0')).join('');
     list.unshift({id:rand,name:a.name,ids:a.row?[a.row]:[]})
   }
   if(a.op==='delete')list.splice(list.indexOf(p),1);
   if(a.op==='rename')p.name=a.name;
   if(a.op==='set'){
     p.ids=p.ids.filter(id=>id!==a.row);
     if(a.on)p.ids.unshift(a.row)
   }
   if(opt.native){
     if(!opt.native.storePacks(text,JSON.stringify(list)))throw Error('包已变化或存储已满，请重新打开');
   }else localStorage.setItem(key,JSON.stringify(list));
   return list
 }
 async function change(a){
   if(waiting)return;
   waiting=true;
   try{
     const list=opt.post?await opt.post('packs',a):updateLocal(a);
     sync(list);dirty=true;
     if(dlg.open)showList(a.op==='create'?(a.row?'已新建并加入这张图':'已新建表情包'):a.op==='set'?(a.on?'已加入 · 可继续选其他包':'已移出 · 原图保留'):'已更新');
     else{dirty=false;opt.changed(false)}
   }catch(e){const text=dlg.querySelector('.packStatus');if(text)text.textContent=e.message||'保存失败'}
   finally{waiting=false}
 }
 function button(text,fn,c=''){
   const b=el('button',c,text);b.type='button';b.onclick=()=>{if(!waiting)fn()};return b
 }
 function header(title,back=false){
   const top=el('div','packTop');
   top.append(el('strong','',title),button(back?'返回':'完成',()=>back?showList():dlg.close(),'packDone'));
   dlg.replaceChildren(top);
 }
 function form(p,remove=false){
   header(remove?'删除「'+p.name+'」？':p?'修改包名':'新建表情包',true);
   if(remove){
     dlg.append(el('p','packStatus','只移除这份分组，不影响原图、收藏和其他包。'),
      button('确认删除',()=>change({op:'delete',id:p.id}),'packDanger'));return
   }
   const box=el('form','packForm'),input=el('input','');
   input.placeholder='例如 群聊救场';input.maxLength=24;input.autocomplete='off';
   input.value=p?p.name:'';
   const submit=()=>{
     const name=input.value.trim();
     if(!name){input.focus();return}
     change({op:p?'rename':'create',id:p?p.id:undefined,name,row:editing?editing.id:null})
   };
   box.onsubmit=e=>{e.preventDefault();submit()};
   box.append(input,button(p?'保存':editing?'创建并加入':'创建',submit,'packPrimary'));
   dlg.append(box,el('p','packStatus','最多 24 个字符，包名可随时更改。'));input.focus();input.select()
 }
 function showList(message=''){
   const scroll=dlg.querySelector('.packScroll'),prev=scroll?scroll.scrollTop:0;
   header(editing?'收进表情包':'分组与自定义包');
   const pane=el('div','packScroll');
   const hint=editing?'可同时加入多个包，再点一次移出。':'按作品找图，或把不同作品的图收进同一个包。';
   dlg.append(el('p','packStatus',message||hint),pane);
   const bar=el('div','packHeading');
   bar.append(el('strong','','我的包'));
   if(!editing&&opt.share)bar.append(button('投稿到社区',()=>{dlg.close();opt.share(records)},'sharePack'));
   if(!opt.ime)bar.append(button('＋ 新建包',()=>form(null),'newPack'));
   else bar.append(el('small','','在下拉面板或图库里新建'));
   pane.append(bar);
   if(!records.length)pane.append(el('p','packEmpty',opt.ime?'在完整图库新建包后，这里就能直接选用。':'还没有包。试试「回复收到」或「开会时用」。'));
   const ids=new Set(opt.rows().map(r=>r.id));
   for(const p of records){
      const on=editing?p.ids.includes(editing.id):scope==='p:'+p.id;
      const row=el('div','packRow'),choice=button('',()=>editing?
          change({op:'set',id:p.id,row:editing.id,on:!on}):setScope('p:'+p.id),'packChoice'+(on?' chosen':''));
      choice.dataset.pack=p.id;choice.setAttribute('aria-pressed',String(on));
      choice.append(el('span','packCheck',on?'✓':editing?'＋':'#'),el('span','packTitle',p.name),el('small','',String(p.ids.filter(id=>ids.has(id)).length)));
      row.append(choice);
      if(!editing&&opt.share&&p.ids.length)row.append(button('投稿',()=>{dlg.close();opt.share(records,p.id)},'sharePack'));
      if(!editing&&!opt.ime)row.append(button('改名',()=>form(p),'renamePack'),button('删除',()=>form(p,true),'deletePack'));
      pane.append(row)
   }
   if(!editing){
     const counts=new Map();
     for(const r of opt.rows())counts.set(group(r),(counts.get(group(r))||0)+1);
     pane.append(el('strong','packHeading','来源分组'));
     const chips=el('div','packGroups');
     chips.append(button('全部来源',()=>setScope(''),!scope?'chosen':''));
     for(const [name,n] of counts)chips.append(button(name+' · '+n,()=>setScope('g:'+name),scope==='g:'+name?'chosen':''));
     pane.append(chips);
     const series=new Map();
     for(const r of opt.rows())for(const name of r.bands){
       if(name&&name!=='未知'&&!counts.has(name))series.set(name,(series.get(name)||0)+1)
     }
     if(series.size){
       const byBand=el('div','packGroups packSeries');
       for(const [name,n] of series)byBand.append(button(name+' · '+n,()=>setScope('b:'+name),scope==='b:'+name?'chosen':''));
       pane.append(el('strong','packHeading','系列速选'),byBand)
     }
   }
   pane.scrollTop=prev;
 }
 function open(r=null){
   editing=r;dirty=false;showList();
   if(!dlg.open)dlg.showModal();
   dlg.querySelector('.packScroll').scrollTop=0
 }
 dlg.onclick=e=>{if(e.target===dlg&&e.clientX>=0){const r=dlg.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dlg.close()}};
 dlg.onkeydown=e=>e.stopPropagation();
 dlg.addEventListener('close',()=>{if(dirty){dirty=false;opt.changed(false)}});
 return {init,sync,clear,open,matches,inAny,group,close:()=>{if(!dlg.open)return false;dlg.close();return true},get scoped(){return !!scope},get visible(){return dlg.open}};
})();

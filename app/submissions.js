'use strict';
const Submissions=(()=>{
 const issue='https://github.com/wwwort/StickerDock/issues/new?template=pack.yml';
 const el=(tag,cls,value)=>{
  const node=document.createElement(tag);node.className=cls;
  if(value!=null)node.textContent=value;return node
 };
 function link(text,url){
  const a=el('a','',text);a.href=url;a.target='_blank';a.rel='noopener noreferrer';return a
 }
 function button(label,fn,css='light'){
  const b=el('button',css,label);b.type='button';b.onclick=fn;return b
 }
 function open(rows,packs,initial,post){
  const dlg=el('dialog','submission'),header=el('div','subHead'),content=el('div','subBody');
  const title=el('h2','','投稿到社区'),status=el('p','subStatus');
  status.setAttribute('role','status');
  let ticket='',busy=false;
  const groups=new Map(),selected=new Set(),sources=[];
  for(const r of rows){
   const key=Packs.group(r);
   if(!groups.has(key))groups.set(key,[]);
   groups.get(key).push(r)
  }
  const byId=new Map(rows.map(r=>[r.id,r]));
  for(const p of packs)sources.push({id:p.id,label:'我的包 · '+p.name,name:p.name,rows:p.ids.map(id=>byId.get(id)).filter(Boolean)});
  for(const [name,list] of groups)sources.push({label:'作品 · '+name,name,rows:list});
  const cancel=()=>{if(ticket)post('submission',{op:'cancel',ticket}).catch(()=>{});ticket=''};
  dlg.oncancel=e=>{if(busy)e.preventDefault()};
  dlg.onclose=()=>{cancel();dlg.remove()};
  header.append(title,button('关闭',()=>{if(!busy)dlg.close()},'plain'));
  dlg.append(header,content,status);document.body.append(dlg);dlg.showModal();
  const note=text=>{status.textContent=text};
  const pending=async(text,fn)=>{
   if(busy)return;
   busy=true;content.inert=true;note(text);
   try{await fn()}catch(err){note(err.message||'操作失败，请重新预览')}
   finally{busy=false;content.inert=false}
  };
  const form=el('form','subForm'),scope=el('select',''),cards=el('div','subCards'),count=el('b','');
  const fields=el('div','subFields'),group=el('input','');
  function field(key,label,placeholder,node=el('input','')){
   const wrap=el('label','',label);node.name=key;node.placeholder=placeholder;
   node.maxLength=({slug:64,group:36,page:600})[key]||180;
   node.required=true;wrap.append(node);fields.append(wrap);return node
  }
  field('group','对外展示的包名','例如 一句话回复',group);
  const slug=field('slug','英文标识','例如 quick-replies');
  slug.pattern='[a-z0-9]+(?:-+[a-z0-9]+)*';
  field('author','作者或团队','公开署名，不填私人联系方式');
  field('source','作品出处','例如 作者个人主页');
  field('page','作品或授权页面','https://… 不带查询参数').type='url';
  field('license','再分发许可','例如 CC BY 4.0，或作者明确许可的范围');
  field('credit','使用时的署名文案','作者 · 作品名 · 许可');
  const actions=el('div','subActions'),submit=el('button','strong','生成本地预览');
  actions.append(submit,el('small','','预览不会上传内容'));
  const bar=el('div','subActions');
  sources.forEach((s,i)=>scope.add(new Option(s.label+'  ('+s.rows.length+')',i)));
  function render(){
   const source=sources[scope.selectedIndex];cards.replaceChildren();
   count.textContent='已选 '+selected.size+' / 100';
   submit.disabled=!selected.size;
   if(!source)return;
   for(const row of source.rows){
    const img=el('img','');img.src=row.preview;img.loading='lazy';img.alt=row.description;
    const b=button('',()=>{
     if(selected.has(row.id))selected.delete(row.id);
     else if(selected.size>=100){note('每次最多选 100 张，请分批投稿');return}
     else selected.add(row.id);
     b.setAttribute('aria-pressed',String(selected.has(row.id)));
     count.textContent='已选 '+selected.size+' / 100';submit.disabled=!selected.size
    },'subCard');
    b.title=[row.author,row.text,row.scene].filter(Boolean).join(' · ');
    b.setAttribute('aria-pressed',String(selected.has(row.id)));
    b.append(img,el('span','',row.author&&row.author!=='未知'?row.author:row.tags[0]));cards.append(b)
   }
  }
  function choose(){
   selected.clear();note('');
   const s=sources[scope.selectedIndex];
   group.value=s?.name||'';
   for(const input of fields.querySelectorAll('input:not([name=group])'))input.value='';
   if(s?.id&&s.rows.length<=100)s.rows.forEach(r=>selected.add(r.id));
   render()
  }
  scope.onchange=choose;
  if(initial)scope.selectedIndex=Math.max(0,sources.findIndex(s=>s.id===initial));
  bar.append(scope,count,button('全选',()=>{
   const list=sources[scope.selectedIndex]?.rows||[];
   if(list.length>100){note('当前分组超过 100 张，请手动勾选同一作者、同一许可的图片');return}
   list.forEach(r=>selected.add(r.id));render()
  },'plain'),button('清空',()=>{selected.clear();render()},'plain'));
  const hint=el('p','','每次选择同一作者、同一授权的图片，含清单限 14 MiB。授权不明时，');
  hint.append(link('只推荐作品链接 ↗',issue),' · ',link('按作品找资源 ↗','https://github.com/wwwort/StickerDock/blob/main/community/SOURCES.md'));
  form.append(hint,bar,cards,fields,actions);
  const edit=()=>{cancel();note('');title.textContent='投稿到社区';content.replaceChildren(form);dlg.scrollTop=0};
  form.onsubmit=e=>{
   e.preventDefault();
   const ids=Array.from(selected);
   pending('正在本机核对原图、标注和文件信息…',async()=>{
    const result=await post('submission',{op:'preview',...Object.fromEntries(new FormData(form)),ids});
    ticket=result.ticket;
    title.textContent='核对将要公开的内容';
    const path=el('p','subPath','wwwort/StickerDock · community/packs/'+result.slug+'/');
    const images=el('div','subCards');
    for(const id of ids){
     const row=byId.get(id),img=el('img','');img.src=row.path;img.alt=row.description;
     images.append(img)
    }
    const manifest=el('pre','',JSON.stringify(result.manifest,null,2));
    const summary=el('p','',ids.length+' 张原图及 group.json · '+(result.size/1024/1024).toFixed(2)+' MiB。请检查画面、署名和下方全部文字。');
    const controls=el('div','subActions');
    const download=button('保存 ZIP',()=>pending('正在打包…',async()=>{
     const answer=await post('submission',{op:'download',ticket});
     const bytes=Uint8Array.from(atob(answer.data),c=>c.charCodeAt(0));
     const url=URL.createObjectURL(new Blob([bytes],{type:'application/zip'}));
     const a=el('a','');a.href=url;a.download=result.slug+'.zip';a.click();
     setTimeout(()=>URL.revokeObjectURL(url),30000);note('已生成本地 ZIP，未上传。')
    }));
    const publishBox=el('div','subPublish');
    const connect=button('核对 GitHub 账号',()=>pending('正在通过本机 GitHub CLI 查询账号…',async()=>{
     const {login}=await post('submission',{op:'identify',ticket});
     connect.hidden=true;note('');
     const rights=el('input',''),agree=el('input','');
     rights.type=agree.type='checkbox';
     const send=button('公开提交审核',()=>pending('正在提交，请勿关闭窗口或重复提交…',async()=>{
      send.disabled=true;rights.disabled=agree.disabled=true;
      const answer=await post('submission',{op:'publish',ticket,login,rights:rights.checked,public:agree.checked});
      ticket='';title.textContent='已创建公开投稿';
      content.replaceChildren(el('p','','提交已公开，合入社区图库还需要审核。'),link('在 GitHub 查看投稿 ↗',answer.url));note('')
     }),'strong');
     send.disabled=true;
     const consent=(input,text)=>{
      const label=el('label','subCheck');label.append(input,document.createTextNode(text));
      input.onchange=()=>send.disabled=!(rights.checked&&agree.checked);return label
     };
     publishBox.append(el('b','','GitHub · @'+login),consent(rights,'我有权公开分发全部图片和标注，已核对署名及隐私。'),
      consent(agree,'我同意使用此账号创建公开分支和 Pull Request，必要时在我的账号下创建公开 fork。提交后任何人都可能下载。'),send)
    }),'strong');
    controls.append(button('返回修改',edit,'plain'),download,connect);
    content.replaceChildren(path,summary,images,manifest,el('p','','在线投稿需本机安装 GitHub CLI 并已登录。也可仅保存 ZIP。'),controls,publishBox);
    note('预览有效期 15 分钟。还没有上传任何图片。');dlg.scrollTop=0
   })
  };
  edit();choose();
  if(!sources.length){
   content.replaceChildren(hint,el('p','','图库还是空的。请先点「导入表情」添加图片，之后就可以按作品或自定义包投稿。'))
  }
 }
 return {open}
})();

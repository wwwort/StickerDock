'use strict';
// One preference for the panel and full gallery. A detail view can override it locally.
const Clarity=(()=>{
  const versions=window.BANDORI_HD||{}, key='stickerdock-quality-v1';
  const button=document.getElementById('quality');
  let enabled=true, allowed=null;
  const variant=r=>r.frames===1&&(!allowed||allowed.has(r.id))?versions[r.id]:undefined;
  const active=(r,prefer=enabled)=>!!(prefer&&variant(r));
  const file=(r,prefer=enabled)=>active(r,prefer)?variant(r).path:(r.export||r.path);
  const preview=r=>active(r)?variant(r).preview:r.preview;
  function paint(){
    button.hidden=allowed?allowed.size===0:!Object.keys(versions).length;
    button.textContent=enabled?'高清优先':'仅原版';
    button.setAttribute('aria-pressed',String(enabled));
    button.title=enabled?'优先使用本地超分图，点击切换为原版':'当前使用原版，点击优先使用高清图';
  }
  function sync(boot){
    const old=enabled;
    if(boot){
      allowed=new Set(boot.hdIds||[]);
      enabled=boot.hd!==false;
    }else{
      try{enabled=localStorage.getItem(key)!=='off'}catch{}
    }
    paint();
    return old!==enabled;
  }
  async function toggle(post){
    button.disabled=true;
    try{
      if(post)enabled=(await post('quality',{hd:!enabled})).hd;
      else{
        enabled=!enabled;
        try{localStorage.setItem(key,enabled?'on':'off')}catch{}
      }
      paint();
    }finally{button.disabled=false}
  }
  return {variant,active,file,preview,sync,toggle,get enabled(){return enabled}};
})();

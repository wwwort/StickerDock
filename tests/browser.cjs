const assert=require('node:assert/strict'),{chromium}=require('playwright');
(async()=>{
 const root=process.argv[2],browser=await chromium.launch({headless:true,executablePath:process.env.BROWSER_BIN||undefined});
 try{
  const c=await browser.newContext({viewport:{width:1290,height:990}}),errors=[];
  await c.route('**/*',r=>r.request().url().startsWith(root)?r.continue():r.abort());
  c.on('page',p=>{p.on('pageerror',e=>errors.push(e.message));p.setDefaultTimeout(4500)});
  const p=await c.newPage();
  await p.goto(root);await p.waitForSelector('article');assert.equal(await p.innerText('#count'),'4 张');
  await p.waitForFunction(()=>[...document.querySelectorAll('article img')].every(i=>i.complete&&i.naturalWidth>0));
  await p.screenshot({path:'work/demo.png'});
  const group=async n=>{await p.click('#packOpen');await p.locator('.packGroups button').filter({hasText:n}).click()};
  await group('打个招呼');assert.equal(await p.innerText('#count'),'2 张');
  await p.locator('article .heart').first().click();await p.waitForSelector('.heart.active');
  await p.locator('.intoPack').first().click();
  const create=async name=>{await p.click('.newPack');await p.fill('.packForm input',name);await p.click('.packPrimary');await p.waitForSelector('.packChoice.chosen')};
  await create('群聊救场');await create('我的常用');
  assert.equal(await p.locator('.packChoice.chosen').count(),2);
  await p.click('.packDone');await group('今天心情');await p.locator('.intoPack').first().click();
  await p.locator('.packChoice').filter({hasText:'群聊救场'}).click();await p.waitForSelector('.packChoice.chosen');await p.click('.packDone');
  await p.reload();await p.click('#packOpen');await p.locator('.packChoice').filter({hasText:'群聊救场'}).click();
  assert.equal(await p.innerText('#count'),'2 张');
  assert.deepEqual(await p.locator('article .meta strong').allTextContents(),['你好','收到']);
  await p.click('#packOpen');await p.locator('.packDialog').screenshot({path:'work/pack-preview.png'});
  await p.locator('.renamePack').last().click();await p.fill('.packForm input','跨组回复');await p.click('.packPrimary');
  await p.waitForSelector('.packChoice.chosen');await p.click('.packDone');
  const panel=await c.newPage();await panel.setViewportSize({width:554,height:664});
  await panel.goto(root+'panel.html');await panel.waitForSelector('.panelPack');await panel.click('#packOpen');
  await panel.locator('.packChoice').filter({hasText:'跨组回复'}).click();
  await panel.waitForFunction(()=>document.querySelector('#total').textContent==='2 张');
  await panel.locator('.card').first().hover();await panel.locator('.panelPack').first().click();
  await panel.locator('.packChoice').filter({hasText:'跨组回复'}).click();await panel.waitForSelector('.packStatus:text("已移出")');
  await panel.click('.packDone');await panel.waitForFunction(()=>document.querySelector('#total').textContent==='1 张');
  await panel.close();await p.reload();await p.click('#packOpen');
  for(let i=2;i>=1;i--){
    await p.locator('.deletePack').last().click();await p.click('.packDanger');
    await p.waitForFunction(n=>document.querySelectorAll('.deletePack').length===n,i-1);
  }
  await p.click('.packDone');await p.reload();await p.waitForSelector('article');
  assert.equal(await p.innerText('#count'),'4 张');assert.equal(await p.locator('.heart.active').count(),1);
  assert.deepEqual(errors,[]);console.log('Groups, multi-pack, restart, rename, panel sync, remove and delete without touching originals or favorites OK');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});

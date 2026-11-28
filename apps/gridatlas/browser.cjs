const {chromium}=require('playwright'),assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const pin=require('./adapter-pin.json'), fixture=require('./exercise.json');
const adapter=process.env.GRIDATLAS_LEGAL_ADAPTER, focus=process.env.GRIDATLAS_VICINITY_FOCUS;
const root=path.resolve(__dirname,'../..');
for (const [file,digest] of [[adapter,pin.sha256],[focus,pin.focus_sha256]]) {
  assert.equal(createHash('sha256').update(fs.readFileSync(file)).digest('hex'),digest);
}
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_EXECUTABLE_PATH,args:['--no-sandbox']});
 try{
  const page=await browser.newPage({viewport:{width:393,height:852},isMobile:true,hasTouch:true});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  const f=fixture;
  await page.context().route('**/*',route=>{
    const u=new URL(route.request().url());
    if (u.origin!=='https://ventusltd.github.io') return route.abort();
    if (u.pathname==='/gridatlas/atlas/') return route.fulfill({body:'<!DOCTYPE html><html><head></head><body></body></html>',contentType:'text/html'});
    const relative=u.pathname.slice('/legislation/'.length);
    const allowed={'legal-evidence/':'legal-evidence/index.html','legal-evidence/reader.js':'legal-evidence/reader.js','legal-evidence/reader.css':'legal-evidence/reader.css','data/catalogue.json':'data/catalogue.json','data/regulatory-references.json':'data/regulatory-references.json','case/ia6.json':'case/ia6.json'};
    if (!u.pathname.startsWith('/legislation/') || !Object.hasOwn(allowed,relative)) return route.abort();
    return route.fulfill({path:path.join(root,allowed[relative])});
  });
  await page.goto(f.gridatlas_arrival);
  await page.evaluate(ref=>{
    const d=document,e=(parent,tag)=>parent.appendChild(d.createElement(tag)),card=e(d.body,'section');
    const head=e(card,'div'),nav=e(head,'div'),prev=e(nav,'button'),label=e(nav,'span'),next=e(nav,'button');
    prev.textContent='Previous';next.textContent='Next';
    const tl=e(head,'div'),pn=e(head,'div'),csv=e(head,'div'),details=e(head,'details');
    Object.assign(card,{project:true,r:{n:'Training Meadow',p:{repd_ref:ref,technology:'Solar PV + battery',capacity_mw:48}},head,tl,pn,csv,d:details,swipe:{prev,label,next,index:0,entries:[{tab:'s',name:'Synthetic neighbour',km:2.1}]},k:[{name:'Synthetic neighbour',kv:33}]});
    next.addEventListener('click',()=>{label.textContent='1 of 1';});
    window.__GRIDATLAS_MODULES__={ukOfftakers:{state:{pp:card}}};
  },f.test_only_ref);
  await page.addScriptTag({path:focus});
  await page.addScriptTag({path:adapter});
  const anchor=page.getByRole('link',{name:'Legal evidence'});await anchor.waitFor();
  assert.deepEqual(Object.fromEntries(new URL(await anchor.getAttribute('href')).searchParams),f.expected_context);
  const [reader] = await Promise.all([page.context().waitForEvent('page'),anchor.click()]);
  await reader.locator('#context').getByText(f.test_only_ref,{exact:true}).waitFor();
  for(const text of ['solar photovoltaic development','battery energy storage']) {
    await reader.getByRole('button',{name:text,exact:true}).click();
    await reader.locator('#results article').first().waitFor();
  }
  assert.equal(await reader.locator('#context').getByText('Unknown',{exact:true}).count(),1);
  await page.getByRole('button',{name:'Next'}).click();
  await anchor.waitFor({state:'detached',timeout:5000});
  assert.equal(await page.locator('[data-vicinity-focus-title]').innerText(),'Synthetic neighbour');
  assert.deepEqual(errors,[]);
  console.log('PASS Chromium mobile-sized fixture, actual GridAtlas focus cartridge + candidate. Opened the local reader, checked exact identity and both technology filters; neighbour removes link. No JS errors.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});

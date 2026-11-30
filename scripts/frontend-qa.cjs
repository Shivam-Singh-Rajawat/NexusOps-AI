const {spawn}=require('node:child_process');const fs=require('node:fs');const os=require('node:os');const path=require('node:path');const assert=require('node:assert/strict');
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'nexusops-browser-'));
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--remote-debugging-port=9339','--user-data-dir='+profile,'--window-size=1440,1000','about:blank'],{stdio:'ignore'});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{let ws;try{
let pages;for(let i=0;i<60;i++){try{pages=await(await fetch('http://127.0.0.1:9339/json/list')).json();break}catch{await sleep(200)}}assert(pages,'Chrome failed to launch');
ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j});let id=0;const pending=new Map(),errors=[];ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){const cb=pending.get(m.id);if(cb){pending.delete(m.id);m.error?cb.reject(Error(JSON.stringify(m.error))):cb.resolve(m.result)}}else if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.text)};
function cdp(method,params={}){return new Promise((resolve,reject)=>{const n=++id;pending.set(n,{resolve,reject});ws.send(JSON.stringify({id:n,method,params}))})}
async function evaluate(expression){const r=await cdp('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.text);return r.result.value}
async function wait(expr){for(let i=0;i<320;i++){if(await evaluate(expr))return;await sleep(125)}throw Error('Timed out: '+expr)}
await cdp('Runtime.enable');await cdp('Page.enable');await cdp('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});await cdp('Page.navigate',{url:'http://127.0.0.1:8769/'});await wait("document.querySelector('#connection')?.textContent==='Local connected'");assert.equal(await evaluate("document.querySelector('#count').textContent"),'10');await wait("document.querySelector('#chart .chart-line') && document.querySelectorAll('#evidence-body .metric').length>0");
await sleep(650);
assert.equal(await evaluate("document.querySelector('#samples').textContent"),'721');
await wait("document.querySelector('#hero-wave-content .hero-trace') && document.querySelector('#hero-case').textContent==='CASE-001'");
assert.equal(await evaluate("document.querySelector('#hero-metric').textContent"),await evaluate("document.querySelector('#metric-select').options[0].value"));
await wait("document.querySelector('#hero-play-text').textContent==='Replay'");
const reference=await evaluate("({before:document.querySelector('#hero-before').textContent,after:document.querySelector('#hero-after').textContent,score:document.querySelector('#hero-score').textContent})");
await evaluate("document.querySelector('#hero-replay').click()");
await wait("document.querySelector('#hero-play-text').textContent==='Pause' && Number(document.querySelector('#hero-scrub').value)>0");
await evaluate("document.querySelector('#hero-replay').click()");
const stopped=await evaluate("document.querySelector('#hero-scrub').value");
await sleep(250);
assert.equal(await evaluate("document.querySelector('#hero-scrub').value"),stopped);
await evaluate("document.querySelector('#hero-scrub').value='0';document.querySelector('#hero-scrub').dispatchEvent(new Event('input'))");
assert.equal(await evaluate("document.querySelector('#hero-phase').textContent"),'PRE-INJECTION');
await evaluate("document.querySelector('#hero-scrub').value=document.querySelector('#hero-scrub').max;document.querySelector('#hero-scrub').dispatchEvent(new Event('input'))");
assert.equal(await evaluate("document.querySelector('#hero-phase').textContent"),'POST-INJECTION');
assert.deepEqual(await evaluate("({before:document.querySelector('#hero-before').textContent,after:document.querySelector('#hero-after').textContent,score:document.querySelector('#hero-score').textContent})"),reference);
await evaluate("document.querySelector('#hero-replay').click();document.querySelector('#motion').click()");
assert(await evaluate("document.querySelector('#hero-scrub').value===document.querySelector('#hero-scrub').max && document.querySelector('#hero-play-text').textContent==='Replay'"));
await evaluate("document.querySelector('#motion').click()");
await sleep(1500);const playbackShot=await cdp('Page.captureScreenshot',{format:'png'});fs.writeFileSync('runs/signal-playback.png',Buffer.from(playbackShot.data,'base64'));

await evaluate("document.querySelector('.workflow-section').scrollIntoView({behavior:'instant',block:'start'})");
await wait("!document.querySelector('.workflow-section').classList.contains('pending')");
await sleep(850);
await evaluate("document.querySelector('#slide-next').click()");
await wait("document.querySelector('#slide-position').textContent==='02 / 04' && document.querySelector('#feature-viewport').scrollLeft>100");
await sleep(750);
assert.equal(await evaluate("document.querySelector('#slide-position').textContent"),'02 / 04');
await evaluate("document.querySelector('#feature-viewport').focus();document.querySelector('#feature-viewport').dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}))");
await sleep(800);
assert.equal(await evaluate("document.querySelector('#slide-position').textContent"),'03 / 04');
await evaluate("document.querySelector('#slide-dots').lastElementChild.click()");
await sleep(800);
assert.equal(await evaluate("document.querySelector('#slide-position').textContent"),'04 / 04');
assert(await evaluate("document.querySelector('#slide-next').disabled"));
await evaluate("document.querySelector('#slide-dots').firstElementChild.click()");
await sleep(800);
assert.equal(await evaluate("document.querySelector('#slide-position').textContent"),'01 / 04');
const slideshot=await cdp('Page.captureScreenshot',{format:'png'});fs.writeFileSync('runs/premium-slider.png',Buffer.from(slideshot.data,'base64'));

await evaluate("document.querySelector('[data-sort=metric]').click()");
assert.equal(await evaluate("document.querySelector('[data-sort-header=metric]').getAttribute('aria-sort')"),'ascending');
assert(await evaluate("(()=>{const a=[...document.querySelectorAll('.metric-name')].map(n=>n.textContent);return a.every((v,i)=>!i||a[i-1].localeCompare(v)<=0)})()"));
await evaluate("document.querySelector('[data-sort=score]').click()");
await evaluate("document.querySelectorAll('.metric-name')[1].click()");
assert(await evaluate("document.querySelector('#metric-select').value===document.querySelectorAll('.metric-name')[1].textContent"));
await evaluate("document.querySelector('#case').value='case-002';document.querySelector('#case').dispatchEvent(new Event('change'))");
await wait("document.querySelector('#chart .chart-line') && !document.querySelector('#metric-select').disabled");
await evaluate("document.querySelector('#case').value='case-001';document.querySelector('#case').dispatchEvent(new Event('change'))");
await wait("document.querySelector('#chart .chart-line') && !document.querySelector('#metric-select').disabled");
await cdp('Input.dispatchMouseEvent',{type:'mouseMoved',x:700,y:250});await sleep(150);assert(await evaluate("[...document.querySelectorAll('.pupil')].some(p=>Math.abs(parseFloat(p.style.getPropertyValue('--ex')))>0)"),'eye tracking');
await evaluate("document.querySelector('#run').click()");await wait("document.querySelector('#message').textContent.includes('completed')");assert(await evaluate("document.querySelectorAll('.metric').length>0 && document.querySelector('#bell').classList.contains('unread')"));await evaluate("document.querySelector('#bell').click()");assert(await evaluate("!document.querySelector('#notices').hidden && !document.querySelector('#bell').classList.contains('unread')"));await evaluate("document.querySelector('#bell').click()");await evaluate("document.querySelector('#filter').value='no such case';document.querySelector('#filter').dispatchEvent(new Event('input'))");assert(await evaluate("document.querySelector('#history').textContent.includes('No matching')"));await evaluate("document.querySelector('#filter').value='';document.querySelector('#filter').dispatchEvent(new Event('input'));document.querySelector('#motion').click()");assert(await evaluate("document.body.classList.contains('no-motion')"));await evaluate("document.querySelector('#motion').click()");await wait("document.querySelector('#chart .chart-line') && document.querySelectorAll('#evidence-body .metric').length>0");
// Live local AI and operator review round-trip using the disposable QA database.
await evaluate("document.querySelector('#engine-mode').value='agentic';document.querySelector('#run').click()");
await wait("!document.querySelector('#run').disabled && !document.querySelector('#review-panel').hidden");
await evaluate("document.querySelector('#review-panel').open=true;document.querySelector('#review-note').value='QA-only review';document.querySelector('#review-save').click()");
await wait("document.querySelector('#review-status').textContent.includes('Review saved')");
await evaluate("document.querySelector('#run').click()");
await wait("!document.querySelector('#run').disabled && document.querySelector('#review-context').textContent.includes('QA-only review')");
await evaluate("document.querySelector('#review-panel').open=false;document.querySelector('#engine-mode').value='statistical'");
await sleep(650);
await evaluate("window.scrollTo({top:0,behavior:'instant'})");await sleep(400);
const desk=await cdp('Page.captureScreenshot',{format:'png'});fs.writeFileSync('runs/frontend-desktop.png',Buffer.from(desk.data,'base64'));
for(const [section,name] of [['investigation','telemetry'],['result','investigation'],['evidence','evidence'],['history-panel','history']]){
 await evaluate("document.getElementById('"+section+"').scrollIntoView({behavior:'instant',block:'start'})");
 await wait("!document.querySelector('#"+section+" .reveal').classList.contains('pending')");
 await sleep(900);
 assert(await evaluate("document.querySelector('.journey-nav a[href=\"#"+section+"\"]').classList.contains('active')"),'active navigation '+section);
 const shot=await cdp('Page.captureScreenshot',{format:'png'});fs.writeFileSync('runs/journey-'+name+'.png',Buffer.from(shot.data,'base64'));
}
assert(await evaluate("new DOMMatrix(getComputedStyle(document.querySelector('.scroll-progress i')).transform).a>.5"),'scroll progress');
await evaluate("document.querySelector('#motion').click()");assert(await evaluate("document.body.classList.contains('no-motion') && [...document.querySelectorAll('.reveal')].every(n=>getComputedStyle(n).opacity==='1')"));await evaluate("document.querySelector('#motion').click()");
await evaluate("window.scrollTo({top:0,behavior:'instant'})");
await cdp('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});await sleep(1600);assert(await evaluate("document.documentElement.scrollWidth<=window.innerWidth+1"),'mobile horizontal overflow');assert(await evaluate("(()=>{const a=document.querySelector('#case').getBoundingClientRect(),b=document.querySelector('#run').getBoundingClientRect();return a.bottom<=b.top||a.right<=b.left})()"),'mobile case control overlap');assert(await evaluate("getComputedStyle(document.querySelector('.console-face')).opacity==='1'"),'mobile hero animation settled');const mob=await cdp('Page.captureScreenshot',{format:'png'});fs.writeFileSync('runs/frontend-mobile.png',Buffer.from(mob.data,'base64'));assert.deepEqual(errors,[]);console.log('BROWSER_QA_PASS: real case, pointer tracking, notifications, history search, motion toggle, mobile layout; screenshots saved');
}finally{if(ws)ws.close();chrome.kill()}})().catch(e=>{console.error(e);process.exitCode=1});

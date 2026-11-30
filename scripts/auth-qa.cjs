const {spawn}=require('node:child_process');const fs=require('node:fs');const os=require('node:os');const path=require('node:path');const assert=require('node:assert/strict');
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'nexusops-browser-'));
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--remote-debugging-port=9339','--user-data-dir='+profile,'--window-size=1440,1000','about:blank'],{stdio:'ignore'});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{let ws;try{
let pages;for(let i=0;i<60;i++){try{pages=await(await fetch('http://127.0.0.1:9339/json/list')).json();break}catch{await sleep(200)}}assert(pages,'Chrome failed to launch');
ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j});let id=0;const pending=new Map(),errors=[];ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){const cb=pending.get(m.id);if(cb){pending.delete(m.id);m.error?cb.reject(Error(JSON.stringify(m.error))):cb.resolve(m.result)}}else if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.text)};
function cdp(method,params={}){return new Promise((resolve,reject)=>{const n=++id;pending.set(n,{resolve,reject});ws.send(JSON.stringify({id:n,method,params}))})}
async function evaluate(expression){const r=await cdp('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.text);return r.result.value}
async function wait(expr){for(let i=0;i<80;i++){if(await evaluate(expr))return;await sleep(125)}throw Error('Timed out: '+expr)}
await cdp('Runtime.enable');await cdp('Page.enable');await cdp('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
await cdp('Page.navigate',{url:'http://127.0.0.1:8770/'});
await wait("document.querySelector('#submit') && !document.querySelector('#submit').disabled");
await sleep(1000);
assert.equal(await evaluate("document.querySelector('#heading').textContent"),'Create your workspace.');
await cdp('Input.dispatchMouseEvent',{type:'mouseMoved',x:700,y:350});await sleep(200);
assert(await evaluate("[...document.querySelectorAll('.pupil')].some(p=>p.style.transform && p.style.transform!=='translate(0px, 0px)')"));
await evaluate("document.querySelector('#email').focus();document.querySelector('#email').value='qa@example.test';document.querySelector('#email').dispatchEvent(new Event('input'))");
await sleep(150);
const gazeEnd=await evaluate("[...document.querySelectorAll('.pupil')].map(p=>p.style.transform)");
await evaluate("document.querySelector('#email').setSelectionRange(0,0);document.querySelector('#email').dispatchEvent(new KeyboardEvent('keyup',{key:'Home'}))");
await sleep(150);
assert.notDeepEqual(await evaluate("[...document.querySelectorAll('.pupil')].map(p=>p.style.transform)"),gazeEnd);
await evaluate("document.querySelector('#password').focus()");
assert(await evaluate("document.querySelector('#sentinel-stage').classList.contains('privacy')"));
await evaluate("document.querySelector('#show-password').click()");
assert.equal(await evaluate("document.querySelector('#password').type"),'text');
await evaluate("document.querySelector('#show-password').click();document.querySelector('#email').focus()");
const shot=await cdp('Page.captureScreenshot',{format:'png'});fs.writeFileSync('runs/auth-desktop.png',Buffer.from(shot.data,'base64'));
await cdp('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});await sleep(300);
assert(await evaluate("document.documentElement.scrollWidth<=innerWidth+1"));
const mob=await cdp('Page.captureScreenshot',{format:'png',captureBeyondViewport:true});fs.writeFileSync('runs/auth-mobile.png',Buffer.from(mob.data,'base64'));
await evaluate("document.querySelector('#motion-toggle').click()");assert(await evaluate("document.body.classList.contains('no-motion')"));await evaluate("document.querySelector('#motion-toggle').click()");await evaluate("document.querySelector('#password').value='QA-test-only-password-123';document.querySelector('#login-form').requestSubmit()");
await wait("document.querySelector('#connection')?.textContent==='Local connected'");
await wait("document.querySelector('#sign-out')");
await evaluate("document.querySelector('#sign-out').click()");
await wait("document.querySelector('#heading')?.textContent==='Welcome back.' && !document.querySelector('#submit').disabled");
await evaluate("document.querySelector('#email').value='qa@example.test';document.querySelector('#password').value='wrong-password';document.querySelector('#login-form').requestSubmit()");
await wait("document.querySelector('#status').textContent.includes('incorrect')");
assert(await evaluate("document.querySelector('#sentinel-stage').classList.contains('failed')"));
await evaluate("document.querySelector('#password').value='QA-test-only-password-123';document.querySelector('#login-form').requestSubmit()");
await wait("document.querySelector('#connection')?.textContent==='Local connected'");
assert.deepEqual(errors,[]);console.log('AUTH_BROWSER_QA_PASS');
}finally{if(ws)ws.close();chrome.kill()}})().catch(e=>{console.error(e);process.exitCode=1});

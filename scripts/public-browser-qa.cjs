const {spawn}=require('node:child_process');const fs=require('node:fs');const os=require('node:os');const path=require('node:path');const assert=require('node:assert/strict');
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'nexusops-browser-'));
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--remote-debugging-port=9341','--user-data-dir='+profile,'--window-size=1440,1000','about:blank'],{stdio:'ignore'});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{let ws;try{
let pages;for(let i=0;i<60;i++){try{pages=await(await fetch('http://127.0.0.1:9341/json/list')).json();break}catch{await sleep(200)}}assert(pages,'Chrome failed to launch');
ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j});let id=0;const pending=new Map(),errors=[];ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){const cb=pending.get(m.id);if(cb){pending.delete(m.id);m.error?cb.reject(Error(JSON.stringify(m.error))):cb.resolve(m.result)}}else if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.text)};
function cdp(method,params={}){return new Promise((resolve,reject)=>{const n=++id;pending.set(n,{resolve,reject});ws.send(JSON.stringify({id:n,method,params}))})}
async function evaluate(expression){const r=await cdp('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.text);return r.result.value}
async function wait(expr){for(let i=0;i<320;i++){if(await evaluate(expr))return;await sleep(125)}throw Error('Timed out: '+expr)}
await cdp('Runtime.enable');await cdp('Page.enable');
const urls=process.argv[2]?[process.argv[2]]:['http://127.0.0.1:8888/'];
for(const url of urls){
 await cdp('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
 await cdp('Page.navigate',{url});
 await wait("document.querySelector('#connection')?.textContent==='Browser ready'");
 await wait("document.querySelector('#hero-metric').textContent==='cartservice_latency-90'");
 assert.equal(await evaluate("document.querySelector('#count').textContent"),'3');
 assert.equal(await evaluate("document.querySelector('#engine-mode').options.length"),1);
 assert(await evaluate("document.body.textContent.includes('Full Qwen / GraphRAG / MCP / A2A stack runs locally')"));
 await evaluate("document.querySelector('#run').click()");
 await wait("!document.querySelector('#run').disabled && document.querySelector('#result-chip').textContent==='SAVED'");
 assert.equal(await evaluate("document.querySelector('#lead').textContent"),'cartservice');
 assert.equal(await evaluate("document.querySelector('#saved').textContent"),'1');
 assert(await evaluate("!document.querySelector('#export').disabled"));
 await evaluate("document.querySelector('#case').value='case-002';document.querySelector('#case').dispatchEvent(new Event('change'))");
 await wait("document.querySelector('#hero-metric').textContent==='adservice_mem'");
 await evaluate("document.querySelector('#run').click()");
 await wait("!document.querySelector('#run').disabled && document.querySelector('#lead').textContent==='adservice'");
 assert.equal(await evaluate("document.querySelector('#saved').textContent"),'2');
 await cdp('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
 await sleep(350);assert(await evaluate("document.documentElement.scrollWidth<=innerWidth+1"));
 assert.deepEqual(errors,[]);
 await cdp('Page.reload');await wait("document.querySelector('#connection')?.textContent==='Browser ready'");
 assert.equal(await evaluate("document.querySelector('#saved').textContent"),'0');
 console.log('PUBLIC_BROWSER_QA_OK',url);
}
}finally{if(ws)ws.close();chrome.kill()}})().catch(e=>{console.error(e);process.exitCode=1});

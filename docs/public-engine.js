/* Public, browser-only median/MAD RCA. No remote inference, identity or private database. */
(function(root){
"use strict";
const finite=v=>typeof v==="number"&&Number.isFinite(v);
const median=values=>{const a=[...values].sort((x,y)=>x-y),i=Math.floor(a.length/2);return a.length%2?a[i]:(a[i-1]+a[i])/2};
function rank(data){
 const time=data.columns.time,cutoff=data.cutoff,ranked=[];
 for(const metric of Object.keys(data.columns).filter(k=>k!=="time").sort()){
  const col=data.columns[metric],a=[],b=[];
  for(let i=0;i<time.length;i++)if(finite(time[i])&&finite(col[i]))(time[i]<cutoff?a:b).push(col[i]);
  if(Math.min(a.length,b.length)<3)continue;
  const center=median(a),after=median(b),scale=Math.max(1.4826*median(a.map(v=>Math.abs(v-center))),Math.abs(center)*.01,1e-9);
  ranked.push({metric,service:metric.split("_")[0],score:Math.min(Math.abs(after-center)/scale,1e6),before_median:center,after_median:after,before_n:a.length,after_n:b.length});
 }
 return ranked.sort((a,b)=>b.score-a.score||(a.metric<b.metric?-1:a.metric>b.metric?1:0));
}
function preview(data){
 const series=rank(data).slice(0,10).map(m=>{
  let points=data.columns.time.flatMap((t,i)=>finite(t)&&finite(data.columns[m.metric][i])?[[t,data.columns[m.metric][i]]]:[]).sort((a,b)=>a[0]-b[0]);
  if(points.length>240){const source=points;points=Array.from({length:240},(_,i)=>source[Math.round(i*(source.length-1)/239)]);}
  return {...m,points};
 });
 return {case_id:data.id,cutoff:data.cutoff,samples:data.columns.time.length,series};
}
const cache=new Map(),records=[];
let manifestPromise;
async function manifest(){
 return manifestPromise??=(async()=>{const r=await fetch("./public-data/manifest.json");if(!r.ok)throw Error("Public benchmark unavailable");return r.json()})();
}
async function getCase(id){
 if(!(await manifest()).cases.includes(id))throw Error("Unknown public case");
 if(!cache.has(id))cache.set(id,(async()=>{const r=await fetch("./public-data/"+id+".json");if(!r.ok)throw Error("Case unavailable");const d=await r.json();if(d.id!==id)throw Error("Case mismatch");return d})());
 return cache.get(id);
}
async function api(path,options={}){
 const u=new URL(path,"https://demo.invalid");
 if(u.pathname==="/api/cases")return (await manifest()).cases;
 if(u.pathname==="/api/telemetry")return preview(await getCase(u.searchParams.get("case_id")));
 if(u.pathname==="/api/incidents")return [...records];
 if(u.pathname==="/api/investigate"&&options.method==="POST"){
  const id=JSON.parse(options.body).case_id,metrics=rank(await getCase(id)).slice(0,10);
  const item={id:crypto.randomUUID(),case_id:id,created:new Date().toISOString(),findings:{mode:"statistical",metrics,status:metrics.some(m=>m.score>0)?"hypothesis":"abstain"}};
  records.unshift(item);records.splice(20);return item;
 }
 throw Error("Available only in the full local edition");
}
const engine={rank,preview,api};
if(typeof module==="object"&&module.exports)module.exports=engine;else root.NexusPublic=engine;
})(globalThis);

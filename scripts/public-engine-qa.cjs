const assert=require('node:assert/strict'),fs=require('node:fs');
const engine=require('../docs/public-engine.js'),refs=JSON.parse(fs.readFileSync(process.argv[2]||'runs/public-reference.json'));
for(const [id,expected] of Object.entries(refs)){
 const data=JSON.parse(fs.readFileSync('docs/public-data/'+id+'.json'));
 const actual=engine.rank(data).slice(0,10);
 assert.equal(actual.length,expected.length);
 for(let i=0;i<expected.length;i++){
  for(const k of ['metric','service','before_n','after_n'])assert.equal(actual[i][k],expected[i][k],id+' '+k);
  for(const k of ['score','before_median','after_median'])assert(Math.abs(actual[i][k]-expected[i][k])<=1e-10*Math.max(1,Math.abs(expected[i][k])),id+' '+k);
 }
 assert.equal(engine.preview(data).series.length,10);
 console.log('PARITY',id,actual[0].metric,actual[0].score);
}
const fixture={id:'case-test',cutoff:3,columns:{time:[0,1,2,3,4,5],db_cpu:[1,1,1,9,9,9],bad:[null,null,null,null,null,null]}};
assert.equal(engine.rank(fixture).length,1);assert.equal(engine.rank(fixture)[0].score,800);
console.log('PUBLIC_ENGINE_QA_OK');

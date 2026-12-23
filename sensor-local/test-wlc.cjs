const assert=require('node:assert/strict')
const nodes={},events={}
const document={
  getElementById:id=>nodes[id]??={classList:{toggle(){}}},
  querySelectorAll:()=>[],querySelector:()=>({})
}
const window={addEventListener:(name,fn)=>events[name]=fn}
let now=0
const api=new Function('document','window','performance','setInterval',
  require('fs').readFileSync(__dirname+'/eye.js','utf8')+
  ';stream={};threshold=.21;previous=0;return {normalize,evaluate,advise}')(document,window,{now:()=>now},()=>{})
for(const [id,v] of Object.entries({lightLimit:100,tempLimit:2,rhLimit:10}))
  document.getElementById(id).valueAsNumber=v
const send=(values=[500,24,50])=>events.environment({detail:values})
for(;now<60000;now+=2000)send()
api.evaluate(now,60000,0,12,18000)
assert.equal(nodes.score.textContent,'0.0')
now=70000
api.evaluate(now,60000,18000,12,15300)
assert.equal(nodes.score.textContent,'60.0')
for(;now<=80000;now+=2000)send()
assert.match(nodes.signal.textContent,/깜빡여/)
for(;now<=92000;now+=2000)send([600,22,60])
assert.match(nodes.signal.textContent,/조도.*온도.*습도/)
for(;now<=104000;now+=2000)send([500,null,50])
assert.match(nodes.signal.textContent,/보류/)
events['environment-off']()
assert.match(nodes.signal.textContent,/보류/)
api.evaluate(now,50000,0,10,15000)
assert.equal(nodes.score.textContent,'—')
assert.equal(api.normalize(35,0,.1,{e:.3,b:10}).total,100)
console.log('WLC checks passed')

const fs=require('node:fs')
const path=require('node:path')
const vision='node_modules/@mediapipe/tasks-vision/'
const files=new Map([
  ['/eye.js','eye.js'],['/vision.mjs',vision+'vision_bundle.mjs'],
  ['/model.task','../Smart_Rest_System/face_landmarker.task']
])
for(const name of fs.readdirSync(path.join(__dirname,vision,'wasm')))
  files.set('/wasm/'+name,vision+'wasm/'+name)
const read=file=>fs.readFileSync(path.resolve(__dirname,file),'utf8')
require('node:http').createServer((req,res)=>{
  const url=req.url.split('?')[0]
  res.setHeader('Cache-Control','no-store')
  res.setHeader('Permissions-Policy','camera=(self), microphone=()')
  if(url==='/'){
    res.setHeader('Content-Type','text/html; charset=utf-8')
    return res.end(read('index.html').replace('환경 모니터 · UNO R3','눈 활동과 환경 · Smart Rest')
      .replace('<section>',read('eye.html')+'<section>').replace('<h1>환경 모니터</h1>','<h2>실내 환경</h2>'))
  }
  if(!files.has(url))return res.writeHead(404).end()
  res.setHeader('Content-Type',url.endsWith('.wasm')?'application/wasm':url.endsWith('.task')?'application/octet-stream':'text/javascript')
  fs.createReadStream(path.resolve(__dirname,files.get(url))).on('error',()=>res.destroy()).pipe(res)
}).listen(8766,'127.0.0.1',()=>console.log('http://127.0.0.1:8766'))

const http = require('node:http')
const path = require('node:path')
const fs = require('node:fs')
http.createServer((req,res)=>{
  if(req.url!=='/') return res.writeHead(404).end()
  res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'})
  res.end(fs.readFileSync(path.join(__dirname,'index.html')))
}).listen(8765,'127.0.0.1',()=>console.log('http://127.0.0.1:8765'))

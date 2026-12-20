const fs = require('node:fs')
const http = require('node:http')
const crypto = require('node:crypto')
const os = require('node:os')
const {toQR} = require('toqr')
const {execFile} = require('node:child_process')
process.chdir(__dirname)
const local = process.argv.includes('--local')
const addresses = Object.values(os.networkInterfaces()).flat().filter(a =>
  a.family === 'IPv4' && /^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/.test(a.address))
if (!local && addresses.length !== 1) throw Error('Conecta una sola red privada de confianza.')
const host = local ? '127.0.0.1' : addresses[0].address
const path = '/' + crypto.randomBytes(16).toString('hex') + '/'
const html = fs.readFileSync('dist/index.html','utf8')
const script = html.match(/src="(\/_expo\/static\/js\/web\/index-[a-f0-9]+\.js)"/)[1]
const js = fs.readFileSync('dist'+script)
const page = html.replace(script,path+'app.js')
let port, url
let progress=0
const own=new Set(Object.values(os.networkInterfaces()).flat().map(a=>a.address))
const server = http.createServer((req,res)=>{
  const isJS = req.url === path+'app.js'
  if(req.headers.host !== host+':'+port || req.method !== 'GET' || (!isJS && req.url !== path)){
    res.writeHead(404).end()
    return
  }
  res.writeHead(200,{'Content-Type':isJS?'text/javascript':'text/html; charset=utf-8',
    'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY',
    'Permissions-Policy':'camera=(), microphone=(), geolocation=()'})
  if(!own.has(req.socket.remoteAddress)){
    res.once('finish',()=>{progress=Math.max(progress,isJS?2:1)})
  }
  res.end(isJS?js:page)
})
// Prefer a predictable non-privileged port. Never evict another local service.
server.once('error',err=>{
  if(err.code!=='EADDRINUSE'||local)throw err
  server.listen(0,host)
})
server.once('listening',()=>{
  port=server.address().port
  url='http://'+host+':'+port+path
  console.log(url)

  const bits=toQR(url), n=Math.sqrt(bits.length)
  const pixels=Array.from(bits,(v,i)=>v?'M'+(i%n)+' '+Math.floor(i/n)+'h1v1h-1z':'').join('')
  const expires=new Date(Date.now()+3600000).toLocaleTimeString('es-CL',{hour:'2-digit',minute:'2-digit'})
  const guide=`<!doctype html><html lang="es"><meta charset="utf-8"><title>SENTRY · Acceso móvil</title>
  <style>
    body{background:#101011;color:#f5f4f2;font:16px/1.5 "Segoe UI",sans-serif;margin:0;display:grid;min-height:100vh;place-items:center}
    main{width:min(88%,660px);padding:30px 0;text-align:center}
    small{letter-spacing:4px;font-weight:600;color:#eaca9c}
    h1{font-weight:500;letter-spacing:-1.4px;font-size:36px;margin:14px 0 0}
    p{color:#c2c1c6;margin:10px auto;max-width:480px}
    svg{display:block;margin:24px auto;border-radius:12px;max-width:100%}
    a{color:#ebce9e;text-underline-offset:4px} output{display:block;color:#eed19f;margin:18px}
    footer{font-size:14px;color:#aaaab2;margin-top:20px}
  </style><main><small>SENTRY</small><h1>Abre la prueba en tu teléfono</h1>
  <p>Conecta el teléfono a la misma Wi-Fi que la PC. Escanea con la cámara y abre el enlace en Safari o Chrome.</p>
  <svg width="330" style="background:white" viewBox="-4 -4 ${n+8} ${n+8}" shape-rendering="crispEdges"><path d="${pixels}"/></svg>
  <output id="state">Esperando otro dispositivo…</output>
  <a href="${url}">Abrir en esta PC</a>
  <footer>Datos ficticios · Acceso local hasta las ${expires} · Puerto ${port}<br>Si no conecta, comprueba que la red permita compartir entre dispositivos.</footer></main>
  <script>
    const out=document.querySelector('output')
    setInterval(async()=>{
      try{
        const value=await (await fetch('/state',{cache:'no-store'})).text()
        out.textContent=['Esperando otro dispositivo…','Otro dispositivo solicitó la página','La PC envió la app a otro dispositivo'][Number(value)]
      }catch{out.textContent='Acceso terminado. Vuelve a abrir Probar-web.cmd.'}
    },2000)
  </script></html>`
  const info=http.createServer((req,res)=>{
    if(req.headers.host!=='127.0.0.1:'+info.address().port)return res.writeHead(404).end()
    if(req.url==='/state')return res.writeHead(200,{'Cache-Control':'no-store'}).end(String(progress))
    res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'}).end(guide)
  }).listen(0,'127.0.0.1',()=>{
    const link='http://127.0.0.1:'+info.address().port
    console.log(link)
    if(!local)execFile('explorer.exe',[link])
  })
  setTimeout(()=>process.exit(),3600000)
})

server.listen(local?0:8080,host)

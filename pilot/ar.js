'use strict'
if(location.hash==='#win32'){
 document.querySelectorAll('a[href="/obra"]').forEach(a=>a.href='/obra#win32')
 document.querySelector('#anchor').hidden=true
}
const historyLink=document.querySelector('#viewHistory')
function syncHistory(){
 const chosen=archiveTower.records.find(r=>r.h===Number(document.querySelector('#cut').value))
 const url=new URL('/obra?panel=avance',location.origin)
 if(chosen)url.searchParams.set('hito',chosen.date)
 if(location.hash==='#win32')url.hash='win32'
 historyLink.href=url
}
document.querySelector('#cut').addEventListener('input',syncHistory)
syncHistory()
const place=document.querySelector('#place')
if(place.relList.supports?.('ar')) document.querySelector('#placement').hidden=false
// The normal viewer never requests camera access or loads the marker reader.
function loadReader(){
 if(window.jsQR)return Promise.resolve()
 return new Promise((resolve,reject)=>{
  const file=document.createElement('script')
  file.src='/jsqr.min.js'
  file.onload=()=>window.jsQR?resolve():reject(new Error('decoder'))
  file.onerror=()=>reject(new Error('decoder'))
  document.head.append(file)
 })
}
const expected='https://sentry-obra-movil.vercel.app/ar.html'
const canvas=document.querySelector('#camera'),ctx=canvas.getContext('2d',{willReadFrequently:true})
const video=document.querySelector('video'),statusLine=document.querySelector('#status'),panel=document.querySelector('#live')
let stream,raf,previous,count=0,generation=0
const norm=v=>Math.hypot(...v)
const dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0)
const diff=(a,b)=>a.map((x,i)=>x-b[i])
function pose(q,w,h){
 const f=Math.max(w,h)*.94
 const [a,b,c,d]=q.map(p=>[(p[0]-w/2)/f,(p[1]-h/2)/f,1])
 const u=diff(b,c),v=diff(d,c),t=diff(diff(a,b),diff(d,c))
 const det=u[0]*v[1]-u[1]*v[0]
 if(Math.abs(det)<.001)return
 const g=(t[0]*v[1]-t[1]*v[0])/det,k=(u[0]*t[1]-u[1]*t[0])/det
 const X=b.map((x,i)=>x*(1+g)-a[i]),Z=d.map((x,i)=>x*(1+k)-a[i])
 const length=(norm(X)+norm(Z))/2
 if(Math.abs(dot(X,Z))/(norm(X)*norm(Z))>.22||Math.abs(norm(X)-norm(Z))>.24*length)return
 const n=X.map((_,i)=>X[(i+1)%3]*Z[(i+2)%3]-X[(i+2)%3]*Z[(i+1)%3])
 if(n[2]<=0)return
 const Y=n.map(x=>-x*length/norm(n))
 const project=([x,y,z])=>{
  const [r,s,depth]=a.map((o,i)=>o+X[i]*(.5+x/235)+Z[i]*(.5+z/235)+Y[i]*y/235)
  return [w/2+f*r/depth,h/2+f*s/depth,-depth]
 }
 if(-project([0,300,0])[2]<.25||Math.abs(Y[2])/length>.992)return
 return project
}
function reset(text){previous=null;count=0;statusLine.textContent=text}
function track(q,w,h){
 if(!q||q.data!==expected)return reset(q?'Usa el QR de Gran Torre Santiago':'Encuadra el QR completo')
 const corners=['topLeftCorner','topRightCorner','bottomRightCorner','bottomLeftCorner'].map(k=>[q.location[k].x,q.location[k].y])
 const sides=corners.map((a,i)=>norm(diff(a,corners[(i+1)%4])))
 if(Math.min(...sides)<52||Math.max(...sides)>Math.min(w,h)*.78)return reset('Ajusta la distancia al QR')
 const moved=previous&&corners.some((p,i)=>norm(diff(p,previous[i]))>Math.max(...sides)*.23)
 if(moved)reset('Mantén la cámara estable')
 previous=previous?corners.map((p,i)=>p.map((x,j)=>x*.72+previous[i][j]*.28)):corners
 const project=pose(previous,w,h)
 if(!project)return reset('Muévete un poco hacia arriba o a un lado de la pantalla')
 if(++count<3){statusLine.textContent='Estabilizando…';return}
 const top=project([0,300,0])
 if(top[1]<5||top[1]>h-5||top[0]<5||top[0]>w-5)return reset('Aléjate para ver la torre completa')
 window.paintTower(ctx,project,300,0,true)
 statusLine.textContent='Gran Torre Santiago · Maqueta AR'
}
function frame(){
 if(!stream)return
 if(video.readyState>=2&&video.videoWidth){
  const scale=Math.min(1,900/Math.max(video.videoWidth,video.videoHeight))
  const w=Math.round(video.videoWidth*scale),h=Math.round(video.videoHeight*scale)
  if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;reset('Buscando…')}
  ctx.drawImage(video,0,0,w,h)
  try{track(jsQR(ctx.getImageData(0,0,w,h).data,w,h,{inversionAttempts:'dontInvert'}),w,h)}
  catch{reset('No se pudo leer la imagen')}
 }else{ctx.clearRect(0,0,canvas.width,canvas.height);reset('Esperando cámara')}
 raf=requestAnimationFrame(frame)
}
function stop(){
 generation++;cancelAnimationFrame(raf)
 if(stream)stream.getTracks().forEach(t=>t.stop())
 stream=null;video.srcObject=null;panel.hidden=true;reset('Encuadra el QR completo')
 ctx.clearRect(0,0,canvas.width,canvas.height)
}
document.querySelector('#close').onclick=stop
window.addEventListener('pagehide',stop)
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()})
document.querySelector('#start').onclick=async function(){
 const msg=document.querySelector('#msg')
 this.disabled=true;msg.textContent='Permite el acceso a la cámara para ver la torre.'
 const request=++generation
 try{
  const [result]=await Promise.all([
   navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}},audio:false}).then(s=>{
    if(request!==generation)s.getTracks().forEach(t=>t.stop())
    else stream=s
    return s
   }),
   loadReader()
  ])
  if(generation!==request){result.getTracks().forEach(t=>t.stop());return}
  video.srcObject=result;stream.getVideoTracks()[0].onended=stop
  await video.play()
  if(generation===request){msg.textContent='';reset('Apunta al código de la PC');panel.hidden=false;frame()}
 }catch(error){
  if(generation!==request)return
  stop()
  msg.textContent=error.message==='decoder'?'No se pudo cargar el lector. Comprueba tu conexión y reintenta.':error.name==='NotAllowedError'?'Permite la cámara en los ajustes de este sitio en Safari o Chrome y vuelve a intentarlo.':'No se pudo abrir la cámara. Cierra otras apps que la estén usando y vuelve a intentarlo en Safari o Chrome.'
 }
 finally{this.disabled=false}
}

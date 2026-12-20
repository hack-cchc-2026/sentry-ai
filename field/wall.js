// Orthographic projection of metric 3D vertices. Camera pixels never enter this path.
const wallPanel=document.getElementById('wallPanel')
const wallEl=id=>document.getElementById(id)
let wallData=null, wallTicket=0
const signed=n=>(n>0?'+':'')+n.toFixed(1)
function drawWall(){
 const m=wallData?.measurement
 if(!m)return
 const canvas=wallEl('wallCanvas')
 const ctx=canvas.getContext('2d')
 ctx.setTransform(2,0,0,2,0,0)
 ctx.clearRect(0,0,340,322)
 const theta=Number(wallEl('orbit').value)*Math.PI/180
 const top=wallEl('planView').checked
 const tilt=top?Math.PI/2:0.42
 function project([x,y,z]){
   const u=x*Math.cos(theta)+(y-1500)*Math.sin(theta)
   const depth=-x*Math.sin(theta)+(y-1500)*Math.cos(theta)
   return [170+.077*u,128-.077*((z-1300)*Math.cos(tilt)+depth*Math.sin(tilt))]
 }
 function line(points,color,width=1,dashes=[]){
   ctx.beginPath()
   points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y))
   ctx.strokeStyle=color
   ctx.lineWidth=width
   ctx.setLineDash(dashes)
   ctx.stroke()
   ctx.setLineDash([])
 }
 for(let i=-1500;i<=1500;i+=500){
   line([project([i,0,0]),project([i,3000,0])],'#33505f')
   line([project([-1500,i+1500,0]),project([1500,i+1500,0])],'#33505f')
 }
 const A=m.approved.map(project),B=m.observed.map(project)
 function surface(points,edge,fill,dashes){
   line([...points,points[0]],edge,top?3:2,dashes)
   ctx.fillStyle=fill
   ctx.fill()
 }
 surface(B,'#ffbd70','#ff9b5670',[])
 surface(A,'#63ffdc','#21eac446',[7,4])
 const i=m.worst
 const start=m.observed[i].map((v,k)=>v-m.corner_mm[i]*m.normal[k])
 line([project(start),B[i]],'#ffffff',3)
 ctx.font='bold 14px system-ui'
 ctx.fillStyle='#fff'
 ctx.textAlign='center'
 for(const j of [0,1]){
   const [x,y]=A[j]
   ctx.fillText(j?'B':'A',x,Math.min(y+16,250))
 }
 // Magnified, fixed reference cross-section, never exaggerate the two planes.
 const offset=m.corner_mm[i]
 const end=170+offset*1.6
 ctx.fillStyle='#0a1a25'
 ctx.fillRect(0,256,340,66)
 ctx.fillStyle='#fff'
 ctx.fillText('Detalle '+([0,3].includes(i)?'A':'B')+' · '+signed(offset)+' mm',170,275)
 line([[170,282],[170,313]],'#63ffdc',3,[4,3])
 if(offset!==0){
   line([[end,282],[end,313]],'#ffbd70',3)
   const back=end-Math.sign(offset)*Math.min(8,Math.abs(offset))
   line([[170,297],[end,297]],'#fff',2)
   line([[back,291],[end,297],[back,303]],'#fff',2)
 }
 ctx.fillStyle='#b7d6e5'
 ctx.fillText('−X',26,302)
 ctx.fillText('+X',314,302)
}
function clearWall(reason){
 wallTicket++
 wallData=null
 wallEl('wallView').hidden=true
 wallEl('wallSubmit').hidden=true
 wallEl('wallResult').textContent=reason
}
function syncWall(s){
 const scan=document.querySelector('[data-panel="wallPanel"]')
 scan.disabled=s.site!=='norte'||s.manager!=='luz'
 wallPanel.hidden=panel!=='wallPanel'||scan.disabled
 if(wallData && wallData.revision!==s.current)clearWall('Cambió la revisión. Repetir comparación.')
}
async function compareWall(){
 wallEl('cameraPanel').open=false
 stopCamera()
 clearWall('Comprobando referencias…')
 const ticket=wallTicket
 try{
   const response=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json'},
     body:JSON.stringify({action:'wall',case:wallEl('sample').value})})
   const r=await response.json()
   if(ticket!==wallTicket)return
   if(!response.ok||r.current!==current) throw Error(r.error||'Verificar la revisión vigente.')
   wallData=r.wall
   const m=wallData.measurement
   wallEl('wallResult').textContent=(m?'':'No calculable · ')+wallData.reason
   if(!m)return
   wallEl('wallView').hidden=false
   wallEl('wallSubmit').hidden=!wallData.review
   wallEl('wallValues').textContent='A '+signed(m.corner_mm[0])+' mm · B '+signed(m.corner_mm[1])+
     ' mm · Centro '+signed(m.midpoint_mm)+' mm · Giro '+signed(m.yaw_deg)+'°'
   wallEl('wallQuality').textContent='Plano '+r.current+' · Margen de prueba ±'+m.tolerance_mm+
     ' mm · Incertidumbre ±'+m.uncertainty_mm+' mm · Residual '+m.residual_mm+
     ' mm · Cobertura '+Math.round(m.coverage*100)+' %'
   drawWall()
 }catch(e){if(ticket===wallTicket)clearWall(e.message)}
}
wallEl('measure').onclick=compareWall
wallEl('sample').onchange=()=>clearWall('Selecciona Comparar para evaluar la muestra.')
wallEl('orbit').oninput=drawWall
wallEl('planView').onchange=drawWall
wallEl('wallSubmit').onclick=()=>{
 if(!wallData?.review)return
 send('wall_review',{case:wallEl('sample').value,revision:wallData.revision})
}

// Local, consent-driven acquisition. Independent of the measurement fixture.
let media=null,localUrl=null,cameraTicket=0
const video=wallEl('cameraPreview')
const photo=wallEl('localPhoto')
const cameraState=wallEl('cameraState')
function stopCamera(){
 cameraTicket++
 media?.getTracks().forEach(track=>track.stop())
 media=null
 video.srcObject=null
 video.hidden=true
 wallEl('snap').hidden=true
 wallEl('stopCamera').hidden=true
 if(localUrl)URL.revokeObjectURL(localUrl)
 localUrl=null
 photo.removeAttribute('src')
 photo.hidden=true
 wallEl('localFile').value=''
 cameraState.textContent='Sin imagen · No se ha medido el muro.'
}
function preview(blob){
 stopCamera()
 localUrl=URL.createObjectURL(blob)
 photo.src=localUrl
 photo.hidden=false
 wallEl('stopCamera').hidden=false
 cameraState.textContent='Solo vista local · Sin escala validada. No calculable.'
}
wallEl('startCamera').onclick=async()=>{
 stopCamera()
 const ticket=cameraTicket
 if(!window.isSecureContext||!navigator.mediaDevices?.getUserMedia){
   cameraState.textContent='Cámara no disponible. Elige una imagen local.'
   return
 }
 try{
   const stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}},audio:false})
   if(ticket!==cameraTicket){stream.getTracks().forEach(t=>t.stop());return}
   media=stream
   video.srcObject=stream
   video.hidden=false
   wallEl('stopCamera').hidden=false
   await video.play()
   if(ticket!==cameraTicket)return
   wallEl('snap').hidden=false
   cameraState.textContent='Cámara local · Comprueba el encuadre. Sin medición.'
 }catch{
   if(ticket!==cameraTicket)return
   stopCamera()
   cameraState.textContent='Cámara no disponible o permiso denegado. Elige una imagen local.'
 }
}
wallEl('snap').onclick=()=>{
 if(!media||!video.videoWidth)return
 const scratch=document.createElement('canvas')
 scratch.width=video.videoWidth
 scratch.height=video.videoHeight
 scratch.getContext('2d').drawImage(video,0,0)
 const ticket=cameraTicket
 scratch.toBlob(blob=>{if(blob&&ticket===cameraTicket)preview(blob)},'image/png')
}
wallEl('localFile').onchange=e=>{
 const file=e.target.files[0]
 if(!file)return
 if(!['image/png','image/jpeg','image/webp'].includes(file.type)||file.size>12000000){
   stopCamera()
   cameraState.textContent='Elige JPG, PNG o WebP hasta 12 MB.'
   return
 }
 preview(file)
}
photo.onerror=()=>{if(localUrl){stopCamera();cameraState.textContent='No se pudo abrir la imagen.'}}
wallEl('stopCamera').onclick=stopCamera
window.addEventListener('pagehide',stopCamera)
document.addEventListener('visibilitychange',()=>{if(document.hidden)stopCamera()})
wallEl('cameraPanel').ontoggle=e=>{if(!e.target.open)stopCamera();else clearWall('La imagen local no genera mediciones.')}

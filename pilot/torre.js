(()=>{
const canvas=document.querySelector('#tower'),range=document.querySelector('#cut')
const {height:H,roof,outline,palette}=costanera
const start=-.53,pitch=.23
let angle=start,tilt=pitch,zoom=1,drag
let cached,quick
function mesh(cut,fast){
 if(fast)return quick??=costanera.build(H,true)
 if(cached?.cut!==cut)cached={cut,faces:costanera.build(cut)}
 return cached.faces
}
window.paintTower=function(ctx,project,cut,angle,fast){
 const faces=[]
 const poly=(points,fill,line,width=.5)=>{
  ctx.beginPath()
  for(const [x,y] of points)ctx.lineTo(x,y)
  ctx.closePath()
  ctx.fillStyle=fill;ctx.fill()
  if(line){ctx.lineWidth=width;ctx.strokeStyle=line;ctx.stroke()}
 }
 for(const face of mesh(cut,fast)){
  const p=face.points.map(project)
  if(face.side!==-1&&face.points[0][1]<roof){
   const [a,b,c]=p
   if((b[0]-a[0])*(c[1]-a[1])>=(b[1]-a[1])*(c[0]-a[0]))continue
  }
  const depth=p.reduce((sum,x)=>sum+x[2],0)/p.length
  faces.push({p,face,depth})
 }
 faces.sort((a,b)=>a.depth-b.depth)
 for(const {p,face} of faces){
  const {side,mat,t,band}=face
  if(side===-1&&face.points[0][1]===0)continue
  const glass=mat==='Glass'||mat==='Shade'||mat==='Lobby'
  if(!glass){
   const color='#'+palette[mat]
   poly(p,color,mat==='Louver'?null:color,fast?.22:.33)
   continue
  }
  // The two halves of each folded face reflect different parts of the sky.
  const normal=side*Math.PI/2-angle+.105*Math.sign(t)
  const key=(1+Math.cos(normal+.44))/2
  const sun=Math.pow(Math.max(0,Math.cos(normal-.45)),30)
  const v=face.points[0][1]/H
  const light=mat==='Lobby'?18:mat==='Shade'?24:17+key*23+v*17+sun*19+Math.cos(band*7.9)*1.65
  const tone=l=>'hsl('+(202-key*6)+' 32% '+l+'%)'
  let fill=tone(light)
  if(!fast&&mat==='Glass'){
   const g=ctx.createLinearGradient(p[0][0],p[0][1],p[1][0],p[1][1])
   g.addColorStop(0,tone(light-5))
   g.addColorStop(.67,tone(light+4))
   g.addColorStop(1,tone(light))
   fill=g
  }
  poly(p,fill,tone(light-5),.4)
  if(fast)continue
  const mix=(a,b,f)=>[a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f]
  ctx.beginPath()
  for(let i=1;i<14;i++){
   ctx.moveTo(...mix(p[0],p[1],i/14))
   ctx.lineTo(...mix(p[3],p[2],i/14))
  }
  ctx.lineWidth=.45;ctx.strokeStyle='#10232e99';ctx.stroke()
  ctx.beginPath();ctx.moveTo(p[3][0],p[3][1]);ctx.lineTo(p[2][0],p[2][1])
  ctx.strokeStyle='#daf2ff9c';ctx.stroke()
 }
 if(cut<=roof){
  const ring=r=>outline(cut).map(([x,y,z])=>project([r*x,y,r*z]))
  poly(ring(1),'#d5b374','#ffe7ae',1.3)
  poly(ring(.94),'#495660','#26323b')
  const core=r=>[[-1,-1],[1,-1],[1,1],[-1,1]].map(([x,z])=>project([x*13.4*r,cut,z*12.3*r]))
  poly(core(1),'#b7ac97','#efe8cc')
  poly(core(.84),'#23272c','#56575a')
 }
}
if(!canvas)return

function render(canvas,cut,angle,tilt,zoom,guide){
 const w=canvas.clientWidth,h=canvas.clientHeight,d=Math.min(devicePixelRatio,2)
 const ctx=canvas.getContext('2d')
 if(!w||!h)return
 canvas.width=w*d;canvas.height=h*d;ctx.scale(d,d)
 const s=Math.min(w/157,h/349)*zoom,ca=Math.cos(angle),sa=Math.sin(angle),ct=Math.cos(tilt),st=Math.sin(tilt)
 function project([x,y,z]){
  const u=x*ca-z*sa,v=x*sa+z*ca
  return [w/2+s*u,h/2+s*((H/2-y)*ct+v*st),v*ct+(y-H/2)*st]
 }
 function poly(points,fill,line,width=.5){
  ctx.beginPath()
  points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y))
  if(points.length>2)ctx.closePath()
  if(fill){ctx.fillStyle=fill;ctx.fill()}
  if(line){ctx.lineWidth=width;ctx.strokeStyle=line;ctx.stroke()}
 }
 for(let i=-165;i<=165;i+=8){
  const c=(i+165)%32?'#292d31':'#373c41'
  poly([project([i,0,-135]),project([i,0,135])],null,c)
  poly([project([-168,0,i]),project([168,0,i])],null,c)
 }
 poly(outline(0).map(project),'#080a0a','#af9771',1)
 if(guide && cut<H){
  ctx.save()
  ctx.setLineDash([3,4])
  const rim=outline(H)
  poly(rim.map(project),null,'#8c989e')
  outline(cut).forEach((p,i)=>poly([project(p),project(rim[i])],null,'#688090aa'))
  ctx.restore()
 }
 window.paintTower(ctx,project,cut,angle,false)
 ctx.font='11px system-ui'
 if(guide){
  const from=project([0,cut,0])[1],edge=w/2+39*s
  if(edge<w-58){
   poly([[edge,from],[w-54,from]],null,'#bea475')
   ctx.fillStyle='#f3d5a3'
   ctx.fillText(cut+' m',w-49,from+4)
  }
 }
 for(const y of [0,100,200,300]){
  const [x,v]=project([0,y,0])
  ctx.fillStyle='#c5c7cb';ctx.fillText(String(y).replace('.',',')+' m',12,v+4)
  if(w/2-39*s>70)poly([[64,v],[w/2-39*s,v]],null,'#606369')
 }
}
window.renderReport=(canvas,height)=>render(canvas,height,start,pitch,1,true)
function draw(){
 const cut=Number(range.value)
 render(canvas,cut,angle,tilt,zoom,false)
 document.querySelector('#height').textContent=cut.toLocaleString('es-CL')+' m'
}
const zoomButton=document.querySelector('#zoom')
function setZoom(value){
 zoom=value
 zoomButton.setAttribute('aria-pressed',String(zoom!==1))
}
let requested
function scheduleDraw(){
 if(requested)return
 requested=requestAnimationFrame(()=>{requested=null;draw()})
}
range.oninput=scheduleDraw
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY,angle,tilt]}
canvas.onpointermove=e=>{if(!drag)return;angle=drag[2]+(e.clientX-drag[0])*.012;tilt=Math.max(.06,Math.min(1.45,drag[3]+(e.clientY-drag[1])*.008));scheduleDraw()}
canvas.onlostpointercapture=()=>drag=null
document.querySelector('#reset').onclick=()=>{angle=start;tilt=pitch;setZoom(1);range.value=H;range.dispatchEvent(new Event('input'))}
document.querySelector('#orbit').onclick=()=>{angle+=Math.PI/4;draw()}
zoomButton.onclick=()=>{setZoom(zoom===1?1.55:1);draw()}
new ResizeObserver(scheduleDraw).observe(canvas)
})()

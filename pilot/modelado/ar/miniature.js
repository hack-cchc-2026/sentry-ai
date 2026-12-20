'use strict'
// Offline build entry. Use the editor's exact proposal, camera-independent
// city buffers and glass shader, then adapt the scene to a finite tabletop.
const T=THREE, atlas=document.createElement('canvas'),size=2048
atlas.width=atlas.height=size
const ink=atlas.getContext('2d')
const parts={},scale=1400,ground=13
const to64=a=>{
 let s=''
 const b=new Uint8Array(a.buffer)
 for(let i=0;i<b.length;i+=16384)s+=String.fromCharCode(...b.subarray(i,i+16384))
 return btoa(s)
}
function layer(name,metal,rough){
 const values=[]
 parts[name]={metal,rough,values}
 return (p,uv)=>values.push(p[0]/scale,(p[1]+ground)/scale,p[2]/scale,uv[0]/size,1-uv[1]/size)
}
const chip=new Map()
function color(hex){
 if(!chip.has(hex)){
  const n=chip.size,x=1600+(n%26)*16,y=1424+Math.floor(n/26)*16
  if(y>2032)throw Error('Palette full')
  ink.fillStyle='#'+hex; ink.fillRect(x,y,16,16)
  chip.set(hex,[x+8,y+8])
 }
 return chip.get(hex)
}
const tint=(rgb,f=1)=>rgb.map(c=>Math.min(255,Math.max(0,Math.round(255*f*c))).toString(16).padStart(2,'0')).join('')
function bakeGlass({renderer,mesh,uniforms}){
 // Four orthographic captures of the actual editor glass shader. The sky
 // and reflected neighbourhood are baked, not a dome around the viewer.
 const scene=new T.Scene(),replica=new T.Mesh(mesh.geometry,mesh.material)
 replica.frustumCulled=false
 scene.add(replica)
 const cam=new T.OrthographicCamera(-29,29,301,-1,1,1400)
 const oldSize=renderer.getSize(new T.Vector2()),ratio=renderer.getPixelRatio()
 const oldMode=uniforms.perspective.value
 renderer.setPixelRatio(1)
 renderer.setSize(392,2048,false)
 uniforms.perspective.value=true
 ink.fillStyle='#36546a';ink.fillRect(0,0,size,size)
 for(let j=0;j<4;j++){
  const a=j*Math.PI/2
  cam.position.set(Math.sin(a)*510,0,Math.cos(a)*510)
  cam.lookAt(0,0,0)
  // The projection is parallel. Move the shading eye to mid-height only.
  cam.position.y=150;cam.top=151;cam.bottom=-151;cam.updateProjectionMatrix()
  renderer.render(scene,cam)
  ink.drawImage(renderer.domElement,j*392,0)
 }
 renderer.setPixelRatio(ratio);renderer.setSize(oldSize.x,oldSize.y,false)
 uniforms.perspective.value=oldMode
}
function tower(){
 const glass=layer('Torre_Vidrio',.36,.19),frame=layer('Torre_Corona_y_perfiles',.46,.3)
 const coords=Model.vertices(Model.original)
 for(const {ids,face} of Model.triangles){
  const s=face.side,mat=face.mat
  for(const id of ids){
   const p=Array.from(coords.subarray(3*id,3*id+3)),[x,y,z]=p
   if(face.uv&&s>=0&&['Glass','Slab','Shade','Lobby','Louver'].includes(mat)){
    const u=[x,-z,-x,z][s]
    glass(p,[(s+(u+29)/58)*392,(301-y)*size/302])
   }else frame(p,color(SantiagoTower.palette[mat]))
  }
 }
}
// Every facade chart has a gutter. Keep windows legible at phone distances
// without exporting thousands of individual panes or a custom shader.
function windows(){
 const schemes=[['b6aca0','52636e'],['346679','6490a5'],['b6afa3','446070'],['4e6f83','79a5ae']]
 schemes.forEach(([wall,pane],k)=>{
  const y=8+k*352
  ink.fillStyle='#'+wall;ink.fillRect(1582,y,454,340)
  for(let row=0;row<16;row++)for(let col=0;col<16;col++){
   const x=1588+col*27,w=y+6+row*20
   ink.fillStyle='#'+pane;ink.globalAlpha=.75+.24*Math.sin(row*76+col*39)
   if(k===0)ink.fillRect(x+5,w+5,17,11)
   else if(k===2)ink.fillRect(x,w+4,26,11)
   else ink.fillRect(x,w,26,18)
   ink.globalAlpha=1
   ink.fillStyle='#ffffff45';ink.fillRect(x,w,27,1)
  }
 })
}
function cityBlocks({city,land}){
 const geo=city.mesh.geometry,{position,kind,paint,uv}=geo.attributes,idx=geo.index.array
 const blocks=layer('Santiago_y_centro_comercial',.10,.65),facade=layer('Fachadas',.14,.5)
 const river=layer('Mapocho',.25,.23),street=layer('Calles_y_plaza',.03,.83),trees=layer('Arbolado',0,.96)
 const angle=land.group.rotation.y,c=Math.cos(angle),s=Math.sin(angle)
 function placed(x,h,z){
  const r=Math.hypot(x,z)
  const f=r<=250?1:(250+140*(1-Math.exp(-(r-250)/650)))/r
  return [f*(x*c+z*s),h>0?h*f:Math.max(-.8,h),f*(z*c-x*s)]
 }
 // The desktop tree generator emits one 20-triangle icosahedron per
 // cluster. Merge the overlapping leaf clusters of each near tree.
 let skipLeaves=0
 for(let j=0;j<idx.length;j+=3){
  const k=idx[j],m=kind.getX(k)
  if(m===9)continue // The infinite ground is replaced by the plinth.
  if(m===7){
   if(kind.getX(idx[j+59])!==7)throw Error('Tree topology changed')
   j+=57
   if(skipLeaves){skipLeaves--;continue}
   const bounds=new T.Box3()
   for(let n=0;n<60;n++)bounds.expandByPoint(new T.Vector3().fromBufferAttribute(position,k+n))
   const {x,y,z}=bounds.getCenter(new T.Vector3())
   const close=Math.hypot(x,z)<365
   skipLeaves=close?5:0
   const a=bounds.getSize(new T.Vector3()).x*(close?.85:.65)
   const hi=placed(x,y+a,z),lo=placed(x,Math.max(0,y-a),z)
   const ring=[placed(x+a,y,z),placed(x,y,z+a),placed(x-a,y,z),placed(x,y,z-a)]
   const uv=color(tint([paint.getX(k),paint.getY(k),paint.getZ(k)]))
   for(let i=0;i<4;i++){
    const p=ring[i],q=ring[(i+1)%4]
    for(const pt of [hi,q,p,lo,p,q])trees(pt,uv)
   }
   continue
  }
  const ids=[k,idx[j+1],idx[j+2]]
  const v=ids.map(i=>placed(position.getX(i),position.getY(i),position.getZ(i)))
  const col=[paint.getX(k),paint.getY(k),paint.getZ(k)]
  const r=Math.hypot(v[0][0],v[0][2])
  const flat=color(tint(col))
  const destination=m===5?river:m===4||m===10?street:blocks
  const chart=m===1?0:m===2?1:m===3?2:m===6?3:-1
  const uSpan=Math.max(...ids.map(i=>uv.getX(i)))
  const vSpan=Math.max(...ids.map(i=>uv.getY(i)))
  for(let t=0;t<3;t++){
   const id=ids[t]
   if(chart>=0&&r<341&&uSpan>1&&vSpan>0){
    const u=uv.getX(id)/uSpan,vv=uv.getY(id)/vSpan
    const nx=Math.min(16,Math.max(1,Math.round(uSpan/2.6)))
    const ny=Math.min(16,Math.max(1,Math.round(vSpan)))
    facade(v[t],[1588+nx*27*u,14+chart*352+ny*20*(1-vv)])
   }else destination(v[t],flat)
  }
 }
}
function ringPoint(r,h,i,count){
 const angle=i*2*Math.PI/count+.55
 return [r*Math.sin(angle),h,r*Math.cos(angle)]
}
function relief(){
 const terrain=layer('Andes',.01,.96),N=224
 const {samples,radii,step}=reliefData,bytes=atob(reliefData.data)
 const rings=[]
 // Retain the full angular sweep and the sampled terrain profile. Compress
 // range and elevation separately so the skyline fits behind the tower.
 for(let i=0;i<radii.length;i+=2){
  const ring=[]
  const r=392+90*i/(radii.length-2)
  for(let j=0;j<N;j++){
   const h=bytes.charCodeAt(i*samples+j*samples/N)*step
   const y=Math.min(86,Math.max(0,h-45)/radii[i]*495)*Math.min(1,i/7)
   ring.push([...ringPoint(r,y-.78,j,N),h])
  }
  rings.push(ring)
 }
 const face=(a,b,c)=>{
  const h=(a[3]+b[3]+c[3])/3
  const uv=color(h>2850?'e7edf1':h>2300?'b1c3cd':h>1550?'818d9a':h>980?'697583':h>350?'687771':'667864')
  for(const p of [a,b,c])terrain(p,uv)
 }
 for(let i=1;i<rings.length;i++)for(let j=0;j<N;j++){
  const k=(j+1)%N,l=rings[i-1],r=rings[i]
  face(r[j],r[k],l[j]);face(l[j],r[k],l[k])
  if(i===rings.length-1){
   const a=ringPoint(482,-.9,j,N),b=ringPoint(482,-.9,k,N)
   face(r[k],r[j],[...a,0]);face(r[k],[...a,0],[...b,0])
  }
 }
}
function stand(){
 const board=layer('Base',.28,.56),N=128
 const sections=[[0,-.85,'aaa699'],[393,-.85,'687860'],[482,-.85,'222930'],
  [488,-.85,'dbb676'],[489,-2,'222930'],[489,-6,'d5ac70'],[489,-7.35,'20262b'],
  [489,-11,'151a20'],[486,-ground,'1b2027'],[0,-ground,'1b2027']]
 for(let i=1;i<sections.length;i++){
  const [r,h,t]=sections[i-1],[rr,hh]=sections[i],uv=color(t)
  for(let j=0;j<N;j++){
   const a=ringPoint(r,h,j,N),b=ringPoint(r,h,j+1,N)
   const c=ringPoint(rr,hh,j,N),d=ringPoint(rr,hh,j+1,N)
   for(const p of [c,d,a,a,d,b])board(p,uv)
  }
 }
}
function prepare(args){
 bakeGlass(args);windows();tower();cityBlocks(args);relief();stand()
 for(const part of Object.values(parts)){
  part.buffer=to64(new Float32Array(part.values))
  delete part.values
 }
 window.tabletop={parts,atlas:atlas.toDataURL('image/png').split(',')[1]}
}
const view=towerStudio(document.getElementById('surface'),()=>{},prepare)
view.change(Model.original)
view.fit()

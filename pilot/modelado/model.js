'use strict'
// Y up, metres. The public tower mesh and its immutable provenance stay separate
// from the two editable envelopes. Visual bands never stand for surveyed floors.
const Model = (() => {
 const original=Object.freeze({height:300,width:51.9,depth:51.9,crown:32,twist:0,taper:0,finish:'hielo'})
 const controls={
  height:['Altura total','m',100,420,0.5],
  width:['Ancho','m',25,120,0.1],
  depth:['Fondo','m',25,120,0.1],
  crown:['Corona','m',4,70,0.5],
  taper:['Ensanche superior','%',-30,45,1],
  twist:['Torsión','°',-90,90,1]
 }
 const finishes={hielo:['Hielo','#85b3ca'],plata:['Plata','#bbbfbd'],bronce:['Bronce','#c08d65'],grafito:['Grafito','#647387']}
 const fresh=()=>({schema:'sentry-tower-1',unit:'m',reference:'gran-torre-santiago-1',active:'A',A:{...original},B:{...original}})
 function parse(text){
  const doc=JSON.parse(text),safe=fresh()
  for(const key of ['schema','unit','reference'])if(doc?.[key]!==safe[key])throw Error('Archivo de otro formato o edificio.')
  if(!['A','B'].includes(doc.active))throw Error('Propuesta desconocida.')
  safe.active=doc.active
  for(const id of ['A','B']){
   const p=doc[id]
   if(!p||typeof p.finish!=='string'||!Object.hasOwn(finishes,p.finish))throw Error('Acabado desconocido.')
   for(const [key,[label,,lo,hi,step]] of Object.entries(controls)){
    const n=p[key]
    if(!Number.isFinite(n)||n<lo||n>hi||Math.abs(n/step-Math.round(n/step))>1e-6)throw Error(label+' fuera de rango en '+id+'.')
    safe[id][key]=n
   }
   safe[id].finish=p.finish
  }
  return safe
 }
 // Generate the topology once. Vertices shared by adjacent faces are
 // transformed together so their boundaries remain coincident during edits.
 const points=[],index=new Map(),triangles=[],faces=[]
 function register(point){
  const key=point.join('|')
  if(!index.has(key)){index.set(key,points.length);points.push(point)}
  return index.get(key)
 }
 for(const f of SantiagoTower.build()){
  const ids=f.points.map(register)
  const face={uv:f.uv,mat:f.mat,band:f.band,side:f.side,t:f.t,ids}
  faces.push(face)
  for(let i=1;i<ids.length-1;i++)triangles.push({face,ids:[ids[0],ids[i],ids[i+1]],corners:[0,i,i+1]})
 }
 const raw=Float32Array.from(points.flat())
 const ratio=costanera.roof/costanera.height
 function transform(x,y,z,p){
  const v=y/costanera.height
  const Y=v<=ratio?(p.height-p.crown)*v/ratio:p.height-p.crown*(1-v)/(1-ratio)
  const scale=(1+p.taper*.01*v)/original.width
  const a=p.twist*Math.PI/180*v, c=Math.cos(a),s=Math.sin(a)
  const X=x*scale*p.width,Z=z*scale*p.depth
  return [X*c+Z*s,Y,Z*c-X*s]
 }
 function ring(p,level){
  return SantiagoTower.outline(level).map(([x,y,z])=>transform(x,y,z,p))
 }
 function vertices(p,out=new Float32Array(raw.length)){
  for(let i=0;i<raw.length;i+=3)out.set(transform(raw[i],raw[i+1],raw[i+2],p),i)
  return out
 }
 // A standard binary glTF, in metres, with no external files or private data.
 function glb(p){
  const data=vertices(p),groups=new Map(),parts=[],accessors=[],views=[],materials=[],primitives=[]
  let size=0
  function append(arr,type,componentType){
   const view=views.push({buffer:0,byteOffset:size,byteLength:arr.byteLength})-1
   size+=arr.byteLength
   parts.push(new Uint8Array(arr.buffer,arr.byteOffset,arr.byteLength))
   return accessors.push({bufferView:view,componentType,count:type==='VEC3'?arr.length/3:arr.length,type})-1
  }
  const POSITION=append(data,'VEC3',5126)
  const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity]
  data.forEach((n,i)=>{const k=i%3;lo[k]=Math.min(lo[k],n);hi[k]=Math.max(hi[k],n)})
  Object.assign(accessors[POSITION],{min:lo,max:hi})
  for(const tri of triangles){
   const key=tri.face.mat
   if(!groups.has(key))groups.set(key,[])
   groups.get(key).push(...tri.ids)
  }
  for(const [name,indices] of groups){
   const color=name==='Glass'?finishes[p.finish][1].slice(1):costanera.palette[name]
   const rgb=color.match(/../g).map(x=>Math.pow(parseInt(x,16)/255,2.2))
   const material=materials.push({name,doubleSided:true,pbrMetallicRoughness:{baseColorFactor:[...rgb,1],metallicFactor:.32,roughnessFactor:.4}})-1
   primitives.push({attributes:{POSITION},indices:append(new Uint32Array(indices),'SCALAR',5125),mode:4,material})
  }
  const doc={asset:{version:'2.0',generator:'SENTRY · Estudio volumétrico'},scene:0,scenes:[{nodes:[0]}],
    nodes:[{mesh:0,name:'Propuesta conceptual · Gran Torre Santiago'}],meshes:[{primitives}],
    materials,accessors,bufferViews:views,buffers:[{byteLength:size}]}
  const json=new TextEncoder().encode(JSON.stringify(doc)),padded=(json.length+3)&~3
  const result=new Uint8Array(28+padded+size),header=new DataView(result.buffer)
  function word(i,n){header.setUint32(i,n,true)}
  word(0,0x46546c67);word(4,2);word(8,result.length);word(12,padded);word(16,0x4e4f534a)
  result.fill(32,20,20+padded);result.set(json,20)
  word(20+padded,size);word(24+padded,0x004e4942)
  let cursor=28+padded
  for(const part of parts){result.set(part,cursor);cursor+=part.length}
  return result
 }
 return {controls,finishes,original,fresh,parse,faces,triangles,raw,ring,vertices,glb}
})()

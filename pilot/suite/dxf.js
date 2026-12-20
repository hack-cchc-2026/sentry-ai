'use strict'
// Read-only, local preview. Never used to register or approve a revision.
const DXFView=(()=>{
 const numeric=/^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/
 function require(ok,reason='Estructura DXF incompleta o fuera de los límites de la vista previa.'){
  if(!ok)throw Error(reason)
 }
 function number(raw){
  require(numeric.test(raw)&&Number.isFinite(+raw)&&Math.abs(+raw)<=1e9)
  return +raw
 }
 function parse(text){
  require(typeof text==='string'&&text.length<=1000000&&!/[\x00\uFFFD]/.test(text),'Elige un DXF de texto en UTF-8 de hasta 1 MB.')
  const lines=text.replace(/^\uFEFF/,'').trimEnd().split(/\r\n?|\n/)
  require(lines.length%2===0&&lines.length<=140000)
  let section='',units=null,eof=false,sawEntities=false,group
  const entities=[],layers=new Set()
  const bounds=[Infinity,Infinity,-Infinity,-Infinity]
  function extend(x,y){
   bounds[0]=Math.min(bounds[0],x)
   bounds[1]=Math.min(bounds[1],y)
   bounds[2]=Math.max(bounds[2],x)
   bounds[3]=Math.max(bounds[3],y)
  }
  function commit(){
   if(!group)return
   const {type,fields}=group
   group=null
   function field(key,fallback){
    const entries=fields.get(key)
    if(!entries&&fallback!==undefined)return fallback
    require(entries?.length===1)
    return entries[0]
   }
   const num=(key,fallback)=>number(field(key,fallback))
   require(entities.length<4000,'El límite es de 4.000 entidades por archivo.')
   require(['LINE','LWPOLYLINE','ARC','CIRCLE','TEXT'].includes(type),'Geometría no compatible con el visor 2D. Exporta líneas, polilíneas rectas, arcos, círculos o texto.')
   require([30,31,38,39,67,210,220].every(k=>num(k,'0')===0)&&num(230,'1')===1,'Se admite solo el espacio modelo 2D en el plano XY.')
   const layer=field(8,'0')
   require(layer.length>0&&layer.length<=128)
   layers.add(layer)
   require(layers.size<=128)
   const entity={type,layer}
   if(type==='LWPOLYLINE'){
    const xs=fields.get(10),ys=fields.get(20)
    const count=num(90),flag=num(70,'0')
    require(xs?.length===count&&ys?.length===count&&count>=2&&count<=5000&&[0,1,128,129].includes(flag))
    require([40,41,42,43].every(k=>(fields.get(k)||[]).every(v=>number(v)===0)),'Hay polilíneas curvas o con ancho. Convierte los tramos en líneas y arcos.')
    entity.closed=!!(flag&1)
    entity.points=xs.map((v,i)=>{
     const point=[number(v),number(ys[i])]
     extend(...point)
     return point
    })
   }else{
    const x=num(10),y=num(20)
    Object.assign(entity,{x,y})
    extend(x,y)
    if(type==='LINE'){
     const u=num(11),v=num(21)
     require(Math.hypot(x-u,y-v)>1e-9)
     extend(u,v)
     entity.points=[[x,y],[u,v]]
    }else if(type==='TEXT'){
     const label=field(1),size=num(40),a=num(72,'0'),b=num(73,'0')
     require(size>0&&label.length<=500&&[0,1,2].includes(a)&&[0,1,2,3].includes(b))
     require(num(71,'0')===0&&num(51,'0')===0&&num(41,'1')===1,'Texto inclinado o espejado fuera del formato admitido.')
     const anchor=a||b?[num(11),num(21)]:[x,y]
     Object.assign(entity,{label,size,a,b,anchor,rotation:num(50,'0')})
     extend(...anchor)
    }else{
     const r=num(40)
     require(r>0)
     extend(x-r,y-r)
     extend(x+r,y+r)
     entity.r=r
     if(type==='ARC'){
      const a=num(50),b=num(51)
      require(a>=0&&a<=360&&b>=0&&b<=360&&(b-a)%360!==0)
      entity.start=a*Math.PI/180
      entity.end=b*Math.PI/180
     }
    }
   }
   entities.push(entity)
  }
  for(let i=0;i<lines.length;i+=2){
   const code=lines[i].trim(),value=lines[i+1].trim()
   require(/^\d{1,4}$/.test(code)&&!eof)
   const k=Number(code)
   if(k===999)continue
   if(k===0){
    commit()
    if(value==='SECTION'){
     require(!section&&lines[i+2]?.trim()==='2')
     section=lines[i+3]?.trim()
     require(section)
     if(section==='ENTITIES'){require(!sawEntities);sawEntities=true}
     i+=2
    }else if(value==='ENDSEC'){
     require(section)
     section=''
    }else if(value==='EOF'){
     require(!section)
     eof=true
    }else if(section==='ENTITIES')group={type:value,fields:new Map()}
   }else if(section==='HEADER'&&k===9&&value==='$INSUNITS'){
    require(units===null&&lines[i+2]?.trim()==='70')
    units=lines[i+3]?.trim()
    i+=2
   }else if(section==='ENTITIES'){
    require(group)
    if(!group.fields.has(k))group.fields.set(k,[])
    group.fields.get(k).push(value)
   }
  }
  require(eof&&entities.length>0&&entities.some(e=>e.type!=='TEXT'))
  require(['4','6'].includes(units),'El DXF necesita unidades declaradas en milímetros o metros.')
  return {entities,layers:[...layers],bounds,unit:units==='4'?'mm':'m'}
 }
 function show(text,host){
  const doc=parse(text)
  const node=(tag,parent,label)=>{
   const el=document.createElement(tag)
   if(label)el.textContent=label
   parent.append(el)
   return el
  }
  const tools=node('div',host)
  tools.className='row cadTools'
  const select=node('select',tools)
  select.setAttribute('aria-label','Capa del plano')
  select.add(new Option('Todas las capas ('+doc.layers.length+')',''))
  for(const layer of doc.layers)select.add(new Option(layer,layer))
  const button=(title,label)=>{
   const b=node('button',tools,label)
   b.setAttribute('aria-label',title)
   b.title=title
   return b
  }
  const minus=button('Alejar','−'),plus=button('Acercar','+'),fit=button('Ver el plano completo','Encuadrar')
  const canvas=node('canvas',host)
  canvas.className='cad'
  canvas.width=1800
  canvas.height=1000
  canvas.setAttribute('role','img')
  canvas.setAttribute('aria-label','Vista local del DXF. Arrastra para desplazar.')
  const ctx=canvas.getContext('2d')
  const [x1,y1,x2,y2]=doc.bounds
  const initial=Math.min(1640/(x2-x1),850/(y2-y1))
  require(Number.isFinite(initial)&&initial>0)
  let zoom=1,panX=0,panY=0,drag
  const colors=['#d0dbe6','#e7bd7c','#8cbac5','#c8c7be','#e5ae95']
  function draw(){
   const s=initial*zoom
   ctx.resetTransform()
   ctx.clearRect(0,0,1800,1000)
   ctx.setTransform(s,0,0,-s,900+panX-(x1+x2)*s/2,500+panY+(y1+y2)*s/2)
   ctx.lineWidth=2.4/s
   for(const e of doc.entities){
    if(select.value&&e.layer!==select.value)continue
    ctx.fillStyle=ctx.strokeStyle=colors[doc.layers.indexOf(e.layer)%colors.length]
    ctx.beginPath()
    if(e.points){
     ctx.moveTo(...e.points[0])
     for(let i=1;i<e.points.length;i++)ctx.lineTo(...e.points[i])
     if(e.closed)ctx.closePath()
    }else if(e.type==='TEXT'){
     ctx.save()
     ctx.translate(...e.anchor)
     ctx.rotate(e.rotation*Math.PI/180)
     ctx.scale(e.size/100,-e.size/100)
     ctx.font='100px sans-serif'
     ctx.textAlign=['left','center','right'][e.a]
     ctx.textBaseline=['alphabetic','bottom','middle','top'][e.b]
     ctx.fillText(e.label,0,0)
     ctx.restore()
     continue
    }else ctx.arc(e.x,e.y,e.r,e.start??0,e.end??Math.PI*2)
    ctx.stroke()
   }
   minus.disabled=zoom<=1
   plus.disabled=zoom>=16
  }
  function scale(factor){
   const next=Math.min(16,Math.max(1,zoom*factor))
   panX*=next/zoom;panY*=next/zoom;zoom=next
   if(zoom===1)panX=panY=0
   draw()
  }
  fit.onclick=()=>scale(1/zoom)
  minus.onclick=()=>scale(.5)
  plus.onclick=()=>scale(2)
  select.onchange=draw
  canvas.onpointerdown=e=>{
   if(drag||e.button!==0)return
   canvas.setPointerCapture(e.pointerId)
   drag={id:e.pointerId,x:e.clientX,y:e.clientY,panX,panY}
  }
  canvas.onlostpointercapture=()=>{drag=null}
  canvas.onpointermove=e=>{
   if(drag?.id!==e.pointerId)return
   const scale=Math.max(1800/canvas.clientWidth,1000/canvas.clientHeight)
   panX=drag.panX+(e.clientX-drag.x)*scale
   panY=drag.panY+(e.clientY-drag.y)*scale
   draw()
  }
  draw()
  node('p',host,'DXF 2D · '+doc.entities.length+' entidades · '+doc.unit+' · Tipografía y trazos aproximados. Confirma la revisión en el documento de origen.').className='fine'
 }
 return {parse,show}
})()
if(typeof module!=='undefined')module.exports=DXFView

'use strict'
;(()=>{
 const $=id=>document.getElementById(id)
 const fmt=n=>n.toLocaleString('es-CL',{maximumFractionDigits:1})
 let doc=Model.fresh(),overlay=false,mode='orbit',pending=null,timer
 const past=[],future=[]
 const current=()=>doc[doc.active],other=()=>doc.active==='A'?'B':'A'
 const same=(a,b)=>Object.keys(Model.original).every(k=>a[k]===b[k])
 const round=(key,n)=>{
  const [,,min,max,step]=Model.controls[key]
  return Number(Math.min(max,Math.max(min,Math.round(n/step)*step)).toFixed(1))
 }
 function toast(text){
  $('toast').textContent=text
  $('toast').hidden=false
  clearTimeout(timer)
  timer=setTimeout(()=>$('toast').hidden=true,3200)
 }
 function position({mode,scale,x,top,bottom,width,height,center,webgl,location,outside}){
  document.querySelector('.locations').hidden=!webgl
  $('credits').hidden=!outside
  $('stage').classList.toggle('landscape',outside)
  $('base').hidden=outside
  for(const id of ['city','podium','crownView','isolate'])
   $(id).setAttribute('aria-pressed',String(mode==='orbit'&&location===id))
  const measure=$('measure'),knob=$('handle')
  const cam=document.querySelector('.camera').getBoundingClientRect()
  const stage=$('stage').getBoundingClientRect()
  const intersectsCamera=x+79>cam.left-stage.left&&x-18<cam.right-stage.left&&top<cam.bottom-stage.top+20&&top>cam.top-stage.top-20
  const show=!intersectsCamera&&mode!=='plan'&&top>=6&&top<height-35&&x>center+15&&x<width-55&&bottom>top+20
  measure.hidden=knob.hidden=!show
  if(show){
   measure.style.left=knob.style.left=x+'px'
   measure.style.top=knob.style.top=top+'px'
   measure.style.height=(bottom-top)+'px'
   measure.style.setProperty('--leader',Math.max(0,x-center-10)+'px')
  }
  const unit=[1,2,5,10,20,50,100,200].find(n=>n*scale>=48)||200
  $('scale').textContent=unit+' m'
  document.querySelector('.baseline').style.width=unit*scale+'px'
  $('instruction').textContent=mode==='orbit'?'Arrastra para girar · Mayús para desplazar':'Arrastra para desplazar · Rueda para acercar'
  $('current').textContent='Propuesta '+doc.active+' · '+(same(current(),Model.original)?'Forma inicial':'Edición local')+(webgl?'':' · Vista simplificada')
  $('surface').dataset.engine=webgl?'webgl':'canvas'
 }
 const view=towerStudio($('surface'),position)
 function buttonState(){
  $('undo').disabled=!past.length&&!pending
  $('redo').disabled=!future.length
  $('copy').disabled=same(doc.A,doc.B)
  $('reset').disabled=same(current(),Model.original)
 }
 function render(keep){
  const p=current()
  for(const [key,[,unit,min,max]] of Object.entries(Model.controls)){
   const range=$(key),value=$(key+'Value')
   range.value=p[key]
   range.style.setProperty('--value',100*(p[key]-min)/(max-min)+'%')
   range.setAttribute('aria-valuetext',fmt(p[key])+' '+unit)
   if(value!==keep)value.value=p[key]
  }
  $('heightMark').textContent=fmt(p.height)+' m'
  $('finishName').textContent=Model.finishes[p.finish][0]
  for(const b of $('swatches').children)b.setAttribute('aria-pressed',String(b.id===p.finish))
  for(const id of ['a','b'])$(id).setAttribute('aria-pressed',String(id.toUpperCase()===doc.active))
  $('copy').querySelector('span').textContent='Copiar a '+other()
  $('current').textContent='Propuesta '+doc.active+' · '+(same(p,Model.original)?'Forma inicial':'Edición local')
  buttonState()
  view.change(p)
 }
 const snapshot=()=>JSON.stringify(doc)
 function begin(){if(pending===null)pending=snapshot()}
 function finish(){
  if(pending!==null&&pending!==snapshot()){
   past.push(pending)
   if(past.length>80)past.shift()
   future.length=0
  }
  pending=null
  buttonState()
 }
 function command(action){finish();begin();action();finish();render()}
 function history(from,to){
  finish()
  if(!from.length)return
  to.push(snapshot())
  doc=JSON.parse(from.pop());render()
 }
 function edit(key,n,keep){
  begin()
  current()[key]=round(key,n)
  render(keep)
 }
 for(const [key,[name,unit,min,max,step]] of Object.entries(Model.controls)){
  const field=document.createElement('div')
  field.className='field'
  field.innerHTML='<div><label for="'+key+'">'+name+'</label><div class="numeric"><input id="'+key+'Value" type="number" aria-label="'+name+' en '+unit+'" inputmode="'+(min<0?'text':'decimal')+'"><span>'+unit+'</span></div></div><input type="range" id="'+key+'">'
  $('fields').append(field)
  const input=$(key+'Value'),range=$(key)
  for(const item of [range,input])Object.assign(item,{min,max,step})
  range.oninput=()=>edit(key,range.valueAsNumber)
  range.onchange=range.onblur=finish
  input.oninput=()=>{
   if(Number.isFinite(input.valueAsNumber)&&input.valueAsNumber>=min&&input.valueAsNumber<=max)
    edit(key,input.valueAsNumber,input)
  }
  input.onblur=()=>{
   const n=input.valueAsNumber
   if(!Number.isFinite(n)||n<min||n>max){
    if(pending!==null){doc=JSON.parse(pending);pending=null}
    toast(name+' admite de '+fmt(min)+' a '+fmt(max)+' '+unit+'.')
   }
   finish();render()
  }
  input.onkeydown=e=>{
   if(e.key==='Escape'){
    if(pending!==null){doc=JSON.parse(pending);pending=null}
    render();input.blur()
   }
   if(e.key==='Enter')input.blur()
  }
 }
 for(const [key,[name,color]] of Object.entries(Model.finishes)){
  const b=document.createElement('button')
  b.id=key;b.title=name;b.setAttribute('aria-label','Vidrio '+name)
  b.style.setProperty('--glass',color)
  b.onclick=()=>command(()=>current().finish=key)
  $('swatches').append(b)
 }
 $('undo').onclick=()=>history(past,future)
 $('redo').onclick=()=>history(future,past)
 document.addEventListener('keydown',e=>{
  if(!(e.ctrlKey||e.metaKey)||$('exporter').open||e.target.type==='number')return
  const key=e.key.toLowerCase()
  if(!['z','y'].includes(key))return
  e.preventDefault()
  if(key==='y'||e.shiftKey)history(future,past)
  else history(past,future)
 })
 for(const id of ['a','b'])$(id).onclick=()=>{
  finish()
  doc.active=id.toUpperCase()
  render()
 }
 $('copy').onclick=()=>{
  const target=other()
  command(()=>doc[target]={...current()})
  toast('Propuesta copiada a '+target+'. Puedes deshacer este cambio.')
 }
 $('reset').onclick=()=>{
  command(()=>doc[doc.active]={...Model.original})
  view.fit()
 }
 $('compare').onclick=()=>{
  overlay=!overlay
  $('compare').setAttribute('aria-pressed',String(overlay))
  view.compare(overlay)
  if(overlay)toast('Línea dorada · Silueta inicial de 300 m')
 }
 for(const key of ['orbit','front','plan'])$(key).onclick=()=>{
  mode=key
  for(const id of ['orbit','front','plan'])$(id).setAttribute('aria-pressed',String(key===id))
  view.camera(mode)
 }
 for(const key of ['city','podium','crownView','isolate'])$(key).onclick=()=>{
  mode='orbit'
  for(const id of ['orbit','front','plan'])$(id).setAttribute('aria-pressed',String(id==='orbit'))
  view.location(key)
 }
 $('in').onclick=()=>view.zoom(.8)
 $('out').onclick=()=>view.zoom(1.25)
 $('fit').onclick=view.fit
 let drag=null
 const handle=$('handle')
 handle.onpointerdown=e=>{
  if(drag||e.button!==0)return
  handle.setPointerCapture(e.pointerId)
  drag={id:e.pointerId,y:e.clientY,h:current().height,scale:view.pixelsPerMeter()}
 }
 handle.onpointermove=e=>{
  if(!drag||drag.id!==e.pointerId)return
  edit('height',drag.h+(drag.y-e.clientY)/drag.scale)
 }
 handle.onlostpointercapture=e=>{if(drag?.id===e.pointerId){drag=null;finish()}}
 handle.onkeydown=e=>{
  if(!['ArrowUp','ArrowDown'].includes(e.key))return
  e.preventDefault()
  edit('height',current().height+(e.key==='ArrowUp'?1:-1)*(e.shiftKey?10:.5))
 }
 handle.onkeyup=handle.onblur=finish
 function download(blob,name){
  if(!blob){toast('No se pudo preparar la descarga.');return}
  const a=document.createElement('a')
  a.download=name;a.href=URL.createObjectURL(blob)
  a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),30000)
 }
 $('save').onclick=()=>{
  finish()
  $('glbLabel').textContent='GLB · Propuesta '+doc.active+' en metros'
  $('exporter').showModal()
 }
 $('exporter').onclose=()=>{
  const file='SENTRY-Torre-'+doc.active
  switch($('exporter').returnValue){
   case 'json':download(new Blob([JSON.stringify(doc,null,2)],{type:'application/json'}),'SENTRY-Torre.json');break
   case 'glb':download(new Blob([Model.glb(current())],{type:'model/gltf-binary'}),file+'.glb');break
   case 'png':{
    const c=view.snapshot(),g=c.getContext('2d')
    g.shadowColor='#000';g.shadowBlur=5
    g.fillStyle='#f2dfc2';g.font='500 '+Math.max(12,Math.round(c.width*.014))+'px Segoe UI, sans-serif'
    g.fillText('SENTRY   /   Propuesta '+doc.active+'   ·   '+fmt(current().height)+' m   ·   Maqueta aproximada',18,c.height-18,c.width-36)
    if(!$('credits').hidden){
     g.fillStyle='#ffffff'
     g.font='500 '+Math.max(10,Math.round(c.width*.012))+'px Segoe UI, sans-serif'
     g.fillText('© OpenStreetMap contributors · openstreetmap.org/copyright · Terrain Tiles / USGS',18,c.height-43,c.width-36)
    }
    c.toBlob(blob=>download(blob,file+'.png'))
   }
  }
  $('exporter').returnValue=''
 }
 $('open').onclick=()=>$('file').click()
 $('file').onchange=async e=>{
  const file=e.target.files[0]
  e.target.value=''
  if(!file)return
  const before=snapshot()
  try{
   if(file.size>32768)throw Error()
   const imported=Model.parse(await file.text())
   if(before!==snapshot()){toast('El proyecto cambió durante la lectura. Inténtalo otra vez.');return}
   command(()=>doc=imported);view.fit()
   toast('Se abrieron A y B. Deshacer recupera la escena anterior.')
  }catch{toast('Proyecto inválido. Elige un JSON de SENTRY Torre de hasta 32 KB.')}
 }
 // Optional local study viewer. Exchange one validated shape, never the project file.
 if(window.connectEstudio){
  let local=null
  window.connectEstudio({
   read:()=>({active:doc.active,...current()}),
   follow(scene){
    if(!scene){
     if(local){doc=local;local=null;render()}
     return
    }
    const {active,...shape}=scene
    const incoming=Model.parse(JSON.stringify({...Model.fresh(),active,[active]:shape}))
    if(!local){finish();local=doc}
    doc=incoming
    render()
   }
  })
 }
 render();view.fit()
})()

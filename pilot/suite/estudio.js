'use strict'
;(()=>{
 const id=name=>document.getElementById(name)
 const root=document.documentElement
 let panel, frame, session, following=false, sending=false, lastSent='', lastSeen=-1
 let busy=false, writing=false, paused=false
 const editor=()=>frame?.contentWindow?.studioView
 const isPC=location.hostname==='127.0.0.1'
 const visible=(name,on)=>{id(name).hidden=!on}
 const report=(message='')=>{
  id('modelNotice').textContent=message
  visible('modelNotice',!!message)
  fit()
 }
 function fit(){
  if(panel!=='modelo')return
  const top=id('mount').getBoundingClientRect().top+scrollY
  id('mount').style.height=Math.max(210,Math.floor(innerHeight-top))+'px'
 }
 const refresh=()=>{requestAnimationFrame(fit)}
 window.addEventListener('resize',refresh)
 for(const bar of [id('shellbar'),document.querySelector('main>header'),document.querySelector('main>nav')])
  new ResizeObserver(refresh).observe(bar)

 function openEditor(){
  if(frame)return
  frame=document.createElement('iframe')
  frame.title='Maqueta editable de la Gran Torre Santiago'
  frame.src='editor.html'
  frame.addEventListener('load',()=>{
   if(!editor()){
    report('No se pudo abrir la escena. Verifica la conexión con el PC y vuelve a Estudio 3D.')
    frame.remove()
    frame=null
    return
   }
   display()
   fit()
  })
  id('mount').replaceChildren(frame)
 }
 function navigate(name){
  panel=name
  root.dataset.panel=name
  if(panel==='modelo'){
   openEditor()
   fit()
  }else if(following)stopWatching()
  if(panel==='qr')update()
  const current=document.querySelector('#shellbar nav a[aria-current]')
  if(current&&desktop)current.scrollIntoView({block:'nearest',inline:'nearest'})
  if(panel==='ruido'||panel==='registros'){
   const target=panel==='ruido'?id('readings'):id('result')
   target.before(id('msg'))
  }
  visible('leaveView',!isPC&&panel==='modelo')
 }
 const leave=document.createElement('button')
 leave.id='leaveView'
 leave.hidden=true
 leave.textContent='Volver'
 leave.onclick=()=>showPanel(following?'qr':'inicio')
 id('openTools').before(leave)
 window.addEventListener('studio-panel',e=>navigate(e.detail))
 window.addEventListener('selected-project',()=>{
  id('answers').replaceChildren()
  id('question').value=''
  id('ask').value=''
 })
 id('homeMobile').textContent=isPC?'Ver en móvil':'Ver maqueta'
 id('clearSession').onclick=()=>{
  if(confirm('¿Descartar los archivos y la edición local? Guarda tus propuestas antes de recargar.'))location.reload()
 }
 id('sheet').addEventListener('change',()=>visible('clearSheet',true))
 id('clearSheet').onclick=()=>{
  if(imageURL)URL.revokeObjectURL(imageURL)
  imageURL=undefined
  visible('preview',false)
  id('preview').removeAttribute('src')
  id('map').replaceChildren()
  id('caption').textContent=''
  visible('clearSheet',false)
 }
 id('sound').addEventListener('change',()=>visible('restoreNoise',true))
 id('restoreNoise').onclick=()=>{
  id('readings').replaceChildren()
  id('msg').textContent=''
  visible('noiseArchive',true)
  visible('restoreNoise',false)
 }
 // Do not put file names, imported records, query history or a whole project on the wire.
 async function request(payload){
  const abort=new AbortController(),timeout=setTimeout(()=>abort.abort(),4000)
  try{
   const options={signal:abort.signal,cache:'no-store',referrerPolicy:'no-referrer'}
   if(payload)Object.assign(options,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)})
   const response=await fetch('v1/session',options)
   if(!response.ok)throw Error('session')
   const data=await response.json()
   if(data.version!==1||data.desktop!==isPC)throw Error('schema')
   return data
  }finally{clearTimeout(timeout)}
 }
 function stopWatching(){
  following=false
  lastSeen=-1
  editor()?.follow(null)
  report()
 }
 function display(){
  if(!session)return
  visible('networkError',false)
  if(isPC){
   const active=!!session.url
   visible('sharing',active)
   visible('inactive',!active)
   visible('code',active)
   visible('poster',!active)
   id('status').textContent=session.live?'En vivo · Móvil':active?'QR activo':'Ver en móvil'
   id('status').classList.toggle('live',session.live)
   if(active){
    if(session.live&&!sending&&!editor()){
     id('shareError').textContent='La última propuesta sigue visible. Puedes detenerla aquí o reiniciar la edición.'
    }
    if(id('address').textContent!==session.url){
     id('address').textContent=session.url
     id('code').src='qr.svg?'+Date.now()
    }
    id('connection').textContent=['Esperando el primer escaneo','Página solicitada en la red local','Maqueta solicitada en la red local'][session.progress]
   }else{
    id('address').textContent=''
    id('code').removeAttribute('src')
    sending=false
   }
   id('broadcast').checked=sending||session.live
   if(panel==='modelo'&&sending&&!session.live)report('Preparando la vista compartida…')
   else report()
  }else{
   visible('watch',!!session.scene)
   if(!following)return
   if(!session.scene){
    stopWatching()
    report('La transmisión terminó. Volviste a tu edición local.')
   }else if(editor()&&lastSeen!==session.revision){
    editor().follow(session.scene)
    lastSeen=session.revision
    report('Siguiendo los cambios del PC')
   }
  }
 }
 async function update(payload){
  if(busy&&!payload)return
  if(writing)return
  if(payload)writing=true
  busy=true
  const serial=++update.serial
  try{
   const data=await request(payload)
   if(serial!==update.serial)return
   session=data
   paused=false
   if(payload)id('shareError').textContent=''
   display()
   return true
  }catch{
   if(serial!==update.serial)return
   paused=true
   if(isPC){
    id('shareError').textContent=payload?.action==='open'?'No se encontró una red privada disponible. Comprueba tu Wi-Fi e inténtalo otra vez.':'No se pudo confirmar la conexión. Revisa el acceso antes de seguir.'
    if(panel==='modelo')report('No se pudo actualizar el teléfono. Revisa la conexión en Ver en móvil.')
    if(sending)id('status').textContent='Revisar conexión'
   }else{
    visible('networkError',true)
    visible('watch',false)
    if(following){
     stopWatching()
     report('Se interrumpió la conexión con el PC. Estás editando en este dispositivo.')
    }
   }
   return false
  }finally{
   if(serial===update.serial)busy=false
   if(payload)writing=false
  }
 }
 update.serial=0
 async function change(payload){
  const controls=['startShare','endShare','broadcast']
  for(const key of controls)id(key).disabled=true
  while(writing)await new Promise(resolve=>setTimeout(resolve,50))
  const ok=await update(payload)
  for(const key of controls)id(key).disabled=false
  return ok
 }
 id('startShare').onclick=()=>change({action:'open'})
 id('endShare').onclick=async()=>{
  sending=false
  if(!await change({action:'close'}))sending=!!session?.live
  lastSent=''
 }
 id('broadcast').onchange=async e=>{
  if(e.target.checked){
   sending=true
   lastSent=''
   showPanel('modelo')
  }else{
   sending=false
   if(!await change({scene:null}))sending=!!session?.live
   id('broadcast').checked=sending
   lastSent=''
  }
 }
 id('watch').onclick=()=>{
  if(!session?.scene||paused)return
  following=true
  showPanel('modelo')
  display()
 }
 async function pulse(){
  try{
   if(document.hidden||busy)return
   if(isPC&&sending&&editor()){
    const scene=editor().read(), text=JSON.stringify(scene)
    if(text!==lastSent||paused){
     if(await update({scene}))lastSent=text
     return
    }
   }
   if(following||panel==='qr'&&(!isPC||session?.url))await update()
  }finally{
   setTimeout(pulse,following?320:sending?190:1200)
  }
 }
 visible('station',isPC)
 visible('portable',!isPC)
 if(!isPC){
  const link=id('quicklook')
  if(!link.relList.supports?.('ar')&&!/iPhone|iPad|iPod/.test(navigator.userAgent)){
   link.removeAttribute('href')
   link.removeAttribute('aria-label')
   id('placeHelp').textContent='Puedes recorrer el conjunto y editar la torre en 3D. La colocación de esta maqueta en realidad aumentada requiere Safari con Quick Look en iPhone o iPad.'
  }
 }
 navigate([...views].find(([,el])=>!el.hidden)[0])
 if(panel!=='qr')update()
 pulse()
})()

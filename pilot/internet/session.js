let ready=false, invite=new URLSearchParams(location.search).get('room')
 let proof, joining=false, pairUntil=0, queuedRestore, boardAt=0, checkAt=0
 const roleName={manager:'Encargado',inspector:'Inspección',viewer:'Solo maqueta'}
 const text=(key,value)=>{id(key).textContent=value}
 const node=(tag,content,cls='')=>{
  const el=document.createElement(tag)
  el.textContent=content
  el.className=cls
  return el
 }
 function button(caption,action,cls='ghost'){
  const b=node('button',caption,cls)
  b.type='button'
  b.onclick=action
  return b
 }
 const manager=()=>session?.access==='manager'
 const team=()=>manager()||session?.access==='inspector'
 const clock=t=>new Date(t*1000).toLocaleTimeString('es-CL',{hour:'2-digit',minute:'2-digit'})
 function leaveInvite(){
  invite=null
  proof=null
  joining=false
  const url=new URL(location.href)
  url.searchParams.delete('room')
  history.replaceState({},'',url)
 }
 async function request(action,data={}){
  const abort=new AbortController(),timer=setTimeout(()=>abort.abort(),16000)
  try{
   const res=await fetch('/api/v2',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({action,...data}),credentials:'same-origin',redirect:'error',cache:'no-store',signal:abort.signal})
   const result=await res.json()
   if(!res.ok||result.apiVersion!==2)throw Object.assign(new Error(result.error||'Servicio no disponible.'),{status:res.status})
   return result
  }finally{clearTimeout(timer)}
 }
 function stopWatching(){
  following=false
  lastSeen=-1
  editor()?.follow(null)
  report()
 }
 function clearAccess(){
  session=null
  sending=false
  lastSent=''
  queuedRestore=null
  if(following)stopWatching()
  id('devices').replaceChildren()
  id('members').replaceChildren()
  id('pending').replaceChildren()
  id('code').removeAttribute('src')
  text('address','')
  resetBoard()
  display()
 }
 function issue(error){
  const message=error.status?error.message:'Se perdió la conexión. Vuelve a intentarlo.'
  if(error.status===403){
   clearAccess()
  }else{
   if(following)stopWatching()
   if(panel==='equipo')resetBoard()
  }
  if(panel==='modelo')report(message+' Vista local.')
  const target=panel==='equipo'?'teamMsg':panel==='cuenta'?'accountMsg':'networkError'
  text(target,message)
  visible(target,true)
 }
 function approvals(){
  const box=id('pending')
  const list=session.pending||[]
  if(box.dataset.digits===list.join(','))return
  box.dataset.digits=list.join(',')
  box.replaceChildren()
  for(const digits of list){
   const row=node('div','','pairRow')
   row.append(node('b',digits))
   for(const [act,title] of [['approveView','Solo 3D'],['approveInspection','Inspección'],['approveOwn','Mi equipo']]){
    row.append(button(title,()=>{
     if(act!=='approveView'&&!confirm(act==='approveOwn'?
      '¿Es tu propio dispositivo? Tendrá permisos de encargado en la obra ficticia durante 8 horas, incluso al cerrar el QR.':
      '¿Dar acceso de inspección a la obra ficticia durante 8 horas? Podrá escribir registros incluso al cerrar el QR.'))return
     run(async()=>{await request(act,{digits,room:session.room});await refreshSession()})
    },act==='approveView'?'load':'ghost'))
   }
   box.append(row)
  }
 }
 function display(){
  const own=session?.owner, canStart=manager()&&!session.room
  const directView=panel==='qr'&&!invite&&new URLSearchParams(location.search).get('place')==='1'
  const active=!!own
  const waiting=!!invite&&!session
  visible('station',!directView&&(active||canStart))
  visible('pairing',waiting)
  visible('direct',!directView&&!waiting&&!session)
  visible('portable',directView||(!waiting&&!active&&!canStart))
  visible('remoteBar',!directView&&!waiting&&!active&&!canStart)
  text('peer',session?roleName[session.access]+' · '+(session.scene?'En vivo':session.room?'En espera':'Sin transmisión'):
   'Para vincular este equipo, abre el enlace de «Ver en móvil» desde el PC autorizado.')
  text('status',own?(session.scene?'En vivo · Móvil':'QR activo'):session?.scene?'Ver en vivo':'Ver en móvil')
  id('status').classList.toggle('live',!!session?.scene)
  visible('watch',!!session?.scene&&!own)
  visible('inactive',!active)
  visible('sharing',active)
  visible('poster',!active)
  visible('code',active)
  visible('restoreDraft',!!session?.draft&&!sending)
  if(session?.draft)text('restoreDraft','Recuperar '+session.draft.active+' · '+session.draft.height+' m · '+session.draft.finish)
  if(active){
   text('address',session.url)
   text('roomCode',session.room.slice(0,12).match(/.{4}/g).join(' '))
   text('connection',session.connections+' vinculados · Hasta las '+clock(session.expires)+' · '+(session.scene?'Versión '+session.revision:'Sin emitir'))
   approvals()
  }else{
   sending=false
   lastSent=''
   id('code').removeAttribute('src')
   id('pending').replaceChildren()
   id('pending').dataset.digits=''
   text('address','')
   text('roomCode','')
  }
  id('broadcast').checked=sending||!!(own&&session.scene)
  text('member',session?roleName[session.access]+' · '+(team()?'Norte · Prueba ficticia':'Maqueta compartida')+
   ' · Hasta las '+clock(Math.min(session.until,team()?Infinity:session.expires)):'Archivo público. Para entrar al piloto, abre desde este dispositivo el enlace del PC autorizado y compara las seis cifras.')
  showKeys()
  visible('renewLink',!!team())
  visible('leaveTeam',!!session)
  text('pairDevice',manager()?'Vincular dispositivo':'Ver maqueta')
  document.querySelectorAll('.linked').forEach(b=>b.hidden=!team())
  if(editor()&&queuedRestore){
   editor().restore(queuedRestore)
   queuedRestore=null
  }
  if(following){
   if(!session?.scene){
    stopWatching()
    report('La edición compartida terminó. Volviste a tu propuesta local.')
   }else if(editor()&&lastSeen!==session.revision){
    editor().follow(session.scene)
    lastSeen=session.revision
    report('Vista compartida · '+session.scene.height+' m · '+session.scene.finish+' · v'+lastSeen)
   }
  }
 }
 async function refreshSession(){
  session=await request('session')
  checkAt=Date.now()
  if(session.owner&&(id('code').dataset.room!==session.room||!id('code').hasAttribute('src'))){
   const start=await request('start')
   if(start.room!==session.room)throw new Error()
   id('code').src='data:image/svg+xml;base64,'+start.qr
   id('code').dataset.room=start.room
  }
  visible('networkError',false)
  display()
 }
 async function beginPair(){
  text('pairTitle','Conectando al estudio…')
  text('pairInfo','Comprobando el código.')
  const bytes=crypto.getRandomValues(new Uint8Array(32))
  proof=Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('')
  visible('retry',false)
  const result=await request('join',{room:invite,proof})
  pairUntil=Date.now()+178000
  joining=true
  text('pairTitle','Confirma en el PC')
  text('digits',result.digits)
  text('pairInfo','En «Ver en móvil», elige el acceso junto a estas seis cifras. Esta pantalla se abrirá sola.')
 }
 async function pollPair(){
  if(Date.now()>pairUntil)throw Object.assign(new Error('Solicitud vencida.'),{status:403})
  const result=await request('claim',{room:invite,proof})
  if(result.linked){
   leaveInvite()
   await refreshSession()
   if(session.scene)watch()
  }
 }
 function watch(){
  if(!session?.scene||session.owner)return
  following=true
  lastSeen=-1
  showPanel('modelo')
  display()
 }
 async function sync(scene){
  const saved=await request('sync',{scene,room:session.room,version:session.revision})
  session.revision=saved.revision
  session.scene=scene
  if(scene)session.draft=scene
  lastSent=scene?JSON.stringify(scene):''
  display()
  report(scene?'En vivo · '+scene.height+' m · '+scene.finish+' · v'+saved.revision:'')
 }
 let chain=Promise.resolve()
 function run(task){
  chain=chain.then(async()=>{
   busy=true
   try{
    if(panel==='cuenta')text('accountMsg','')
    visible('networkError',false)
    await task()
   }catch(e){
    if(invite&&!session){
     joining=false
     text('pairTitle','No se pudo vincular')
     text('digits','')
     text('pairInfo','Verifica que el PC siga compartiendo y que el enlace esté vigente.')
     visible('retry',true)
    }
    if(sending&&panel==='modelo'){
     sending=false
     lastSent=''
    }
    issue(e)
   }finally{busy=false}
  })
  return chain
 }
 function showKeys(){
  const hasAPI=!!window.PublicKeyCredential?.parseCreationOptionsFromJSON&&!!window.PublicKeyCredential?.parseRequestOptionsFromJSON&&!!window.PublicKeyCredential?.prototype.toJSON
  const supported=hasAPI&&!desktop&&!navigator.userAgent.includes('SENTRYMobile/')
  const m=session?.membership
  const retry=!session&&supported
  visible('keys',!!m||retry||!!session?.operator)
  visible('loginKey',retry)
  visible('enableKey',!!m&&!m.registered&&supported)
  let info='Usa la llave registrada en este navegador. Si cambiaste de equipo, vuelve a vincularlo desde Windows.'
  if(session?.operator)info='Empresa A · Norte. En otros dispositivos, habilita una cuenta de prueba para permitir el ingreso con llave durante 30 días. Solo para usuarios ficticios.'
  if(m){
   info='Empresa A · Norte · '+m.id.slice(0,8)+' · Hasta el '+new Date(m.expires*1000).toLocaleDateString('es-CL')+'. '
   info+=m.registered?'Llave de acceso registrada.':supported?'Se guardan un identificador aleatorio y la clave pública para volver desde este navegador. Tu PIN y datos biométricos se quedan en el dispositivo.':'Vincula un navegador compatible con llaves de acceso para registrarla.'
  }
  text('keyInfo',info)
 }
 async function useKey(create){
  const action=create?'registerKey':'loginKey'
  text('accountMsg','Preparando la verificación…')
  try{
   const {options}=await request(action+'Begin')
   const publicKey=create?PublicKeyCredential.parseCreationOptionsFromJSON(options):PublicKeyCredential.parseRequestOptionsFromJSON(options)
   const key=await (create?navigator.credentials.create({publicKey}):navigator.credentials.get({publicKey}))
   await request(action+'Finish',{credential:key.toJSON()})
   await refreshSession()
   await devicesList()
   text('accountMsg',create?'Llave creada para este navegador.':'Sesión iniciada.')
  }catch(e){
   text('accountMsg',e.name==='NotAllowedError'?'Verificación cancelada o vencida.':'No se pudo verificar la llave. Comprueba la autorización desde el PC de origen.')
  }
 }
 id('enableKey').onclick=()=>run(()=>useKey(true))
 id('loginKey').onclick=()=>run(()=>useKey(false))
 async function devicesList(){
  if(!manager())return
  const {devices,members}=await request('devices')
  const box=id('devices')
  box.replaceChildren(node('h2','Otros dispositivos'))
  if(!devices.length)box.append(node('p','Sin otros dispositivos vinculados.'))
  for(const d of devices){
   const row=node('div','','pairRow')
   row.append(node('span',roleName[d.access]+' · '+d.id.slice(0,6)+' · '+clock(d.created)),
    button('Revocar',()=>run(async()=>{
     await request('revoke',{device:d.id})
     await refreshSession()
     await devicesList()
    })))
   if(d.eligible)row.append(button('Habilitar cuenta',()=>{
    if(!confirm('¿Autorizar el registro de una llave en este dispositivo por 30 días con el rol '+roleName[d.access]+'?'))return
    run(async()=>{await request('grantMember',{device:d.id});await devicesList()})
   }))
   box.append(row)
  }
  const accounts=id('members')
  accounts.replaceChildren()
  if(members.length)accounts.append(node('h2','Cuentas de prueba'))
  for(const member of members){
   const row=node('div','','pairRow')
   row.append(node('span',roleName[member.access]+' · '+member.id.slice(0,8)+' · '+(member.registered?'Llave activa':'Esperando registro')),
    button('Revocar cuenta',()=>{
     if(!confirm('¿Cerrar las sesiones y revocar esta cuenta de prueba?'))return
     run(async()=>{await request('revokeMember',{id:member.id});await devicesList()})
    }))
   accounts.append(row)
  }
 }
 function onPanel(){
  if(joining&&panel!=='qr'){
   leaveInvite()
   display()
  }
  if(!session)return
  if(panel==='equipo'&&team()&&!board)text('teamMsg','Consultando la obra…')
  if(panel==='cuenta'||panel==='equipo'||panel==='qr')run(async()=>{
   await refreshSession()
   if(panel==='cuenta')await devicesList()
   if(panel==='equipo'&&team())await loadBoard()
  })
 }
 id('direct').onsubmit=e=>{
  e.preventDefault()
  const code=id('manualRoom').value.toUpperCase().replace(/[\s-]/g,'')
  if(!/^[A-F0-9]{12}$/.test(code)){
   visible('networkError',true)
   text('networkError','Escribe los 12 caracteres de «Conectar sin cámara».')
   return
  }
  invite=code
  display()
  run(beginPair)
 }
 id('retry').onclick=()=>{
  leaveInvite()
  visible('networkError',false)
  display()
  id('manualRoom').focus()
 }
 id('startShare').onclick=()=>run(async()=>{
  const start=await request('start')
  id('code').src='data:image/svg+xml;base64,'+start.qr
  id('code').dataset.room=start.room
  await refreshSession()
 })
 id('endShare').onclick=()=>run(async()=>{
  sending=false
  await request('stop',{room:session.room})
  await refreshSession()
  report()
 })
 id('broadcast').onchange=()=>{
  const enabled=id('broadcast').checked
  run(async()=>{
   sending=enabled
   lastSent=''
   if(enabled){
    if(session.scene&&!editor())queuedRestore=session.scene
    showPanel('modelo')
    report('Conectando la edición…')
   }else await sync(null)
  })
 }
 id('restoreDraft').onclick=()=>{
  queuedRestore=session.draft
  showPanel('modelo')
  display()
  report('Variante recuperada. Puedes deshacer el cambio en el editor.')
 }
 id('watch').onclick=watch
 id('renewLink').onclick=()=>run(async()=>{await request('renew');await refreshSession();text('accountMsg','Sesión renovada.')})
 id('leaveTeam').onclick=()=>run(async()=>{
  await request('logout')
  clearAccess()
  text('accountMsg','Sesión cerrada.')
 })
 async function pulse(){
  if(!document.hidden&&!busy){
   const elapsed=Date.now()-checkAt
   if(joining&&panel==='qr')await run(pollPair)
   else if(session){
    if(sending&&editor()&&session.owner&&panel==='modelo'&&JSON.stringify(editor().read())!==lastSent){
     await run(()=>sync(editor().read()))
    }else if(following||panel==='qr'&&session.room||panel==='modelo'&&sending&&elapsed>12000){
     await run(refreshSession)
    }else if(panel==='equipo'&&team()&&Date.now()-boardAt>6000)await run(loadBoard)
    else if(elapsed>45000)await run(refreshSession)
   }
  }
  setTimeout(pulse,sending&&panel==='modelo'?420:following||joining?1400:2400)
 }
 function boot(){
  const link=id('quicklook')
  const android=/Android/i.test(navigator.userAgent)
  const ios=/iPhone|iPad|iPod/i.test(navigator.userAgent)||navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1
  const inApp=navigator.userAgent.includes('SENTRYMobile/')
  const fallback=new URLSearchParams(location.search).get('ar')==='unavailable'
  const publicScene=location.origin+'/obra?panel=qr&place=1'
  if(android){
   link.removeAttribute('rel')
   const file=encodeURIComponent(location.origin+'/Costanera.glb')
   const back=encodeURIComponent(location.origin+'/obra?panel=qr&ar=unavailable')
   link.href='intent://arvr.google.com/scene-viewer/1.0?file='+file+
    '&mode=ar_only&resizable=false#Intent;scheme=https;package=com.google.ar.core;action=android.intent.action.VIEW;S.browser_fallback_url='+back+';end;'
   text('placeHelp','Se abrirá Scene Viewer si este equipo admite RA. Apunta a una superficie despejada y espera a que reconozca el plano.')
   id('portable').querySelector('.fine').textContent='Reconstrucción aproximada · GLB de 6,6 MB. Base de 70 cm con arbolado lejano simplificado. La edición en vivo se ve en el visor 3D.'
  }
  if(inApp&&(android||ios)){
   link.href=publicScene
   link.removeAttribute('rel')
   text('placeHelp','Abre la maqueta en el navegador del teléfono. Elige «Colocar en mi espacio» y vuelve a la app para seguir la edición.')
  }else if(fallback||(!android&&!ios&&!link.relList.supports?.('ar'))){
   link.removeAttribute('href')
   link.removeAttribute('aria-label')
   text('placeHelp',fallback?'Este teléfono no abrió la realidad aumentada. Puedes recorrer la maqueta en el visor 3D.':'Para colocar la maqueta en una mesa, abre esta página en Safari para iPhone o en Chrome para Android con RA compatible.')
  }else if(ios){
   text('placeHelp','Toca la maqueta, selecciona RA y apunta a una mesa iluminada. Una vez colocada, aparta el QR y comprueba si la base se mantiene en su sitio al volver.')
  }
  navigate([...views].find(([,el])=>!el.hidden)[0])
  display()
  run(async()=>{
   try{await refreshSession()}
   catch(e){
    if(e.status!==403)throw e
    if(invite)await beginPair()
    else if(location.hash==='#win32'){
     try{await request('bootstrap');await refreshSession()}
     catch(e){if(e.status!==403)throw e}
    }
   }
   if(session&&invite){
    const matches=invite===session.room
    leaveInvite()
    if(matches&&session.scene&&!session.owner)watch()
   }
   ready=true
   if(session&&panel==='cuenta')await devicesList()
   if(panel==='equipo'&&team())await loadBoard()
  }).finally(()=>{ready=true;pulse()})
 }
 window.addEventListener('pageshow',e=>{if(e.persisted)location.reload()})
 document.addEventListener('visibilitychange',()=>{
  if(!document.hidden&&session){
   if(panel==='modelo')run(refreshSession)
   else onPanel()
  }
 })

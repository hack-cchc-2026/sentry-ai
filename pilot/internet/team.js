let board,tab='drawing',previousBoard='',submitting=false
 function resetBoard(){
  board=null
  previousBoard=''
  visible('teamBody',false)
  text('teamMsg','Acceso cerrado.')
  for(const key of ['sheetState','liveAlerts','revisions','messages','lots','teamCuts','trace','costs'])id(key).replaceChildren()
  for(const form of id('teamBody').querySelectorAll('form'))form.reset()
 }
 function choose(name){
  tab=name
  for(const b of id('teamTools').querySelectorAll('[data-tab]'))b.classList.toggle('active',b.dataset.tab===name)
  id('teamBody').querySelectorAll('.workPane').forEach(el=>el.hidden=el.id!==name)
 }
 for(const b of id('teamTools').querySelectorAll('[data-tab]'))b.onclick=()=>choose(b.dataset.tab)
 function addLine(key,title,description){
  const item=node('article','')
  item.append(node('strong',title),node('p',description))
  id(key).append(item)
  return item
 }
 function submit(task){
  if(submitting)return
  submitting=true
  run(async()=>{
   text('teamMsg','Guardando…')
   const status=await task()
   await loadBoard()
   if(typeof status==='string')text('teamMsg',status)
  }).finally(()=>{submitting=false})
 }
 function form(name,task){
  id(name).onsubmit=e=>{
   e.preventDefault()
   const el=e.currentTarget
   const obj=Object.fromEntries(new FormData(el))
   submit(async()=>{
    const status=await task(obj)
    el.reset()
    return status
   })
  }
 }
 function renderDrawing(plan){
  const {current,archived,pauses,alerts,plans}=plan
  const top=addLine('sheetState','Pasillo · EL-01 · '+current+' vigente',plan.coverage)
  for(const revision of [current,...archived.slice().reverse()]){
   top.append(button('Abrir '+revision,()=>submit(async()=>{
    const result=await request('open',{revision})
    return result.status||'Revisión consultada.'
   }),revision===current?'load':'ghost'))
  }
  for(const a of pauses){
   const row=addLine('liveAlerts','Confirmación en pausa · '+a.used+' → '+a.approved,
    a.reason+' '+a.created_utc+' UTC · '+(a.ack?'Acuse registrado. Falta la decisión del encargado.':'Sin acuse.'))
   if(manager())row.append(a.ack?button('Revisar pausa',()=>{
    const note=prompt('Motivo de la revisión. Solo habilita la confirmación en la aplicación.')
    if(note)submit(()=>request('resolve',{id:a.id,note,revision:current}))
   }):button('Registrar acuse',()=>submit(()=>request('ack',{id:a.id}))))
  }
  for(const a of alerts.filter(a=>a.review))addLine('liveAlerts','Revisada · '+a.used+' → '+a.approved,a.review.note+' · '+a.review.utc+' UTC')
  const select=id('calculate').elements.revision
  const before=select.value
  select.replaceChildren()
  visible('newSheet',manager())
  for(const [revision,d] of Object.entries(plans)){
   const row=addLine('revisions',revision+' · '+d.state,d.origin+' · '+d.lines+' líneas · '+d.unit+' · '+d.sha256.slice(0,12))
   const svg=document.createElementNS('http://www.w3.org/2000/svg','svg')
   const xs=d.segments.flatMap(v=>[v[0],v[2]]),ys=d.segments.flatMap(v=>[-v[1],-v[3]])
   const x=Math.min(...xs),y=Math.min(...ys),w=Math.max(...xs)-x,h=Math.max(...ys)-y,p=Math.max(w,h)*.05
   svg.setAttribute('viewBox',[x-p,y-p,w+2*p,h+2*p].join(' '))
   svg.setAttribute('aria-label','Vista del plano '+revision)
   const path=document.createElementNS(svg.namespaceURI,'path')
   path.setAttribute('d',d.segments.map(([x,y,a,b])=>'M'+x+' '+(-y)+'L'+a+' '+(-b)).join(''))
   path.setAttribute('vector-effect','non-scaling-stroke')
   svg.append(path)
   row.append(svg)
   if(manager()&&d.state==='Pendiente de aprobación'&&d.previous===current){
    select.add(new Option(revision,revision))
    row.append(button('Publicar '+revision,()=>{
     if(confirm('¿Sustituir '+current+' por '+revision+' en la obra de prueba?'))submit(()=>request('publish',{revision,previous:current,sha256:d.sha256,confirmed:true}))
    }))
   }
  }
  if([...select.options].some(o=>o.value===before))select.value=before
  visible('calculate',!!select.length)
  visible('budgetEmpty',!select.length)
 }
 function lot(event,lot,data){
  const payload={event,lot,request:crypto.randomUUID(),data}
  return request('lot',payload)
 }
 function renderStock(lots){
  visible('receive',!manager())
  if(!lots.length)text('lots','Sin lotes recibidos.')
  for(const l of lots){
   const row=addLine('lots',l.lot+' · '+(l.apto?'Liberado':'Retenido')+' · '+(l.apto?l.cantidad-l.reservado:0)+' ud disponibles',
    l.spec+' · Saldo '+l.cantidad+' · '+(l.finding||l.evidence||'Sin evidencia'))
   function option(title,event,make){
    row.append(button(title,()=>{const data=make();if(data)submit(()=>lot(event,l.lot,data))}))
   }
   if(manager()){
    if(!l.apto&&!l.finding&&l.evidence)option('Liberar','release',()=>{
     const reason=prompt('Motivo de liberación tras verificar '+l.evidence)
     return reason&&{reason,spec:l.spec,evidence:l.evidence}
    })
    option('Retener','hold',()=>{const reason=prompt('Motivo de retención');return reason&&{reason}})
   }else{
    if(!l.apto)option('Inspeccionar','inspect',()=>{
     const evidence=prompt('Identificador de evidencia de prueba')
     return evidence&&{spec:l.spec,evidence,matches:confirm('¿Cumple '+l.spec+'? Cancelar indica discrepancia.')}
    })
    if(l.apto)option('Instalar','install',()=>{
     const quantity=Number(prompt('Unidades instaladas')),zone=quantity&&prompt('Zona de instalación')
     return zone&&{zone,quantity}
    })
   }
   row.append(button('Historial',()=>run(async()=>{
    const r=await request('events',{lot:l.lot})
    const events={inspect:'Inspección',receive:'Recepción',release:'Liberación',install:'Instalación',hold:'Retención',correct:'Corrección'}
    id('trace').replaceChildren(node('h2',l.lot))
    for(const e of r.events)addLine('trace',events[e.event]+' · '+e.utc+' UTC',[e.actor,e.details.zone,e.details.reason,e.details.evidence,e.available+' disponibles'].filter(Boolean).join(' · '))
    id('trace').scrollIntoView()
   })))
  }
 }
 async function loadBoard(){
  boardAt=Date.now()
  if(!team())return
  const data=await request('board')
  checkAt=Date.now()
  const stamp=JSON.stringify(data)
  visible('teamBody',true)
  text('teamMsg',roleName[session.access]+' · Actualizado a las '+clock(Date.now()/1000))
  if(stamp===previousBoard)return
  board=data
  for(const key of ['sheetState','liveAlerts','revisions','messages','lots','teamCuts','costs'])id(key).replaceChildren()
  visible('budgetAccess',manager())
  choose(tab==='quote'&&!manager()?'drawing':tab)
  renderDrawing(board.plan)
  renderStock(board.lots)
  for(const r of data.progress){
   const row=addLine('teamCuts',r.activity+' · '+(100*r.done/r.total).toLocaleString('es-CL',{maximumFractionDigits:1})+' %',
    r.done+' de '+r.total+' '+r.unit+' · '+r.ref+' · '+r.stamp+' UTC')
   const bar=node('progress','')
   bar.max=r.total
   bar.value=r.done
   row.append(bar)
  }
  for(const r of data.chat.messages.slice().reverse())addLine('messages',r.author+' · '+r.stamp+' UTC',r.text)
  for(const r of data.estimates||[]){
   const est=r.solicitud.resultado
   addLine('costs',est.propuesta+' · '+est.presupuesto.estado,(est.presupuesto.total==null?'Importe pendiente':'CLP '+est.presupuesto.total.toLocaleString('es-CL'))+' · '+r.utc+' UTC')
  }
  previousBoard=stamp
 }
 id('refreshBoard').onclick=()=>run(loadBoard)
 form('take',({activity,unit,ref,total,done})=>request('capture',{activity,unit,ref,total:+total,done:+done}))
 form('sendTeam',({body})=>request('post',{body,channel:'general'}))
 form('receive',({lot:code,quantity})=>lot('receive',code,{quantity:+quantity,material:'panel'}))
 form('uploadDraft',async({revision,origin,source})=>{
  if(source.size>100000)throw Object.assign(new Error('El archivo supera los 100 KB.'),{status:413})
  await request('register',{revision,origin,previous:board.plan.current,text:await source.text()})
  return 'Registrado para revisión.'
 })
 form('calculate',({revision,initial,count,stock,buy,labor,redo})=>{
  const today=new Date().toISOString().slice(0,10)
  return request('save',{id:crypto.randomUUID(),input:{
   propuesta:revision,vigente:board.plan.current,moneda:'CLP',base:'neto sin IVA',inicial:+initial,
   corte:today,necesario:today,mano_obra:+labor,costo_retrabajo:+redo,
   elementos:[{id:'paneles',material:'panel',unidad:'ud',antes:0,después:+count,rehacer:0}],
   precios:{panel:{unidad:'ud',compra:+buy,stock:+stock,fecha:today}}}})
 })

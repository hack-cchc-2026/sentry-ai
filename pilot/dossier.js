'use strict'
const towerBook=(()=>{
 const {records,offices,cite,day}=archiveTower
 const tower=$('reportTower'),list=$('history')
 let index=records.length-1
 function show(i,update){
  if(i<0||i>=records.length)return
  index=i
  $('earlier').disabled=i===0
  $('later').disabled=i===records.length-1
  const r=records[i]
  $('reportHeight').textContent=r.h+' m'
  $('reportDate').textContent=day(r.date)
  $('reportDate').dateTime=r.date
  $('reportDelta').textContent=i?'+'+(r.h-records[i-1].h)+' m desde el anterior':'Primer registro de la serie'
  $('reportText').textContent=r.note
  tower.setAttribute('aria-label','Corte ilustrativo a '+r.h+' m · '+day(r.date))
  archiveTower.selected(list,i)
  cite($('reportSource'),r.source)
  window.renderReport(tower,r.h)
  if(update){
   const url=new URL(location.href)
   url.searchParams.set('hito',r.date)
   history.replaceState({},'',url)
  }
 }
 records.forEach((r,i)=>{
  const b=add(list,'button','')
  const date=add(b,'time',day(r.date))
  date.dateTime=r.date
  const line=add(b,'span','')
  line.style.setProperty('--h',100*r.h/costanera.height+'%')
  add(b,'b',r.h+' m')
  b.onclick=()=>show(i,true)
 })
 function fromURL(){
  const date=new URLSearchParams(location.search).get('hito')
  const found=records.findIndex(r=>r.date===date)
  show(found===-1?records.length-1:found,false)
 }
 window.addEventListener('popstate',fromURL)
 new ResizeObserver(()=>window.renderReport(tower,records[index].h)).observe(tower)
 fromURL()
 $('earlier').onclick=()=>show(index-1,true)
 $('later').onclick=()=>show(index+1,true)
 $('openCut').onclick=()=>{
  $('reset').click()
  $('cut').value=records[index].h
  $('cut').dispatchEvent(new Event('input'))
 }
 const rooms=offices.map(([id,area])=>{
  const b=add($('floorPlan'),'button',id)
  add(b,'span',area+' m²')
  b.onclick=()=>{
   for(const other of rooms)other.setAttribute('aria-pressed',String(other===b))
   $('officeDetail').textContent='Oficina '+id+' · '+area+' m²'
  }
  return b
 })
 rooms[0].click()
 // Counts only. No raw addresses, locations or device identifiers in this build.
 // 5 dB intervals, left-closed. Verified against the source ZIP in test_real.py.
 const counts=[7,7,21,36,44,36,12,2,1]
 counts.forEach((n,i)=>{
  const col=add($('histogram'),'div','')
  col.setAttribute('aria-label',(40+i*5)+' a menos de '+(45+i*5)+' dB(A), '+n+' estaciones')
  add(col,'b',n)
  add(col,'i','').style.height=n*100/Math.max(...counts)+'%'
  add(col,'span',String(40+i*5))
 })
 function reply(q,card){
  const say=(text,source)=>{
   add(card,'p',text)
   add(card,'small','Gran Torre Santiago · Archivo histórico')
   cite(add(card,'div',''),source)
  }
  if(/ruido|acustic|sonometro/.test(q)){
   add(card,'p','No hay registros acústicos de la torre. En Ruido puedes importar tu archivo por punto de medición.')
   return
  }
  if(/avance actual|en vivo|porcentaje|certifica|avance hoy|%/.test(q)){
   add(card,'p','Falta un registro de ejecución verificado. Los hitos de altura solo documentan cómo creció la estructura entre 2010 y 2012.')
   return
  }
  if(/presupuesto|costo|inversion|financ/.test(q))return say('En 2011 se estimaron más de US$ 1.000 millones para todo el complejo. Falta el costo final de la torre por separado.','budget')
  if(/oficina|34|plano/.test(q))return say('La propuesta del piso 34 incluye '+offices.map(([id,a])=>id+' de '+a+' m²').join(', ')+'. Se requiere una lámina aprobada para trabajar en obra.','floor')
  if(/hormigon|fundacion|acero|nucleo/.test(q))return say('La losa de fundación mide 52,8 × 52,8 m y tiene 3 m de espesor. Se informaron 9.000 m³ de hormigón H50 y 220.000 kg de acero. El núcleo de planta tipo mide 26,8 × 24,6 m.','structure')
  if(/arquitect|ubicacion|donde/.test(q))return say('La Gran Torre Santiago de Pelli Clarke & Partners se ubica en Providencia, Santiago de Chile. La ficha de arquitectura indica 2014 como año de término.','architecture')
  if(/termin|finaliz|culmin/.test(q)){
   say('La obra gruesa culminó el 14 de febrero de 2012. El estudio de arquitectura registra 2014 como año de término del proyecto.','top')
   cite(add(card,'div',''),'architecture')
   return
  }
  const year=q.match(/\b(?:19|20)\d{2}\b/)?.[0]
  const target=q.match(/\b(160|205|226|280|300)\b/)?.[1]
  if(year||target||/alto|altura|avance|hito|constru|metros/.test(q)){
   const result=records.filter(r=>(!year||r.date.startsWith(year))&&(!target||r.h===Number(target)))
   if(!result.length)return add(card,'p','No hay una altura registrada para esa consulta.')
   add(card,'p',result.map(r=>day(r.date)+' · '+r.h+' m').join('\n'))
   for(const id of new Set(result.map(r=>r.source)))cite(add(card,'div',''),id)
   return
  }
  add(card,'p','Puedo consultar alturas por año, la fundación, las oficinas del piso 34 o la inversión del complejo.')
 }
 return {reply}
})()

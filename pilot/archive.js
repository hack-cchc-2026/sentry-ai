'use strict'
// Cut heights reported during construction, not completion ratios. Dates are
// publication dates unless the source identifies a specific earlier event.
const archiveTower=(()=>{
 const sources={
  architecture:['Pelli Clarke & Partners · Gran Torre Santiago','https://pcparch.com/es/work/gran-torre-santiago'],
  structure:['Revista BiT 86 · septiembre de 2012, pp. 32–35','https://www.cdt.cl/wp-content/uploads/2020/04/BiT-86-Septiembre-2012.pdf#page=32'],
  floor:['Office Hub Costanera · propuesta del piso 34','https://officehubcostanera.cl/sites/default/files/2024-01/Brochure%20Pisos%20Habilitados%20copia.pdf#page=8'],
  sep:['La Tercera · 9 sep 2010','https://www.latercera.com/diario-impreso/proyecto-costanera-center-finaliza-obra-gruesa-del-mall-y-torre-llega-a-piso-41/'],
  nov:['La Tercera · 4 nov 2010','https://www.latercera.com/diario-impreso/costanera-center-supera-altura-de-titanium-y-paulmann-anuncia-que-construira-tunel/'],
  dec:['La Tercera · 30 dic 2011','https://www.latercera.com/noticia/costanera-center-un-gigante-que-despierta/'],
  top:['La Tercera · 14 feb 2012','https://www.latercera.com/noticia/costanera-center-alcanza-su-altura-maxima-y-culmina-etapa-de-obra-gruesa/'],
  budget:['Emol · 21 oct 2011','https://www.emol.com/noticias/economia/2011/10/21/509197/horst-paulmann-reconoce-que-el-costo-total-de-costanera-center-superara-los-us-1000-millones.html'],
  zone:['La Tercera · 11 sep 2011','https://www.latercera.com/diario-impreso/costanera-center-como-se-construye-el-proyecto-comercial-mas-grande-del-pais/']
 }
 const records=[
  {date:'2010-09-09',h:160,source:'sep',note:'Las obras de la torre llegaban al piso 41.'},
  {date:'2010-11-04',h:205,source:'nov',note:'La estructura ya superaba los 200 m y la altura de la torre Titanium.'},
  {date:'2011-04-12',h:226,source:'dec',note:'La torre superó a las dos torres de Parque Central, en Caracas. El informe de diciembre recoge este hito de abril.'},
  {date:'2011-12-30',h:280,source:'dec',note:'El equipo trabajaba en la parte superior de la torre para terminar la corona.'},
  {date:'2012-02-14',h:300,source:'top',note:'La instalación de la última pieza de acero marcó el cierre de la obra gruesa.'}
 ]
 const offices=[['34A',385],['34B',396],['34C',290],['34D',395]]
 const day=date=>new Date(date+'T12:00:00Z').toLocaleDateString('es-CL',{timeZone:'UTC',day:'numeric',month:'short',year:'numeric'}).replaceAll(' de ',' ').replaceAll('.','')
 function cite(box,id){
  const [title,url]=sources[id]
  box.replaceChildren()
  // WebView2 blocks external navigations. Offer a selectable URL there.
  if(location.hash==='#win32'||window.parent!==window){
   const entry=document.createElement('details')
   const label=document.createElement('summary')
   label.textContent=title
   const address=document.createElement('span')
   address.textContent=url
   entry.append(label,address)
   box.append(entry)
  }else{
   const a=document.createElement('a')
   a.href=url;a.target='_blank';a.rel='noopener noreferrer';a.textContent=title+' ↗'
   box.append(a)
  }
  box.classList.add('citation')
 }
 function choices(parent,select){
  records.forEach((r,i)=>{
   const b=document.createElement('button')
   b.type='button'
   b.textContent=r.h+' m'
   b.setAttribute('aria-label',day(r.date)+' · '+r.h+' m')
   b.title=day(r.date)
   b.onclick=()=>select(i)
   parent.append(b)
  })
 }
 function selected(parent,index){
  Array.from(parent.children).forEach((b,i)=>b.setAttribute('aria-pressed',String(i===index)))
 }
 return {records,offices,day,cite,choices,selected}
})()

// Shared interactions for the Windows, web and single-scan phone viewers.
;(()=>{
 const node=id=>document.getElementById(id)
 const {records,day,cite,choices,selected}=archiveTower
 const cut=node('cut'),row=node('cuts')
 function choose(i){
  cut.value=records[i].h
  cut.dispatchEvent(new Event('input'))
 }
 function describe(){
  const index=records.findIndex(r=>r.h===+cut.value)
  const r=records[index]
  selected(row,index)
  node('cutDate').textContent=r?day(r.date)+' · '+r.note:'Corte libre · Sin registro histórico a esta altura.'
  cite(node('cutSource'),r?.source||'architecture')
 }
 choices(row,choose)
 cut.addEventListener('input',describe)
 describe()
 for(const el of document.querySelectorAll('[data-source]'))cite(el,el.dataset.source)
})()

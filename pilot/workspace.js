'use strict'
// The same panels serve new windows, bookmarks and the original WebView host.
const views=new Map([...document.querySelectorAll('main>section')].map(el=>[el.id,el]))
const insideHost=window.parent!==window
if(insideHost) document.documentElement.classList.add('embedded')
const menu=$('tools')
$('openTools').onclick=()=>menu.showModal()
menu.addEventListener('click',e=>{if(e.target===menu)menu.close()})
const desktop=location.hash==='#win32'&&!insideHost
document.documentElement.classList.toggle('desktop',desktop)
if(desktop){
 desktopSurface(document)
 document.querySelectorAll('a[href="/ar.html"]').forEach(a=>a.hash='win32')
}
function showPanel(id,update=true){
 if(!views.has(id))id='inicio'
 if(menu.open)menu.close()
 for(const [key,el] of views)el.hidden=key!==id
 for(const button of document.querySelectorAll('[data-panel]')){
  const current=button.dataset.panel===id
  button.classList.toggle('active',current)
  if(current)button.setAttribute('aria-current','page')
  else button.removeAttribute('aria-current')
 }
 if(id==='planos')$('planos').insertBefore($('sheetTools'),$('offices'))
 if(id==='predio')$('siteFile').append($('sheetTools'))
 $('msg').textContent=''
 if(update){
  const target=new URL(location.href)
  target.searchParams.set('panel',id)
  history.pushState({},'',target)
 }
 window.scrollTo(0,0)
}
document.querySelectorAll('[data-panel]').forEach(b=>b.addEventListener('click',e=>{
 e.preventDefault()
 showPanel(b.dataset.panel)
}))
function route(){
 const view=new URLSearchParams(location.search).get('panel')
 showPanel(view||(location.hash==='#win32'?'inicio':'avance'),false)
}
window.addEventListener('popstate',route)
route()

function density(value){
 const compact=value==='compact'
 document.documentElement.classList.toggle('compact',compact)
 $('density').value=compact?'compact':'normal'
}
try{density(localStorage.getItem('sentry-density'))}catch{density('normal')}
$('density').onchange=e=>{
 density(e.target.value)
 try{localStorage.setItem('sentry-density',e.target.value)}catch{}
}
$('clearSession').onclick=()=>location.reload()
$('windowHelp').hidden=location.hash!=='#win32'
function renderPublicTools(projects){
 const usd=new Intl.NumberFormat('es-CL',{style:'currency',currency:'USD',maximumFractionDigits:0})
 for(const project of projects){
  const row=add($('funds'),'article','')
  add(row,'small',project.area+' · #'+project.id+' · '+project.updated)
  add(row,'h2',project.name)
  add(row,'strong',usd.format(project.funding))
  $('chatProject').add(new Option(project.name,project.id))
 }
 window.addEventListener('selected-project',e=>{
  const p=e.detail
  $('homeName').textContent=p?p.name:'Gran Torre Santiago'
  $('homeValue').textContent=p?number(p.phases[2][0])+' %':'300 m'
  $('homeDate').textContent=p?'Construcción informada · '+p.updated:'Cinco hitos de obra · 2010–2012'
  $('chatProject').value=p?p.id:'costanera'
  $('queryScope').textContent=$('homeName').textContent
  $('ask').placeholder=p?'¿Cuándo termina la construcción?':'¿Qué altura tenía en 2011?'
  $('question').placeholder=p?'Pregunta por el avance o el financiamiento':'Pregunta por la torre, sus planos o sus hitos'
  const suggestions=$('suggestions')
  suggestions.replaceChildren()
  for(const query of p?['¿Cuándo termina la construcción?','¿Qué financiamiento tiene?']:['Altura en 2011','Oficinas del piso 34','Hormigón de la fundación']){
   add(suggestions,'button',query).onclick=()=>{
    $('ask').value=query
    $('askForm').requestSubmit()
   }
  }
 })
 $('chatProject').onchange=()=>{
  $('parkPick').value=$('chatProject').value
  $('parkPick').dispatchEvent(new Event('change'))
 }
 $('askForm').onsubmit=e=>{
  e.preventDefault()
  const project=projects.find(x=>x.id===$('chatProject').value)
  const question=$('ask').value.trim()
  if(!question)return
  const q=question.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'')
  const aliases=[
   ['costanera',/costanera|gran torre santiago/],['9966',/penn south|9966/],
   ['9368',/east river|9368/],['9661',/drenaje|drainage|9661/],['10454',/escalera|staircase|10454/]
  ]
  const mentions=aliases.filter(([,pattern])=>pattern.test(q))
  if(mentions.some(([id])=>id!==$('chatProject').value)){
   const card=add($('answers'),'article','')
   add(card,'b',question)
   add(card,'p','La consulta menciona otra obra. Selecciona ese proyecto antes de consultar sus registros.')
   $('answers').prepend(card)
   return
  }
  if(!project){
   const card=add($('answers'),'article','')
   add(card,'b',question)
   towerBook.reply(q,card)
   $('answers').prepend(card)
   $('ask').value=''
   return
  }
  const phase=q.includes('diseno')?0:q.includes('procur')?1:2
  const [pct,start,end,adjusted,actual]=project.phases[phase]
  const label=['Diseño','Procuración','Construcción'][phase]
  const answer=/presupuesto|costo|dinero|fondo|financ/.test(q)?
    'Financiamiento publicado de '+usd.format(project.funding)+'. Sin desglose de gasto ejecutado.':
    /avance|porcentaje|plazo|fecha|inicio|comien|termin|fin|constru|fase|diseno|procur/.test(q)?
    [label+' al '+number(pct)+' %',start&&'Inicio '+start,end&&'Fin previsto '+end,adjusted&&'Fin ajustado '+adjusted,actual?'Fin real '+actual:'Sin fecha de fin real publicada'].filter(Boolean).join(' · '):
    'El archivo solo contiene avance, fechas de fase y financiación. Prueba con «¿Cuándo termina la construcción?».'
  const card=add($('answers'),'article','')
  add(card,'b',question)
  add(card,'p',answer)
  add(card,'small',project.name+' · NYC Parks #'+project.id+' · '+project.updated)
  $('answers').prepend(card)
  $('ask').value=''
 }
 $('askForm').querySelector('button').disabled=false
 $('consult').querySelector('button').disabled=false
 $('consult').onsubmit=e=>{
  e.preventDefault()
  if(!$('question').value.trim())return
  $('ask').value=$('question').value
  $('question').value=''
  showPanel('chat')
  $('askForm').requestSubmit()
 }
 $('question').onkeydown=e=>{
  if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){
   e.preventDefault()
   $('consult').requestSubmit()
  }
 }
}
window.addEventListener('projects-ready',e=>renderPublicTools(e.detail))

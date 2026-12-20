(()=>{
 const node=id=>document.getElementById(id)
 const day=s=>s?new Date(s+'T00:00:00Z').toLocaleDateString('es-CL',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'}):'Sin publicar'
 const pct=n=>n.toLocaleString('es-CL',{minimumFractionDigits:1,maximumFractionDigits:2})+' %'
 const pick=node('parkPick')
 function render(project){
  node('parkTitle').textContent=project.name
  node('parkMeta').textContent=project.area+' · NYC Parks · #'+project.id
  node('parkDate').textContent='Actualizado el '+day(project.updated)
  node('parkValue').textContent=pct(project.phases[2][0])
  const box=node('phaseList')
  box.replaceChildren()
  project.phases.forEach(([value,start,end,adjusted,actual],i)=>{
   const card=document.createElement('article')
   function line(tag,text){const el=document.createElement(tag);el.textContent=text;card.append(el);return el}
   const name=['Diseño','Procuración','Construcción'][i]
   line('b',name).append(Object.assign(document.createElement('span'),{textContent:pct(value)}))
   const bar=line('progress','')
   bar.max=100;bar.value=value;bar.setAttribute('aria-label',name)
   const dates=document.createElement('dl')
   for(const [label,date] of [['Inicio',start],['Fin previsto',end],['Fin ajustado',adjusted],['Fin real',actual]]){
    const pair=document.createElement('div')
    for(const [tag,text] of [['dt',label],['dd',day(date)]])pair.append(Object.assign(document.createElement(tag),{textContent:text}))
    dates.append(pair)
   }
   card.append(dates)
   if(actual&&end){
    const days=(Date.parse(actual)-Date.parse(end))/86400000
    line('small',days===0?'Terminó en la fecha prevista':Math.abs(days)+' días '+(days<0?'antes':'después')+' de lo previsto')
   }
   box.append(card)
  })
 }
 function load(projects){
  for(const p of projects)pick.add(new Option(p.name,p.id))
  pick.onchange=()=>{
   const p=projects.find(p=>p.id===pick.value)
   node('chronicle').hidden=!!p
   node('nyc').hidden=!p
   if(p)render(p)
   window.dispatchEvent(new CustomEvent('selected-project',{detail:p}))
  }
  window.dispatchEvent(new CustomEvent('projects-ready',{detail:projects}))
  pick.onchange()
 }
 fetch('/parks.json').then(r=>{
  if(!r.ok)throw Error()
  return r.json()
 }).then(load,()=>{
  node('projectLoad').textContent='NYC Parks no está disponible. Todavía puedes consultar los hitos de la torre.'
  load([])
 })
})()

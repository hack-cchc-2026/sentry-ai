// Render only server-validated coordinates. Never embed an uploaded file as HTML.
function renderDrawing(s,manager) {
  const holder=el('drawing')
  holder.replaceChildren()
  el('register').hidden=!manager
  el('previous').value=s.current
  el('cad').hidden=false
  el('versions').textContent='Obsoletas: '+s.archived.join(', ')
  for(const [revision,p] of Object.entries(s.plans)){
    const row=add(el('plans'),[p.id,p.zone,p.previous+' → '+revision,p.origin,p.unit,p.scale,p.state].join(' · ')+' ')
    if(p.state!=='Plano obsoleto')
      add(row,'Ver '+revision,'button').onclick=()=>send('open',{revision})
  }
  if(!s.view) return
  const p=s.view
  add(holder,[s.site,p.zone,p.id,p.revision,p.state].join(' · '),'strong')
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg')
  svg.setAttribute('role','img')
  svg.setAttribute('aria-label','Trazado '+p.id+' '+p.revision)
  svg.style.cssText='background-color:#17181b;background-image:linear-gradient(#ffffff09 1px,transparent 1px),linear-gradient(90deg,#ffffff09 1px,transparent 1px);background-size:20px 20px;width:100%;height:260px;border-radius:12px'
  const xs=[],ys=[]
  for(const [x,y,u,v] of p.segments){
    xs.push(x,u)
    ys.push(-y,-v)
    const line=document.createElementNS(svg.namespaceURI,'line')
    for(const [key,value] of Object.entries({x1:x,y1:-y,x2:u,y2:-v,stroke:'#eed5a8',
          'stroke-width':2,'vector-effect':'non-scaling-stroke'})) line.setAttribute(key,value)
    svg.append(line)
  }
  const left=Math.min(...xs),top=Math.min(...ys)
  const width=Math.max(...xs)-left,height=Math.max(...ys)-top
  const pad=Math.max(width,height)*0.08
  svg.setAttribute('viewBox',[left-pad,top-pad,width+2*pad,height+2*pad].join(' '))
  holder.append(svg)
  add(holder,p.lines+' líneas · '+p.unit+' · Escala: '+p.scale+' · Vista ajustada a pantalla')
  add(holder,'Origen: '+p.origin+' · Huella SHA-256: '+p.sha256)
  if(manager && p.state==='Pendiente de aprobación' && p.previous===s.current){
    const label=add(holder,'','label')
    const box=add(label,'','input')
    box.type='checkbox'
    label.append(' Revisé '+p.revision+' y autorizo sustituir '+p.previous)
    const publish=add(holder,'Publicar como plano vigente','button')
    publish.disabled=true
    box.onchange=()=>publish.disabled=!box.checked
    publish.onclick=()=>{
      if(!box.checked) return
      publish.disabled=true
      send('publish',{revision:p.revision,previous:p.previous,sha256:p.sha256,confirmed:true})
    }
  }
}

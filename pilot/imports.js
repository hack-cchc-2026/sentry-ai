// Imports from the public NYC Parks snapshot, stored only in this tab.
function localPhases(lines, box) {
 const formats = {
  schedule: 'proyecto_id,titulo,fase,fase_es,estado_fase,porcentaje_completado,fecha_inicio,fecha_fin_prevista,fecha_fin_ajustada,fecha_fin_real,desviacion_fin_real_vs_previsto_dias,desviacion_fin_real_vs_ajustado_dias,campos_origen_inicio,campos_origen_fin_previsto,campos_origen_fin_ajustado,campos_origen_fin_real,ultima_actualizacion,trackerid_fuente',
  report: 'proyecto_id,titulo,fase_actual,porcentaje_diseno,porcentaje_procuracion,porcentaje_construccion,ultima_actualizacion_informada,fuente_campo_avance_construccion,fuente',
  comparison: 'trackerid,title,borough,currentphase,designpercentcomplete,procurementpercentcomplete,constructionpercentcomplete,constructionstart,constructionprojectedcom,constructionadjustedcompletion,lastupdated,totalfunding,designprojectedcompletion,designactualcompletion,procurementprojectedcompletion,procurementactualcompletion,es_principal'
 }
 const header=lines[0]||[]
 const format=Object.keys(formats).find(k=>formats[k]===header.join(','))
 if(!format)return false
 const phases=['design','procurement','construction']
 const labels=['Diseño','Procuración','Construcción']
 const projects=new Map()
 function require(ok) {
  if(!ok)throw Error('Revisa el CSV de avance. Comprueba fechas, porcentajes, obra y fases duplicadas o incompletas.')
 }
 function checkDate(d) {
  require(/^\d{4}-\d\d-\d\d$/.test(d)&&Number.isFinite(Date.parse(d))&&new Date(d).toISOString().slice(0,10)===d)
 }
 require(lines.length>1&&lines.length<=301)
 for(const line of lines.slice(1)){
  require(line.length===header.length)
  const row=Object.fromEntries(header.map((key,i)=>[key,line[i].trim()]))
  const id=line[0].trim(),name=line[1].trim()
  const date=row.ultima_actualizacion||row.ultima_actualizacion_informada||row.lastupdated
  checkDate(date)
  require(/^\d+$/.test(id)&&name)
  if(!projects.has(id)) projects.set(id,{name,date,items:[]})
  const project=projects.get(id)
  require(project.name===name&&project.date===date)
  function phase(i,value,start,end,adjusted,actual){
   require(i>=0&&!project.items[i]&&/^\d+(\.\d+)?$/.test(value)&&+value<=100)
   const dates=[start,end,adjusted,actual]
   dates.filter(Boolean).forEach(checkDate)
   require(!start||!actual||start<=actual)
   project.items[i]={value:+value,dates}
  }
  if(format==='schedule'){
   require(id===row.trackerid_fuente)
   phase(phases.indexOf(row.fase),row.porcentaje_completado,row.fecha_inicio,row.fecha_fin_prevista,row.fecha_fin_ajustada,row.fecha_fin_real)
  }else if(format==='report'){
   phase(0,row.porcentaje_diseno)
   phase(1,row.porcentaje_procuracion)
   phase(2,row.porcentaje_construccion)
  }else{
   phase(0,row.designpercentcomplete,null,row.designprojectedcompletion,null,row.designactualcompletion)
   phase(1,row.procurementpercentcomplete,null,row.procurementprojectedcompletion,null,row.procurementactualcompletion)
   phase(2,row.constructionpercentcomplete,row.constructionstart,row.constructionprojectedcom,row.constructionadjustedcompletion)
  }
 }
 for(const project of projects.values())require(project.items.filter(Boolean).length===3)
 add(box,'p','Archivo local · Porcentajes declarados por fase, sin validación independiente.')
 for(const [id,project] of projects){
  const panel=add(box,'article','')
  add(panel,'small','#'+id+' · '+project.date)
  add(panel,'h2',project.name)
  project.items.forEach(({value,dates},i)=>{
   const label=labels[i]+' · '+number(value)+' %'
   add(panel,'b',label)
   const bar=add(panel,'progress','')
   bar.max=100;bar.value=value;bar.setAttribute('aria-label',label)
   const details=dates.map((v,j)=>v?['Inicio','Fin previsto','Fin ajustado','Fin real'][j]+' '+v:'').filter(Boolean)
   if(details.length)add(panel,'p',details.join(' · '))
  })
 }
 return true
}

// Plan outlines use the coordinates in the file, never a geocoder or a tile server.
function showFootprints(input,box){
 const data=JSON.parse(input)
 const features=data.features
 if(data.type!=='FeatureCollection'||!Array.isArray(features)||!features.length||features.length>5000)
  throw Error('Usa un GeoJSON de hasta 5.000 huellas poligonales.')
 let minX=Infinity,maxX=-Infinity,minY=Infinity,maxY=-Infinity,count=0
 for(const feature of features){
  const geo=feature?.geometry
  if(geo?.type!=='Polygon'||!Array.isArray(geo.coordinates)||!geo.coordinates.length)throw Error('Solo se admiten polígonos GeoJSON.')
  for(const ring of geo.coordinates){
   if(!Array.isArray(ring)||ring.length<4)throw Error('Contorno incompleto.')
   for(const pt of ring){
    if(!Array.isArray(pt)||pt.length!==2||!pt.every(Number.isFinite)||Math.abs(pt[0])>180||Math.abs(pt[1])>85||++count>100000)throw Error('Coordenadas o tamaño no admitidos.')
    minX=Math.min(minX,pt[0]);maxX=Math.max(maxX,pt[0])
    minY=Math.min(minY,pt[1]);maxY=Math.max(maxY,pt[1])
   }
   if(ring[0].some((v,i)=>v!==ring[ring.length-1][i]))throw Error('El polígono no está cerrado.')
  }
 }
 if(maxX<=minX||maxY<=minY||maxX-minX>2||maxY-minY>2)throw Error('Selecciona un área urbana local con coordenadas válidas.')
 const projection=Math.cos((minY+maxY)*Math.PI/360)
 const w=(maxX-minX)*projection,h=maxY-minY
 const scale=952/Math.max(w,h)
 const paths=features.map(feature=>{
  const path=new Path2D()
  for(const ring of feature.geometry.coordinates){
   ring.forEach(([x,y],i)=>{
    const a=(1000-w*scale)/2+(x-minX)*projection*scale
    const b=(1000-h*scale)/2+(maxY-y)*scale
    if(i===0)path.moveTo(a,b);else path.lineTo(a,b)
   })
   path.closePath()
  }
  return path
 })
 const osm=features.every(f=>f.properties?.source==='OpenStreetMap')
 add(box,'p',features.length.toLocaleString('es-CL')+' huellas · Norte arriba · Referencia cartográfica sin aprobación de obra')
 const choice=add(box,'select','')
 choice.setAttribute('aria-label','Edificio')
 choice.add(new Option('Ver todos los edificios','-1'))
 const canvas=add(box,'canvas','')
 canvas.width=canvas.height=1000
 canvas.setAttribute('aria-label','Mapa local de huellas. Selecciona un edificio para ver su referencia.')
 const info=add(box,'p','')
 if(osm)add(box,'small','© OpenStreetMap contributors · ODbL 1.0 · openstreetmap.org/copyright')
 const ctx=canvas.getContext('2d')
 const label=i=>{
  const p=features[i].properties||{}
  const name=typeof p.name==='string'&&p.name.trim()?p.name:'Edificio '+(i+1)
  return name+(osm&&p.osm_id?' · OSM '+p.osm_id:'')
 }
 const named=new Set()
 function option(i){
  if(named.has(i))return
  choice.add(new Option(label(i),String(i)));named.add(i)
 }
 features.forEach((f,i)=>{if(f.properties?.name)option(i)})
 function draw(i){
  ctx.fillStyle='#141619';ctx.fillRect(0,0,1000,1000)
  ctx.fillStyle='#727981';ctx.strokeStyle='#b5bac0';ctx.lineWidth=.8
  for(const path of paths){ctx.fill(path,'evenodd');ctx.stroke(path)}
  if(i>=0){
   option(i)
   ctx.fillStyle='#ebc17c';ctx.strokeStyle='#fff3db';ctx.lineWidth=3
   ctx.fill(paths[i],'evenodd');ctx.stroke(paths[i])
  }
  choice.value=String(i)
  info.textContent=i>=0?label(i):'Toca una huella o elige un edificio de la lista.'
 }
 choice.onchange=()=>draw(Number(choice.value))
 canvas.onclick=e=>{
  const r=canvas.getBoundingClientRect()
  const x=(e.clientX-r.left)*1000/r.width,y=(e.clientY-r.top)*1000/r.height
  draw(paths.findIndex(path=>ctx.isPointInPath(path,x,y,'evenodd')))
 }
 draw(-1)
}

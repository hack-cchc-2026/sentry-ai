'use strict'
const $=id=>document.getElementById(id)
function add(parent,tag,text){
 const el=document.createElement(tag)
 el.textContent=text
 parent.append(el)
 return el
}
function read(id,target,show){
 $(id).onchange=async e=>{
  const f=e.target.files[0];if(!f)return
  e.target.value=''
  $(target).replaceChildren()
  if(id==='sound')$('noiseArchive').hidden=true
  if(id==='csv')$('filters').replaceChildren()
  $('msg').textContent=''
  e.target.disabled=true
  try{
   if(f.size>4000000)throw Error('El archivo supera 4 MB.')
   show(await f.text())
  }catch(err){
   $(target).replaceChildren()
   $('msg').textContent=err.message
  }
  finally{e.target.disabled=false}
 }
}
const number=n=>Number(n.toFixed(3)).toLocaleString('es-CL',{maximumFractionDigits:3})
read('csv','result',text=>{
 const lines=grid(text)
 if(localPhases(lines,$("result")))return
 if(lines.shift()?.join(',')!=='obra,fecha,actividad,plano,revision,unidad,total,planificado,ejecutado,evidencia'||!lines.length)throw Error('Usa la plantilla CSV con al menos un registro.')
 const keys=new Set()
 const data=lines.map((line,i)=>{
  const [obra,date,name,plan,rev,unit,total,expected,done,ref]=line.map(x=>x.trim())
  const key=JSON.stringify([obra,date,name,plan])
  if(line.length!==10||!line.every(v=>v.trim())||!/^\d{4}-\d\d-\d\d$/.test(date)||!Number.isFinite(Date.parse(date))||new Date(date).toISOString().slice(0,10)!==date||
   ![total,expected,done].every(v=>/^\d+(\.\d+)?$/.test(v)&&Number(v)<=1e12)||+total<0.000001||+expected>+total||keys.has(key))
   throw Error('Revisa el registro '+(i+1)+'. Comprueba fecha, cantidades, evidencia y duplicados.')
  keys.add(key)
  return {obra,date,name,plan,rev,unit,total:+total,expected:+expected,done:+done,ref}
 })
 const select=label=>{const s=add($('filters'),'select','');s.setAttribute('aria-label',label);return s}
 const site=select('Obra'),date=select('Fecha de corte')
 for(const v of new Set(data.map(r=>r.obra)))site.add(new Option(v,v))
 site.onchange=()=>{
  date.replaceChildren()
  for(const d of [...new Set(data.filter(r=>r.obra===site.value).map(r=>r.date))].sort().reverse())date.add(new Option(d,d))
  date.onchange()
 }
 date.onchange=()=>{
  $('result').replaceChildren()
  const rows=data.filter(r=>r.obra===site.value&&r.date===date.value)
  add($('result'),'p',rows.length+' actividades · '+rows.filter(r=>r.done<r.expected).length+' bajo lo previsto · Respaldo sin verificar')
  for(const r of rows.sort((a,b)=>(b.expected-b.done)/b.total-(a.expected-a.done)/a.total)){
   const el=add($('result'),'article','')
   add(el,'small',r.plan+' · '+r.rev)
   add(el,'h2',r.name)
   add(el,'b',number(100*r.done/r.total)+' % ejecutado · '+number(100*r.expected/r.total)+' % previsto')
   const bar=add(el,'progress','');bar.max=r.total;bar.value=r.done;bar.setAttribute('aria-label',r.name)
   add(el,'div',number(r.done)+' de '+number(r.total)+' '+r.unit+' · Diferencia frente al plan '+number(r.done-r.expected)+' '+r.unit)
   add(el,'small','Referencia · '+r.ref)
  }
 }
 site.onchange()
})
read('sound','readings',text=>{
 if(text.replace(/^\uFEFF/,'').startsWith('station_id,address_text,')){
  const records=grid(text)
  if(records.shift().join(',')!=='station_id,address_text,latitude,longitude,observed_at_utc,observed_at_local_europe_madrid,laeq_db_a,battery_pct,sensor_state,model_guess_derived,source,source_url'||!records.length)throw Error('Formato de estaciones desconocido.')
  const valid=[],seen=new Set()
  for(const row of records){
   const [id,address,,,utc,,db,,,,source]=row
   if(row.length!==12||!id||seen.has(id)||source!=='Ajuntament de Barcelona / Sentilo Connecta BCN')throw Error('Estación duplicada o fuente inválida.')
   seen.add(id)
   if(!db)continue
   if(!Number.isFinite(Date.parse(utc))||!/^\d+(\.\d+)?$/.test(db)||+db>160)throw Error('Lectura inválida.')
   valid.push([id,address,utc,db])
  }
  const box=$('readings')
  add(box,'h2','Barcelona · '+valid.length+' lecturas')
  add(box,'p',seen.size+' estaciones · '+(seen.size-valid.length)+' sin lectura. Archivo histórico del Ajuntament de Barcelona / Sentilo Connecta BCN, independiente de la obra.')
  for(const [id,address,utc,db] of valid){
   const card=add(box,'article','')
   add(card,'b',id+' · '+db+' dB(A)')
   const level=add(card,'meter','')
   level.min=0;level.max=160;level.value=Number(db)
   level.setAttribute('aria-label',id+' · dB(A)')
   add(card,'div',address+' · '+utc)
  }
  return
 }
 const rows=SentryNoise.importCSV(text,text.length)
 const groups=new Map()
 for(const r of rows){if(!groups.has(r.point))groups.set(r.point,[]);groups.get(r.point).push(r)}
 for(const [name,list] of groups){
  const a=SentryNoise.summarize(list,null)
  add($('readings'),'article',name+' · '+number(a.laeq)+' dB(A) · '+list.length+' intervalos · '+a.covered+' s')
 }
})
let imageURL
$('sheet').onchange=async e=>{
 const input=e.target,f=input.files[0]
 if(!f)return
 input.value=''
 input.disabled=true
 if(imageURL)URL.revokeObjectURL(imageURL)
 const img=$('preview'),caption=$('caption'),map=$('map')
 img.hidden=true
 img.removeAttribute('src')
 map.replaceChildren()
 caption.textContent=''
 try{
  if(typeof DXFView!=='undefined'&&/\.dxf$/i.test(f.name)){
   if(f.size>1000000)throw Error('El DXF supera 1 MB.')
   DXFView.show(await f.text(),map)
   caption.textContent=f.name+' · Vista local · Vigencia sin verificar'
   return
  }
  if(/\.geojson$/i.test(f.name)){
   if(f.size>8000000)throw Error('El GeoJSON supera 8 MB.')
   showFootprints(await f.text(),map)
   return
  }
  if(!['image/jpeg','image/png'].includes(f.type)||f.size>20000000)throw Error('Elige una imagen PNG o JPG de hasta 20 MB, o un archivo GeoJSON.')
  img.src=imageURL=URL.createObjectURL(f)
  await img.decode()
  img.hidden=false
  caption.textContent=f.name+' · Vigencia sin verificar'
 }catch(error){
  map.replaceChildren()
  caption.textContent=error.name==='Error'?error.message:'No se pudo leer el archivo. Comprueba su formato.'
 }finally{input.disabled=false}
}

  function grid(s) {
    if (typeof s !== 'string' || s.length > 4e6) throw new Error('El CSV excede el tamaño permitido.');
    s=s.replace(/^\uFEFF/,'');
    const out=[];let row=[],field='',quoted=false,closed=false;
    const save=()=>{
      if(row.length>=20 || field.length>256)throw new Error('Fila o campo demasiado grande.');
      row.push(field);field='';closed=false;
    };
    const line=()=>{save(); if(row.some(Boolean)) out.push(row); if(out.length>5001)throw new Error('Máximo 5.000 filas.'); row=[]};
    for(let i=0;i<s.length;i++){
      const c=s[i],n=s[i+1];
      if(quoted){ if(c==='"'){if(n==='"'){field+='"';i++}else{quoted=false;closed=true}}else{field+=c} continue; }
      if(c===','){save();continue}
      if(c==='\n'||c==='\r'){if(c==='\r'&&n==='\n')i++;line();continue}
      if(closed)throw new Error('CSV inválido: texto después de las comillas.');
      if(c==='"'){if(field)throw new Error('CSV inválido: comillas fuera de lugar.');quoted=true}else field+=c;
    }
    if(quoted) throw new Error('CSV inválido: faltan comillas de cierre.');
    line(); return out;
  }

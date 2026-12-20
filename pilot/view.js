(()=>{
 const noise=location.pathname.includes('/ruido/')
 const tool=noise?'noise':'progress'
 const bar=document.createElement('div')
 bar.style.cssText='display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:12px 0;font:14px system-ui;color:#c0c0c6'
 const report=document.createElement('span')
 report.setAttribute('role','status')
 const save=document.createElement('button'),load=document.createElement('button')
 for(const b of [save,load]){
   b.type='button'
   b.style.cssText='min-height:44px;border:1px solid #49494d;background:#1c1c1f;color:#edd2a4;border-radius:9px;padding:8px 12px;font:14px system-ui'
   bar.append(b)
 }
 bar.append(report)
 save.textContent='Compartir vista'
 load.textContent='Ver la compartida'
 const target=document.querySelector(noise?'.bar':'.layout')
 target.before(bar)
 let version=0
 async function update(write){
   save.disabled=load.disabled=true
   try{
     const get=id=>document.getElementById(id)
     if(noise&&!get('source').textContent.startsWith('Datos simulados')){
       report.textContent='El CSV se queda en tu equipo. Carga la muestra para compartir la vista.'
       return
     }
     const body={action:write?'share':'view',tool,version}
     if(write){
       if(noise&&!get('threshold').value.trim())throw Error()
       body.value=noise?{point:get('point').value,threshold:Number(get('threshold').value)}:
        {level:get('issues').querySelector('[aria-pressed=true]').dataset.id,mode:document.querySelector('[data-mode][aria-pressed=true]').dataset.mode,stage:Number(get('stage').value)}
     }
     const r=await fetch('/api/v1',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
     if(!r.ok){report.textContent=r.status===409?'Otro equipo cambió la vista. Consulta la compartida.':'No se pudo sincronizar.';return}
     const result=await r.json(),v=result.value
     version=result.version
     if(!write&&v){
       if(noise){
         if(!get('source').textContent.startsWith('Datos simulados'))return
         get('point').value=v.point
         get('threshold').value=v.threshold
         get('point').dispatchEvent(new Event('change'))
       }else{
         document.querySelector('[data-mode="'+v.mode+'"]').click()
         if(v.mode==='plan'){get('stage').value=v.stage;get('stage').dispatchEvent(new Event('input'))}
         get('issues').querySelector('[data-id="'+v.level+'"]').click()
       }
     }
     report.textContent=v?'Vista '+version+' · '+result.stamp+' UTC':(noise?'Comparte el punto y el umbral de la muestra.':'Comparte nivel, etapa y modo de Torre A.')
   }catch{report.textContent='Sin sincronizar.'}
   finally{save.disabled=load.disabled=false}
 }
 save.onclick=()=>update(true)
 load.onclick=()=>update(false)
 update(false)
})()

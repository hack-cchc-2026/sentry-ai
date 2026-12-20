async function deviceCall(action,data={}){
 const res=await fetch('/api/v1',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,...data})})
 if(!res.ok)throw Error(String(res.status))
 return res.json()
}
function addLinkButton(){
 const btn=document.createElement('button')
 btn.textContent='Vincular teléfono'
 btn.id='invite'
 document.querySelector('header').append(btn)
 const box=document.createElement('dialog')
 box.style='background:#18181a;color:white;border:1px solid #464648;border-radius:20px;text-align:center;width:min(94vw,420px);padding:22px'
 box.innerHTML='<small>SENTRY · EQUIPO NUEVO</small><h2>Escanea con la cámara</h2><img src="/phone.svg" style="width: min(100%,255px);margin:auto" alt="QR para abrir SENTRY"><p></p><button class="primary" hidden>Aprobar</button> <button>Cerrar</button>'
 document.body.append(box)
 const [approve,close]=box.querySelectorAll('button'),msg=box.querySelector('p')
 let timer
 box.onclose=()=>clearInterval(timer)
 close.onclick=()=>box.close()
 btn.onclick=async()=>{
   box.showModal();approve.hidden=true;msg.textContent='Preparando…'
   try{
     await deviceCall('invite')
     msg.textContent='Válido durante 15 minutos. Esperando al teléfono…'
     if(!box.open)return
     timer=setInterval(async()=>{
       if(document.hidden)return
       try{
         const {match}=await deviceCall('pending')
         if(!match)return
         clearInterval(timer)
         msg.textContent='Confirma solo si tu teléfono muestra '+match
         approve.hidden=false;approve.textContent='Aprobar '+match
         approve.onclick=async()=>{
           approve.hidden=true
           try{await deviceCall('approve',{match});msg.textContent='Aprobado. Vuelve al teléfono.'}
           catch{msg.textContent='Solicitud vencida. Vuelve a empezar.'}
         }
       }catch{clearInterval(timer);msg.textContent='Cierra y vuelve a vincular.'}
     },4500)
   }catch{msg.textContent='Vincula desde el equipo original de la prueba.'}
 }
}
async function mobileJoin(){
 const message=document.getElementById('pairError')
 const proof=Array.from(crypto.getRandomValues(new Uint8Array(32)),n=>n.toString(16).padStart(2,'0')).join('')
 try{
   const {match}=await deviceCall('join',{proof})
   message.textContent='En Windows, pulsa Aprobar '+match+' si coincide. Deja esta pantalla abierta.'
   for(let i=0;i<38;i++){
     await new Promise(r=>setTimeout(r,4000))
     if(connected)return
     try{await deviceCall('claim',{proof});location.replace('/obra');return}catch{}
   }
 }catch{}
 message.textContent='En Windows abre Planos QR → Vincular teléfono y vuelve a escanear.'
}

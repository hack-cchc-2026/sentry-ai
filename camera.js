/* SENTRY-AI | local camera preview; no recording, upload or spatial anchoring. */
(() => {
  'use strict';
  const viewer = document.querySelector('[data-camera-stage]');
  const toggle = document.querySelector('[data-camera-toggle]');
  const notice = document.querySelector('[data-camera-status]');
  if (!viewer || !toggle || !notice) return;
  const label = toggle.querySelector('[data-camera-label]') || toggle;
  const offLabel = label.textContent;
  const feed = document.createElement('video');
  feed.className = 'sentry-camera-feed';
  feed.playsInline = true;
  feed.muted = true;
  feed.autoplay = true;
  feed.hidden = true;
  feed.setAttribute('aria-hidden', 'true');
  viewer.prepend(feed);
  let stream = null, operation = 0, pending = false;

  const toast = document.createElement('p');
  toast.className = 'sentry-camera-alert';
  toast.setAttribute('role','alert');
  toast.hidden = true;
  viewer.append(toast);
  let timer = null, decoder = null, last = null, frames = 0, lastFrame = 0;
  const buf=document.createElement('canvas'), ctx=buf.getContext('2d',{willReadFrequently:true});
  function clearMarker(){
    viewer.classList.remove('camera-marker-locked');
    toast.hidden=true; toast.textContent='';
    last=null;frames=0;lastFrame=0;
  }
  function startScan(id){
    if(timer)window.clearInterval(timer);
    if(!decoder) decoder=new Promise(resolve=>{
      const script=document.createElement('script');
      script.src='/jsqr.min.js';script.onload=()=>resolve(window.jsQR ?? null);
      script.onerror=()=>resolve(null);document.head.append(script);
    });
    decoder.then(read=>{
      if(!read || operation!==id || !ctx) return;
      timer=window.setInterval(()=>{
        if(operation!==id || feed.readyState<2 || !feed.videoWidth) return;
        const w=Math.min(560,feed.videoWidth), h=Math.max(1,Math.round(w*feed.videoHeight/feed.videoWidth));
        if(buf.width!==w || buf.height!==h){buf.width=w;buf.height=h;}
        ctx.drawImage(feed,0,0,w,h);
        const rgba=ctx.getImageData(0,0,w,h);
        const hit=read(rgba.data,w,h,{inversionAttempts:'dontInvert'});
        let rev=null;
        try{
          const u=new URL(hit?.data);
          if(u.host===location.host && u.protocol===location.protocol && u.searchParams.get('plan')==='torre-a'){
            rev=u.searchParams.get('rev')||'R4';
            if(!/^R[1-9][0-9]?$/.test(rev))rev=null;
          }
        }catch{}
        if(!rev){if(Date.now()-lastFrame>850 && viewer.classList.contains('camera-marker-locked'))viewer.classList.remove('camera-marker-locked');return;}
        lastFrame=Date.now();
        if(last!==rev){last=rev;frames=0;}
        frames+=1;
        const pts=hit.location;
        if(pts && frames>=2){
          const corners=[pts.topLeftCorner,pts.topRightCorner,pts.bottomLeftCorner,pts.bottomRightCorner];
          const cx=corners.reduce((s,p)=>s+p.x,0)/4, cy=corners.reduce((s,p)=>s+p.y,0)/4;
          const {width,height}=viewer.getBoundingClientRect();
          const cover=Math.max(width/w,height/h);
          const dx=Math.min(width*.33,Math.max(-width*.33,(cx-w/2)*cover));
          const dy=Math.min(height*.33,Math.max(-height*.33,(cy-h/2)*cover));
          viewer.style.setProperty('--marker-shift-x',dx+'px');
          viewer.style.setProperty('--marker-shift-y',dy+'px');
          viewer.classList.add('camera-marker-locked');
        }
        if(frames===2){
          if(rev!=='R4'){
            toast.textContent='Revisión '+rev+' detectada. La revisión vigente en esta demo es R4. Verifica el plano antes de seguir.';
            toast.hidden=false;
          }else{
            toast.hidden=true;toast.textContent='';
            notice.textContent='Etiqueta R4 detectada · superposición guiada por QR, no calibrada.';
          }
        }
      },340);
    });
  }

  const close = (message) => {
    operation += 1;
    if(timer){window.clearInterval(timer);timer=null;}
    clearMarker();
    pending = false;
    stream?.getTracks().forEach(track => track.stop());
    stream = null;
    feed.srcObject = null;
    feed.hidden = true;
    viewer.classList.remove('camera-preview-on');
    toggle.setAttribute('aria-pressed', 'false');
    toggle.removeAttribute('aria-busy');
    label.textContent = offLabel;
    notice.textContent = message || '';
  };
  const open = async () => {
    if (pending || stream) { close(''); return; }
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
      notice.textContent = 'Cámara no disponible aquí. Puedes seguir usando el modelo 3D.';
      return;
    }
    const id = ++operation;
    pending = true;
    toggle.setAttribute('aria-busy', 'true');
    notice.textContent = 'Esperando permiso para usar la cámara…';
    try {
      const next = await navigator.mediaDevices.getUserMedia({audio:false,video:{facingMode:{ideal:'environment'},width:{ideal:1280},height:{ideal:720}}});
      if (operation !== id) { next.getTracks().forEach(track => track.stop()); return; }
      stream = next;
      feed.srcObject = stream;
      feed.hidden = false;
      await feed.play();
      if (operation !== id) return;
      viewer.classList.add('camera-preview-on');
      toggle.setAttribute('aria-pressed', 'true');
      label.textContent = 'Cerrar cámara';
      notice.textContent = 'Vista de cámara · superposición manual, sin anclaje al terreno.';
      startScan(id);
      stream.getVideoTracks().forEach(track => track.addEventListener('ended', () => {
        if (operation === id) close('La cámara se desconectó. El modelo 3D sigue disponible.');
      }, {once:true}));
    } catch (error) {
      if (operation !== id) return;
      close(error?.name === 'NotAllowedError'
        ? 'Permiso no concedido. Puedes seguir usando el modelo 3D.'
        : 'No se pudo abrir la cámara. Puedes seguir usando el modelo 3D.');
    } finally {
      if (operation === id) { pending = false; toggle.removeAttribute('aria-busy'); }
    }
  };
  toggle.addEventListener('click', open);
  document.addEventListener('visibilitychange', () => { if (document.hidden) close(''); });
  window.addEventListener('pagehide', () => close(''));
})();

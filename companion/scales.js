'use strict';
// Loaded only by the Windows shell. The browser preview keeps its own wake.
function desktopSurface(doc) {
  const root=doc.querySelector('.ambient') || doc.querySelector('#home');
  if(!root)return ()=>{};
  const win=doc.defaultView;
  const media=win.matchMedia('(hover:hover) and (pointer:fine) and (prefers-reduced-motion:no-preference)');
  const canvas=doc.createElement('canvas');
  canvas.setAttribute('aria-hidden','true');
  canvas.style.cssText='position:absolute;pointer-events:none;inset:0;width:100%;height:100%;z-index:-1';
  root.style.position=root.id==='home'?'relative':'absolute';
  root.style.isolation='isolate';
  const original=doc.getElementById('metal-surface');
  if(original)original.hidden=true;
  root.prepend(canvas);
  const ctx=canvas.getContext('2d');
  let active=true,frame=0,point=null,start=0,last=0;
  const enabled=()=>active && media.matches && !doc.hidden && !document.hidden &&
    !doc.documentElement.matches('.ambient-static,.light');
  function stop(){
    win.cancelAnimationFrame(frame);
    frame=0;
    point=null;
    ctx.clearRect(0,0,canvas.width,canvas.height);
  }
  function size(){
    stop();
    canvas.width=root.clientWidth;
    canvas.height=root.clientHeight;
  }
  function paint(now){
    frame=0;
    if(!enabled() || !point || now-start>480){stop();return}
    const rate=1-Math.exp(-Math.max(1,now-last)/46);
    last=now;
    point.x+=(point.tx-point.x)*rate;
    point.y+=(point.ty-point.y)*rate;
    const fade=Math.min(1,(480-now+start)/340);
    ctx.clearRect(0,0,canvas.width,canvas.height);
    // Staggered metallic facets tilt in a travelling, damped wave.
    const row=Math.floor(point.y/14),col=Math.floor(point.x/23);
    for(let j=row-8;j<=row+8;j++){
      for(let i=col-7;i<=col+7;i++){
        const x=i*23+(j%2)*11.5,y=j*14;
        const dx=x-point.x,dy=y-point.y;
        const radius=Math.hypot(dx/148,dy/104);
        if(radius>=1)continue;
        const phase=radius*9-now*.008+Math.sin(i*.7+j*.6)*.6;
        const tilt=Math.sin(phase);
        const reflection=(.15+.85*Math.pow((tilt+1)/2,3))*(1-radius*radius)**2*fade;
        ctx.save();
        ctx.translate(x,y);
        ctx.rotate(.24*tilt+.15*dy/104);
        ctx.scale(1,.78+.17*Math.cos(phase));
        ctx.globalAlpha=reflection;
        const metal=ctx.createLinearGradient(-6,-4,3,12);
        metal.addColorStop(0,'rgba(9,10,12,0)');
        metal.addColorStop(.6,'rgba(88,90,95,.12)');
        metal.addColorStop(.92,'rgba(207,205,201,.28)');
        metal.addColorStop(1,'rgba(21,22,24,.14)');
        ctx.fillStyle=metal;
        ctx.beginPath();
        ctx.moveTo(-11,-5);
        ctx.bezierCurveTo(-11,14,8,19,11,-5);
        ctx.fill();
        ctx.restore();
      }
    }
    frame=win.requestAnimationFrame(paint);
  }
  function move(e){
    if(!enabled()||e.pointerType!=='mouse'||e.target.closest('button,a,form,nav,.workspace,dialog,input,select,details,section')){
      if(frame)stop();
      return;
    }
    const bounds=root.getBoundingClientRect();
    const tx=e.clientX-bounds.left,ty=e.clientY-bounds.top;
    if(tx<0||ty<0||tx>bounds.width||ty>bounds.height){stop();return}
    if(!point)point={x:tx,y:ty};
    point.tx=tx;point.ty=ty;
    start=win.performance.now();
    if(!frame){last=start;frame=win.requestAnimationFrame(paint)}
  }
  function activation(e){active=e.detail===true;if(!active)stop()}
  const observer=new ResizeObserver(size);
  observer.observe(root);
  doc.addEventListener('pointermove',move,{passive:true});
  doc.documentElement.addEventListener('pointerleave',stop);
  media.addEventListener('change',stop);
  window.addEventListener('desktop-active',activation);
  window.addEventListener('blur',stop);
  document.addEventListener('visibilitychange',stop);
  size();
  return ()=>{
    observer.disconnect();
    window.removeEventListener('desktop-active',activation);
    window.removeEventListener('blur',stop);
    document.removeEventListener('visibilitychange',stop);
    media.removeEventListener('change',stop);
  };
}

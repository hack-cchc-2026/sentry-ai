'use strict';
(() => {
  const main=document.getElementById('main');
  const canvas=document.getElementById('metal-surface');
  const ctx=canvas?.getContext('2d');
  if(!ctx || !main)return;

  const desktop=matchMedia('(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)');
  const enabled=()=>!canvas.hidden && desktop.matches && !document.hidden &&
    !document.documentElement.classList.contains('ambient-static');
  const cell=2, lifetime=560;
  let width,height,previous,surface,pixels,frame=0,lastStep=0,lastMove=0,point=null;
  let area=null;

  function reset(){
    cancelAnimationFrame(frame);
    frame=0;
    point=area=null;
    ctx.clearRect(0,0,canvas.width,canvas.height);
    if(!enabled())return;
    width=canvas.width=Math.ceil(main.clientWidth/cell);
    height=canvas.height=Math.ceil(main.clientHeight/cell);
    previous=new Float32Array(width*height);
    surface=new Float32Array(width*height);
    pixels=ctx.createImageData(width,height);
  }

  // Each movement displaces a small patch. A damped wave transports that
  // displacement sideways, so reflected light follows the changing slope.
  function disturb(cx,cy,strength){
    const left=Math.max(1,Math.floor(cx-10)), right=Math.min(width-2,Math.ceil(cx+10));
    const top=Math.max(1,Math.floor(cy-10)), bottom=Math.min(height-2,Math.ceil(cy+10));
    for(let y=top;y<=bottom;y++){
      for(let x=left;x<=right;x++){
        const d=((x-cx)**2+(y-cy)**2)/18;
        surface[y*width+x]+=strength*Math.exp(-d)*(1-d);
      }
    }
    area=area ? {left:Math.min(area.left,left),right:Math.max(area.right,right),
      top:Math.min(area.top,top),bottom:Math.max(area.bottom,bottom)} : {left,right,top,bottom};
  }

  function step(){
    area.left=Math.max(1,area.left-1);
    area.right=Math.min(width-2,area.right+1);
    area.top=Math.max(1,area.top-1);
    area.bottom=Math.min(height-2,area.bottom+1);
    for(let y=area.top;y<=area.bottom;y++){
      for(let x=area.left;x<=area.right;x++){
        const i=y*width+x;
        const neighbors=surface[i-1]+surface[i+1]+surface[i-width]+surface[i+width];
        previous[i]=(.74*surface[i]+.28*neighbors-.86*previous[i])*.994;
      }
    }
    [previous,surface]=[surface,previous];
  }

  function paint(now){
    frame=0;
    if(!enabled() || now-lastMove>=lifetime){reset();return}
    const count=Math.min(4,Math.floor((now-lastStep)/11));
    if(count){
      lastStep=now-(now-lastStep)%11;
      for(let i=0;i<count;i++)step();
      const fade=Math.min(1,(lifetime-now+lastMove)/310);
      const rgba=pixels.data;
      for(let y=area.top;y<=area.bottom;y++){
        for(let x=area.left;x<=area.right;x++){
          const i=y*width+x;
          const dx=surface[i+1]-surface[i-1],dy=surface[i+width]-surface[i-width];
          const tilt=dx*.48+dy*.87;
          const glint=Math.max(0,1-Math.abs(tilt-.32)*4);
          const alpha=tilt>0 ? Math.min(51,tilt*90)+glint*glint*29 : Math.min(158,-tilt*490);
          rgba[i*4]=tilt>0?213:3;
          rgba[i*4+1]=tilt>0?216:4;
          rgba[i*4+2]=tilt>0?222:6;
          rgba[i*4+3]=alpha*fade;
        }
      }
      ctx.putImageData(pixels,0,0,area.left,area.top,area.right-area.left+1,area.bottom-area.top+1);
    }
    frame=requestAnimationFrame(paint);
  }

  main.addEventListener('pointermove',event=>{
    if(!enabled() || !surface || event.pointerType!=='mouse' || event.target.closest('.workspace,button,a,input,textarea')){
      point=null;
      return;
    }
    const rect=main.getBoundingClientRect();
    const x=(event.clientX-rect.left)/cell, y=(event.clientY-rect.top)/cell;
    const now=performance.now(), from=point;
    point={x,y};
    if(!from)return;
    const distance=Math.hypot(x-from.x,y-from.y);
    if(distance<.65 || distance>55)return;
    const steps=Math.ceil(distance/3);
    for(let i=1;i<=steps;i++){
      disturb(from.x+(x-from.x)*i/steps,from.y+(y-from.y)*i/steps,
              .36*Math.min(1,distance/steps/2));
    }
    lastMove=now;
    if(!frame){lastStep=now-11;frame=requestAnimationFrame(paint)}
  },{passive:true});
  main.addEventListener('pointerleave',()=>{point=null});
  desktop.addEventListener('change',reset);
  document.addEventListener('visibilitychange',reset);
  new MutationObserver(reset).observe(document.documentElement,{attributes:true,attributeFilter:['class']});
  new ResizeObserver(reset).observe(main);
  reset();
})();

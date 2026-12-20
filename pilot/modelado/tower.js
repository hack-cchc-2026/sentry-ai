'use strict'
// Editor-only reconstruction. Local Y is vertical. Each glazed face consists
// of two slightly inclined planes. The corners recede behind the outer blades.
const SantiagoTower=(()=>{
 const {height,roof,palette}=costanera
 function point(face,t,y,inset=0){
  const f=y/height,k=f*f
  const depth=24.55-2.05*f-1.92*k
  const half=23.25-4.05*f-3.05*k
  const x=half*t,z=depth+(1-Math.abs(t))*(1.4+.14*f)-inset
  return [[x,y,z],[z,y,-x],[-x,y,-z],[-z,y,x]][face%4]
 }
 const outline=y=>[0,1,2,3].flatMap(i=>[-1,0,1].map(t=>point(i,t,y)))
 function build(){
  const faces=[]
  function add(points,mat,side=-1,t=0,band=0,uv=null){
   faces.push({points,mat,side,t,band,uv})
  }
  for(const y of [0,roof]){
   const ring=outline(y)
   ring.forEach((a,i)=>add([[0,y,0],a,ring[(i+1)%ring.length]],'Deck'))
  }
  for(let i=0;i<4;i++){
   const at=(t,y,d)=>point(i,t,y,d)
   function strip(t,u,a,b,m,d=0,level=0){
    const x=(t+1)*15,z=(u+1)*15
    add([at(t,a,d),at(u,a,d),at(u,b,d),at(t,b,d)],m,i,(t+u)/2,level,
        [[x,0],[z,0],[z,1],[x,1]])
   }
   function band(a,b,m,j){
    for(const sign of [-1,1]){
     const side=(s,t,mat)=>strip(sign<0?-t:s,sign<0?-s:t,a,b,mat,0,j)
     side(0,.007,'Silver')
     side(.007,.984,m)
     side(.984,1,'Edge')
    }
    // The dark inner corner and two return walls give the vertical slots depth.
    const crease=y=>{
     const d=.3+2.35*y/height
     return [at(1,y),at(1,y,d),point(i+1,-1,y,d),point(i+1,-1,y)]
    }
    const low=crease(a),high=crease(b)
    for(let k=0;k<3;k++)add([low[k],low[k+1],high[k+1],high[k]],
      k===1?(m==='Slab'?'Reveal':'Shade'):'Reveal',i,1,j)
   }
   band(0,10,'Lobby',-1)
   // Move entrance fittings with the proposal, including in its GLB.
   // Keep the ground vertices on the section used by the dimension controls.
   const local=(x,y,z)=>[[x,y,z],[z,y,-x],[-x,y,-z],[-z,y,x]][i]
   function panel(x,y,z,w,h,m){
    add([local(x,y,z),local(x+w,y,z),local(x+w,y+h,z),local(x,y+h,z)],m,i)
   }
   for(let j=-22;j<=22;j+=2)panel(j,.08,26.04-.06*Math.abs(j),.12,9.92,'Silver')
   if(i===1||i===2){
    for(let k=0;k<6;k++){
     const x=k*2-6
     panel(x,.09,26.72,2,4.31,'Lobby')
     panel(x,.09,26.78,.1,4.31,'Silver')
     for(const [width,dy,m] of [[2,0,'Glass'],[.13,.06,'Edge']]){
      add([local(x,5.32+dy,25.86),local(x+width,5.32+dy,25.86),
       local(x+width,5.53+dy,32),local(x,5.53+dy,32)],m,i)
     }
    }
    panel(-6,4.4,26.78,12,.17,'Silver')
    panel(-6,5.32,32,12,.28,'Edge')
    for(const side of [-1,1]){
     const x=6*side
     add([local(x,.09,25.5),local(x,.09,26.75),local(x,4.55,26.75),local(x,4.55,25.5)],'Reveal',i)
     panel(5.8*side,.08,31.36,.16,5.32,'Silver')
    }
   }
   const levels=62
   for(let j=0;j<levels;j++){
    const a=10+(roof-10)*j/levels,b=10+(roof-10)*(j+1)/levels
    band(a,a+.48,'Slab',j)
    band(a+.48,b,[20,41,58].includes(j)?'Shade':'Glass',j)
   }
   // Split screen above the observation deck. Back rails, recessed uprights,
   // light-catching blades and rim are separate from the interior octagon.
   for(let j=0;j<8;j++){
    const a=roof+j*4,b=a+4
    for(const start of [-1,0]){
     strip(start,start+1,a,a+.23,'Silver',1.05)
     for(let k=0;k<4;k++){
      const y=a+k
      strip(start,start+1,y,y+.79,'Louver',.1)
      strip(start,start+1,y+.79,y+.89,'Silver')
     }
    }
    for(let r=-8;r<=8;r++){
     const t=r/8
     strip(Math.max(-1,t-.011),Math.min(1,t+.011),a,b,'Silver',.56)
    }
    for(const sign of [-1,1]){
     strip(sign<0?-1:.979,sign<0?-.979:1,a,b,'Edge')
     add([at(sign,a),at(sign,a,1.2),at(sign,b,1.2),at(sign,b)],'Silver',i)
    }
    strip(-.009,.009,a,b,'Silver')
   }
   for(const t of [-1,0]){
    strip(t,t+1,height-.55,height,'Edge',-.03)
    add([at(t,height,-.03),at(t+1,height,-.03),at(t+1,height,1.28),at(t,height,1.28)],'Silver',i)
   }
  }
  function vertex(i,y,r=12.6){
   const a=(i+.5)*Math.PI/4
   return [r*Math.sin(a),y,r*Math.cos(a)]
  }
  for(let i=0;i<8;i++){
   const wall=(a,b,r,mat)=>add([vertex(i,a,r),vertex(i+1,a,r),vertex(i+1,b,r),vertex(i,b,r)],mat,-1)
   wall(roof,roof+5,12.4,'Lobby')
   wall(roof+5,roof+5.6,12.5,'Silver')
   for(let j=0;j<4;j++){
    const y=roof+5.6+j*5.25
    wall(y,y+.48,12.5,'Silver')
    for(const offset of [-.5,-.03])add([vertex(i+offset,y),vertex(i+offset+.04,y),
     vertex(i+offset+.04,y+5.25),vertex(i+offset,y+5.25)],'Silver')
   }
   const y=roof+26.6
   wall(y,y+.35,12.5,'Edge')
   add([vertex(i,y+.35,12.5),vertex(i+1,y+.35,12.5),vertex(i+1,y+.35,11.8),vertex(i,y+.35,11.8)],'Silver')
  }
  return faces
 }
 return {outline,build,palette,roof,height}
})()

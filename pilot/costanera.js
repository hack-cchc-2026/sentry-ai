// Gran Torre Santiago. Y up, coordinates in metres. Only overall height is
// authoritative. Envelope, floor lines and the open crown are visual estimates.
// Shared by the orbit view, QR pose renderer and the offline USDZ exporter.
const costanera = (() => {
 const height=300, roof=268
 const palette={
  Glass:'628ba0',Shade:'325669',Reveal:'183544',Slab:'436473',
  Silver:'aec2c9',Edge:'d5e4e8',Louver:'88a3af',Lobby:'274454',Deck:'43535c'
 }
 function rotate(i,x,y,z){
  return [[x,y,z],[z,y,-x],[-x,y,-z],[-z,y,x]][i%4]
 }
 // A shallow fold on each face. Corner reveals widen into four separate fins.
 function point(i,t,y){
  const k=y/height, depth=24.2-3.1*k-1.5*k*k
  const half=depth-1.55-2*k-2.9*Math.max(0,(y-roof)/(height-roof))
  return rotate(i,t*half,y,depth+1.75*(1-Math.abs(t)))
 }
 function outline(y){
  return [0,1,2,3].flatMap(i=>[-1,0,1].map(t=>point(i,t,y)))
 }
 function build(cut=height,fast=false){
  const faces=[]
  function add(points,mat,side,t=0,band=0){
   faces.push({points,mat,side,t,band})
  }
  function strip(i,a,b,y,end,mat,band=0){
   add([point(i,a,y),point(i,b,y),point(i,b,end),point(i,a,end)],mat,i,(a+b)/2,band)
  }
  const end=Math.min(cut,roof)
  add(outline(0),'Deck',-1)
  if(cut>=roof)add(outline(roof).reverse(),'Deck',-1)
  for(let i=0;i<4;i++){
   const corner=y=>[point(i,1,y),point(i+1,-1,y)]
   function ribbon(y,top,mat,j){
    if(top<=y)return
    add([...corner(y),...corner(top).reverse()],mat==='Slab'?'Shade':'Reveal',i,1,j)
    for(const sign of [-1,1]){
     const pair=(a,b,m)=>strip(i,sign<0?-b:a,sign<0?-a:b,y,top,m,j)
     pair(0,.018,'Silver')
     pair(.018,.967,mat)
     pair(.967,1,'Edge')
    }
   }
   ribbon(0,Math.min(end,9),'Lobby',-1)
   for(let j=0;j<63;j++){
    const y=9+j*(roof-9)/63
    if(y>=end)break
    const next=Math.min(end,9+(j+1)*(roof-9)/63)
    const line=Math.min(next,y+.8)
    ribbon(y,line,'Slab',j)
    ribbon(line,next,j===41||j===60?'Shade':'Glass',j)
   }
   if(cut<=roof)continue
   const ribs=fast?4:8
   for(let j=-ribs;j<=ribs;j++){
    const t=j/ribs, r=j===0||Math.abs(j)===ribs?.023:.009
    strip(i,Math.max(-1,t-r),Math.min(1,t+r),roof,cut,'Silver')
   }
   const step=fast?2:1.28
   for(let y=roof;y<cut-.001;y+=step){
    for(const a of [-1,0])strip(i,a,a+1,y,Math.min(y+step*.57,cut),'Louver')
   }
   if(cut===height)for(const a of [-1,0])strip(i,a,a+1,height-.42,height,'Edge')
  }
  return faces
 }
 return {height,roof,palette,build,outline}
})()
if(typeof module!=='undefined')module.exports=costanera

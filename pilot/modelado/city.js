'use strict'
// Merge the fixed neighbourhood into one indexed draw. Footprints and roads
// come from OSM. Unmapped heights, facade finishes, planting and details are
// illustrative. None of these context objects enter the editable tower GLB.
function santiagoCity(T,data,light){
 let seed=41873
 const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)
 const pos=[],uv=[],paint=[],kind=[],indices=[]
 const point=(x,z)=>new T.Vector2(x,z)
 const ring=a=>Array.from({length:a.length/2},(_,i)=>point(a[2*i],a[2*i+1]))
 const rgb=h=>[h>>16,(h>>8)&255,h&255].map(v=>v/255)
 function vertex(p,y,c,m,u=0,v=0){
  pos.push(p.x,y,p.y);paint.push(...c);kind.push(m);uv.push(u,v)
 }
 function quad(pts,levels,color,m=0,u=1,v=1){
  const k=kind.length,c=rgb(color)
  for(let i=0;i<4;i++)vertex(pts[i],levels[i],c,m,i===1||i===2?u:0,i>=2?v:0)
  indices.push(k,k+1,k+2,k,k+2,k+3)
 }
 function top(poly,y,color,m=0){
  const triangles=T.ShapeUtils.triangulateShape(poly,[])
  const k=kind.length,c=rgb(color)
  for(const p of poly)vertex(p,y,c,m,p.x,p.y)
  for(const [a,b,d] of triangles)indices.push(k+a,k+b,k+d)
 }
 function block(poly,base,h,wall,roof,m=0,floors=1,roofMat=0){
  top(poly,h,roof,roofMat)
  poly.forEach((p,i)=>{
   const q=poly[(i+1)%poly.length],width=p.distanceTo(q)
   if(width<.05)return
   quad([p,q,q,p],[base,base,h,h],wall,m,width,floors)
  })
 }
 function rect(x,z,w,d,a=0){
  return [[-1,-1],[1,-1],[1,1],[-1,1]].map(([u,v])=>
   point(x+(u*w*Math.cos(a)-v*d*Math.sin(a))/2,z+(u*w*Math.sin(a)+v*d*Math.cos(a))/2))
 }
 const flat=(poly,h,c,m=0)=>quad(poly,[h,h,h,h],c,m)
 function strip(p,q,width,y,color,m=0,offset=0){
  const n=q.clone().sub(p).normalize().rotateAround(point(0,0),Math.PI/2)
  const a=offset-width/2,b=offset+width/2
  quad([p.clone().addScaledVector(n,a),q.clone().addScaledVector(n,a),
   q.clone().addScaledVector(n,b),p.clone().addScaledVector(n,b)],
   [y,y,y,y],color,m,p.distanceTo(q),width)
 }
 const leaf=new T.IcosahedronGeometry(1,0).attributes.position
 function tree(x,z,size){
  const c=rgb([0x556c43,0x52663c,0x394f34,0x495e40,0x627944][Math.floor(rand()*5)])
  const t=size*(.65+rand()*.6)
  const near=Math.hypot(x,z)<365
  const m=near?6:1
  for(let j=0;j<m;j++){
   const k=kind.length,a=j*1.76
   const u=x+(j?size*.62*Math.cos(a):0),v=z+(j?size*.62*Math.sin(a):0)
   const radius=j?size*(.48+.28*rand()):size*.87
   const center=size*(near?1.48:.76)+t*(j?rand()*.58:.71)
   for(let i=0;i<leaf.count;i++){
    pos.push(u+radius*leaf.getX(i),center+radius*leaf.getY(i),v+radius*leaf.getZ(i))
    paint.push(...c);kind.push(7);uv.push(0,0);indices.push(k+i)
   }
  }
  if(near)block(rect(x,z,.45,.45),-.8,size*2,0x504237,0x504237)
 }
 for(let x=-26;x<26;x++)for(let z=-26;z<26;z++){
  flat(rect((x+.5)*235,(z+.5)*235,235,235),-.7,0xb0a89b,9)
 }
 for(const r of data.river){
  const path=ring(r)
  for(let i=1;i<path.length;i++){
   const a=path[i-1],b=path[i]
   strip(a,b,82,-.53,0x61784e)
   strip(a,b,42,-.43,0xaba190)
   strip(a,b,32,-.33,0x7d8d8c,5)
   for(const d of [-1,1]){
    strip(a,b,3,-.27,0xc4b89f,0,d*25)
    for(let j=0;j<a.distanceTo(b);j+=5){
     const p=a.clone().lerp(b,j/a.distanceTo(b))
     const n=b.clone().sub(a).normalize()
     const v=d*(28+rand()*12)
     tree(p.x+n.y*v,p.y-n.x*v,2.3+rand()*3.7)
    }
   }
  }
 }
 for(const [w,bridge,r] of data.roads){
  const path=ring(r)
  for(let i=1;i<path.length;i++){
   const a=path[i-1],b=path[i],len=a.distanceTo(b)
   if(len<.1)continue
   const delta=b.clone().sub(a).normalize()
   const y=bridge?.43:-.12
   strip(a,b,w+3,y-.08,0xada79c)
   strip(a,b,w,y,0x55595b,4)
   if(bridge)continue
   for(let j=6;j<len-2;j+=9+rand()*9){
    const p=a.clone().lerp(b,j/len)
    const side=(rand()>.5?1:-1)
    const offset=side*(w/2+2.3)
    if(rand()<.76)tree(p.x+delta.y*offset,p.y-delta.x*offset,1.95+rand()*2.55)
    if(p.length()<340&&rand()<.63){
     const x=p.x-delta.y*side*w*.23,z=p.y+delta.x*side*w*.23,a=Math.atan2(delta.y,delta.x)
     const c=[0xf1ece3,0xc3c6ca,0x2c3d48,0xb25442,0x788694][Math.floor(rand()*5)]
     block(rect(x,z,4.2,1.84,a),.02,1.05,c,c)
     block(rect(x,z,2.7,1.73,a),1.05,1.52,0x30404a,c)
    }
   }
  }
 }
 for(const [id,height,levels,pts] of data.buildings){
  const poly=ring(pts)
  const area=Math.abs(T.ShapeUtils.area(poly))
  if(area<8)continue
  const center=poly.reduce((a,b)=>a.add(b),point(0,0)).multiplyScalar(1/poly.length)
  const {x,y:z}=center
  if(id==='mall'||id==='terrace'){
   const bottom=id==='mall'?0:29,topY=id==='mall'?29:height
   block(poly,bottom,topY,0xb4ac9f,0xb1aca5,3,id==='mall'?6:2,10)
   poly.forEach((a,i)=>{
    const b=poly[(i+1)%poly.length]
    strip(a,b,.8,topY+.38,0xe2dcd1)
    if(id==='mall'&&a.distanceTo(b)>25){
     const steps=Math.ceil(a.distanceTo(b)/5)
     for(let j=0;j<=steps;j++){
      const p=a.clone().lerp(b,j/steps)
      block(rect(p.x,p.y,.65,.65,.55),0,topY+.4,0xddd8cf,0xbcb6a9)
     }
    }
   })
   continue
  }
  if(id==='light'){
   const apex=poly[0].clone().lerp(poly[2],.5)
   poly.forEach((p,i)=>{
    const q=poly[(i+1)%poly.length]
    quad([p,q,apex,apex],[height-4,height-4,height,height],0x86a7af,6,p.distanceTo(q),4)
   })
   continue
  }
  if(id==='vault'){
   block(poly,29,height,0x497682,0x79a0aa,2,2,6)
   continue
  }
  const n=levels||Math.max(2,Math.round(height?height/3.5:Math.min(7,1+area/200)))
  const h=height||n*(id==='wtc'?3.52:3.16)
  const glass=!!id||h>50&&rand()<.5
  const c=glass?[0x345465,0x4d7885,0x577688,0x5e7478][Math.floor(rand()*4)]:
   [0xb9b6ab,0xcfc6b6,0xd7d4cb,0xa58370,0x9c9b98,0xc9b8a2][Math.floor(rand()*6)]
  block(poly,-.64,h,c,glass?0x889398:0xaca69d,glass?2:1,n,10)
  if(h>12&&area>225){
   const w=Math.min(11,Math.sqrt(area)*.27)
   const roofBox=rect(x,z,w,w*.77,.55)
   if(roofBox.every(pt=>inside(poly,pt)))block(roofBox,h,h+2.6,0x93938b,0xc2c1b9)
  }
 }
 function inside(poly,p){
  let ok=false
  for(let i=0,j=poly.length-1;i<poly.length;j=i++){
   const a=poly[i],b=poly[j]
   if((a.y>p.y)!==(b.y>p.y)&&p.x<(b.x-a.x)*(p.y-a.y)/(b.y-a.y)+a.x)ok=!ok
  }
  return ok
 }
 // Entrance plaza, curtain-wall atrium, projecting canopies and approach.
 flat(rect(-1,0,78,76,.55),-.04,0xc9c4b8,10)
 for(const s of [-1,1]){
  const x=s*16.2,z=-s*26.4
  if(s>0){
   block(rect(x,z,33,14,.55),0,13.2,0x61858b,0x9fbcc2,2,3,6)
  }else{
   flat(rect(x,z,32,12,.55),8.5,0x8eb1b7,6)
   for(let j=-15;j<=15;j+=5){
    const a=x+j*.853-2.6,b=z+j*.523+4.25
    block(rect(a,b,.43,.43,.55),0,8.6,0xdad9d0,0xdad9d0)
   }
  }
 }
 for(let i=0;i<11;i++)tree(-48-i*1.9,10+i*3,2.25+rand())
 // A recessed entrance, a ribbed glass canopy and low planting beds at
 // the back of the pavement. Coordinates are local to the mall frontage.
 const origin=point(-42,16),forward=point(-.535,.845),out=point(-.845,-.535)
 const local=(s,t)=>origin.clone().addScaledVector(forward,s).addScaledVector(out,t)
 const bay=(s,t,w,d)=>[local(s,t),local(s+w,t),local(s+w,t+d),local(s,t+d)]
 block(bay(3,0,48,1.5),0,8,0x336678,0x708e92,2,2)
 block(bay(2,0,50,1.1),8,9,0xf2efe4,0xf3e5d2)
 block(bay(5,0,44,.8),11.5,21,0x437187,0x85949a,2,2)
 for(let j=0;j<=12;j++){
  const s=4+j*3.85
  block(bay(s,.6,.2,1.1),8,23,0xeee9d9,0xb3afa6)
  if(j%3===0)block(bay(s,7,.36,.36),0,6.5,0xc5c0b5,0xc5c0b5)
  if(j===12)continue
  for(let k=0;k<6;k++){
   const start=1.5+k*1.22,end=start+1.22
   const rise=t=>7.55-1.55*Math.pow(t/9,2)
   quad(bay(s,start,3.85,1.22),[rise(start),rise(start),rise(end),rise(end)],0x7fabb3,6,3.85,1.22)
   quad(bay(s,start,.15,1.22),[rise(start)+.04,rise(start)+.04,rise(end)+.04,rise(end)+.04],0xe6ece8)
  }
 }
 for(let j=0;j<3;j++){
  const s=3+j*17
  block(bay(s,10,10,2),0,.68,0xc8bcaa,0x506742)
  const p=local(s+5,11)
  tree(p.x,p.y,2.35)
 }
 // Long-distance skyline uses mapped building bounds, not exact outlines.
 for(const [x,z,width,depth,h,levels] of data.distant){
  const color=rand()>.34?0xc6beb4:0x69828e
  block(rect(x,z,width*.77,depth*.77,.55),-2,h||levels*3.16,color,0xaaa89e,1,levels||h/3.4)
 }
 const geometry=new T.BufferGeometry()
 geometry.setAttribute('position',new T.Float32BufferAttribute(pos,3))
 geometry.setAttribute('uv',new T.Float32BufferAttribute(uv,2))
 geometry.setAttribute('paint',new T.Float32BufferAttribute(paint,3))
 geometry.setAttribute('kind',new T.Float32BufferAttribute(kind,1))
 geometry.setIndex(indices)
 const uniforms={sunDir:{value:light},depthMap:{value:null},shadowMatrix:{value:new T.Matrix4()},shaded:{value:false}}
 const mat=new T.ShaderMaterial({
  uniforms,side:T.DoubleSide,
  vertexShader:`
   attribute float kind;
   attribute vec3 paint;
   varying vec3 P,col;
   varying vec2 st;
   varying float detail;
   void main(){
    P=position;col=paint;st=uv;detail=kind;
    gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
   }`,
  fragmentShader:`
   varying vec3 P,col;
   varying vec2 st;
   varying float detail;
   uniform vec3 sunDir;
   uniform mat4 shadowMatrix;
   uniform sampler2D depthMap;
   uniform bool shaded;
   float hash(vec2 p){
     vec3 p3=fract(vec3(p.xyx)*.1031);
     p3+=dot(p3,p3.yzx+33.33);
     return fract((p3.x+p3.y)*p3.z);
   }
   float edge(float p,float size){
     float d=max(.0001,fwidth(p));
     return (1.-smoothstep(size-d*.5,size+d*.5,abs(fract(p+.5)-.5)))*min(1.,size*2.6/d);
   }
   float shade(vec3 world){
     if(!shaded)return 1.;
     vec3 uvz=(shadowMatrix*vec4(world,1.)).xyz*.5+.5;
     if(max(abs(uvz.x-.5),abs(uvz.y-.5))>.497)return 1.;
     float v=0.;
     for(int i=-1;i<=1;i+=2)for(int j=-1;j<=1;j+=2)
      v+=step(uvz.z-.00076,texture2D(depthMap,uvz.xy+vec2(float(i),float(j))*.00026).r);
     return v*.25;
   }
   void main(){
     float type=floor(detail+.5);
     vec3 n=normalize(cross(dFdx(P),dFdy(P)));
     float direct=max(0.,dot(n,sunDir));
     float occ=shade(P+n*.34);
     float grain=hash(floor(P.xz*1.8+P.y));
     vec3 base=col;
     float dist=length(P.xz);
     vec2 win=st*vec2(.43,1.);
     float random=hash(floor(win));
     if(type==1.){
       float wall=mix(max(edge(win.x,.16),edge(win.y,.25)),.63,smoothstep(.28,.7,fwidth(win.y)));
       base=mix(vec3(.20,.275,.32)*(.7+.6*random),col,.13+.87*wall);
     }else if(type==2.||type==3.){
       vec3 panes=col*(.7+.24*random)+vec3(.16,.225,.25)*smoothstep(0.,80.,P.y);
       if(type==3.)panes=mix(vec3(.23,.31,.34),col,step(1.1,st.y)*.87);
       base=mix(panes,vec3(.79,.79,.75),max(edge(win.x,.03),edge(win.y,.075))*.59);
     }else if(type==4.){
       base+=.24*edge(st.y/3.5,.018)*step(.5,fract(st.x/6.));
     }else if(type==5.){
       base+=.13*grain;
     }else if(type==6.){
       base+=.30*max(edge(st.x*.48,.03),edge(st.y*.48,.04));
     }else if(type==9.){
       vec2 grid=mat2(.85,-.52,.52,.85)*P.xz;
       float land=hash(floor(grid*.016));
       float footprint=hash(floor(grid*.086));
       float interior=step(.14,fract(grid.x*.021))*step(.1,fract(grid.y*.03));
       vec3 pattern=mix(vec3(.30,.37,.26),vec3(.79,.75,.72),smoothstep(.23,.63,footprint));
       pattern*=.46+.32*land+.14*grain+.15*interior+.14*hash(floor(grid*.21));
       base=mix(base*(.96+.06*grain),pattern,smoothstep(310.,840.,dist));
       base*=1.-.13*max(edge(grid.x/120.,.055),edge(grid.y/120.,.055));
     }else if(type==10.){
       base-=.12*max(edge(st.x*.25,.025),edge(st.y*.25,.025));
     }
     vec3 c=base*(vec3(.50,.585,.67)+vec3(.68,.57,.44)*direct*occ);
     c*=.945+.045*grain;
     if(type==7.)c*=.87+.4*grain;
     if(type==7.)c+=vec3(.08,.12,.03)*max(0.,n.y);
     float fog=1.-exp(-pow(dist*.00055,1.18));
     if(type==9.)fog=1.-exp(-pow(dist*.00048,1.28));
     c=mix(c,vec3(.60,.667,.728),fog);
     gl_FragColor=vec4(c,1.);
   }`
 })
 const mesh=new T.Mesh(geometry,mat)
 return {mesh,uniforms}
}

'use strict'
function towerStudio(container,onView,prepareExport){
 const T=window.THREE, V=T.Vector3
 let canvas=document.createElement('canvas'),renderer=null,ctx
 const scene=new T.Scene(),ortho=new T.OrthographicCamera(-1,1,1,-1,.5,5000)
 const photo=new T.PerspectiveCamera(38,1,1.4,85000)
 const angles={yaw:-1.08,pitch:.093}
 let location='city',camera=ortho,range=575
 let yaw=angles.yaw,pitch=angles.pitch,mode='orbit',span=375,focus=150,offX=0,offY=0
 let w=1,h=1,scale=1,px=1,viewHeight=0,compare=false,proposal=null,frame=0
 const vertices=new Float32Array(Model.raw.length)
 const geometry=new T.BufferGeometry(),count=Model.triangles.length*3
 const xyz=new Float32Array(count*3),tints=new Float32Array(count*3)
 const refs=new Uint32Array(count),uv=new Float32Array(count*2),kinds=new Float32Array(count)
 const colorArray=hex=>hex.match(/[a-f0-9]{2}/ig).map(c=>parseInt(c,16)/255)
 const glassMaterial={Glass:1,Shade:2,Lobby:3,Slab:4,Louver:5,Reveal:6}
 let cursor=0
 for(const {face,ids,corners} of Model.triangles){
  const rgb=colorArray(costanera.palette[face.mat])
  for(let i=0;i<3;i++,cursor++){
   refs[cursor]=ids[i]*3
   kinds[cursor]=glassMaterial[face.mat]||0
   tints.set(rgb,cursor*3)
   const c=corners[i]
   uv[cursor*2]=face.uv?face.uv[c][0]:+(c===1||c===2)
   uv[cursor*2+1]=face.uv?face.uv[c][1]:+(c>=2)
  }
 }
 geometry.setAttribute('position',new T.BufferAttribute(xyz,3).setUsage(T.DynamicDrawUsage))
 geometry.setAttribute('shade',new T.BufferAttribute(tints,3))
 geometry.setAttribute('kind',new T.BufferAttribute(kinds,1))
 geometry.setAttribute('uv',new T.BufferAttribute(uv,2))
 const uniforms={glass:{value:new V()},towerHeight:{value:300},eye:{value:new V()},
   environment:{value:null},perspective:{value:false}}
 const surface=new T.ShaderMaterial({
  side:T.DoubleSide,uniforms,
  vertexShader:`
    attribute vec3 shade;
    attribute float kind;
    varying vec3 P,N,paint;
    varying float glassKind;
    varying vec2 panel;
    void main(){
      P=position; N=normal; paint=shade; glassKind=kind; panel=uv;
      gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
    }`,
  fragmentShader:`
    uniform vec3 glass,eye;
    uniform float towerHeight;
    uniform samplerCube environment;
    uniform bool perspective;
    varying vec3 P,N,paint;
    varying float glassKind;
    varying vec2 panel;
    float line(float x,float size){
      float d=abs(fract(x+.5)-.5);
      float aa=max(.0001,fwidth(x));
      return (1.-smoothstep(size-aa*.45,size+aa*.45,d))*min(1.,size*2.6/aa);
    }
    float hash(vec2 a){
      vec3 p=fract(a.xyx*.1031);
      p+=dot(p,p.yzx+33.33);
      return fract((p.x+p.y)*p.z);
    }
    void main(){
      vec3 n=normalize(N);
      vec3 view=perspective?normalize(cameraPosition-P):eye;
      float y=clamp(P.y/towerHeight,0.,1.);
      float sun=dot(n,normalize(vec3(-.83,.8,.015)));
      vec3 color=paint*(.62+.36*sun+.13*y);
      if(glassKind>.5){
        float mat=floor(glassKind+.5);
        float bay=floor(panel.x);
        float row=floor(y*63.+.3);
        float variation=hash(vec2(bay,row));
        // Slight waviness of individual panes, then a view-dependent ray
        // into the cube rendered from the neighbourhood (tower excluded).
        float bow=(fract(panel.x)-.5)*.005;
        vec3 r=reflect(-view,normalize(n+vec3(bow,(variation-.5)*.012,-bow)));
        vec3 projected=r;
        if(r.y<0.){
          float t=clamp((P.y+3.)/-r.y,8.,5000.);
          projected=normalize(P+r*t-vec3(0.,126.,0.));
          projected=mix(projected,r,smoothstep(-.17,0.,r.y));
        }
        vec3 env=textureCube(environment,projected).rgb;
        float fresnel=pow(1.-abs(dot(view,n)),3.);
        vec3 tint=glass/vec3(.73,.77,.77);
        vec3 reflection=pow(max(env,vec3(0.)),vec3(1.12))*tint;
        vec3 inside=glass*vec3(.22,.32,.37)*(.8+.36*variation);
        float metal=line(panel.x,.024);
        float trim=line(panel.y,.026);
        color=mix(inside,reflection,.66+.29*fresnel);
        color*=.943+.083*variation;
        color*=1.-.11*line(panel.x-.5,.011);
        float glow=pow(max(0.,dot(r,normalize(vec3(-.92,.122,-.37)))),95.);
        color+=vec3(.43,.39,.29)*glow;
        color+=vec3(.12,.111,.09)*smoothstep(.97,1.,variation)*(.6+.4*panel.y);
        if(mat==2.)color*=.67;
        if(mat==3.)color*=.69;
        if(mat==4.)color=mix(color,glass*.42,.49);
        if(mat==5.)color=mix(color,vec3(.32,.46,.54),.37);
        if(mat==6.)color*=.46;
        color=mix(color,vec3(.06,.125,.16),max(metal,trim)*.72);
        color+=vec3(.28,.32,.35)*line(panel.x-.037,.016);
        color+=vec3(.27,.29,.31)*line(panel.y-.034,.012);
      }
      gl_FragColor=vec4(clamp(color,0.,1.),1.);
    }`
 })
 const mesh=new T.Mesh(geometry,surface)
 mesh.frustumCulled=false
 scene.add(mesh)
 const floor=new T.Mesh(new T.PlaneGeometry(2200,2200),new T.ShaderMaterial({
   transparent:true,depthWrite:false,
   vertexShader:`
    varying vec3 world;
    void main(){
     world=(modelMatrix*vec4(position,1.)).xyz;
     gl_Position=projectionMatrix*viewMatrix*vec4(world,1.);
    }`,
   fragmentShader:`
    varying vec3 world;
    float grid(vec2 pos){
      vec2 d=abs(fract(pos-.5)-.5)/max(fwidth(pos),vec2(.0001));
      return 1.-min(min(d.x,d.y),1.);
    }
    void main(){
      vec2 p=world.xz;
      float fade=1.-smoothstep(65.,395.,length(p));
      float line=grid(p/10.)*.15+grid(p/50.)*.16;
      float ao=1.-smoothstep(.0,70.,length(p));
      vec3 col=mix(vec3(.44,.52,.58),vec3(.0),ao*.75);
      gl_FragColor=vec4(col,(line+ao*.33)*fade);
    }`
 }))
 floor.rotation.x=-Math.PI/2;floor.position.y=-.08;scene.add(floor)
 const lines=[]
 for(const y of [0,75,150,225,268,300]){
  const r=SantiagoTower.outline(y)
  r.forEach((v,i)=>lines.push(...v,...r[(i+1)%r.length]))
 }
 for(let j=0;j<16;j++){
  const lower=SantiagoTower.outline(j*300/16),upper=SantiagoTower.outline((j+1)*300/16)
  lower.forEach((v,i)=>lines.push(...v,...upper[i]))
 }
 const wireGeo=new T.BufferGeometry()
 wireGeo.setAttribute('position',new T.Float32BufferAttribute(lines,3))
 const wire=new T.LineSegments(wireGeo,new T.LineDashedMaterial({color:0xffce87,dashSize:2.5,gapSize:1.7,transparent:true,opacity:.82,depthTest:false}))
 wire.computeLineDistances();wire.renderOrder=4;scene.add(wire)
 // Capture actual surrounding geometry as a static environment. The tower
 // stays editable without re-rendering all six sides on each input event.
 let backdrop=null,city=null,probe=null,shadow=null,shadowDirty=true
 function prepareSite(){
  const land=santiagoLandscape(T,reliefData)
  backdrop=land.group
  city=santiagoCity(T,mapData,land.light)
  backdrop.add(city.mesh)
  scene.add(backdrop)
  if(renderer.capabilities.isWebGL2){
   const target=new T.WebGLRenderTarget(2048,2048)
   target.depthTexture=new T.DepthTexture(2048,2048)
   const sun=new T.OrthographicCamera(-405,405,405,-405,1,1750)
   sun.position.copy(land.light).applyAxisAngle(new V(0,1,0),.55).multiplyScalar(890)
   sun.lookAt(0,0,0)
   sun.updateMatrixWorld()
   const depth=new T.MeshBasicMaterial({colorWrite:false,side:T.DoubleSide})
   const u=city.uniforms
   u.shadowMatrix.value.multiplyMatrices(sun.projectionMatrix,sun.matrixWorldInverse)
   u.depthMap.value=target.depthTexture
   u.shaded.value=true
   shadow=()=>{
    scene.overrideMaterial=depth
    renderer.setRenderTarget(target)
    renderer.render(scene,sun)
    renderer.setRenderTarget(null)
    scene.overrideMaterial=null
    shadowDirty=false
   }
  }
  const cube=new T.WebGLCubeRenderTarget(512,{generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter})
  probe=new T.CubeCamera(1,85000,cube)
  probe.position.set(0,126,0)
  mesh.visible=wire.visible=floor.visible=false
  if(shadow)shadow()
  probe.update(renderer,scene)
  mesh.visible=true
  uniforms.environment.value=cube.texture
  if(prepareExport)prepareExport({renderer,mesh,city,land,uniforms})
  shadowDirty=true
 }
 function change(p){
  if(proposal&&Object.keys(p).every(key=>p[key]===proposal[key]))return
  if(proposal&&proposal.height!==p.height&&mode!=='plan'&&location!=='podium'&&location!=='crownView'&&p.height>focus+span*.438){
   const high=Math.max(p.height,compare?300:0)
   span=high*1.36;focus=high*.46;offY=0
  }
  proposal={...p}
  if(location==='crownView'&&mode==='orbit')focus=p.height-p.crown*.82
  shadowDirty=true
  Model.vertices(p,vertices)
  for(let i=0,o=0;i<count;i++,o+=3){
   const idx=refs[i]
   xyz[o]=vertices[idx];xyz[o+1]=vertices[idx+1];xyz[o+2]=vertices[idx+2]
  }
  geometry.attributes.position.needsUpdate=true
  geometry.computeVertexNormals()
  uniforms.glass.value.set(...colorArray(Model.finishes[p.finish][1].slice(1)))
  uniforms.towerHeight.value=p.height
  schedule()
 }
 const cameraMatrix=new T.Matrix4()
 function project(x,y,z){
  const v=new V(x,y,z).applyMatrix4(cameraMatrix)
  return [(v.x+1)*w/2,(1-v.y)*h/2,v.z]
 }
 function cpu(){
  ctx.setTransform(px,0,0,px,0,0)
  ctx.clearRect(0,0,w,h)
  const stroke=(a,b,color)=>{
   ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.strokeStyle=color;ctx.lineWidth=.75;ctx.stroke()
  }
  for(let i=-250;i<=250;i+=10){
   stroke(project(-250,0,i),project(250,0,i),'#899baa34')
   stroke(project(i,0,-250),project(i,0,250),'#899baa34')
  }
  const points=[]
  for(let i=0;i<vertices.length;i+=3)points.push(project(vertices[i],vertices[i+1],vertices[i+2]))
  const faces=Model.faces.map(f=>{
   const ps=f.ids.map(id=>points[id])
   return [ps.reduce((s,p)=>s+p[2],0)/ps.length,ps,f]
  }).sort((a,b)=>b[0]-a[0])
  for(const [,ps,f] of faces){
   ctx.beginPath()
   for(const [x,y] of ps)ctx.lineTo(x,y)
   ctx.closePath()
   let color='#'+costanera.palette[f.mat]
   if(f.mat==='Glass'){
    const light=.51+.36*Math.cos(f.side*Math.PI/2-yaw+.2*Math.sign(f.t))+.15*f.band/63
    color='rgb('+uniforms.glass.value.toArray().map(c=>Math.round(light*255*c)).join(',')+')'
   }
   ctx.fillStyle=color;ctx.fill()
   ctx.lineWidth=.38;ctx.strokeStyle=color;ctx.stroke()
  }
  if(compare){
   ctx.setLineDash([4,3])
   for(let i=0;i<lines.length;i+=6)stroke(project(...lines.slice(i,i+3)),project(...lines.slice(i+3,i+6)),'#ffce87')
   ctx.setLineDash([])
  }
 }
 function draw(){
  frame=0
  if(!proposal||!w||!h||document.hidden)return
  const plan=mode==='plan',front=mode==='front'
  const a=plan||front?0:yaw,b=plan?Math.PI/2:front?0:pitch
  const outside=!!renderer&&mode==='orbit'&&location!=='isolate'
  const occupied=w<720?Math.min(h*.57,Math.max(90,164-h*.104)):w<900?36:0
  scale=Math.min((h-occupied)/span,w/(span*(plan?1:.62)))
  const dh=h/(2*scale),dw=w/(2*scale)
  const right=offX/scale,up=(offY+(outside?(w<720?2:-4):occupied*.18))/scale
  camera=outside?photo:ortho
  uniforms.perspective.value=outside
  if(outside){
   camera.fov=2*Math.atan(dh/range)*180/Math.PI
   camera.aspect=w/h
   camera.setViewOffset(w,h,-right*scale,-up*scale,w,h)
  }else Object.assign(camera,{left:-dw-right,right:dw-right,top:dh+up,bottom:-dh+up})
  const focusY=plan?0:focus
  const n=uniforms.eye.value.set(Math.sin(a)*Math.cos(b),Math.sin(b),Math.cos(a)*Math.cos(b))
  camera.up.set(0,plan?0:1,plan?-1:0)
  camera.position.set(0,focusY,0).addScaledVector(n,outside?range:1600)
  camera.lookAt(0,focusY,0)
  camera.updateProjectionMatrix()
  camera.updateMatrixWorld(true)
  cameraMatrix.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse)
  if(renderer){
   if(!backdrop)prepareSite()
   backdrop.visible=outside
   if(outside&&shadowDirty&&shadow){
    wire.visible=floor.visible=false
    shadow()
   }
   wire.visible=compare
   floor.visible=!outside&&!front
   renderer.render(scene,camera)
  }else cpu()
  const bottom=project(0,0,0),top=project(0,proposal.height,0)
  const outline=[...Model.ring(proposal,0),...Model.ring(proposal,300),...Model.ring(proposal,150)]
  const edge=Math.max(...outline.map(v=>project(...v)[0]))
  viewHeight=outside?Math.max(.001,top[1]-project(0,proposal.height+1,0)[1]):scale*Math.cos(b)
  onView({mode,scale,x:Math.min(w-81,edge+(w<500?10:31)),top:top[1],bottom:bottom[1],
          width:w,height:h,center:top[0],webgl:!!renderer,location,outside})
 }
 function schedule(){if(!frame)frame=requestAnimationFrame(draw)}
 function resize(){
  w=container.clientWidth;h=container.clientHeight;px=Math.min(devicePixelRatio||1,2)
  if(renderer){renderer.setPixelRatio(px);renderer.setSize(w,h,false)}
  else{canvas.width=w*px;canvas.height=h*px}
  schedule()
 }
 function fit(){
  offX=offY=0
  const p=proposal||Model.original
  if(mode==='plan')span=Math.max(p.width,p.depth,compare?52:0)*1.65*(1+Math.max(0,p.taper)*.01)
  else{
   const high=Math.max(p.height,compare?300:0)
   const outside=mode==='orbit'&&renderer&&location!=='isolate'
   span=Math.max(high*(outside?1.36:1.22),Math.max(p.width,p.depth)*1.75)
   focus=high*(outside?.438:.5)
   range=Math.max(530,high*1.86)
   if(outside&&location==='podium'){span=137;focus=32;range=244}
   if(outside&&location==='crownView'){span=Math.max(87,p.crown*2.1,p.width*1.6);focus=p.height-p.crown*.82;range=195}
  }
  schedule()
 }
 function zoom(factor){span=Math.max(12,Math.min(980,span*factor));schedule()}
 function bind(){
  const pointers=new Map()
  let prev,base
  const pinch=()=>{
   const [p,q]=pointers.values()
   return {distance:Math.max(2,Math.hypot(p.x-q.x,p.y-q.y)),x:(p.x+q.x)/2,y:(p.y+q.y)/2}
  }
  canvas.addEventListener('wheel',e=>{e.preventDefault();zoom(Math.exp(Math.sign(e.deltaY)*.12))},{passive:false})
  canvas.onpointerdown=e=>{
   if(e.button>1||pointers.size>=2)return
   canvas.setPointerCapture(e.pointerId)
   pointers.set(e.pointerId,{x:e.clientX,y:e.clientY})
   prev={x:e.clientX,y:e.clientY}
   if(pointers.size===2)base=pinch()
  }
  canvas.onpointermove=e=>{
   if(!pointers.has(e.pointerId))return
   const p={x:e.clientX,y:e.clientY}
   pointers.set(e.pointerId,p)
   if(pointers.size===2){
    const now=pinch()
    offX+=now.x-base.x;offY+=now.y-base.y
    zoom(base.distance/now.distance);base=now
   }else{
    const dx=p.x-prev.x,dy=p.y-prev.y
    if(mode!=='orbit'||e.shiftKey||e.buttons===4){offX+=dx;offY+=dy}
    else{yaw-=dx*.009;pitch=Math.max(.015,Math.min(1.51,pitch+dy*.008))}
    schedule()
   }
   prev=p
  }
  canvas.onlostpointercapture=e=>{
   pointers.delete(e.pointerId)
   prev=pointers.values().next().value
  }
  canvas.tabIndex=0
  canvas.setAttribute('aria-label','Torre 3D. Flechas para girar, más y menos para acercar y alejar.')
  canvas.onkeydown=e=>{
   if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','+','-','='].includes(e.key))return
   e.preventDefault()
   if(['+','-','='].includes(e.key))zoom(e.key==='-'?1.18:.84)
   else if(mode==='orbit'){
    yaw+=e.key==='ArrowLeft'?.1:e.key==='ArrowRight'?-.1:0
    pitch=Math.max(.015,Math.min(1.51,pitch+(e.key==='ArrowUp'?.08:e.key==='ArrowDown'?-.08:0)))
   }else{
    offX+=e.key==='ArrowLeft'?-20:e.key==='ArrowRight'?20:0
    offY+=e.key==='ArrowUp'?-20:e.key==='ArrowDown'?20:0
   }
   schedule()
  }
 }
 function fallback(){
  const old=canvas
  canvas=document.createElement('canvas')
  old.replaceWith(canvas)
  renderer=null;ctx=canvas.getContext('2d')
  bind();resize()
 }
 container.append(canvas)
 try{
  renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true,powerPreference:'high-performance'})
  canvas.addEventListener('webglcontextlost',fallback,{once:true})
  bind()
 }catch{fallback()}
 new ResizeObserver(resize).observe(container)
 document.addEventListener('visibilitychange',schedule)
 resize()
 return {change,zoom,fit,
  pixelsPerMeter:()=>viewHeight,
  compare:value=>{compare=value;fit()},
  location:value=>{
   location=value; mode='orbit'
   const preset={city:angles,podium:{yaw:-1.18,pitch:.22},crownView:{yaw:-.91,pitch:.375},isolate:{yaw:-.61,pitch:.235}}[value]
   yaw=preset.yaw;pitch=preset.pitch
   fit()
  },
  camera:value=>{
   mode=value
   if(value==='orbit'){location='city';yaw=angles.yaw;pitch=angles.pitch}
   fit()
  },
  snapshot(){
   if(frame)cancelAnimationFrame(frame)
   draw()
   const target=document.createElement('canvas')
   target.width=canvas.width;target.height=canvas.height
   const c=target.getContext('2d'),bg=c.createRadialGradient(target.width/2,target.height*.4,0,target.width/2,target.height*.4,Math.max(target.width,target.height)*.7)
   bg.addColorStop(0,'#34404b');bg.addColorStop(1,'#111316')
   c.fillStyle=bg;c.fillRect(0,0,target.width,target.height)
   c.drawImage(canvas,0,0)
   return target
  }
 }
}

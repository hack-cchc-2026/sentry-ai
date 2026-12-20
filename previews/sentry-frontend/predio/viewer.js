'use strict';
// Local metres, Z up. Both object headings and true north turn clockwise from +Y.
function sceneViewer(select) {
  const byId = id => document.getElementById(id);
  const viewport = byId('viewport');
  const zone = new Intl.DateTimeFormat('sv-SE', {
    timeZone:'America/Santiago',year:'numeric',month:'2-digit',day:'2-digit',
    hour:'2-digit',minute:'2-digit',hourCycle:'h23'
  });
  function hours() {
    const previous = byId('hour').selectedOptions[0]?.textContent.slice(0,5) || '13:00';
    const date = byId('day').value;
    const first = Date.parse(date+'T00:00:00Z');
    byId('hour').replaceChildren();
    for(let i=0;i<30;i++){
      const utc = new Date(first+i*3600000);
      if(!Number.isFinite(+utc))break;
      const [day,time] = zone.format(utc).split(' ');
      if(day===date){
        const option = new Option(time+' · UTC '+utc.toISOString().slice(11,16),utc.toISOString());
        byId('hour').add(option);
        if(time===previous)option.selected=true;
      }
    }
  }
  byId('day').value=zone.format(new Date()).split(' ')[0];
  hours();
  let renderer;
  try {
    renderer=new THREE.WebGLRenderer({antialias:true,alpha:true});
  } catch {
    byId('empty').textContent='WebGL no disponible. Puedes editar las medidas y exportar la escena.';
    return ()=>{};
  }
  const T=THREE, rad=Math.PI/180, canvas=renderer.domElement;
  canvas.setAttribute('aria-label','Vista 3D de la propuesta');
  canvas.tabIndex=0;
  viewport.append(canvas);
  renderer.setPixelRatio(Math.min(devicePixelRatio,2));
  renderer.shadowMap.enabled=true;
  renderer.shadowMap.type=T.PCFSoftShadowMap;
  const scene=new T.Scene(), camera=new T.OrthographicCamera(-10,10,10,-10,.01,100000);
  const light=new T.DirectionalLight(0xffe2ac,2.8);
  light.shadow.mapSize.set(2048,2048);
  light.shadow.bias=-.00015;
  const fill=new T.HemisphereLight(0xfff6e4,0xa8aabe,1.7);
  fill.position.set(0,0,1);
  scene.add(fill,light,light.target);
  const grid=new T.GridHelper(50,50,0x958770,0x474747);
  grid.rotation.x=Math.PI/2;
  const ground=new T.Mesh(new T.PlaneGeometry(1,1),new T.ShadowMaterial({opacity:.55}));
  ground.receiveShadow=true;
  scene.add(grid,ground);
  const colors={building:0xe1d5c2,roof:0xb28a69,neighbor:0x858996,tree:0x808b75,
                barrier:0xa68e78,pool:0x669aae};
  const center=new T.Vector3(), ray=new T.Raycaster();
  const box=new T.BoxGeometry(), sphere=new T.SphereGeometry(.5,24,16);
  let yaw=.62, pitch=.63, plan=false, span=18, zoom=1, drag=null;
  let meshes=[], variants, active, chosen;
  function volumes(objects){
    return objects.map((o,i)=>{
      const geometry=o.kind==='tree'?sphere:box;
      const mesh=new T.Mesh(geometry,new T.MeshStandardMaterial({color:colors[o.kind],roughness:.86}));
      mesh.scale.set(o.width,o.length,o.height);
      mesh.position.set(o.x,o.y,o.z+o.height/2);
      mesh.rotation.z=-o.angle*rad;
      mesh.castShadow=mesh.receiveShadow=true;
      mesh.userData.index=i;
      mesh.updateMatrixWorld();
      return mesh;
    });
  }
  function draw(){
    const aspect=viewport.clientWidth/Math.max(1,viewport.clientHeight);
    const half=span*.57/zoom/Math.min(1,aspect);
    Object.assign(camera,{left:-half*aspect,right:half*aspect,top:half,bottom:-half});
    camera.up.set(0,plan?1:0,plan?0:1);
    const direction=plan?new T.Vector3(0,0,1):
      new T.Vector3(Math.sin(yaw)*Math.cos(pitch),-Math.cos(yaw)*Math.cos(pitch),Math.sin(pitch));
    camera.position.copy(center).addScaledVector(direction,span*3);
    camera.lookAt(center);
    camera.updateProjectionMatrix();
    renderer.render(scene,camera);
  }
  function facadeTest(objects,sun){
    const models=volumes(objects);
    const results=[];
    objects.forEach((o,i)=>{
      if(o.kind!=='building')return;
      const visible=[];
      for(const [side,angle,depth] of [['+Y',0,o.length],['+X',90,o.width],['−Y',180,o.length],['−X',270,o.width]]){
        const bearing=(o.angle+angle)*rad;
        const normal=new T.Vector3(Math.sin(bearing),Math.cos(bearing),0);
        if(normal.dot(sun)<=1e-6)continue;
        const point=models[i].position.clone().addScaledVector(normal,depth/2+.0001);
        ray.set(point,sun);
        if(!ray.intersectObjects(models,false).length)visible.push(side);
      }
      results.push(o.label+' · '+(visible.join(', ')||'sin sol directo'));
    });
    models.forEach(m=>m.material.dispose());
    return results.join(' / ');
  }
  function solar(){
    const coords=['north','lat','lon'].map(byId);
    const [north,lat,lon]=coords.map(input=>input.valueAsNumber);
    const time=byId('hour').value;
    const valid=window.SunCalc && time && coords.every(el=>el.checkValidity()&&Number.isFinite(el.valueAsNumber));
    let text='Indica norte verdadero, coordenadas y hora para calcular las sombras.';
    byId('facades').textContent='';
    light.position.copy(center).add(new T.Vector3(-span,-span,2*span));
    light.target.position.copy(center);
    light.castShadow=false;
    light.intensity=1.6;
    if(valid){
      const {altitude,azimuth}=SunCalc.getPosition(new Date(time),lat,lon);
      const bearing=(azimuth/rad+540)%360;
      const heading=(bearing+north)*rad;
      const direction=new T.Vector3(Math.sin(heading)*Math.cos(altitude),
        Math.cos(heading)*Math.cos(altitude),Math.sin(altitude));
      text='Azimut '+bearing.toFixed(1)+'° · Elevación '+(altitude/rad).toFixed(1)+'°';
      if(altitude>0){
        light.position.copy(center).addScaledVector(direction,3*span);
        light.castShadow=true;
        light.intensity=3;
        const shadow=light.shadow.camera;
        Object.assign(shadow,{left:-span,right:span,top:span,bottom:-span,near:.01,far:6*span});
        shadow.updateProjectionMatrix();
        const length=1/Math.tan(altitude);
        text+=' · Sombra por metro de altura '+length.toFixed(2)+' m hacia '+((bearing+180)%360).toFixed(1)+'°';
        byId('facades').textContent=['A','B'].map(key=>{
          const result=facadeTest(variants[key],direction);
          return key+' · '+(result||'Sin vivienda modelada');
        }).join('\n');
      }else{
        light.intensity=0;
        text+=' · Noche, sin sol directo';
      }
    }
    byId('sun').textContent=text;
    draw();
  }
  function update(next,key,index){
    variants=next;active=key;chosen=index;
    for(const mesh of meshes){
      scene.remove(mesh);
      mesh.material.dispose();
      for(const edge of mesh.children){edge.geometry.dispose();edge.material.dispose()}
    }
    meshes=volumes(variants[active]);
    const bounds=new T.Box3();
    for(const mesh of meshes){
      const selected=mesh.userData.index===chosen;
      if(selected)mesh.material.color.setHex(0xf4ba63);
      const edge=new T.LineSegments(new T.EdgesGeometry(mesh.geometry,35),
        new T.LineBasicMaterial({color:selected?0xffe4a5:0x413931}));
      mesh.add(edge);
      scene.add(mesh);
      bounds.expandByObject(mesh);
    }
    byId('empty').hidden=meshes.length>0;
    if(meshes.length){
      bounds.min.z=Math.min(0,bounds.min.z);
      bounds.max.z=Math.max(0,bounds.max.z);
    }
    bounds.getCenter(center);
    span=Math.max(4,bounds.getSize(new T.Vector3()).length());
    grid.position.set(center.x,center.y,-.002);
    grid.scale.setScalar(Math.max(1,Math.ceil(span/20)));
    ground.position.set(center.x,center.y,0);
    ground.scale.setScalar(span*5);
    solar();
  }
  function view(top){
    plan=top;
    byId('plan-view').setAttribute('aria-pressed',String(top));
    byId('orbit').setAttribute('aria-pressed',String(!top));
    draw();
  }
  byId('plan-view').onclick=()=>view(true);
  byId('orbit').onclick=()=>view(false);
  byId('fit').onclick=()=>{zoom=1;yaw=.62;pitch=.63;draw()};
  canvas.onpointerdown=e=>{
    drag={x:e.clientX,y:e.clientY,yaw,pitch};
    canvas.setPointerCapture(e.pointerId);
  };
  canvas.onpointermove=e=>{
    if(!drag||plan)return;
    yaw=drag.yaw-(e.clientX-drag.x)*.009;
    pitch=Math.min(1.55,Math.max(.05,drag.pitch+(e.clientY-drag.y)*.009));
    draw();
  };
  canvas.onpointercancel=()=>{drag=null};
  canvas.onpointerup=e=>{
    const start=drag;drag=null;
    if(!start||Math.hypot(e.clientX-start.x,e.clientY-start.y)>5)return;
    const r=canvas.getBoundingClientRect();
    ray.setFromCamera({x:2*(e.clientX-r.left)/r.width-1,y:1-2*(e.clientY-r.top)/r.height},camera);
    const hit=ray.intersectObjects(meshes,false)[0];
    if(hit)select(hit.object.userData.index);
  };
  canvas.onwheel=e=>{
    e.preventDefault();
    zoom=Math.max(.25,Math.min(12,zoom*Math.exp(-e.deltaY*.001)));
    draw();
  };
  canvas.onkeydown=e=>{
    if(e.key==='ArrowLeft'||e.key==='ArrowRight'){yaw+=e.key==='ArrowLeft'?-.15:.15;draw()}
  };
  byId('day').onchange=()=>{hours();solar()};
  for(const id of ['lat','lon','north','hour'])byId(id).addEventListener('input',solar);
  new ResizeObserver(()=>{
    renderer.setSize(viewport.clientWidth,viewport.clientHeight,false);
    draw();
  }).observe(viewport);
  return update;
}

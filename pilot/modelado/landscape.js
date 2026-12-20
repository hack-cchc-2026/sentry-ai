'use strict'
// East X / south Z in the public data layer. Align the local editing axes to
// the long edges of the tower footprint. The panorama has no external images.
function santiagoLandscape(T,terrain){
 const group=new T.Group()
 group.rotation.y=.55
 const light=new T.Vector3(-.71,.8,-.42).normalize()
 const common={sunDir:{value:light}}
 const sky=new T.Mesh(new T.SphereGeometry(70300,40,24),new T.ShaderMaterial({
  side:T.BackSide,depthWrite:false,uniforms:common,
  vertexShader:`
    varying vec3 dir;
    void main(){
      dir=position;
      gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
      gl_Position.z=gl_Position.w;
    }`,
  fragmentShader:`
    varying vec3 dir;
    uniform vec3 sunDir;
    float rnd(vec2 p){
      vec3 q=fract(p.xyx*vec3(.1031,.103,.0973));
      q+=dot(q,q.yzx+33.33);
      return fract((q.x+q.y)*q.z);
    }
    float noise(vec2 p){
      vec2 a=floor(p),u=fract(p);
      u=u*u*(3.-2.*u);
      return mix(mix(rnd(a),rnd(a+vec2(1.,0.)),u.x),
                 mix(rnd(a+vec2(0.,1.)),rnd(a+1.),u.x),u.y);
    }
    void main(){
      vec3 d=normalize(dir);
      float sun=clamp(dot(d,sunDir),0.,1.);
      float h=max(0.,d.y);
      vec3 c=mix(vec3(.88,.85,.81),vec3(.22,.48,.72),1.-exp(-h*5.));
      vec2 p=d.xz/max(.05,h)*vec2(1.45,2.3);
      float f=.54*noise(p)+.27*noise(p*2.2)+.13*noise(p*5.)+.06*noise(p*14.);
      c=mix(c,vec3(.99,.975,.948),smoothstep(.48,.82,f)*.62*smoothstep(.02,.24,h));
      c+=vec3(.32,.23,.13)*pow(sun,8.)+vec3(.65,.62,.51)*pow(sun,96.);
      gl_FragColor=vec4(c,1.);
    }`
 }))
 sky.renderOrder=-4
 group.add(sky)
 const {samples,radii,step}=terrain,bytes=atob(terrain.data)
 const pos=[],index=[]
 for(let i=0;i<radii.length;i++){
  const r=radii[i]
  for(let j=0;j<samples;j++){
   const a=j*Math.PI*2/samples,k=i*samples+j,l=i*samples+(j+1)%samples
   const h=bytes.charCodeAt(k)*step
   pos.push(r*Math.sin(a),h-45,r*Math.cos(a))
   if(i)index.push(k,l,k-samples,l,l-samples,k-samples)
  }
 }
 const geo=new T.BufferGeometry()
 geo.setAttribute('position',new T.Float32BufferAttribute(pos,3))
 geo.setIndex(index)
 geo.computeVertexNormals()
 const mountain=new T.Mesh(geo,new T.ShaderMaterial({
  side:T.DoubleSide,uniforms:common,
  vertexShader:`
    varying vec3 P,N;
    void main(){
      P=position;N=normal;
      gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
    }`,
  fragmentShader:`
    varying vec3 P,N;
    uniform vec3 sunDir;
    float hash(vec2 a){
      vec3 p=fract(a.xyx*.1031);
      p+=dot(p,p.yzx+33.33);
      return fract((p.x+p.y)*p.z);
    }
    void main(){
      vec3 n=normalize(N);
      if(n.y<0.)n=-n;
      float dist=length(P.xz);
      float grain=hash(floor((P.xz+P.y*.82)*.013))-.5;
      float ravine=.065*sin(P.x*.012+P.z*.003+P.y*.008)+.064*cos(P.z*.022-P.y*.015);
      grain+=ravine*1.35;
      float sun=dot(n,sunDir)+.29*grain- .26;
      float snow=smoothstep(1700.,2650.,P.y+grain*950.)*smoothstep(.44,.86,n.y+.25*grain);
      vec3 rock=mix(vec3(.20,.255,.315),vec3(.69,.59,.51),smoothstep(-.22,1.,sun));
      rock=mix(vec3(.265,.325,.30)*(.6+.46*sun),rock,smoothstep(0.,1300.,P.y));
      vec3 ice=mix(vec3(.43,.56,.72),vec3(1.,.99,.965),smoothstep(-.04,.74,sun));
      vec3 c=mix(rock,ice,snow);
      float mist=(.18+.56*(1.-exp(-dist*.000035)))*(1.-.45*smoothstep(900.,4000.,P.y));
      c=mix(c,vec3(.70,.785,.866),mist);
      vec3 valley=vec3(.585,.645,.696)+.13*grain*exp(-dist*.00018);
      c=mix(valley,c,smoothstep(-30.,420.,P.y));
      gl_FragColor=vec4(c,1.);
    }`
 }))
 group.add(mountain)
 return {group,light}
}

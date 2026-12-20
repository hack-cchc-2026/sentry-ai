"""Render the packaged geometry and UVs independently for the phone poster."""
import base64
from pathlib import Path
import os, sys
from zipfile import ZipFile
import numpy as np
from pxr import Usd, UsdGeom
from playwright.sync_api import sync_playwright

from build_ar import package

def encoded(data,dtype):
    return base64.b64encode(np.asarray(data,dtype=dtype).tobytes()).decode()

def poster(root):
    path=root/'Costanera.usdz'
    model=Usd.Stage.Open(str(path))
    with ZipFile(path) as z:
        png=base64.b64encode(z.read(z.namelist()[1])).decode()
    parts=[]
    for prim in model.Traverse():
        if not prim.IsA(UsdGeom.Mesh):
            continue
        mesh=UsdGeom.Mesh(prim)
        parts.append([prim.GetName(),encoded(mesh.GetPointsAttr().Get(),'<f4'),
            encoded(UsdGeom.PrimvarsAPI(prim).GetPrimvar('st').Get(),'<f4'),
            encoded(mesh.GetFaceVertexIndicesAttr().Get(),'<u4')])
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ['CHROMIUM'])
        tab=browser.new_page()
        tab.add_script_tag(path=package.vendor/'three-0.160.1.min.js')
        result=tab.evaluate("""async ([png,parts])=>{
          const T=THREE,dec=d=>Uint8Array.from(atob(d),x=>x.charCodeAt(0)).buffer
          const texture=await new T.TextureLoader().loadAsync('data:image/png;base64,'+png)
          texture.colorSpace=T.SRGBColorSpace
          texture.anisotropy=8
          const scene=new T.Scene(),renderer=new T.WebGLRenderer({antialias:true,alpha:true})
          renderer.setSize(1440,1080)
          const camera=new T.OrthographicCamera(-.384,.384,.288,-.288,.01,4)
          for(const [name,p,t,i] of parts){
            const g=new T.BufferGeometry()
            g.setAttribute('position',new T.BufferAttribute(new Float32Array(dec(p)),3))
            g.setAttribute('uv',new T.BufferAttribute(new Float32Array(dec(t)),2))
            g.setIndex(new T.BufferAttribute(new Uint32Array(dec(i)),1))
            const mat=new T.MeshStandardMaterial({map:texture,side:T.DoubleSide,flatShading:true,roughness:.72})
            const mesh=new T.Mesh(g,mat)
            scene.add(mesh)
          }
          scene.add(new T.HemisphereLight(0xe4efff,0xcaab88,1.95))
          const sun=new T.DirectionalLight(0xffefdc,2.25)
          sun.position.set(-.6,.9,.25)
          scene.add(sun)
          const shots=[]
          for(const [yaw,el,zoom,center] of [[-1.08,.56,1,.038],[-.9,.32,2.35,.11],[2.4,.75,1,.02]]){
           camera.position.set(Math.sin(yaw),Math.tan(el)+center,Math.cos(yaw))
           camera.lookAt(0,center,0);camera.zoom=zoom;camera.updateProjectionMatrix()
           renderer.render(scene,camera)
           const card=document.createElement('canvas')
           card.width=1440;card.height=1080
           const c=card.getContext('2d'),bg=c.createRadialGradient(720,530,50,720,530,720)
           bg.addColorStop(0,'#374453');bg.addColorStop(1,'#111214')
           c.fillStyle=bg;c.fillRect(0,0,1440,1080)
           c.shadowBlur=42;c.shadowColor='#04060a';c.shadowOffsetY=28
           c.drawImage(renderer.domElement,0,0)
           shots.push(card.toDataURL('image/jpeg',.94).split(',')[1])
          }
          return shots
        }""",[png,parts])
        for key,data in zip(['Conjunto','Detalle','Reverso'],result):
            (root/(key+'.jpg')).write_bytes(base64.b64decode(data))
        browser.close()

if __name__=='__main__':
    poster(Path(sys.argv[1]).resolve())

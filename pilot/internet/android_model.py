"""Convert the approved public tabletop USDZ to a self-contained Android glTF 2.0 asset."""
import json
import struct
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from pxr import Usd, UsdGeom, UsdShade


def align(data, padding=b'\0'):
    return data + padding*((-len(data))%4)


def build_glb(source, output):
    stage=Usd.Stage.Open(str(Path(source).resolve()))
    assert UsdGeom.GetStageMetersPerUnit(stage)==1 and UsdGeom.GetStageUpAxis(stage)=='Y'
    out=dict(asset=dict(version='2.0',generator='SENTRY tabletop',copyright='OpenStreetMap contributors ODbL 1.0, Terrain Tiles / USGS'),
             scene=0,scenes=[dict(nodes=[])],nodes=[],meshes=[],materials=[],
             textures=[dict(source=0)],images=[],accessors=[],bufferViews=[])
    binary=bytearray()
    def view(raw,**opts):
        index=len(out['bufferViews'])
        out['bufferViews'].append(dict(buffer=0,byteOffset=len(binary),byteLength=len(raw),**opts))
        binary.extend(align(raw))
        return index
    def attribute(array,typ,**opts):
        assert np.isfinite(array).all()
        index=len(out['accessors'])
        data=np.ascontiguousarray(array,dtype='<f4')
        out['accessors'].append(dict(bufferView=view(data.tobytes(),target=34962),
                                     type=typ,componentType=5126,count=len(data),**opts))
        return index
    with ZipFile(source) as archive:
        png=archive.read(next(n for n in archive.namelist() if n.endswith('Acabados.png')))
        assert struct.unpack('>II',png[16:24])==(2048,2048)
        out['images'].append(dict(bufferView=view(png),mimeType='image/png'))
    count=0
    for prim in stage.Traverse():
        if not prim.IsA(UsdGeom.Mesh):
            continue
        mesh=UsdGeom.Mesh(prim)
        name=prim.GetName()
        points=np.array(mesh.GetPointsAttr().Get(),dtype='<f4')
        faces=np.array(mesh.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)
        assert np.all(np.asarray(mesh.GetFaceVertexCountsAttr().Get())==3)
        uv=np.array(UsdGeom.PrimvarsAPI(prim).GetPrimvar('st').Get(),dtype='<f4')
        uv[:,1]=1-uv[:,1]  # glTF's origin is the top left
        if name=='Arbolado':
            # Preserve complete eight-triangle canopies nearest the tower.
            groups=faces.reshape(-1,8,3)
            centres=points[groups].mean(axis=(1,2))
            take=np.argsort(np.linalg.norm(centres[:,[0,2]],axis=1),kind='stable')[:540]
            faces=groups[take].reshape(-1,3)
        vertices=points[faces]
        # glTF 2.0 §3.7.2.1. Omitted normals request flat faces, matching the USD mesh.
        rows=np.concatenate([vertices,uv[faces]],axis=2)
        unique,indices=np.unique(rows.reshape(-1,5),axis=0,return_inverse=True)
        pos=unique[:,:3]
        assert pos[:,1].min()>=0 and np.linalg.norm(pos[:,[0,2]],axis=1).max()<=.35
        if name=='Torre_Corona_y_perfiles':
            assert abs(pos[:,1].max()-313/1400)<1e-6
        attrs=dict(POSITION=attribute(pos,'VEC3',min=pos.min(0).tolist(),max=pos.max(0).tolist()),
                   TEXCOORD_0=attribute(unique[:,3:],'VEC2'))
        short=len(unique)<65535
        element=len(out['accessors'])
        out['accessors'].append(dict(bufferView=view(indices.astype('<u2' if short else '<u4').tobytes(),target=34963),
                                     componentType=5123 if short else 5125,type='SCALAR',count=indices.size))
        shader=UsdShade.Shader.Get(stage,'/Costanera/Looks/'+name+'/Surface')
        material=dict(baseColorTexture=dict(index=0),metallicFactor=shader.GetInput('metallic').Get(),
                      roughnessFactor=shader.GetInput('roughness').Get())
        idx=len(out['meshes'])
        out['materials'].append(dict(name=name,pbrMetallicRoughness=material,doubleSided=True))
        out['meshes'].append(dict(name=name,primitives=[dict(attributes=attrs,indices=element,material=idx)]))
        out['nodes'].append(dict(mesh=idx,name=name))
        out['scenes'][0]['nodes'].append(idx)
        count+=len(faces)
    assert len(out['meshes'])==9 and 0<count<=100000
    out['buffers']=[dict(byteLength=len(binary))]
    meta=align(json.dumps(out,separators=(',',':'),allow_nan=False).encode(),b' ')
    size=28+len(meta)+len(binary)
    assert size<10000000
    data=struct.pack('<4sIII4s',b'glTF',2,size,len(meta),b'JSON')+meta
    data+=struct.pack('<I4s',len(binary),b'BIN\0')+binary
    assert len(data)==size
    Path(output).write_bytes(data)
    print('Android asset',count,'triangles',size,'bytes')


if __name__=='__main__':
    import sys
    build_glb(sys.argv[1],sys.argv[2])

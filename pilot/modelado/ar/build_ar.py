"""Create the offline Quick Look model from the current desktop editor."""
import base64
import io
import json
import math
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
from playwright.sync_api import sync_playwright
from pxr import Sdf, Usd, UsdGeom, UsdShade, UsdUtils, UsdValidation, Vt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import package


def render(directory):
    page = directory/'miniature.html'
    package.build(page, HERE/'miniature.js')
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ['CHROMIUM'])
        tab = browser.new_page(viewport={'width':1200,'height':800})
        errors = []
        tab.on('pageerror', lambda e: errors.append(str(e)))
        tab.on('console', lambda e: errors.append(e.text) if e.type=='error' else None)
        tab.on('request', lambda r: errors.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
        tab.goto(page.as_uri())
        tab.wait_for_function('window.tabletop || false',timeout=20000)
        assert not errors, errors
        pixels = base64.b64decode(tab.evaluate('tabletop.atlas'))
        (directory/'Acabados.png').write_bytes(pixels)
        for name in tab.evaluate('Object.keys(tabletop.parts)'):
            part = tab.evaluate('n => tabletop.parts[n]', name)
            triangles = np.frombuffer(base64.b64decode(part['buffer']),dtype='<f4').reshape(-1,3,5)
            yield name, part['metal'], part['rough'], triangles
        browser.close()


def material(stage, name, metallic, roughness):
    base='/Costanera/Looks/'+name
    material = UsdShade.Material.Define(stage,base)
    shader = UsdShade.Shader.Define(stage,base+'/Surface')
    shader.CreateIdAttr('UsdPreviewSurface')
    for key,value in [('metallic',metallic),('roughness',roughness)]:
        shader.CreateInput(key,Sdf.ValueTypeNames.Float).Set(value)
    tex = UsdShade.Shader.Define(stage,base+'/Color')
    tex.CreateIdAttr('UsdUVTexture')
    tex.CreateInput('file',Sdf.ValueTypeNames.Asset).Set(Sdf.AssetPath('Acabados.png'))
    tex.CreateInput('sourceColorSpace',Sdf.ValueTypeNames.Token).Set('sRGB')
    st = UsdShade.Shader.Define(stage,base+'/UV')
    st.CreateIdAttr('UsdPrimvarReader_float2')
    st.CreateInput('varname',Sdf.ValueTypeNames.String).Set('st')
    st.CreateOutput('result', Sdf.ValueTypeNames.Float2)
    tex.CreateInput('st',Sdf.ValueTypeNames.Float2).ConnectToSource(st.ConnectableAPI(),'result')
    tex.CreateOutput('rgb', Sdf.ValueTypeNames.Float3)
    shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).ConnectToSource(tex.ConnectableAPI(),'rgb')
    shader.CreateOutput('surface',Sdf.ValueTypeNames.Token)
    material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
    return material


def add_mesh(stage, name, metallic, rough, triangles):
    assert np.isfinite(triangles).all()
    v=triangles[:,:,:3]
    area=np.linalg.norm(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]),axis=1)
    tri=triangles[area>1e-11]
    assert len(tri)>0
    data,indices=np.unique(tri.reshape(-1,5),axis=0,return_inverse=True)
    xyz=np.ascontiguousarray(data[:,:3])
    uv=np.ascontiguousarray(data[:,3:])
    assert uv.min()>=0 and uv.max()<=1 and xyz[:,1].min()>=0, name
    mesh=UsdGeom.Mesh.Define(stage,'/Costanera/'+name)
    points=Vt.Vec3fArray.FromNumpy(xyz)
    mesh.CreatePointsAttr(points)
    mesh.CreateExtentAttr(UsdGeom.PointBased.ComputeExtent(points))
    mesh.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(tri),3,np.int32)))
    mesh.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(indices.ravel().astype(np.int32)))
    mesh.CreateSubdivisionSchemeAttr('none')
    mesh.CreateDoubleSidedAttr(True)
    st=UsdGeom.PrimvarsAPI(mesh).CreatePrimvar('st',Sdf.ValueTypeNames.TexCoord2fArray,UsdGeom.Tokens.vertex)
    st.Set(Vt.Vec2fArray.FromNumpy(uv))
    UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(material(stage,name,metallic,rough))
    print(name,len(tri),'triangles',len(xyz),'vertices',flush=True)


def check(model):
    with ZipFile(model) as z:
        assert z.testzip() is None
        assert z.namelist()[0]=='Costanera.usdc' and len(z.namelist())==2
        assert z.namelist()[1].endswith('Acabados.png')
    stage=Usd.Stage.Open(str(model))
    assert stage.GetDefaultPrim() and UsdGeom.GetStageMetersPerUnit(stage)==1
    assert UsdGeom.GetStageUpAxis(stage)=='Y'
    names=set()
    total=0
    for prim in stage.Traverse():
        if not prim.IsA(UsdGeom.Mesh):
            continue
        names.add(prim.GetName())
        mesh=UsdGeom.Mesh(prim)
        xyz=np.asarray(mesh.GetPointsAttr().Get())
        uv=np.asarray(UsdGeom.PrimvarsAPI(prim).GetPrimvar('st').Get())
        indices=np.asarray(mesh.GetFaceVertexIndicesAttr().Get())
        assert indices.min()>=0 and indices.max()<len(xyz) and len(uv)==len(xyz)
        assert np.isfinite(xyz).all() and np.isfinite(uv).all()
        assert np.linalg.norm(xyz[:,[0,2]],axis=1).max()<=.350
        assert xyz[:,1].min()>=0 and xyz[:,1].max()<=.224
        if prim.GetName()=='Torre_Corona_y_perfiles':
            assert math.isclose(xyz[:,1].max(),313/1400,abs_tol=1e-6)
        assert UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial()[0]
        total+=len(indices)//3
    assert names=={'Torre_Vidrio','Torre_Corona_y_perfiles','Santiago_y_centro_comercial',
                   'Fachadas','Mapocho','Calles_y_plaza','Arbolado','Andes','Base'}
    validators=UsdValidation.ValidationRegistry().GetOrLoadAllValidators()
    problems=UsdValidation.ValidationContext(validators).Validate(stage)
    if problems:
        raise RuntimeError([p.GetErrorAsString() for p in problems])
    print(len(validators),'validators passed;',total,'triangles;',model.stat().st_size,'bytes')


def build(out):
    out.mkdir(exist_ok=True,parents=True)
    model=out/'Costanera.usdz'
    with TemporaryDirectory() as tmp:
        directory=Path(tmp)
        path=str(directory/'Costanera.usdc')
        stage=Usd.Stage.CreateNew(path)
        UsdGeom.SetStageUpAxis(stage,'Y')
        UsdGeom.SetStageMetersPerUnit(stage,1)
        root=UsdGeom.Xform.Define(stage,'/Costanera').GetPrim()
        stage.SetDefaultPrim(root)
        root.SetDocumentation('Gran Torre Santiago 1:1400. Compressed distant context. © OpenStreetMap contributors, ODbL 1.0, https://openstreetmap.org/copyright. Terrain Tiles / USGS.')
        UsdGeom.Scope.Define(stage,'/Costanera/Looks')
        for part in render(directory):
            add_mesh(stage,*part)
        stage.GetRootLayer().Save()
        if not UsdUtils.CreateNewARKitUsdzPackage(path,str(model)):
            raise RuntimeError('USDZ packaging failed')
        del stage
    check(model)


if __name__=='__main__':
    build(Path(sys.argv[1]).resolve())

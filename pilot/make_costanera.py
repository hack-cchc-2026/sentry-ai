"""Build the illustrative 1:1000 Apple Quick Look model. Build only: usd-core==26.11."""
from collections import defaultdict
import json, subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from pxr import Sdf, Usd, UsdGeom, UsdShade, UsdUtils, UsdValidation

SCALE = 1000

def geometry():
    # Use the exact same mesh as the interactive viewer, without a section cut.
    script = "const m=require('./costanera.js'); process.stdout.write(JSON.stringify([m.palette,m.build()]))"
    palette, mesh = json.loads(subprocess.check_output(
        ['node', '-e', script], cwd=Path(__file__).resolve().parent))
    faces = defaultdict(list)
    for face in mesh:
        faces[face['mat']].append([tuple(c/SCALE for c in point) for point in face['points']])
    levels = [p[1] for group in faces.values() for face in group for p in face]
    assert min(levels)==0 and max(levels)==.3
    return palette, faces

def build(out):
    with TemporaryDirectory() as temp:
        path = str(Path(temp)/'Costanera.usdc')
        stage = Usd.Stage.CreateNew(path)
        UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.y)
        UsdGeom.SetStageMetersPerUnit(stage,1)
        stage.SetDefaultPrim(UsdGeom.Xform.Define(stage,'/Costanera').GetPrim())
        UsdGeom.Scope.Define(stage,'/Costanera/Looks')
        palette, groups = geometry()
        for name,faces in groups.items():
            material = UsdShade.Material.Define(stage,'/Costanera/Looks/'+name)
            shader = UsdShade.Shader.Define(stage,material.GetPath().AppendChild('Surface'))
            shader.CreateIdAttr('UsdPreviewSurface')
            rgb = tuple((v/255.)**2.2 for v in bytes.fromhex(palette[name]))
            for key,value in [('diffuseColor',rgb),('metallic',.28),('roughness',.32)]:
                shader.CreateInput(key,Sdf.ValueTypeNames.Color3f if key=='diffuseColor' else Sdf.ValueTypeNames.Float).Set(value)
            material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
            mesh = UsdGeom.Mesh.Define(stage,'/Costanera/'+name)
            points,indices,counts=[],[],[]
            for face in faces:
                for k in range(1,len(face)-1):
                    counts.append(3)
                    indices.extend(range(len(points),len(points)+3))
                    points.extend([face[0],face[k],face[k+1]])
            mesh.CreatePointsAttr(points)
            mesh.CreateExtentAttr(UsdGeom.PointBased.ComputeExtent(points))
            mesh.CreateFaceVertexIndicesAttr(indices)
            mesh.CreateFaceVertexCountsAttr(counts)
            mesh.CreateSubdivisionSchemeAttr('none')
            mesh.CreateDoubleSidedAttr(True)
            UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(material)
        stage.GetRootLayer().Save()
        if not UsdUtils.CreateNewARKitUsdzPackage(path,str(out)):
            raise RuntimeError('USDZ packaging failed')
    with ZipFile(out) as z:
        assert z.testzip() is None and z.namelist()==['Costanera.usdc']
    model=Usd.Stage.Open(str(out))
    assert model.GetDefaultPrim() and UsdGeom.GetStageMetersPerUnit(model)==1
    validators = UsdValidation.ValidationRegistry().GetOrLoadAllValidators()
    problems = UsdValidation.ValidationContext(validators).Validate(model)
    if problems:
        raise RuntimeError([p.GetErrorAsString() for p in problems])
    print(len(validators),'OpenUSD validators passed',out.stat().st_size,'bytes')
if __name__=='__main__':
    build(Path(__file__).with_name('costanera.usdz').resolve())

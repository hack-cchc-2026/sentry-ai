"""Assemble a standalone Windows folder without rebuilding any hosted site."""
import argparse
import hashlib
import importlib.metadata
import re
import shutil
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
pilot = here.parent
repo = pilot.parent
sys.path.insert(0,str(pilot/'modelado'))
from package import build
from server import PUBLIC


def read(file):
    return file.read_text(encoding='utf-8-sig')


def shell():
    template = read(repo/'companion'/'desktop.html')
    bar = template[template.index('<header>'):template.index('</header>')+9]
    bar = bar[:bar.index('<button')]+bar[bar.index('</nav>'):]
    bar = (bar.replace('<header>','<header id="shellbar">').replace('Prueba local','Estudio de obra')
           .replace('Conectando…','Ver en móvil').replace(' role="status"',''))
    panels = iter('inicio planos presupuesto predio modelo ruido cuenta chat avance qr'.split())
    def link(_):
        key = next(panels)
        return f'<a data-panel="{key}" href="obra?panel={key}#win32"'
    bar,count = re.subn('<a href="[^"]+"',link,bar)
    assert count == 10
    return bar


def assemble():
    base = read(pilot/'trabajo.html')
    base = base.replace('<link rel="manifest" href="/manifest.webmanifest">','<link rel="icon" href="studio/mark.svg">')
    base = base.replace('SENTRY · Obra','SENTRY · Estudio de obra')
    base = base.replace('<!-- WIN32_HEADER -->',shell())
    base = base.replace('<link rel="stylesheet" href="/studio.css">',
                        '<link rel="stylesheet" href="studio.css"><link rel="stylesheet" href="estudio.css">')
    base = base.replace('data-panel="edificio">Escena','data-panel="modelo">Escena')
    base = base.replace('Planos QR','Realidad aumentada')
    start = base.index('<nav>',base.index('<main>'))
    base = base[:start]+'''<nav aria-label="Secciones">
<button data-panel="inicio">Inicio</button><button data-panel="modelo">Estudio 3D</button>
<button data-panel="avance">Avance</button><button data-panel="planos">Planos</button>
<button data-panel="qr">RA</button>'''+base[base.index('</nav>',start):]
    for key,file in [('inicio','home.html'),('qr','mobile.html')]:
        start = base.index(f'<section hidden id="{key}">')
        base = base[:start]+read(here/file)+base[base.index('</section>',start)+10:]
    base = base.replace('Explorar en 3D ↗','Ver corte ↗')
    base = base.replace('<a class="load" href="/ar.html">Abrir visor 3D y AR ↗</a>',
                        '<button class="load" data-panel="modelo">Editar torre completa ↗</button>')
    base = base.replace('Mostrar QR en la PC','Maqueta en el teléfono')
    base = base.replace('<div id="readings"></div>',
                        '<div id="readings"></div><button hidden id="restoreNoise" class="ghost">Volver al archivo de Barcelona</button>')
    base = base.replace('accept="image/png,image/jpeg,.geojson"', 'accept="image/png,image/jpeg,.geojson,.dxf"')
    base = base.replace('PNG o JPG · 20 MB','DXF 2D · 1 MB &nbsp; / &nbsp; PNG o JPG · 20 MB')
    base = base.replace('<script src="/trabajo.js">','<script src="dxf.js"></script><script src="/trabajo.js">')
    base = base.replace('<p id="caption">','<button class="ghost" hidden id="clearSheet">Cerrar archivo</button><p id="caption">')
    base = base.replace('Obras · Archivo público','Estudio de obra')
    base = base.replace('Los archivos que importas permanecen en esta pestaña y se descartan al cerrarla o recargar. No se sincronizan con otros dispositivos.',
                        'Los archivos importados solo se usan en este dispositivo. Se descartan al cerrar o recargar.')
    base = base.replace('</html>','<script src="estudio.js"></script></html>')
    base = re.sub(r'(src|href)="/',r'\1="',base)
    assert '/ar.html' not in base and '/costanera.svg' not in base
    return base


def bundle(out, source, runtime, exe):
    if out.exists() and any(out.iterdir()) and not (out/'companion/web/estudio.js').is_file():
        raise ValueError('Use a new build folder')
    app = out/'companion'
    web = app/'web'
    web.mkdir(parents=True,exist_ok=True)
    def copy_changed(src,dest):
        dest = Path(dest)
        if not dest.is_file() or dest.read_bytes()!=Path(src).read_bytes():
            shutil.copyfile(src,dest)
        return str(dest)

    shutil.copytree(runtime,out/'runtime',dirs_exist_ok=True,copy_function=copy_changed)
    copy_changed(exe,app/'SentryEstudio.exe')
    shutil.copyfile(here/'server.py',app/'desktop.py')
    dep = importlib.metadata.distribution('qrcode')
    shutil.copytree(dep.locate_file('qrcode'),app/'deps/qrcode',dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('__pycache__','tests','*.pyc'))
    license_file = next(path for path in dep.files if path.name=='LICENSE')
    shutil.copyfile(dep.locate_file(license_file),app/'deps/qrcode-LICENSE.txt')
    shutil.copyfile(here/'README.md',out/'LEEME.md')
    ar = source/'Costanera-iPhone'
    for name in ('FUENTES.md','santiago.json'):
        shutil.copyfile(ar/name,out/name)
    shutil.copyfile(repo/'previews/sentry-frontend/predio/vendor/three-LICENSE.txt',out/'three-LICENSE.txt')
    build_web(web,ar,source/'Costanera-3D/Conjunto.png')
    digest = out/'SHA256.txt'
    digest.write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(out).as_posix()}\n'
                              for p in sorted(out.rglob('*')) if p.is_file() and p!=digest),encoding='utf8')


def build_web(web, ar, cover):
    """Assemble the same assets for the desktop bundle and online team build."""
    assert hashlib.sha256((ar/'Costanera.usdz').read_bytes()).hexdigest() == 'b49be408e16a55a8497a993f768f9dd5e5a94cdbc3e22735f29804d48bc96099'
    for name in PUBLIC:
        file = web/name
        file.parent.mkdir(exist_ok=True,parents=True)
        if name=='obra':
            file.write_text(assemble(),encoding='utf8')
        elif name=='editor.html':
            build(file)
            text = read(file).replace('</style>','\n'+read(here/'frame.css')+'</style>',1)
            text = text.replace('</head>', '<script>'+read(here/'frame.js')+'</script></head>',1)
            file.write_text(text,encoding='utf8')
        elif name=='parks.js':
            file.write_text(read(pilot/name).replace("fetch('/parks.json')","fetch('parks.json')"),encoding='utf8')
        elif name=='workspace.js':
            text = read(pilot/name).replace("window.scrollTo(0,0)","window.scrollTo(0,0)\n window.dispatchEvent(new CustomEvent('studio-panel',{detail:id}))")
            text = text.replace("view||(location.hash==='#win32'?'inicio':'avance')","view||'inicio'")
            file.write_text(text,encoding='utf8')
        else:
            origin = pilot/name
            if name.startswith('studio/'):
                origin = repo/'previews/sentry-frontend'/name[7:]
            elif name=='scales.js':
                origin = repo/'companion'/name
            elif name in ('Costanera.usdz','Conjunto.jpg'):
                origin = ar/name
            elif name=='Santiago.png':
                origin = cover
            elif name.startswith('estudio.') or name=='dxf.js':
                origin = here/name
            shutil.copyfile(origin,file)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for argument in ('out','source','runtime','exe'):
        parser.add_argument(argument,type=Path)
    bundle(**vars(parser.parse_args()))

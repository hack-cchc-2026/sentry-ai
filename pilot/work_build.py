"""Package only the local file workspace. Never package operator data."""
from pathlib import Path
import hashlib,json,sys,shutil,re
src=Path(__file__).resolve().parent
t=Path(sys.argv[1]).resolve()
assert json.loads((t/'.vercel/project.json').read_text())['projectName']=='sentry-obra-movil'
pub=t/'workspace'
pub.mkdir(exist_ok=True)
def cp(source,name):
    dest=pub/name
    dest.parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(source,dest)
for name in ['workspace.js','workspace.css','ar.html','ar.js','costanera.usdz','colocar.svg','costanera.svg','parks.json','parks.js','costanera.js','archive.js','studio.css','dossier.js','torre.js','trabajo.js','imports.js','avance.csv','ruido.csv']:
    cp(src/name,name)
for name in ['index.html','obra.html','app/index.html']:
    cp(src/'trabajo.html',name)
for name in ('mark.svg','ruido/noise-core.js'):
    cp(src.parent/'previews/sentry-frontend'/name,'studio/'+name)
for name in ['jsqr.min.js','jsqr-LICENSE.txt']:
    cp(src.parent/'previews/sentry-frontend/avance'/name,name)
# Reuse the actual Windows shell links and line icons, avoiding a second iframe.
cp(src.parent/'companion/scales.js','scales.js')
desktop=(src.parent/'companion/desktop.html').read_text(encoding='utf8')
header=desktop[desktop.index('<header>'):desktop.index('</header>')+len('</header>')]
header=header[:header.index('<button')]+header[header.index('</nav>'):]
header=header.replace('<header>','<header id="shellbar">').replace('Prueba local','Control de obra')
header=header.replace('Conectando…','Planos QR').replace(' role="status"','')
panels=iter(['inicio','planos','presupuesto','predio','edificio','ruido','cuenta','chat','avance','qr'])
def link(_):
    key=next(panels)
    return f'<a data-panel="{key}" href="/obra?panel={key}#win32"'
header,count=re.subn('<a href="[^"]+"',link,header)
assert count==10
# Tie first-load scripts to the HTML build so a cached reader cannot replace the new viewer.
for name in ('ar.html', 'index.html', 'obra.html', 'app/index.html'):
    file=pub/name
    text=file.read_text(encoding='utf8').replace('<!-- WIN32_HEADER -->',header)
    for script in ('scales.js','workspace.js','workspace.css','costanera.js','archive.js','studio.css','dossier.js','torre.js','ar.js','trabajo.js','parks.js','imports.js'):
        tag=hashlib.sha256((pub/script).read_bytes()).hexdigest()[:12]
        text=text.replace(f'href="/{script}"',f'href="/{script}?v={tag}"')
        text=text.replace(f'src="/{script}"', f'src="/{script}?v={tag}"')
    file.write_text(text,encoding='utf8')
for w in [180,192,512]:
    cp(t/f'app/icon-{w}.png',f'app/icon-{w}.png')
manifest=json.loads((t/'public/manifest.webmanifest').read_text())
manifest.update(name='SENTRY · Obra')
(pub/'manifest.webmanifest').write_text(json.dumps(manifest))
conf=json.loads((src/'vercel.json').read_text())
# Redirect legacy WebView links before its old iframe theme tries to decorate the new document.
legacy={
 'inicio':['/studio/index.html','/studio','/studio/herramientas','/studio/herramientas/index.html','/desktop'],
 'planos':['/planos.html','/planos'],
 'presupuesto':['/cambios.html','/cambios'],
 'predio':['/studio/predio/index.html','/studio/predio'],
 'edificio':['/studio/predio/sandbox.html'],
 'ruido':['/studio/ruido/index.html','/studio/ruido'],
 'cuenta':['/account.html','/account'],
 'chat':['/studio/chat/index.html','/studio/chat'],
 'avance':['/studio/avance/index.html','/studio/avance'],
 'qr':['/copias.html','/mobile']
}
conf['redirects']=[dict(source=path,destination='/obra?panel='+panel,permanent=False)
                   for panel,paths in legacy.items() for path in paths]
conf['outputDirectory']='workspace'
conf['headers'].extend([
    {'source':'/costanera.usdz','headers':[{'key':'Content-Type','value':'model/vnd.usdz+zip'}]},
    {'source':'/ar.html','headers':[{'key':'Cache-Control','value':'no-store'}]},
])
for header in conf['headers'][0]['headers']:
    if header['key']=='Permissions-Policy':
        header['value']='camera=(self), microphone=(), geolocation=()'
conf['headers'].append({'source':'/app/sw.js','headers':[{'key':'Cache-Control','value':'no-store'}]})
(pub/'app/sw.js').write_text("self.addEventListener('install',()=>self.skipWaiting());self.addEventListener('activate',e=>e.waitUntil(self.registration.unregister()))")
(t/'vercel.json').write_text(json.dumps(conf))

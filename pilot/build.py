import base64,json,sqlite3,zlib,shutil,sys
from pathlib import Path
src=Path(__file__).resolve().parent
root=src.parent
target=Path(sys.argv[1]).resolve()
assert json.loads((target/'.vercel/project.json').read_text())['projectName']=='sentry-obra-movil'
api=target/'api'
lib=api/'_lib'
assert (lib/'corpus.json').exists()
public=target/'public'
public.mkdir(exist_ok=True)
def read(p):return p.read_text(encoding='utf-8-sig')
def write(p,text):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(text,encoding='utf8')
sys.path.insert(0,str(root/'field'))
import seed_house,workspace
db=sqlite3.connect(':memory:')
db.executescript(read(root/'companion/fixture.sql'))
seed_house.seed(db)
workspace.initialize(db)
db.executescript("""
CREATE TABLE paired(code TEXT PRIMARY KEY, token TEXT NOT NULL,device TEXT UNIQUE, generation INTEGER,actor TEXT,expires INTEGER);
CREATE TABLE views(tenant TEXT,site TEXT,tool TEXT,version INTEGER,payload TEXT,author TEXT,stamp TEXT,PRIMARY KEY(tenant,site,tool,version));
""")
write(lib/'initial.py','snapshot='+repr(base64.b64encode(zlib.compress(db.serialize()))))
db.close()
for name in ['field','core_link','assistant_local','wall','workspace','budget','floor']:
    shutil.copyfile(root/'field'/(name+'.py'),lib/(name+'.py'))
shutil.copy(src/'v1.py',api)
shutil.copy(src/'vercel.json',target)
write(target/'requirements.txt','ezdxf==1.4.5\n')
write(target/'.python-version','3.12\n')
shutil.copytree(target/'app',public/'app',dirs_exist_ok=True)
manifest=json.loads(read(public/'app/manifest.webmanifest'))
manifest.update(id='/obra',start_url='/obra',scope='/',name='SENTRY · Obra compartida')
write(public/'manifest.webmanifest',json.dumps(manifest))
write(public/'index.html','<!doctype html><meta charset="utf-8"><title>SENTRY</title><script>location.replace("/obra")</script><a href="/obra">Abrir SENTRY</a>')
def adapt(text):
    return (text.replace('http://127.0.0.1:8197','https://sentry-obra-movil.vercel.app')
        .replace("fetch('/api',","fetch('/api/v1',").replace('href="/"','href="/planos.html"')
        .replace('href="/cambios"','href="/cambios.html"').replace('href="/account"','href="/account.html"')
        .replace("url:'/'","url:'/planos.html'").replace("'/?plan=","'/planos.html?plan="))
front=root/'previews/sentry-frontend'
for f in front.rglob('*'):
    if not f.is_file() or f.suffix not in ('.html','.css','.js','.svg','.csv','.txt') or f.name.startswith('test-'): continue
    dest=public/'studio'/f.relative_to(front)
    if f.suffix in ('.html','.js') and 'vendor' not in f.parts and '.min.' not in f.name:
        text=adapt(read(f))
        if f.parent.name in ('ruido','avance') and f.name=='index.html':
            text=text.replace('</body>','<script defer src="/view.js"></script></body>')
        if f.parent.name=='chat':
            text=text.replace('Los mensajes quedan en esta pestaña hasta recargar. No se envía nada a otros usuarios.','Solo datos ficticios. Los equipos vinculados pueden ver estos mensajes.').replace('Mensajes de la obra de prueba durante esta sesión.','Obra ficticia compartida entre equipos vinculados.').replace('Sesión local','Prueba compartida')
        write(dest,text)
    else:
        dest.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(f,dest)
for name in ('wall.js','drawing.js','theme.js','index.html','changes.html'):
    text=adapt(read(root/'field'/name)).replace('PRUEBA LOCAL','PRUEBA COMPARTIDA').replace('Simulación local','Simulación compartida')
    write(public/{'index.html':'planos.html','changes.html':'cambios.html'}.get(name,name),text)
for name in ('link.js','phone.svg','account.html','view.js','copias.html'):
    shutil.copy(src/name,public)
shutil.copy(root/'companion/scales.js',public)
shell=adapt(read(root/'companion/desktop.html'))
shell=shell.replace("'/account'","'/account.html'").replace("'/cambios'","'/cambios.html'").replace("'/'","'/planos.html'").replace("'/#plansScreen'","'/planos.html#plansScreen'")
shell=shell.replace('Prueba local','Prueba compartida').replace('SENTRY para Windows','Obra compartida')
shell=shell.replace("frame.src='/studio/index.html'\nasync function refresh(){","async function refresh(){\n  if(!connected)return\n  if(document.hidden){setTimeout(refresh,15000);return}")
shell=shell.replace("if(frame.contentWindow.location.pathname!=='/account.html')frame.src='/account.html'","lock()").replace("setTimeout(refresh,2000)","connected&&setTimeout(refresh,12000)")
shell=shell.replace('\nrefresh()\n','\nenter()\n')
shell=shell.replace('<script src="/scales.js">',read(src/'pair.html')+'\n<script src="/scales.js">')
shell=shell.replace('<title>', '<link rel="manifest" href="/manifest.webmanifest"><link rel="apple-touch-icon" href="/app/icon-180.png"><meta name="theme-color" content="#101011"><meta name="apple-mobile-web-app-capable" content="yes"><title>')
shell=shell.replace("link.target='_self'","if(link.pathname!=='/app/')link.target='_self'")
shell=shell.replace('href="/planos.html" id="status"', 'href="/copias.html" id="status"').replace("statusLink.textContent='Norte · EL-01 · '+state.current+(pauses?' · Revisar ('+pauses+')':'')","statusLink.textContent='Planos QR'")
write(public/'obra.html',shell)

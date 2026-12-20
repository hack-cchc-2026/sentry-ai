"""Assemble the audited studio from tracked assets. Windows, Python 3.12."""
import hashlib
import secrets
import json
import re
import shutil
from tempfile import TemporaryDirectory
import sqlite3
import subprocess
import sys
import time
import zlib
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ASSETS=HERE/'assets'
STAGE=ROOT/'build'/'estudio-online'
ORIGIN='https://sentry-estudio-obra.vercel.app'
sys.path[:0]=[str(ROOT/'pilot'/'suite'),str(ROOT/'field')]
import server as shape
sys.modules['shape']=shape
import service
from device import key
from package_studio import build_web


def read(path):
    return path.read_text(encoding='utf-8-sig')


def put(path,content):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(content if isinstance(content,str) else json.dumps(content),encoding='utf-8',newline='\n')


def database():
    db=sqlite3.connect(':memory:')
    db.executescript(read(ROOT/'companion'/'fixture.sql'))
    service.init(db)
    return db


def backend():
    lib=STAGE/'api'/'_lib'
    lib.mkdir(exist_ok=True,parents=True)
    db=database()
    (lib/'init.z').write_bytes(zlib.compress(db.serialize()))
    db.close()
    for name in 'field workspace materials budget core_link assistant_local wall'.split():
        shutil.copyfile(ROOT/'field'/(name+'.py'),lib/(name+'.py'))
    src=read(ROOT/'pilot'/'suite'/'server.py')
    put(lib/'shape.py','import qrcode\n'+src[src.index('LIMITS ='):src.index('def network')]+src[src.index('def make_code'):src.index('class Site')])
    src=read(ROOT/'pilot'/'v1.py')
    put(lib/'store.py','import os,re\nfrom urllib.error import HTTPError\nfrom urllib.request import Request,build_opener,HTTPRedirectHandler\n'+
        src[src.index('class StopRedirect'):src.index('def digest')].replace('def blob(content','def blob(OBJECT,content'))
    put(lib/'membership.py',read(HERE/'membership.py'))
    put(lib/'service.py',read(HERE/'service.py'))
    put(STAGE/'api'/'v2.py',read(HERE/'api.py'))
    put(STAGE/'requirements.txt','ezdxf==1.4.5\nwebauthn==2.8.0\nqrcode==8.3.1\n')
    put(STAGE/'.python-version','3.12\n')
    release=subprocess.check_output(['git','rev-parse','--short=12','HEAD'],cwd=ROOT,text=True).strip()
    put(lib/'config.json',dict(owner=hashlib.sha256(key('device')).hexdigest(),
        qa=hashlib.sha256(key('qa')).hexdigest(),until=int(time.time())+21600 if '--qa' in sys.argv else 0,
        origin=ORIGIN,release=release,checkSpace=secrets.token_hex(8)))


def pages(web):
    public=STAGE/'public'
    for name in shape.PUBLIC:
        if name in ('obra','estudio.js','estudio.css'):continue
        (public/name).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(web/name,public/name)
    from android_model import build_glb
    build_glb(public/'Costanera.usdz',public/'Costanera.glb')
    editor=read(web/'editor.html').replace('({read,follow})','({read,follow,restore})').replace('window.studioView={','window.studioView={restore,')
    editor=editor.replace('read:()=>({active:doc.active,...current()}),',"""read:()=>({active:doc.active,...current()}),
   restore({active,...shape}){
    const incoming=Model.parse(JSON.stringify({...doc,active,[active]:shape}))
    if(!local)command(()=>{doc=incoming})
   },""")
    assert 'window.studioView={restore,' in editor and 'restore({active' in editor
    put(public/'editor.html',editor)
    source=ROOT/'pilot'/'modelado'
    shutil.copyfile(source/'santiago.json',public/'santiago.json')
    shutil.copyfile(ROOT/'previews/sentry-frontend/predio/vendor/three-LICENSE.txt',public/'three-LICENSE.txt')
    put(public/'fuentes.txt',read(source/'FUENTES.md').split('## Actualización')[0].strip()+
        '\n\nLa versión GLB usa la geometría de la maqueta USDZ. Conserva la vegetación cercana y reduce los árboles distantes.\n')
    icons=[]
    for size in [180,192,512]:
        name=f'icon-{size}.png'
        shutil.copyfile(ASSETS/name,public/name)
        icons.append(dict(src='/'+name,sizes=f'{size}x{size}',type='image/png'))
    put(public/'manifest.webmanifest',dict(name='SENTRY · Estudio',short_name='SENTRY',
        start_url='/obra',scope='/',display='standalone',lang='es',background_color='#101012',theme_color='#101012',icons=icons))
    page=read(web/'obra').replace('</title>','</title><link rel="apple-touch-icon" href="/icon-180.png"><link rel="manifest" href="/manifest.webmanifest">')
    start=page.index('<section hidden id="qr">')
    end=page.index('</section>',start)
    portable=page[page.index('<div id="portable"',start):end]
    page=page[:start]+read(HERE/'network.html').replace('<!--portable-->',portable)+page[end+10:]
    page=page.replace('<p>Estás en el archivo público de SENTRY. No hay una sesión de empresa activa.</p>',read(HERE/'account.html'))
    page=page.replace('Configuración local','Dispositivos y preferencias')
    page=page.replace('<div id="toolList">','<div id="toolList"><button data-panel="equipo" class="linked" hidden>Obra compartida</button>')
    page=page.replace('id="homeMobile">Ver en móvil</button>','id="homeMobile">Ver en móvil</button><button class="ghost linked" hidden data-panel="equipo">Obra compartida</button>')
    page=page.replace('<p id="msg"',read(HERE/'team.html')+'<p id="msg"')
    for view in ['planos','avance','presupuesto','chat','ruido']:
        page=re.sub('(<section [^>]*id="'+view+'">)',r'\1<button class="linked teamLink" data-panel="equipo" hidden>Ir a la obra compartida ↗</button>',page)
    page=page.replace('Los archivos importados solo se usan en este dispositivo. Se descartan al cerrar o recargar.',
                      'Los archivos del visor quedan en este dispositivo. Solo se envían los registros de la obra compartida y la edición 3D que actives.')
    # Keep the public timeline isolated from the account and API, including in the offline kit.
    history=read(web/'obra').replace('<script src="parks.js"></script><script src="estudio.js"></script>', '')
    history=history.replace('<header id="shellbar">','<style>main>header,main>nav,.pagebar,footer,#shellbar{display:none!important}</style><header id="shellbar">')
    put(public/'hitos.html',history)
    put(public/'presentar.html',read(HERE/'presentar.html'))
    (public/'maqueta.svg').write_bytes(shape.make_code(ORIGIN+'/obra?panel=qr&place=1'))
    put(public/'obra.html',page)
    put(public/'index.html',page)
    code=read(web/'estudio.js').split('// Do not put file names')[0]
    code=code.replace("location.hostname==='127.0.0.1'","desktop||matchMedia('(min-width: 900px)').matches")
    code=code.replace("if(panel==='qr')update()","if(ready)onPanel()").replace('la conexión con el PC','tu conexión')
    put(public/'estudio.js',code+read(HERE/'session.js')+'\n'+read(HERE/'team.js')+'\nboot()\n})()\n')
    put(public/'estudio.css',read(web/'estudio.css')+'\n'+read(HERE/'network.css'))
    for name in ('dxf.js','trabajo.js'):
        put(public/name,read(web/name))


def package():
    # Never copy another workstation's Vercel link or provision keys for an offline demo.
    public_only='--public-only' in sys.argv
    if public_only and '--qa' in sys.argv:
        raise ValueError('Use either --public-only or --qa')
    with TemporaryDirectory() as tmp:
        web=Path(tmp)
        build_web(web,ASSETS,ASSETS/'Santiago.png')
        pages(web)
    if not public_only:
        put(STAGE/'vercel.json',json.loads(read(HERE/'vercel.template.json')))
        backend()
    print('Staged',STAGE, len(list(STAGE.rglob('*'))),'entries')


if __name__=='__main__':
    package()

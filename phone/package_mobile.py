"""Package only the exported Expo web client and offline assets for a separate public pilot."""
import json, os, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

here=Path(__file__).resolve().parent
out=Path(sys.argv[1]).resolve()
out.mkdir(exist_ok=False)
app=out/'app'
app.mkdir()
html=(here/'dist/index.html').read_text(encoding='utf8')
source=re.search(r'src="(/_expo/static/js/web/index-[a-f0-9]+\.js)"',html)[1]
bundle=Path(source).name
(app/bundle).write_bytes((here/'dist'/source[1:]).read_bytes())
def write(path,text):
    path.write_text(text,encoding='utf8')
write(out/'index.html','''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SENTRY</title>
<script>location.replace(matchMedia('(pointer:coarse)').matches||innerWidth<900?'/app/':'https://sentry-inicio-obra.vercel.app/')</script>
<a href="/app/">Abrir SENTRY móvil</a></html>''')
head='''<meta name="theme-color" content="#101011">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="SENTRY">
<link rel="apple-touch-icon" href="/app/icon-180.png">
<link rel="icon" href="/app/icon-192.png">
<link rel="manifest" href="/app/manifest.webmanifest">
<style>body{background:#101011}#root{box-sizing:border-box;padding:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left)}</style>
<script>if('serviceWorker' in navigator)navigator.serviceWorker.register('/app/sw.js',{scope:'/app/'})</script>'''
write(app/'index.html',html.replace('lang="en"','lang="es"').replace(source,'/app/'+bundle).replace('</head>',head+'</head>').replace('You need to enable JavaScript to run this app.','Activa JavaScript para abrir SENTRY.'))
icons=[]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    page=b.new_page()
    for size in (180,192,512):
        page.set_viewport_size(dict(width=size,height=size))
        page.set_content('<style>body{margin:0;background:#101011}svg{width:100%}</style>'+(here.parent/'previews/sentry-frontend/mark.svg').read_text(encoding='utf8'))
        name=f'icon-{size}.png'
        page.screenshot(path=app/name)
        icons.append(dict(src='/app/'+name,type='image/png',sizes=f'{size}x{size}'))
    b.close()
write(app/'manifest.webmanifest',json.dumps(dict(name='SENTRY Obra',short_name='SENTRY',lang='es',id='/app/',start_url='/app/',scope='/app/',display='standalone',theme_color='#101011',background_color='#101011',icons=icons)))
assets=['/app/']+['/app/'+p.name for p in app.iterdir() if p.name!='index.html']
write(app/'sw.js','const files='+json.dumps(assets)+';const cacheName="sentry-'+bundle+'";'+"""
self.addEventListener('install',event=>event.waitUntil(caches.open(cacheName).then(c=>c.addAll(files))))
self.addEventListener('activate',event=>event.waitUntil(caches.keys().then(names=>Promise.all(names.filter(n=>n.startsWith('sentry-')&&n!==cacheName).map(n=>caches.delete(n)))).then(()=>clients.claim())))
self.addEventListener('fetch',event=>{
 const url=new URL(event.request.url)
 if(event.request.method==='GET'&&url.origin===location.origin&&files.includes(url.pathname))
   event.respondWith(caches.open(cacheName).then(c=>c.match(url.pathname)).then(hit=>hit||fetch(event.request)))
})
""")
write(out/'vercel.json',json.dumps(dict(trailingSlash=True,headers=[dict(source='/(.*)',headers=[dict(key='X-Robots-Tag',value='noindex, nofollow'),dict(key='Referrer-Policy',value='no-referrer'),dict(key='Permissions-Policy',value='camera=(), microphone=(), geolocation=()')])])))

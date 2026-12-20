"""Live regression for the menu links shipped in the original Windows WebView."""
from playwright.sync_api import sync_playwright,expect
import os,sys,json
from pathlib import Path
from urllib.parse import urlsplit
origin='https://sentry-obra-movil.vercel.app'
links={
'/studio/index.html':'inicio',
'/planos.html':'planos',
'/cambios.html':'presupuesto',
'/studio/predio/index.html':'predio',
'/studio/predio/sandbox.html':'edificio',
'/studio/ruido/index.html':'ruido',
'/account.html':'cuenta',
'/studio/chat/index.html':'chat',
'/studio/avance/index.html':'avance',
'/copias.html':'qr',
}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'])
 p=b.new_page(viewport={'width':1024,'height':640})
 p.set_default_timeout(9000)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.on('response',lambda r:errors.append((r.status,r.url)) if r.status>=400 else None)
 # An already-open client keeps the old iframe and paths until restarted.
 if '--local' in sys.argv:
    build=Path(__file__).resolve().parents[2]/'work/sentry-obra-movil'
    redirects={r['source']:r['destination'] for r in json.loads((build/'vercel.json').read_text())['redirects']}
    def local(route):
        path=urlsplit(route.request.url).path
        if path in redirects:
            return route.fulfill(status=200,content_type='text/html',body='<script>location.replace("'+redirects[path]+'")</script>')
        return route.fulfill(path=build/'workspace'/('obra.html' if path=='/obra' else path.lstrip('/')))
    p.route(origin+'/**',local)
 p.route(origin+'/legacy-test',lambda r:r.fulfill(content_type='text/html',body=
  ''.join(f'<a href="{path}" target="workspace">{key}</a> ' for path,key in links.items())+
  '<iframe style="width:98vw;height:540px" name="workspace" sandbox="allow-forms allow-scripts allow-same-origin allow-modals allow-downloads"></iframe>'))
 p.goto(origin+'/legacy-test')
 frame=p.frame_locator('iframe')
 for path,key in links.items():
    p.locator(f'a[href="{path}"]').click()
    expect(frame.locator('#'+key)).to_be_visible(timeout=13000)
    expect(frame.locator('main>header')).to_be_hidden()
    assert frame.locator('section:visible').count()==1
    print('legacy',path,key,flush=True)
 p.goto(origin+'/obra#win32')
 expect(p.locator('#homeName')).to_contain_text('Gran Torre Santiago')
 p.set_viewport_size(dict(width=1366,height=860))
 p.screenshot(path='../outputs/Inicio-SENTRY.png')
 assert p.locator('#shellbar nav a').count()==9
 for key in [*links.values(),'registros']:
    p.set_viewport_size(dict(width=1366,height=860))
    if key=='registros':
        p.click('#shellbar [data-panel="avance"]')
        p.click('#openRecords')
    else:p.click('#shellbar [data-panel="'+key+'"]')
    expect(p.locator('#'+key)).to_be_visible()
    if key=='chat':
        p.fill('#ask','Altura en 2011')
        p.click('#askForm button')
        expect(p.locator('#answers')).to_contain_text('226 m')
        expect(p.locator('#answers')).to_contain_text('280 m')
        p.select_option('#chatProject','9966')
        p.fill('#ask','¿Cuándo termina la construcción?')
        p.click('#askForm button')
        expect(p.locator('#answers')).to_contain_text('2027-07-01')
    if key=='presupuesto':
        expect(p.locator('#funds')).to_contain_text('4.967.000')
    if key=='cuenta':p.select_option('#density','compact')
    if key=='qr':expect(p.locator('#qr img')).to_be_visible()
    for width,height in [(360,360),(720,500),(920,620),(1024,640),(1200,800)]:
        p.set_viewport_size(dict(width=width,height=height))
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),(key,width)
 p.click('#shellbar [data-panel="edificio"]')
 expect(p.locator('#edificio h1')).to_have_text('Gran Torre Santiago')
 p.click('#edificio [data-panel="qr"]')
 expect(p.locator('#qr img')).to_be_visible()
 expect(p.locator('#shellbar')).to_be_visible()
 assert p.url.endswith('panel=qr#win32')
 p.click('#qr a')
 expect(p.locator('#height')).to_have_text('300 m')
 expect(p.locator('#anchor')).to_be_hidden()
 p.click('a.brand')
 expect(p.locator('#shellbar')).to_be_visible()
 assert not errors,errors
 p.reload()
 expect(p.locator('html.desktop.compact')).to_have_count(1)
 print('OK: menu, local query, density, layouts')
 b.close()

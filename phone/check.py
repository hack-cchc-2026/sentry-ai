"""Exercise the actual Expo web export, not a native-device emulator."""
import os
from functools import partial
from threading import Thread
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright, expect

server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory='dist'))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    for w,h in [(320,640),(390,844),(412,915),(1907,1048)]:
        p=browser.new_page(viewport=dict(width=w,height=h),has_touch=True,is_mobile=True)
        p.set_default_timeout(3500)
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(f'http://127.0.0.1:{server.server_port}')
        def tap(text):
            p.get_by_role('button',name=text,exact=True).tap()
        expect(p.get_by_text('Sin confirmación de obra')).to_be_visible()
        assert p.get_by_role('button',name='Comparar muro M-01').bounding_box()['width']<=660
        if os.getenv('SENTRY_EVIDENCE'):
            p.screenshot(path=os.path.join(os.environ['SENTRY_EVIDENCE'],f'obra-{w}.png'))
        for label in ['Obra','Planos','Escanear','Hallazgos']:
            b=p.get_by_role('button',name=label,exact=True).bounding_box()
            assert b['x']>=0 and b['x']+b['width']<=w+1 and b['height']>=48
        tap('Nivelación en mano')
        for label,result in [('Caída izquierda','X 2.00 %'),('Caída derecha','X -2.00 %'),
                             ('Oclusión','Cobertura o geometría insuficiente'),('Deriva','Plano inestable'),
                             ('En el límite','indeterminado'),('Sin escala verificada','Falta calibración')]:
            tap(label)
            expect(p.get_by_text(result,exact=False)).to_be_visible()
        expect(p.get_by_text('Altura al origen',exact=False)).to_have_count(0)
        tap('Volver a obra')
        tap('Escanear')
        expect(p.get_by_text('A +60.0 mm · B +60.0 mm')).to_be_visible()
        prior=p.locator('polygon').first.get_attribute('points')
        tap('Girar vista')
        expect(p.locator('polygon').first).not_to_have_attribute('points',prior)
        tap('Sin escala')
        expect(p.get_by_text('No calculable',exact=True)).to_be_visible()
        assert not p.locator('polygon').count()
        tap('Izquierda')
        expect(p.get_by_text('A -60.0 mm · B -60.0 mm')).to_be_visible()
        tap('Registrar revisión local')
        expect(p.get_by_text('Pausa: requiere revisión')).to_be_visible()
        tap('Volver sin resolver')
        tap('Planos')
        tap('Abrir R3 obsoleta')
        expect(p.get_by_text('Plano obsoleto R3.',exact=False)).to_be_visible()
        tap('Volver sin resolver')
        p.reload()
        expect(p.get_by_text('Pausa: requiere revisión')).to_be_visible()
        tap('Volver sin resolver')
        tap('Hallazgos')
        expect(p.get_by_role('button',name='Muro · Izquierda')).to_be_visible()
        expect(p.get_by_role('button',name='Plano obsoleto R3')).to_be_visible()
        assert not errors,errors
        assert p.evaluate('document.body.scrollWidth<=innerWidth')
        print('PASS Expo web',w)
        p.close()
    browser.close()
server.shutdown()

from tempfile import TemporaryDirectory
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from server import make
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
import os

with TemporaryDirectory() as root,sync_playwright() as pw:
    web=make('luz',0,root+'/check.db')
    phone=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory='../phone/dist'))
    for app in [web,phone]:
        Thread(target=app.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    for name,url,w in [('desktop',web.origin,1366),('mobile',web.origin,320),('budget',web.origin+'/cambios',390),('expo',f'http://127.0.0.1:{phone.server_port}',390)]:
        page=browser.new_page(viewport=dict(width=w,height=844),color_scheme='dark')
        page.set_default_timeout(3500)
        page.goto(url)
        def mode(label):
            return page.get_by_role('button',name='Modo de color · '+label)
        expect(mode('Claro')).to_be_visible()
        if name!='expo':
            expect(page.locator('body')).to_have_css('background-color','rgb(255, 255, 255)')
        page.wait_for_timeout(300)
        page.screenshot(path='../build/'+name+'.png')
        mode('Claro').click()
        page.screenshot(path='../build/'+name+'-selector.png')
        page.get_by_role('button',name='Oscuro',exact=True).click()
        page.reload()
        expect(mode('Oscuro')).to_be_visible()
        mode('Oscuro').click()
        page.get_by_role('button',name='Sistema',exact=True).click()
        expect(mode('Sistema')).to_contain_text('☾')
        page.emulate_media(color_scheme='light')
        expect(mode('Sistema')).to_contain_text('☼')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        if name=='desktop':
            page.locator('#quick input').fill('plano vigente')
            page.locator('#quick button').click()
            expect(page.locator('#answer')).to_contain_text('R4')
        print('PASS',name,flush=True)
        page.close()
    browser.close()
    for app in [web,phone]:
        app.shutdown()
        app.server_close()

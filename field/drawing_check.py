from tempfile import TemporaryDirectory
from threading import Thread
import os
from playwright.sync_api import sync_playwright,expect
from server import make
from test_drawing import drawing

with TemporaryDirectory() as folder, sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    def session(actor):
        app=make(actor,0,folder+'/test.sqlite3')
        Thread(target=app.serve_forever,daemon=True).start()
        page=browser.new_page(viewport=dict(width=375,height=812),is_mobile=True,has_touch=True)
        page.set_default_timeout(4000)
        page.goto(app.origin)
        expect(page.locator('#site')).to_contain_text('R4')
        return app,page
    owner,m=session('luz')
    worker,a=session('ana')
    watcher=browser.new_page(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True)
    watcher.goto(owner.origin)
    expect(watcher.locator('#site')).to_contain_text('R4')
    m.locator('[data-panel="plansScreen"]').tap()
    m.locator('#cad summary').tap()
    m.locator('[name=origin]').fill('Prueba de pasillo')
    m.locator('#register [name=revision]').fill('R5')
    m.locator('#register [type=file]').set_input_files(dict(name='pasillo.dxf',mimeType='application/dxf',
                                                 buffer=drawing().encode()))
    m.get_by_text('Registrar versión').tap()
    expect(m.locator('#drawing line')).to_have_count(2)
    expect(m.locator('#drawing')).to_contain_text('Sin verificar')
    button=m.get_by_text('Publicar como plano vigente')
    expect(button).to_be_disabled()
    m.locator('#drawing input').check()
    button.tap()
    expect(m.locator('#site')).to_contain_text('R5')
    expect(a.locator('#status')).to_contain_text('Plano obsoleto R4',timeout=6000)
    expect(watcher.locator('#pause')).to_be_visible(timeout=6000)
    watcher.locator('#dismiss').tap()
    expect(watcher.locator('#alerts p')).to_have_count(1,timeout=6000)
    expect(watcher.locator('#alerts')).to_contain_text('EL-01/R4/R5')
    expect(a.locator('#drawing svg')).to_be_visible()
    assert a.evaluate('document.body.scrollWidth<=innerWidth')
    a.goto(worker.origin+'/?plan=EL-01&rev=R4')
    expect(a.locator('#status')).to_contain_text('obsoleto')
    expect(a.locator('#drawing svg')).to_have_count(0)
    expect(m.locator('#alerts p')).to_have_count(1)
    expect(m.locator('#alerts')).to_contain_text('EL-01/R4/R5')
    m.locator('[data-panel="home"]').tap()
    m.locator('#alerts button').tap()
    expect(m.locator('#alerts')).to_contain_text('Acuse registrado')
    expect(watcher.locator('#alerts')).to_contain_text('Acuse registrado',timeout=6000)
    expect(watcher.locator('#alerts p')).to_have_count(1)
    # Freeze only the watch response to reproduce delayed synchronization.
    # The stale submission itself goes to the live server.
    def delay_watch(route):
        if route.request.post_data_json.get('watch'):
            delayed.append(route)
        else:
            route.continue_()
    delayed=[]
    watcher.route('**/api',delay_watch)
    watcher.locator('[data-panel="home"]').tap()
    watcher.locator('#alertList button').tap()
    watcher.locator('#decision').fill('Revisé el cambio R4 a R5')
    expect(watcher.locator('#context')).to_contain_text('Aprobada: R5')
    m.locator('[data-panel="plansScreen"]').tap()
    m.locator('#register [name=revision]').fill('R6')
    m.get_by_text('Registrar versión').tap()
    expect(m.locator('#drawing')).to_contain_text('R6')
    m.locator('#drawing input').check()
    button.tap()
    expect(m.locator('#site')).to_contain_text('R6')
    with watcher.expect_response(lambda r:r.url.endswith('/api') and
                                 r.request.post_data_json.get('action')=='resolve') as reply:
        watcher.locator('#resume').tap()
    assert reply.value.status==400
    assert 'desactualizada' in reply.value.json()['error']
    watcher.unroute('**/api',delay_watch)
    for route in delayed:
        route.continue_()
    expect(watcher.locator('#site')).to_contain_text('R6',timeout=8000)
    expect(watcher.locator('#coverage')).to_contain_text('Sin línea base ni evidencia validada')
    expect(watcher.locator('#confirmPlan')).to_be_disabled()
    expect(watcher.locator('#alerts')).not_to_contain_text('Revisión registrada')
    expect(watcher.locator('#context')).to_contain_text('Aprobada: R6')
    watcher.locator('#dismiss').tap()
    watcher.locator('[data-panel="cases"]').tap()
    watcher.locator('#finding button').tap()
    expect(watcher.locator('#findings')).to_contain_text('Evidencia insuficiente',ignore_case=True)
    expect(watcher.locator('#confirmPlan')).to_be_disabled()
    print('PASS DXF R4/R5/R6',browser.version)
    browser.close()
    owner.shutdown()
    worker.shutdown()

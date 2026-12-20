from tempfile import TemporaryDirectory
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from server import make
import os

with TemporaryDirectory() as root, sync_playwright() as pw:
    apps=[make(actor,0,root+'/test.db') for actor in ['ana','luz','sol']]
    for app in apps:
        Thread(target=app.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    def visit(app,query=''):
        page=browser.new_page(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True)
        page.goto(app.origin+query)
        expect(page.locator('#site')).to_contain_text('R9' if app.actor=='sol' else 'R4')
        assert page.locator('main').bounding_box()['y']+page.locator('main').bounding_box()['height']<=page.locator('#chat').bounding_box()['y']
        return page
    a=visit(apps[0],'/?plan=EL-01&rev=R3')
    expect(a.locator('#status')).to_contain_text('obsoleto')
    a.locator('#dismiss').tap()
    a.locator('[data-panel="cases"]').tap()
    a.locator('#finding button').tap()
    expect(a.locator('#findings')).to_contain_text('Hallazgo')
    m=visit(apps[1])
    m.locator('#dismiss').tap()
    m.locator('#alerts button').tap()
    expect(m.locator('#alerts')).to_contain_text('Acuse registrado')
    m.locator('[data-panel="cases"]').tap()
    m.get_by_text('Pedir corrección').tap()
    expect(m.locator('#findings')).to_contain_text('solicitada')
    a.reload()
    a.locator("#dismiss").tap()
    a.locator('[data-panel="cases"]').tap()
    a.get_by_label('Corrección realizada').fill('Prueba local')
    a.get_by_text('Registrar corrección').tap()
    expect(a.locator('#findings')).to_contain_text('registrada')
    m.reload()
    m.locator('#dismiss').tap()
    m.locator('[data-panel="cases"]').tap()
    m.get_by_text('Revisar de nuevo').tap()
    expect(m.locator('#findings')).to_contain_text('reinspección')
    for page,value in [(m,'EL-01 R4'),(visit(apps[2]),'No tengo esa información')]:
        page.locator('#chat').tap()
        page.get_by_label('Pregunta').fill('evidencia')
        page.get_by_text('Buscar',exact=True).tap()
        expect(page.locator('#answer')).to_contain_text(value)
        page.keyboard.press('Escape')
        expect(page.locator('#chat')).to_be_focused()
    browser.close()
    for app in apps:
        app.shutdown()
    print('PASS mobile')

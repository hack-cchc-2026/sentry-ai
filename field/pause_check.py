import os
from tempfile import TemporaryDirectory
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from server import make

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    for width,height in [(320,640),(1280,820)]:
        with TemporaryDirectory() as folder:
            app=make('luz',0,folder+'/site.db')
            Thread(target=app.serve_forever,daemon=True).start()
            p=browser.new_page(viewport=dict(width=width,height=height),is_mobile=width<500,
                               has_touch=width<500,reduced_motion='reduce')
            p.set_default_timeout(5000)
            modal=p.locator('#pause')
            for rev in ['R4','R22']:
                p.goto(app.origin+'/?plan=EL-01&rev='+rev)
                expect(p.locator('#site')).to_contain_text('R4')
                expect(modal).to_be_hidden()
            p.goto(app.origin+'/?plan=EL-01&rev=R3')
            expect(modal).to_be_visible()
            expect(p.locator('#pauseTitle')).to_be_focused()
            for label in ['Pausa: requiere revisión','Sin fecha ni hora','R3','R4','Pasillo','luz']:
                expect(modal).to_contain_text(label)
            box=modal.bounding_box()
            assert 0<=box['x'] and box['x']+box['width']<=width
            assert abs(box['x']+box['width']/2-width/2)<2
            assert modal.evaluate('n=>n.scrollWidth<=n.clientWidth')
            p.locator('#evidenceBtn').click()
            expect(p.locator('#proof')).to_be_visible()
            p.keyboard.press('Escape')
            expect(p.locator('#open button')).to_be_focused()
            expect(p.locator('#confirmPlan')).to_be_disabled()
            p.reload()
            p.locator('#dismiss').click()
            expect(p.locator('#alerts p')).to_have_count(1)
            p.locator('#alerts button').click()
            expect(p.locator('#alerts')).to_contain_text('Acuse registrado')
            expect(p.locator('#confirmPlan')).to_be_disabled()
            p.goto(app.origin)
            expect(modal).to_be_visible()
            p.locator('#decision').fill('Verificada la revisión vigente')
            p.locator('#resume').click()
            expect(p.locator('#confirmPlan')).to_be_enabled()
            p.locator('#confirmPlan').click()
            expect(p.locator('#status')).to_contain_text('No autoriza trabajos')
            p.reload()
            expect(p.locator('#confirmPlan')).to_be_enabled()
            expect(modal).to_be_hidden()
            p.locator('[data-panel="cases"]').click()
            p.locator('#finding button').click()
            expect(p.locator('#findings')).to_contain_text('insuficiente')
            expect(modal).to_be_hidden()
            p.locator('#findings summary').click()
            p.get_by_label('Motivo de discrepancia confirmada').fill('Trazado distinto')
            p.get_by_text('Enviar a revisión',exact=True).click()
            expect(modal).to_contain_text('Trazado distinto')
            expect(modal).to_be_visible()
            print('PASS pausa',width)
            p.close()
            app.shutdown()
            app.server_close()
    browser.close()

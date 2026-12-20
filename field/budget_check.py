from tempfile import TemporaryDirectory
from threading import Thread
import os
from playwright.sync_api import sync_playwright,expect
from server import make
from seed_house import seed
import sqlite3
from contextlib import closing

with TemporaryDirectory() as folder, sync_playwright() as pw:
    path=folder+'/house.sqlite3'
    with closing(sqlite3.connect(path)) as db:
        seed(db)
    app=make('luz',0,path)
    Thread(target=app.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    p=browser.new_page(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True)
    p.set_default_timeout(4500)
    p.goto(app.origin)
    p.locator('[data-panel="plansScreen"]').click()
    p.locator('#cad summary').tap()
    p.get_by_text('Cambios de plano y presupuesto').tap()
    expect(p.locator('#rev')).to_have_value('R5')
    for key,value in dict(cut='2026-05-01',due='2026-05-10',initial='20000',
                          work='2000',redo='0',key='casa-1').items():
        p.locator('#'+key).fill(value)
    for key,value in dict(id='pieza-2',material='panel',antes='0',después='4',rehacer='0',
                          stock='2000',compra='2000',fecha='2026-05-01',pago='2026-05-01').items():
        p.locator('fieldset [name="'+key+'"]').fill(value)
    p.locator('#estimate').tap()
    expect(p.locator('#out')).to_contain_text('Después 30.000 · Diferencia +10.000')
    expect(p.locator('#out')).to_contain_text('Pago de materiales al corte 4.000')
    assert p.evaluate('document.body.scrollWidth<=innerWidth')
    p.locator('#save').tap()
    expect(p.locator('#saved')).to_contain_text('casa-1')
    p.locator('[name=compra]').fill('')
    expect(p.locator('#save')).to_be_disabled()
    p.locator('#estimate').tap()
    expect(p.locator('#out')).to_contain_text('Costo por cotizar')
    expect(p.locator('#out')).to_contain_text('Subtotal conocido 26.000')
    p.reload()
    expect(p.locator('#saved')).to_contain_text('casa-1')
    other=browser.new_page()
    other.goto(app.origin)
    other.locator('[data-panel="plansScreen"]').click()
    other.locator('#cad summary').click()
    other.get_by_text('Ver R5',exact=True).click()
    other.locator('#drawing input').check()
    other.get_by_text('Publicar como plano vigente').click()
    expect(p.locator('#site')).to_contain_text('Vigente R5',timeout=6000)
    expect(p.locator('#save')).to_be_disabled()
    expect(p.locator('#saved')).to_contain_text('casa-1')
    print('PASS presupuesto',browser.version)
    browser.close()
    app.shutdown()

"""Exercise the public archive separately from the private import fixtures."""
import os, sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

base=Path(__file__).resolve().parents[2]
stage=base/'work/sentry-obra-movil/workspace'
out=base/'outputs'
out.mkdir(exist_ok=True)
live='--live' in sys.argv
origin='https://sentry-obra-movil.vercel.app'
def local(route):
    url=urlsplit(route.request.url)
    f=(stage/('obra.html' if url.path=='/obra' else url.path.lstrip('/'))).resolve()
    if url.netloc!=urlsplit(origin).netloc or stage not in f.parents or not f.is_file():
        return route.abort()
    route.fulfill(path=f)
records=[('2010-09-09',160),('2010-11-04',205),('2011-04-12',226),('2011-12-30',280),('2012-02-14',300)]
def verify(browser,w,h):
    desktop=w>=800
    context=browser.new_context(viewport=dict(width=w,height=h),is_mobile=not desktop,
                                has_touch=not desktop,reduced_motion='reduce')
    p=context.new_page()
    p.set_default_timeout(4500)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    if not live:p.route(origin+'/**',local)
    shell='#win32' if desktop else ''
    p.goto(origin+'/obra?panel=avance&hito=2011-04-12'+shell)
    def fits(panel):
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),(panel,w)
        assert p.locator('main>section:visible').count()==1
        if w in (390,1024,1440):
            p.screenshot(path=out/f'{panel}-{w}.png',full_page=True)
    def nav(panel):
        if desktop:p.click('#shellbar [data-panel="'+panel+'"]')
        else:
            p.click('#openTools')
            p.click('#toolList [data-panel="'+panel+'"]')
        expect(p.locator('#'+panel)).to_be_visible()
    expect(p.locator('#reportHeight')).to_have_text('226 m')
    fits('Hitos')
    p.click('#earlier')
    expect(p.locator('#reportHeight')).to_have_text('205 m')
    p.click('#later')
    expect(p.locator('#reportHeight')).to_have_text('226 m')
    images=set()
    for i,(date,height) in enumerate(records):
        p.locator('#history button').nth(i).click()
        expect(p.locator('#reportHeight')).to_have_text(f'{height} m')
        expect(p.locator('#reportDate')).to_have_attribute('datetime',date)
        assert 'hito='+date in p.url
        assert p.locator('#history button[aria-pressed=true]').count()==1
        assert p.locator('#reportSource').inner_text().startswith('La Tercera')
        images.add(p.locator('#reportTower').evaluate('c=>c.toDataURL()'))
    assert len(images)==5
    p.locator('#history button').nth(1).click()
    p.click('#openCut')
    expect(p.locator('#height')).to_have_text('205 m')
    fits('Escena')
    p.locator('#cut').fill('125')
    expect(p.locator('#cutDate')).to_contain_text('Corte libre')
    assert not p.locator('#cuts [aria-pressed=true]').count()
    p.click('#reset')
    expect(p.locator('#height')).to_have_text('300 m')
    expect(p.locator('#cutDate')).to_contain_text('2012')
    for k in ['planos','predio','presupuesto','ruido','cuenta','inicio','chat','avance']:
        nav(k)
        if k=='planos':
            for i,a in enumerate([385,396,290,395]):
                p.locator('#floorPlan button').nth(i).click()
                expect(p.locator('#officeDetail')).to_contain_text(str(a)+' m²')
        if k=='ruido':assert sum(map(int,p.locator('#histogram b').all_text_contents()))==166
        if k=='chat':
            p.fill('#ask','¿Cuándo termina Penn South?')
            p.click('#askForm button')
            expect(p.locator('#answers')).to_contain_text('otra obra')
            p.fill('#ask','¿Qué porcentaje de avance tiene?')
            p.click('#askForm button')
            expect(p.locator('#answers')).to_contain_text('Falta un registro')
            p.locator('#suggestions button').first.click()
            expect(p.locator('#answers article').first).to_contain_text('280 m')
            p.select_option('#chatProject','9966')
            p.locator('#suggestions button').first.click()
            expect(p.locator('#answers article').first).to_contain_text('2027-07-01')
        if k=='avance':
            expect(p.locator('#chronicle')).to_be_hidden()
            expect(p.locator('#parkTitle')).to_contain_text('Penn South')
            p.select_option('#parkPick','costanera')
            expect(p.locator('#nyc')).to_be_hidden()
        fits(k)
    p.goto(origin+'/ar.html'+shell)
    expect(p.locator('#height')).to_have_text('300 m')
    for i,(_,height) in enumerate(records):
        p.locator('#cuts button').nth(i).click()
        expect(p.locator('#height')).to_have_text(str(height)+' m')
    p.locator('#cuts button').nth(1).click()
    p.click('#viewHistory')
    expect(p.locator('#reportHeight')).to_have_text('205 m')
    if desktop:expect(p.locator('#shellbar')).to_be_visible()
    assert not errors,errors
    print(browser.browser_type.name,w,'5 reports + 3D + floor 34 + project switching + phone viewer OK',flush=True)
    context.close()
with sync_playwright() as pw:
    chrome=pw.chromium.launch(executable_path=os.environ['CHROMIUM'])
    webkit=pw.webkit.launch()
    for browser,w,h in [(webkit,390,844),(chrome,320,640),(chrome,768,1024),(chrome,820,1180),(chrome,1024,640),(chrome,1440,900)]:
        verify(browser,w,h)
    chrome.close()
    webkit.close()

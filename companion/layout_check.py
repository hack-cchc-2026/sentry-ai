import os
from pathlib import Path
from threading import Thread
from contextlib import ExitStack
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright,expect
import desktop
desktop.PORT=18197
desktop.ORIGIN="http://127.0.0.1:18197"
out=Path(os.environ['SENTRY_EVIDENCE'])
with TemporaryDirectory() as td,desktop.session(Path(td)/'site.db') as server,sync_playwright() as pw,ExitStack() as cleanup:
 Thread(target=server.serve_forever,daemon=True).start()
 cleanup.callback(server.shutdown)
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM'))
 p=b.new_page()
 errors=[]
 p.on('pageerror',lambda error:errors.append(str(error)))
 p.set_default_timeout(4000)
 p.goto(desktop.ORIGIN+'/desktop#win32')
 expect(p.locator('#status')).to_contain_text('R4')
 for w,h in [(1024,640),(1440,900),(1920,1080)]:
  p.set_viewport_size(dict(width=w,height=h))
  assert p.locator('nav').evaluate('n=>n.scrollWidth<=n.clientWidth+1'),w
  for link in p.locator('nav a').all():
   name=link.inner_text()
   link.click()
   f=p.frame(name='workspace')
   f.wait_for_url(desktop.ORIGIN+link.get_attribute('href'))
   p.wait_for_timeout(250)
   assert f.locator('html').get_attribute('data-desktop'),name
   assert link.get_attribute('aria-current')=='page',name
   overflow=f.evaluate('document.documentElement.scrollWidth-innerWidth')
   assert overflow<=1,(name,w,overflow)
   print(w,name,overflow,end=' ')
   if name=='Ruido':
    print([round(f.locator(x).first.bounding_box()['width']) for x in ['main','.tile','#chart']],end=' ')
    assert overflow<=0
    assert f.locator('main').bounding_box()['width']>=min(w-245,1180)
    assert f.locator('#chart').bounding_box()['width']>w*.5
    assert f.locator('#chart circle').count()==7
   print()
   p.screenshot(path=out/f'{w}-{name}.png')
   if name=='Avance':
    for mode in ('plan','actual','compare'):
     tab=f.locator(f'[data-mode="{mode}"]')
     tab.click()
     expect(tab).to_have_attribute('aria-pressed','true')
     assert f.locator('#model polygon').count()>0
    f.locator('#issues button').nth(1).click()
    expect(f.locator('#issues button').nth(1)).to_have_attribute('aria-pressed','true')
   elif name=='Chat':
    f.locator('#channels button').nth(1).click()
    expect(f.locator('#channels button[aria-current=true]')).to_have_count(1)
    assert f.locator('#channels button').evaluate_all('els=>new Set(els.map(el=>getComputedStyle(el).backgroundColor)).size')==2
   elif name=='Presupuesto':
    rows=f.locator('#lines fieldset')
    count=rows.count()
    f.locator('#more').click()
    expect(rows).to_have_count(count+1)
   elif name=='Escena 3D':
    f.locator('#sample').click()
    f.locator('#plan-view').click()
    expect(f.locator('#plan-view')).to_have_attribute('aria-pressed','true')
    f.locator('#orbit').click()
    f.locator('.stage').scroll_into_view_if_needed()
    p.screenshot(path=out/f'{w}-modelo.png')
   assert not errors,errors
   if name=='Ruido':
    f.locator('#chart').evaluate("e=>e.scrollIntoView({block:'center'})")
    p.screenshot(path=out/f'{w}-chart.png')

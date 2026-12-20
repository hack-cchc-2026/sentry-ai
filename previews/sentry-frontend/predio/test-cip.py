import os
from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('CHROMIUM'))
 for w in [320,390,1440]:
  page=b.new_page(viewport={'width':w,'height':880});err=[];page.on('pageerror',lambda e:err.append(str(e)))
  page.goto(Path(__file__).with_name('index.html').resolve().as_uri())
  page.locator('#case .run').click()
  assert 'FALTA EVIDENCIA' in page.locator('#scope').inner_text()
  page.locator('#fixture').click()
  assert 'DATOS FICTICIOS' in page.locator('#scope').inner_text()
  assert '15 m²' in page.locator('#items').inner_text()
  page.locator('#height').fill('7');page.locator('#case .run').click()
  assert 'En el límite' in page.locator('#items').inner_text()
  page.locator('#address').fill('Caso sin adjuntar');page.locator('#case .run').click()
  assert 'FALTA EVIDENCIA' in page.locator('#scope').inner_text()
  a=page.get_by_role('checkbox',name='Mostrar · Tramos de alta congestión')
  a.uncheck();assert page.locator('#layer-traffic').evaluate("(x)=>x.style.display")=='none'
  a.check(); l=page.get_by_role('slider',name='Opacidad · Edificios de 3 pisos')
  l.focus();l.press('Home');assert page.locator('#layer-levels').get_attribute('opacity')=='0'
  l.press('End');assert page.locator('#layer-levels').get_attribute('opacity')=='1'
  page.locator('#pin').click(); page.locator('#diagram').click();assert page.locator('#marks circle').count()==1
  page.locator('#pins-clear').click();assert page.locator('#marks circle').count()==0
  assert page.evaluate('document.documentElement.scrollWidth===innerWidth') and not err
  print(w,'OK: block, sample, equality, edits, scenario, layer toggle/opacity, map pins, no overflow')

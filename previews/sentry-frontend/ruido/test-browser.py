from pathlib import Path
import os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
 for width in [320,390,1440]:
  page=b.new_page(viewport={'width':width,'height':900})
  errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto((root/'index.html').as_uri())
  assert 'simulados' in page.locator('#source').inner_text()
  assert page.locator('#count').inner_text()=='2/7'
  assert page.locator('#chart .exceed').count()==1
  assert page.locator('#chart circle').count()==7
  assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
  assert '88%' in page.locator('#coverage').inner_text()
  if os.getenv('SENTRY_EVIDENCE'):page.screenshot(path=str(Path(os.environ['SENTRY_EVIDENCE'])/f'SENTRY-Ruido-{width}.png'),full_page=True)
  page.locator('#point').select_option('Acceso de obra')
  assert page.locator('#peak').inner_text()=='—'
  assert page.locator('#chart circle').count()==3
  page.locator('#threshold').fill('74')
  assert page.locator('#count').inner_text()=='2/3'
  page.locator('#csv').set_input_files(str(root/'sample.csv'))
  page.get_by_text('Archivo importado',exact=False).wait_for()
  assert page.locator('#records tr').count()==3
  assert page.locator('#point').input_value()=='PR-01'
  page.locator('#csv').set_input_files({'name':'bad.csv','mimeType':'text/csv','buffer':b'no,headers\n1,2'})
  page.get_by_role('alert').wait_for()
  assert 'anterior' in page.get_by_role('alert').inner_text()
  assert page.locator('#point').input_value()=='PR-01'
  page.get_by_text('Cargar muestra',exact=True).click()
  assert 'simulados' in page.locator('#source').inner_text()
  assert not errors,errors
  print(width,': offline dashboard, chart, threshold, filters, CSV import/reject/reset PASS')
 print('Chromium desktop and phone widths; no physical iPhone or device integration.')

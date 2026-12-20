from playwright.sync_api import sync_playwright,expect
import os
origin='https://sentry-obra-movil.vercel.app'
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'])
 p=b.new_page()
 p.goto(origin+'/obra#win32')
 p.locator('#code').fill(os.environ['TEST_CODE'])
 p.locator('#connect button').click()
 f=p.frame_locator('iframe')
 f.locator('#invite').click(timeout=10000)
 expect(f.locator('dialog p')).to_contain_text('Esperando',timeout=10000)
 m=b.new_page(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True)
 m.goto(origin+'/obra#movil')
 expect(m.locator('#pairError')).to_contain_text('Aprobar',timeout=10000)
 btn=f.locator('dialog button.primary')
 expect(btn).to_be_visible(timeout=11000)
 assert btn.inner_text() in m.locator('#pairError').inner_text()
 btn.click()
 g=m.frame_locator('iframe')
 expect(g.locator('#stamp')).to_contain_text('pausa sigue',timeout=18000)
 m.screenshot(path='../outputs/CASA-movil.png')
 print('match and shared receipt OK')
 for page in (m,p):
    r=page.request.post(origin+'/api/v1',data={'action':'revoke'},headers={'Origin':origin})
    print('revoke',r.status)

import os
from playwright.sync_api import sync_playwright,expect
origin='https://sentry-obra-movil.vercel.app'
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'])
 pages=[]
 for width,key in zip([390,1280],os.environ['TEST_CODES'].split(',')):
    p=b.new_page(viewport=dict(width=width,height=844))
    p.set_default_timeout(12000)
    p.on('pageerror',lambda e:print('error',e.name,str(e)[:75]))
    p.on('response',lambda r:print('HTTP',r.status,r.url.split('?')[0][:80]) if r.status>=400 else None)
    p.goto(origin+'/obra')
    p.locator('#code').fill(key)
    p.locator('#connect button').click()
    f=p.frame_locator('iframe')
    p.wait_for_timeout(2600)
    print(width,p.locator('#pairError').text_content(),p.frames[-1].url,f.locator('body').inner_text()[:100])
    expect(f.locator('#state')).to_contain_text('obsoleta')
    assert f.locator('#plan').evaluate('i=>i.naturalWidth>0')
    p.screenshot(path=f'../work/qr{width}.png')
    pages.append((p,f))
 p,f=pages[0]
 if f.locator('#ack').is_visible(): f.locator('#ack').click()
 expect(f.locator('#stamp')).to_contain_text('pausa sigue')
 other,g=pages[1]
 g.locator('#reload').click()
 expect(g.locator('#stamp')).to_contain_text('pausa sigue')
 g.locator('#latest').click()
 expect(g.locator('#state')).to_contain_text('Vigente · R4')
 f.locator('#copies').select_option('CPY-CASA01-EL01-R3-02')
 expect(f.locator('#msg')).to_contain_text('410')
 print('receipt and pause shared, current and revoked OK')
 for page,frame in pages:
    for i in range(9):
        if page.viewport_size['width']<900 and i in range(2,7):
            page.locator('#toolsButton').click()
            link=page.locator('#toolsMenu a').nth(i-2)
        else:link=page.locator('nav a').nth(i)
        path=link.get_attribute('href')
        link.click()
        page.frames[-1].wait_for_url(origin+path)
        page.wait_for_timeout(350)
        print(path,frame.locator('body').evaluate('el=>[el.innerText.length,el.ownerDocument.documentElement.scrollWidth-innerWidth]'))
 for page,frame in pages:
    for action in ['renew','revoke','read']:
        print(action,page.request.post(origin+'/api/v1',headers={'Origin':origin},data={'action':action}).status)

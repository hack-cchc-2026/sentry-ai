"""Check the original QR target with no camera permission and verify the USDZ transfer."""
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from urllib.parse import urlsplit
import hashlib, os,sys

src=Path(__file__).resolve().parent
out=src.parent.parent/'outputs'
stage=src.parent.parent/'work/sentry-obra-movil/workspace'
origin='https://sentry-obra-movil.vercel.app'
is_live='--live' in sys.argv
def local(route):
    url=urlsplit(route.request.url)
    path=(stage/url.path.lstrip('/')).resolve()
    if url.netloc!=urlsplit(origin).netloc or stage not in path.parents or not path.is_file():
        return route.abort()
    route.fulfill(path=path)
with sync_playwright() as pw:
    chromium=pw.chromium.launch(executable_path=os.environ['CHROMIUM'])
    out.mkdir(exist_ok=True)
    # Read the actual Windows QR image. A stale PNG outside the checkout
    # must not be able to hide an incorrect QR in the deployed shell.
    desktop=chromium.new_page(viewport=dict(width=1360,height=860),device_scale_factor=2)
    if not is_live: desktop.route('**/*',local)
    desktop.goto(origin+('/obra' if is_live else '/obra.html')+'?panel=edificio#win32')
    expect(desktop.locator('#height')).to_have_text('300 m')
    desktop.screenshot(path=out/'Costanera-escritorio.png')
    desktop.click('#edificio [data-panel="qr"]')
    qr=desktop.locator('#qr img')
    expect(qr).to_have_attribute('src','/costanera.svg')
    qr.evaluate('img=>img.decode()')
    qr.screenshot(path=out/'QR-Costanera.png')
    desktop.close()
    reader=chromium.new_page()
    reader.add_script_tag(path=src.parent/'previews/sentry-frontend/avance/jsqr.min.js')
    reader.set_content('<input type=file>')
    reader.set_input_files('input',out/'QR-Costanera.png')
    url=reader.evaluate("""async()=>{
      const img=await createImageBitmap(document.querySelector('input').files[0])
      const c=document.createElement('canvas');c.width=img.width;c.height=img.height
      const g=c.getContext('2d');g.drawImage(img,0,0)
      return jsQR(g.getImageData(0,0,c.width,c.height).data,c.width,c.height).data
    }""")
    assert url==origin+'/ar.html'
    print('PC QR',url,flush=True)
    reader.close()
    webkit=pw.webkit.launch()
    for browser,width,height in [(webkit,390,844),(chromium,320,640),(chromium,412,915),(chromium,1360,860)]:
        context=browser.new_context(viewport=dict(width=width,height=height),has_touch=width<700,is_mobile=width<700)
        page=context.new_page()
        page.set_default_timeout(5000)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        requests=[]
        page.on('request',lambda r:requests.append(r.url))
        if not is_live: page.route('**/*',local)
        page.add_init_script("""window.cameraCalls=0;
        if(navigator.mediaDevices)navigator.mediaDevices.getUserMedia=async()=>{window.cameraCalls++;throw Error('no permission')}""")
        page.goto(url)
        expect(page.locator('#height')).to_contain_text('300')
        expect(page.locator('#tower')).to_be_visible()
        expect(page.locator('h1')).to_have_text('Gran Torre Santiago')
        expect(page.locator('#place')).to_have_attribute('href','/costanera.usdz')
        expect(page.locator('#start')).to_be_hidden()
        assert page.locator('img[src*="costanera.svg"]').count()==0
        assert not page.evaluate("document.body.innerText.includes('QR')")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert not page.evaluate("window.cameraCalls") and not any('jsqr.' in u for u in requests)
        assert page.locator('a[rel="ar"] > img:only-child').count()==1
        snap=page.locator('#tower').screenshot()
        if width==390:page.screenshot(path=out/'SENTRY-escaneo.png')
        page.click('#orbit')
        assert page.locator('#tower').screenshot()!=snap
        page.click('#zoom')
        expect(page.locator('#zoom')).to_have_attribute('aria-pressed','true')
        page.locator('#cut').fill('86')
        expect(page.locator('#height')).to_have_text('86 m')
        page.click('#reset')
        expect(page.locator('#height')).to_contain_text('300')
        assert page.evaluate('window.cameraCalls')==0
        assert not errors,errors
        print(browser.browser_type.name,width,'view + controls OK, no camera or QR request',flush=True)
        context.close()
    if is_live:
        client=pw.request.new_context()
        response=client.get(origin+'/costanera.usdz')
        assert response.status==200 and response.headers['content-type'].split(';')[0]=='model/vnd.usdz+zip', response.headers
        assert response.body()==(src/'costanera.usdz').read_bytes()
        print('USDZ verified',len(response.body()),hashlib.sha256(response.body()).hexdigest())
    chromium.close()
    webkit.close()

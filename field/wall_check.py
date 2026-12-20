"""Emulation only. Fake media, no device footage or external requests."""
from pathlib import Path
import os
from tempfile import TemporaryDirectory
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from server import make

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),
                               args=['--use-fake-device-for-media-stream'])
    for width,height,allow in [(375,812,False),(412,915,True)]:
        with TemporaryDirectory() as folder:
            app=make('ana',0,folder+'/wall.db')
            Thread(target=app.serve_forever,daemon=True).start()
            ctx=browser.new_context(viewport=dict(width=width,height=height),is_mobile=True,
                                    has_touch=True,permissions=['camera'] if allow else [])
            page=ctx.new_page()
            page.set_default_timeout(5000)
            requests=[]
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('request',lambda r:requests.append(r))
            if allow:
                page.add_init_script("""navigator.mediaDevices.getUserMedia=async opts=>{
                  if(opts.video.facingMode.ideal!=='environment'||opts.audio!==false)throw Error()
                  const target=document.createElement('canvas')
                  target.width=320;target.height=240
                  const stream=target.captureStream(10)
                  setTimeout(()=>target.getContext('2d').fillRect(10,10,50,50),100)
                  return stream
                }""")
            page.goto(app.origin)
            page.locator('[data-panel="wallPanel"]').tap()
            def compare(case):
                page.locator('#sample').select_option(case)
                page.locator('#measure').tap()
            compare('right')
            values=page.locator('#wallValues')
            expect(values).to_contain_text('Centro +60.0 mm')
            canvas=page.locator('#wallCanvas')
            original=canvas.screenshot()
            page.locator('#orbit').press('Home')
            assert original!=canvas.screenshot()
            expect(values).to_contain_text('Centro +60.0 mm')
            page.locator('#planView').check()
            assert page.evaluate('document.body.scrollWidth<=innerWidth')
            compare('left')
            expect(values).to_contain_text('Centro -60.0 mm')
            compare('rotated')
            expect(values).to_contain_text('A -45.0 mm · B +45.0 mm')
            compare('aligned')
            expect(values).to_contain_text('Centro 0.0 mm')
            expect(page.locator('#wallSubmit')).to_be_hidden()
            expect(page.locator('#pause')).to_be_hidden()
            for case in ['scale','alignment','old','image','coverage','policy']:
                compare(case)
                expect(page.locator('#wallResult')).to_contain_text('No calculable')
                expect(canvas).to_be_hidden()
                expect(page.locator('#wallSubmit')).to_be_hidden()
            page.locator('#cameraPanel summary').tap()
            page.locator('#startCamera').tap()
            if allow:
                page.locator('#snap').tap()
                expect(page.locator('#localPhoto')).to_be_visible()
                assert page.locator('video').evaluate('v=>v.srcObject===null')
            else:
                expect(page.locator('#cameraState')).to_contain_text('Elige una imagen local')
            page.locator('#localFile').set_input_files(dict(name='fixture.png',mimeType='image/png',buffer=original))
            expect(page.locator('#localPhoto')).to_be_visible()
            expect(page.locator('#cameraState')).to_contain_text('No calculable')
            expect(canvas).to_be_hidden()
            page.locator('#stopCamera').tap()
            expect(page.locator('#localPhoto')).to_be_hidden()
            compare('right')
            page.locator('#wallSubmit').tap()
            expect(page.locator('#pause')).to_be_visible()
            expect(page.locator('#cause')).to_contain_text('+60.0 mm')
            page.locator('#evidenceBtn').tap()
            expect(page.locator('#proof')).to_contain_text('Muestra sintética')
            assert not errors,errors
            for req in requests:
                assert req.url.startswith((app.origin+'/', 'blob:'+app.origin+'/'))
                if req.method=='POST':
                    assert set(req.post_data_json)<=set(['action','known','watch','case','revision'])
                    assert len(req.post_data_buffer)<200
            print('PASS',browser.version,width,'fake camera' if allow else 'denied')
            ctx.close()
            app.shutdown()
            app.server_close()
    browser.close()

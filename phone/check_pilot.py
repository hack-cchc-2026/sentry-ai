"""Loopback only. Decode the rendered QR with the locally bundled reader."""
import os, subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

proc=subprocess.Popen(['node','pilot.cjs','--local'],stdout=subprocess.PIPE,text=True)
try:
    url=proc.stdout.readline().strip()
    guide=proc.stdout.readline().strip()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
        page=browser.new_page(viewport={'width':390,'height':844},has_touch=True)
        page.set_default_timeout(4500)
        page.goto(guide)
        page.add_script_tag(path='../previews/sentry-frontend/avance/jsqr.min.js')
        decoded=page.evaluate("""async ()=>{
            const svg=document.querySelector('svg')
            svg.setAttribute('height','330')
            const img=new Image()
            img.src='data:image/svg+xml,'+encodeURIComponent(new XMLSerializer().serializeToString(svg))
            await img.decode()
            const c=document.createElement('canvas')
            c.width=c.height=330
            const ctx=c.getContext('2d')
            ctx.drawImage(img,0,0)
            return jsQR(ctx.getImageData(0,0,330,330).data,330,330)?.data
        }""")
        assert decoded==url
        for suffix in ['api/v1','index.js','floors.json','../']:
            assert page.request.get(url+suffix).status==404
        assert page.request.post(url).status==404
        page.goto(decoded)
        page.get_by_role('button',name='Nivelación en mano').tap()
        page.get_by_role('button',name='Caída derecha').tap()
        expect(page.get_by_text('X -2.00 %',exact=False)).to_be_visible()
        print('PASS QR + mobile + isolation')
finally:
    proc.terminate()
    proc.wait()

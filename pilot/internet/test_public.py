"""Check the public deployment without an activation or any cookies."""
from test_live import ROOT,ART,post,client,errors,sync_playwright,os,expect
from collections import Counter

with sync_playwright() as p:
    chrome=p.chromium.launch(executable_path=os.environ['CHROMIUM'])
    safari=p.webkit.launch()
    for width,height in [(320,640),(390,844),(1024,640),(1440,900)]:
        page=client(safari if width==390 else chrome,width,height,qa=False)
        response=page.goto(ROOT+('/obra#win32' if width>=1024 else '/'))
        assert response.status==200 and page.url.startswith(ROOT+'/')
        expect(page.locator('#homeMobile')).to_be_visible()
        ids=page.locator('[id]').evaluate_all('els=>els.map(e=>e.id)')
        assert not [key for key,n in Counter(ids).items() if n>1]
        assert post(page,'bootstrap')[0]==403 and post(page,'board')[0]==403
        assert not page.locator('#inicio .linked').is_visible()
        expect(page.locator('#inicio')).to_contain_text('Reconstrucción aproximada')
        for name in ['inicio','avance','planos','presupuesto','predio','ruido','cuenta','chat','qr','modelo']:
            if name!='inicio':
                if width>=1024:page.click('#shellbar [data-panel='+name+']')
                elif name=='modelo':page.click('#portable [data-panel=modelo]')
                elif name in ('avance','planos','qr'):page.click('main>nav [data-panel='+name+']')
                else:
                    page.click('#openTools')
                    page.click('#toolList [data-panel='+name+']')
            expect(page.locator('#'+name)).to_be_visible()
            if name=='ruido':expect(page.locator('#noiseArchive')).to_contain_text('Barcelona')
            if name=='modelo':
                expect(page.frame_locator('#mount iframe').locator('#heightMark')).to_contain_text('300')
            page.wait_for_timeout(360)
            if name in ('ruido','inicio','avance','modelo','qr'):
                page.screenshot(path=ART/(name+str(width)+'.png'))
            overflow=page.evaluate('document.documentElement.scrollWidth-innerWidth')
            assert overflow<=2,(width,name,overflow)
        print('PASS public 10 panels, anonymous denied, no horizontal overflow',width)
        page.context.close()
    req=chrome.new_context().request
    for target in ['/api/v2','/Costanera.usdz','/Costanera.glb','/manifest.webmanifest','/santiago.json','/fuentes.txt']:
        r=req.get(ROOT+target)
        assert r.status==200,(target,r.status)
        if 'glb' in target:
            assert 'model/gltf-binary' in r.headers['content-type'] and r.body().startswith(b'glTF')
        if 'usdz' in target:
            assert 'model/vnd.usdz+zip' in r.headers['content-type'] and r.body().startswith(b'PK')
        print(target,r.status,len(r.body()))
    for path in ['/api/_lib/config.json','/api/_lib/init.z','/api/_lib/field.py','/.vercel/project.json']:
        assert req.get(ROOT+path).status==404
    assert not errors,errors[:5]
    print('PASS public assets and private file isolation')

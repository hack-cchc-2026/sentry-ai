"""Acceptance tests against the exact Windows folder, including its independent Python."""
import hashlib
import json
import os
import subprocess
import sys
import zipfile
from http.client import HTTPConnection
from pathlib import Path
from urllib.parse import urlsplit

import cv2
import numpy as np
from playwright.sync_api import sync_playwright, expect

pkg,out = (Path(arg).resolve() for arg in sys.argv[1:3])
out.mkdir(exist_ok=True,parents=True)
errors = []
outbound = []


def check(page, width, height, name):
    page.set_viewport_size(dict(width=width,height=height))
    page.wait_for_timeout(330)
    size = page.evaluate('document.documentElement.scrollWidth')
    assert size <= width+1,(name,width,size)
    page.screenshot(path=out/f'{name}-{width}.png')


def listen(page):
    page.set_default_timeout(10000)
    page.on('pageerror', lambda error:errors.append(str(error)))
    page.on('request',lambda r:outbound.append(r.url) if r.url.startswith('https:') else None)


def send(host,path,status=200,headers=None,body=None):
    c=HTTPConnection(host.hostname,host.port,timeout=5)
    c.request('GET' if body is None else 'POST',path,headers=headers or {},body=body)
    res=c.getresponse()
    result=res.read()
    c.close()
    assert res.status==status,(res.status,status)
    if path.endswith('.usdz') and status in (200,206):
        assert res.getheader('Content-Type')=='model/vnd.usdz+zip'
        assert res.getheader('Accept-Ranges')=='bytes'
    return result


def desktop(t):
    nav=lambda key:t.locator(f'#shellbar [data-panel={key}]').click()
    t.wait_for_selector('#parkPick option:nth-child(5)',state='attached')
    for size in [(1440,900),(1024,640),(1024,609),(768,700)]:
        check(t,*size,'Inicio')
    t.set_viewport_size(dict(width=1024,height=609))
    for key in ['planos','presupuesto','predio','ruido','cuenta','chat','avance','qr']:
        nav(key)
        check(t,1024,609,key)
        if key=='ruido':
            assert t.locator('#histogram').bounding_box()['width']>360
            assert t.locator('#histogram').evaluate('n=>n.getBoundingClientRect().bottom<=innerHeight')
    nav('avance')
    assert t.locator('#history button').count()==5
    t.locator('#history button').nth(2).click()
    expect(t.locator('#reportHeight')).to_have_text('226 m')
    t.locator('#openCut').click()
    expect(t.locator('#cut')).to_have_value('226')
    check(t,1024,609,'Corte')
    nav('avance')
    t.select_option('#parkPick','9966')
    expect(t.locator('#parkValue')).to_contain_text('23,0')
    expect(t.locator('#phaseList')).to_contain_text('28 días antes')
    check(t,1366,780,'Penn-South')
    nav('inicio')
    t.fill('#question','¿Cuándo termina la construcción?')
    t.press('#question','Enter')
    expect(t.locator('#answers')).to_contain_text('2027-07-01')
    t.select_option('#chatProject','costanera')
    expect(t.locator('#answers')).to_be_empty()
    t.fill('#ask','Altura en 2011')
    t.click('#askForm button')
    expect(t.locator('#answers')).to_contain_text('280')
    nav('planos')
    t.locator('#floorPlan button').nth(2).click()
    expect(t.locator('#officeDetail')).to_contain_text('290')
    t.set_input_files('#sheet',pkg/'companion/web/Conjunto.jpg')
    expect(t.locator('#preview')).to_be_visible()
    t.click('#clearSheet')
    expect(t.locator('#preview')).not_to_be_visible()
    if len(sys.argv)>3:
        with zipfile.ZipFile(sys.argv[3]) as z:
            linework=z.read('qr-obra-corpus/plans/CASA-01/EL-01/DXF/EL-01_R4.dxf')
        t.set_input_files('#sheet',dict(name='EL-01_R4.dxf',mimeType='application/dxf',buffer=linework))
        expect(t.locator('#map canvas.cad')).to_be_visible()
        expect(t.locator('#offices')).to_be_hidden()
        t.locator('#map .cadTools select').select_option(index=1)
        t.click('#map .cadTools button[aria-label="Acercar"]')
        t.click('#map .cadTools button[aria-label="Ver el plano completo"]')
        t.locator('#map .cadTools select').select_option(index=0)
        check(t,1024,609,'DXF-prueba')
        t.set_input_files('#sheet',dict(name='broken.dxf',mimeType='application/dxf',buffer=linework[:900]))
        expect(t.locator('#map canvas')).to_have_count(0)
        expect(t.locator('#caption')).to_contain_text('incompleta')
        t.click('#clearSheet')
        print('DXF preview, layers, zoom, invalid replacement passed')
    nav('avance')
    t.click('#openRecords')
    def upload(key,content):
        t.set_input_files('#'+key,dict(name='local.csv',mimeType='text/csv',buffer=content))
    csv=(pkg/'companion/web/avance.csv').read_bytes().strip()+b'\nTEST,2025-10-02,T1,Q1,R2,m,100,70,59,private-file-ref\n'
    upload('csv',csv)
    expect(t.locator('#result')).to_contain_text('59 %')
    upload('csv',csv+csv.splitlines()[-1])
    expect(t.locator('#msg')).to_contain_text('duplicados')
    nav('ruido')
    csv=(pkg/'companion/web/ruido.csv').read_bytes().strip()+b'\n2025-10-02T00:00:00Z,S1,60,70,,,\n'
    upload('sound',csv)
    expect(t.locator('#readings')).to_contain_text('70 dB')
    upload('sound',b'not a CSV')
    expect(t.locator('#msg')).not_to_be_empty()
    t.click('#restoreNoise')
    expect(t.locator('#histogram')).to_be_visible()
    print('Desktop archive, project isolation, controls, local import and invalid-file recovery passed')
    nav('modelo')
    frame=t.frame_locator('#mount iframe')
    expect(frame.locator('#heightValue')).to_have_value('300')
    frame.locator('#b').click()
    frame.locator('#heightValue').fill('342')
    frame.locator('#heightValue').press('Enter')
    frame.locator('#bronce').click()
    nav('avance')
    expect(t.locator('#reportHeight')).to_have_text('226 m')
    nav('modelo')
    expect(frame.locator('#heightValue')).to_have_value('342')
    expect(frame.locator('#bronce')).to_have_attribute('aria-pressed','true')
    check(t,1440,900,'Propuesta-B')
    frame.locator('#save').click()
    with t.expect_download() as result:
        frame.locator('#json').click()
    data=json.loads(result.value.path().read_bytes())
    assert data['B']['height']==342 and data['A']['height']==300
    print('Editor B and JSON round trip through section changes passed')
    nav('qr')
    t.click('#startShare')
    expect(t.locator('#code')).to_be_visible()
    t.locator('#code').evaluate('img=>img.decode()')
    t.wait_for_timeout(450)
    img=cv2.imdecode(np.frombuffer(t.locator('#code').screenshot(),np.uint8),cv2.IMREAD_COLOR)
    link=cv2.QRCodeDetector().detectAndDecode(img)[0]
    if not link:
        link=cv2.QRCodeDetectorAruco().detectAndDecode(img)[0]
        print('Second detection algorithm used for the same screenshot')
    assert link and t.text_content('#address')==link, 'QR must decode to the current session'
    return link,frame


def share_test(port,link):
    pc=urlsplit('http://127.0.0.1:'+str(port))
    site=urlsplit(link)
    assert site.query=='panel=qr' and site.path.endswith('/obra')
    prefix=site.path[:-4]
    assert site.hostname!='127.0.0.1' and len(prefix)>20
    headers={'Origin':'http://'+pc.netloc,'Content-Type':'application/json'}
    send(pc,'/v1/session',403,body=b'{"action":"close"}')
    send(pc,'/v1/session',403,dict(headers,Origin='https://example.invalid'),b'{}')
    send(pc,'/v1/session',400,headers,b'{"scene":{"height":4,"name":"wrong"}}')
    send(pc,'/v1/session',413,headers,b'x'*1030)
    send(site,'/obra',404)
    send(site,prefix+'studio/../desktop.py',404)
    send(site,prefix+'obra',404,{'Host':'invalid'})
    send(site,prefix+'v1/session',403,headers,b'{"action":"close"}')
    send(site,prefix+'qr.svg',404)
    info=json.loads(send(site,prefix+'v1/session'))
    assert not info['desktop'] and info['scene'] is None and 'url' not in info
    asset=prefix+'Costanera.usdz'
    content=send(site,asset)
    assert hashlib.sha256(content).hexdigest()=='b49be408e16a55a8497a993f768f9dd5e5a94cdbc3e22735f29804d48bc96099'
    assert send(site,asset,206,{'Range':'bytes=0-1'})==b'PK'
    assert send(site,asset,206,{'Range':'bytes=-120'})==content[-120:]
    send(site,asset,416,{'Range':'bytes=99999999-'})
    print('Displayed QR decoded. Private URL, host, read-only phone, body constraints and USDZ ranges passed')


def phone(t,chrome,webkit,link,frame):
    mobile=webkit.new_page(viewport=dict(width=390,height=844),has_touch=True,is_mobile=True,
        user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Version/17.0 Mobile/15E148 Safari/604.1')
    listen(mobile)
    mobile.goto(link)
    expect(mobile.locator('#quicklook')).to_be_visible()
    expect(mobile.locator('#code')).not_to_be_visible()
    assert mobile.locator('#quicklook').evaluate('a=>a.rel==="ar" && a.firstChild.tagName==="IMG" && a.href.endsWith("/Costanera.usdz")')
    for w,h in [(320,568),(390,844),(430,932),(844,390)]:
        check(mobile,w,h,'Safari')
        assert mobile.locator('#quicklook').evaluate('e=>e.getBoundingClientRect().bottom<=innerHeight')
    mobile.set_viewport_size(dict(width=390,height=844))
    for key in ('inicio','planos','predio','presupuesto','cuenta','avance','registros','chat','ruido','modelo'):
        mobile.click('#openTools')
        mobile.click(f'#toolList [data-panel={key}]')
        check(mobile,390,844,'Movil-'+key)
    mobile.click('#leaveView')
    mobile.click('main>nav [data-panel=qr]')
    phone=chrome.new_page(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True)
    listen(phone)
    phone.goto(link)
    expect(phone.locator('#quicklook')).not_to_have_attribute('href','Costanera.usdz')
    phone.click('main>nav [data-panel=modelo]')
    copy=phone.frame_locator('#mount iframe')
    expect(copy.locator('#heightValue')).to_have_value('300')
    phone.click('#leaveView')
    phone.click('main>nav [data-panel=qr]')
    t.check('#broadcast')
    for screen in [mobile,phone]:
        screen.click('#watch')
        expect(screen.frame_locator('#mount iframe').locator('#heightValue')).to_have_value('342')
    frame.locator('#heightValue').fill('279')
    frame.locator('#heightValue').press('Enter')
    for screen in [mobile,phone]:
        expect(screen.frame_locator('#mount iframe').locator('#heightValue')).to_have_value('279')
    check(phone,390,844,'Seguimiento')
    mobile.click('#leaveView')
    expect(mobile.frame_locator('#mount iframe').locator('#heightValue')).to_have_value('300')
    t.click('#status')
    t.uncheck('#broadcast')
    expect(copy.locator('#heightValue')).to_have_value('300')
    expect(phone.locator('#modelNotice')).to_contain_text('terminó')
    mobile.close()
    phone.close()
    t.click('#endShare')
    expect(t.locator('#startShare')).to_be_visible()
    site=urlsplit(link)
    try:
        send(site,site.path)
        raise AssertionError('Old QR is still active')
    except OSError:
        pass
    print('WebKit + Chrome mobile, no QR loop, shared B 342 → 279, local restore 300, revoke passed')


if __name__=='__main__':
    proc=subprocess.Popen([pkg/'runtime/python.exe','-I','-B','-u','desktop.py'],cwd=pkg/'companion',
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    try:
        port=int(proc.stdout.readline())
        with sync_playwright() as pw:
            c=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--enable-unsafe-swiftshader','--use-angle=swiftshader','--no-proxy-server'])
            w=pw.webkit.launch()
            print('Chrome',c.version,'WebKit',w.version)
            page=c.new_page()
            listen(page)
            page.goto(f'http://127.0.0.1:{port}/obra#win32')
            link,frame=desktop(page)
            share_test(port,link)
            phone(page,c,w,link,frame)
            assert not errors, errors
            assert not outbound
            w.close()
            c.close()
    finally:
        proc.stdin.close()
        assert proc.wait(timeout=6)==0
        print('Local server shut down. Browser errors:',errors)

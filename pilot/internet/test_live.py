"""Real HTTPS pilot checks. Access requires the short-lived local QA activation and a QA build."""
import os
from pathlib import Path
import secrets
import re
from urllib.parse import urlsplit

import cv2
import numpy as np
from playwright.sync_api import sync_playwright,expect
from device import key

ROOT='https://sentry-estudio-obra.vercel.app'
ART=Path(__file__).resolve().parents[2]/'build'/'online-check'
ART.mkdir(exist_ok=True)
expect.set_options(timeout=30000)
errors=[]


def client(engine,width,height,native=False,qa=True):
    context=engine.new_context(viewport=dict(width=width,height=height),is_mobile=width<800,has_touch=width<800,locale='es-CL')
    if qa:
        context.add_cookies([dict(name='__Host-sentry-check',value=key('qa').decode(),url=ROOT+'/',httpOnly=True,secure=True,sameSite='Strict')])
    page=context.new_page()
    page.set_default_timeout(26000)
    page.on('pageerror',lambda e:errors.append(str(e)[:150]))
    page.on('response',lambda r:print('unexpected HTTP',r.status,urlsplit(r.url).path[:50]) if r.status>=400 and r.status!=403 else None)
    if native:
        page.goto(ROOT+'/obra#win32')
        expect(page.locator('#member')).to_contain_text('Encargado')
    return page


def post(page,action,**data):
    return page.evaluate("""async body=>{
      let r=await fetch('/api/v2',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
      return [r.status,await r.json()]
    }""",dict(action=action,**data))


def test(pc,ios,android):
    status,session=post(pc,'session')
    assert status==200
    if session.get('room') and not session['owner']:
        # Discard only the previous test emitter in this isolated QA namespace.
        for d in post(pc,'devices')[1]['devices']:
            if d['access']=='manager':
                assert post(pc,'revoke',device=d['id'])[0]==200
    pc.click('#homeMobile')
    pc.click('#startShare')
    code=pc.locator('#code')
    expect(code).to_be_visible()
    pc.wait_for_function("document.querySelector('#code').naturalWidth>0")
    img=cv2.imdecode(np.frombuffer(code.screenshot(),np.uint8),cv2.IMREAD_COLOR)
    link=cv2.QRCodeDetector().detectAndDecode(img)[0]
    assert link.startswith(ROOT+'/obra?panel=qr&room=')
    assert post(pc,'board',tenant='x')[0]==403
    print('PASS scanner read the displayed QR, tenant override denied')
    for phone,title in [(ios,'Solo 3D'),(android,'Inspección')]:
        if phone is ios:
            phone.goto(link)
        else:
            phone.goto(ROOT+'/obra?panel=qr')
            pc.click('#sharing summary')
            phone.fill('#manualRoom',pc.inner_text('#roomCode'))
            phone.click('#direct button')
        expect(phone.locator('#digits')).to_have_text(re.compile(r'^\d{6}$'))
        digits=phone.inner_text('#digits')
        row=pc.locator('.pairRow').filter(has_text=digits)
        row.get_by_text(title,exact=True).click()
        expect(phone.locator('#remoteBar')).to_be_visible()
        print('PASS approval',title)
    assert post(ios,'board')[0]==403
    assert post(android,'ack',id='EL-01/R3/R4')[0]==403
    pc.check('#broadcast')
    editor=pc.frame_locator('#mount iframe')
    editor.locator('#b').click()
    editor.locator('#heightValue').fill('239')
    editor.locator('#heightValue').press('Tab')
    editor.locator('#bronce').click()
    for n,phone in [('webkit',ios),('chrome',android)]:
        phone.click('#watch')
        expect(phone.locator('#modelNotice')).to_contain_text('239 m · bronce')
        frame=phone.frame_locator('#mount iframe')
        expect(frame.locator('#heightMark')).to_contain_text('239')
        expect(frame.locator('#bronce')).to_have_attribute('aria-pressed','true')
        phone.screenshot(path=ART/(n+'.png'))
        print('PASS remote 239 m / bronce',n)
    editor.locator('#heightValue').fill('275')
    editor.locator('#heightValue').press('Tab')
    editor.locator('#plata').click()
    for phone in [ios,android]:
        expect(phone.locator('#modelNotice')).to_contain_text('275 m · plata')
    pc.screenshot(path=ART/'pc.png')
    print('PASS second live change while both viewers active')
    android.click('#leaveView')
    android.click('#remoteBar .linked')
    expect(android.locator('#sheetState')).to_contain_text('vigente')
    android.locator('#sheetState').get_by_text('Abrir R3',exact=True).click()
    expect(android.locator('#liveAlerts')).to_contain_text('R3')
    android.click('[data-tab=progress]')
    ref='QA-'+secrets.token_hex(3)
    for name,value in dict(activity='Prueba de corte',done='8',total='20',ref=ref).items():
        android.fill('#take [name='+name+']',value)
    android.click('#take button')
    expect(android.locator('#teamCuts')).to_contain_text(ref)
    android.screenshot(path=ART/'teamCuts.png')
    pc.click('#shellbar [data-panel=cuenta]')
    pc.click('#cuenta .linked')
    expect(pc.locator('#teamCuts')).to_contain_text(ref)
    expect(pc.locator('#liveAlerts')).to_contain_text('R3')
    if pc.locator('#liveAlerts').get_by_text('Registrar acuse',exact=True).count():
        pc.locator('#liveAlerts').get_by_text('Registrar acuse',exact=True).click()
    expect(pc.locator('#liveAlerts')).to_contain_text('Acuse registrado')
    pc.reload()
    expect(pc.locator('#liveAlerts')).to_contain_text('Acuse registrado')
    expect(pc.locator('#teamCuts')).to_contain_text(ref)
    pc.screenshot(path=ART/'board.png')
    print('PASS plan alert, acknowledgement keeps pause, progress after reload')
    pc.click('#shellbar [data-panel=cuenta]')
    pc.click('#renewLink')
    expect(pc.locator('#accountMsg')).to_contain_text('renovada')
    inspector=post(android,'session')[1]['device']
    pc.locator('#devices .pairRow').filter(has_text=inspector[:6]).get_by_text('Revocar').click()
    expect(pc.locator('#devices')).not_to_contain_text(inspector[:6])
    assert post(android,'board')[0]==403
    pc.click('#pairDevice')
    pc.click('#endShare')
    expect(pc.locator('#startShare')).to_be_visible()
    expect(ios.locator('#modelNotice')).to_contain_text('Vista local')
    assert post(ios,'session')[0]==403
    pc.reload()
    pc.click('#restoreDraft')
    expect(pc.frame_locator('#mount iframe').locator('#heightMark')).to_contain_text('275')
    print('PASS renewal, revocation, stream end, saved studio variant')
    assert not errors,errors


if __name__=='__main__':
    with sync_playwright() as p:
        chrome=p.chromium.launch(executable_path=os.environ['CHROMIUM'])
        safari=p.webkit.launch()
        pc=client(chrome,1440,900,True)
        ios=client(safari,390,844)
        android=client(chrome,360,800)
        pc.on('dialog',lambda d:d.accept())
        try:
            test(pc,ios,android)
        except Exception:
            for label,page in [('pc',pc),('ios',ios),('android',android)]:
                if page.url.startswith(ROOT):
                    print(label,page.locator('#networkError,#teamMsg,#modelNotice,#accountMsg').all_text_contents())
                    page.screenshot(path=ART/(label+'-error.png'))
            print('JS',errors[:5])
            raise
        finally:
            chrome.close()
            safari.close()

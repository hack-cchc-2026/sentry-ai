"""Presentation acceptance, including local offline launch and the displayed QR."""
from test_live import ROOT,ART,client,sync_playwright,expect,errors,os,cv2,np
from pathlib import Path
import sys

WORK=Path(__file__).resolve().parents[2]/'build'
PAGE=WORK/'estudio-online'/'public'/'presentar.html'


def test(browser,target):
    page=client(browser,1366,768,qa=False)
    offline=target.startswith('file:')
    requests=[]
    page.on('request',lambda r:requests.append(r.url) if r.url.startswith('https:') else None)
    if offline:page.context.set_offline(True)
    page.goto(target)
    for width,height in [(1024,640),(1440,900),(1920,1080)]:
        page.set_viewport_size(dict(width=width,height=height))
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert page.evaluate('document.documentElement.scrollHeight<=innerHeight+1')
        scan=page.locator('#scan')
        expect(scan).to_be_visible()
        for big in [False,True]:
            img=cv2.imdecode(np.frombuffer(scan.screenshot(),np.uint8),cv2.IMREAD_COLOR)
            decoded=cv2.QRCodeDetector().detectAndDecode(img)[0]
            assert decoded==ROOT+'/obra?panel=qr&place=1',(width,big)
            if not big:
                page.screenshot(path=ART/f'present-{width}.png')
            scan.click()
    page.click('#model')
    editor=page.frame_locator('#edit')
    expect(editor.locator('#heightMark')).to_contain_text('300')
    editor.locator('#heightValue').fill('309')
    editor.locator('#heightValue').press('Tab')
    editor.locator('#bronce').click()
    page.click('#back')
    page.click('#milestones')
    times=page.frame_locator('#times')
    expect(times.locator('#history button')).to_have_count(5)
    times.locator('#history button').first.click()
    expect(times.locator('#reportHeight')).to_have_text('160 m')
    times.locator('#history button').last.click()
    expect(times.locator('#reportHeight')).to_have_text('300 m')
    page.click('#back')
    page.click('#model')
    expect(editor.locator('#heightMark')).to_contain_text('309')
    expect(editor.locator('#bronce')).to_have_attribute('aria-pressed','true')
    page.click('#back')
    if offline:assert not requests
    page.close()
    print('PASS',('offline' if offline else 'HTTPS'),'presentation, 6 QR scans, 5 milestones and 3D edits retained')


if __name__=='__main__':
    with sync_playwright() as p:
        chrome=p.chromium.launch(executable_path=os.environ['CHROMIUM'])
        test(chrome,Path(sys.argv[1]).resolve().as_uri() if len(sys.argv)>1 else PAGE.as_uri())
        if '--online' in sys.argv[2:]:
            test(chrome,ROOT+'/presentar')
            mobile=client(chrome,390,844,qa=False)
            mobile.goto(ROOT+'/presentar')
            mobile.click('#mobile')
            expect(mobile.locator('#portable')).to_be_visible()
            for el in ['#direct','#remoteBar','#station','#pairing']:expect(mobile.locator(el)).to_be_hidden()
            print('PASS phone enters public model directly')
        assert not errors,errors
        chrome.close()

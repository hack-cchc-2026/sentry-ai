from playwright.sync_api import sync_playwright,expect
from pathlib import Path
import os,sys
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'])
 p=b.new_page(viewport={'width':430,'height':840})
 if len(sys.argv)==1:p.route('**/*',lambda r:r.fulfill(path=Path('../work/sentry-obra-movil/workspace')/r.request.url.split('.app/')[1].split('?')[0]))
 p.on('pageerror',lambda e:print(e))
 p.goto('https://sentry-obra-movil.vercel.app/ar.html')
 expect(p.locator('#height')).to_contain_text('300')
 assert p.locator('img[src*="costanera.svg"], a[href*="costanera.svg"]').count()==0
 assert not p.locator('#start').is_visible()
 p.locator('#anchor summary').click()
 p.evaluate("""async()=>{
 const m=new Image();m.src='/costanera.svg';await m.decode()
 const c=document.createElement('canvas');c.width=540;c.height=840
 const g=c.getContext('2d')
 window.paint=offset=>{
  g.fillStyle='#bbb7ad';g.fillRect(0,0,540,840)
  g.fillStyle='#fafafa';g.fillRect(16,40,508,760)
  g.fillStyle='#24242a';g.font='18px sans-serif';g.fillText('PRUEBA DE SEGUIMIENTO · CÁMARA SIMULADA',35,72)
  if(offset!==null){
   for(let j=0;j<220;j++){
    const v=j/220,scale=1+(v-.5)*.31,w=318*scale
    g.drawImage(m,0,600*v*1.155/scale,600,4,270-w/2+offset,458+j,w,1)
   }
  }
 }
 paint(0)
 const stream=c.captureStream(15);window.fake=stream
 navigator.mediaDevices.getUserMedia=async()=>stream
 }""")
 p.click('#start')
 expect(p.locator('#status')).to_contain_text('Maqueta',timeout=8500)
 p.screenshot(path='../outputs/Costanera-AR.png')
 p.evaluate('paint(44)')
 p.wait_for_timeout(900)
 expect(p.locator('#status')).to_contain_text('Maqueta')
 p.evaluate('paint(null)')
 expect(p.locator('#status')).to_contain_text('Encuadra')
 p.click('#close')
 assert p.evaluate("fake.getTracks()[0].readyState==='ended'")
 p.evaluate("void (navigator.mediaDevices.getUserMedia=async()=>{throw new DOMException('Denied','NotAllowedError')})")
 p.click('#start')
 expect(p.locator('#msg')).to_contain_text('Permite la cámara')
 expect(p.locator('#start')).to_be_enabled()
 print('OK')

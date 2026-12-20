"""Exercise the URL from the displayed QR while the launcher is open."""
from pathlib import Path
from urllib.parse import urlsplit
from http.client import HTTPConnection
import ipaddress
import sys

import cv2
from playwright.sync_api import sync_playwright
from build_ar import check


def test(folder,out):
    image=cv2.imread(str(folder/'QR-Costanera-iPhone.png'))
    link=cv2.QRCodeDetector().detectAndDecode(image)[0]
    host=urlsplit(link)
    ip=ipaddress.IPv4Address(host.hostname)
    assert host.scheme=='http' and ip.is_private and not ip.is_loopback
    assert host.path.endswith('/') and len(host.path)>20
    model=folder/'Costanera.usdz'
    check(model)
    payload=model.read_bytes()
    def request(path,code=200,method="GET",headers=None):
        conn=HTTPConnection(host.hostname,host.port,timeout=6)
        conn.request(method,path,headers=headers or {})
        response=conn.getresponse()
        body=response.read()
        assert response.status==code,(response.status,code)
        if path.endswith('.usdz') and code in (200,206):
            assert response.getheader('Content-Type')=='model/vnd.usdz+zip'
            assert response.getheader('Accept-Ranges')=='bytes'
        conn.close()
        return body
    asset=host.path+'Costanera.usdz'
    assert request(asset)==payload
    assert request(asset,method='HEAD')==b''
    assert request(asset,206,headers={'Range':'bytes=0-1'})==b'PK'
    assert request(asset,206,headers={'Range':'bytes=-256'})==payload[-256:]
    assert request(asset,206,headers={'Range':'bytes=1024-'})==payload[1024:]
    request(asset,416,headers={'Range':'bytes=999999999-'})
    request('/',404)
    request(host.path+'../',404)
    request(host.path+'santiago.json',404)
    request(asset,403,method='POST')
    request(asset,403,headers={'Host':'example.invalid'})
    print('URL decoded, model bytes, MIME, HEAD, range and allowlist OK')
    with sync_playwright() as pw:
        browser=pw.webkit.launch()
        for w,h in [(320,568),(390,844),(430,932),(844,390)]:
            page=browser.new_page(viewport={'width':w,'height':h},is_mobile=True,has_touch=True)
            requests=[]
            page.on('request',lambda req:requests.append(req.url))
            nav=page.goto(link)
            assert nav.status==200
            assert page.locator('a').count()==1
            a=page.locator('a[rel=ar]')
            assert a.evaluate('a=>a.href')==link+'Costanera.usdz'
            assert a.evaluate("a=>a.childElementCount===1 && a.firstChild.tagName==='IMG' && a.firstChild.naturalWidth>0")
            assert 'Colocar en mi espacio' in a.evaluate("a=>getComputedStyle(a,'::after').content")
            assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
            assert a.evaluate('a=>a.getBoundingClientRect().bottom<=innerHeight')
            assert requests and all(r.startswith(link) or r.startswith('data:image/') for r in requests)
            page.screenshot(path=out/('safari-%d.png'%w))
            page.close()
            print('WebKit',w,h,'single link, visible target, no second QR')
        browser.close()


if __name__=='__main__':
    test(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())

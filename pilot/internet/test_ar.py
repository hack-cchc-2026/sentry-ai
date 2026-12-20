"""Test native handoff links, asset delivery and an actual GLB render. No AR hardware simulated."""
from pathlib import Path
from urllib.parse import parse_qs, urlsplit, unquote
from test_live import ROOT, ART, errors, sync_playwright, os, expect

WORK=Path(__file__).resolve().parents[2]/'build'
public=WORK/'estudio-online'/'public'
three=WORK/'test-glb'/'node_modules'/'three'
web=ROOT+'/obra?panel=qr'
android='Mozilla/5.0 (Linux; Android 15; Mobile) AppleWebKit/537.36 Chrome/133.0.0.0 Mobile Safari/537.36'
apple='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Mobile/15E148 Safari/604.1'


def link(browser,ua,kind):
    page=browser.new_page(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True,user_agent=ua)
    page.on('pageerror',lambda e:errors.append(str(e)[:120]))
    page.goto(web)
    expect(page.locator('#portable')).to_be_visible()
    a=page.locator('#quicklook')
    url=a.evaluate('a=>a.href')
    if kind=='app':
        assert url==web+'&place=1'
        assert not a.get_attribute('rel')
    elif kind=='apple':
        assert url==ROOT+'/Costanera.usdz' and a.get_attribute('rel')=='ar'
        assert a.locator(':scope > img').count()==1
    else:
        assert url.startswith('intent://arvr.google.com/scene-viewer/1.0?')
        params=parse_qs(urlsplit(url).query)
        assert params==dict(file=[ROOT+'/Costanera.glb'],mode=['ar_only'],resizable=['false'])
        assert 'package=com.google.ar.core;' in url
        back=unquote(url.split('browser_fallback_url=')[1].split(';')[0])
        assert back==web+'&ar=unavailable'
        page.screenshot(path=ART/'ar-android.png',full_page=True)
        page.goto(back)
        expect(page.locator('#placeHelp')).to_contain_text('no abrió')
        assert a.get_attribute('href') is None
        page.click('#portable [data-panel=modelo]')
        expect(page.frame_locator('#mount iframe').locator('#heightMark')).to_contain_text('300')
    page.close()
    print('PASS',kind,'handoff route')


def render(browser):
    page=browser.new_page(viewport=dict(width=740,height=740))
    model=page.request.get(ROOT+'/Costanera.glb')
    assert model.status==200 and model.body()==(public/'Costanera.glb').read_bytes()
    usdz=page.request.get(ROOT+'/Costanera.usdz')
    assert usdz.status==200 and usdz.body()==(public/'Costanera.usdz').read_bytes()
    print('PASS HTTPS bytes for both model formats')
    page.on('pageerror',lambda e:errors.append(str(e)[:120]))
    files={'/model.glb':public/'Costanera.glb','/three.js':three/'build'/'three.module.js',
           '/loaders/GLTFLoader.js':three/'examples/jsm/loaders/GLTFLoader.js',
           '/utils/BufferGeometryUtils.js':three/'examples/jsm/utils/BufferGeometryUtils.js'}
    def asset(route):
        path=urlsplit(route.request.url).path
        if path=='/':
            return route.fulfill(content_type='text/html',body="""<style>body{margin:0}</style>
            <script type="importmap">{"imports":{"three":"/three.js"}}</script>""")
        if path in files:
            return route.fulfill(path=files[path],content_type='model/gltf-binary' if path.endswith('glb') else 'application/javascript')
        return route.abort()
    page.route('https://render.test/**',asset)
    page.goto('https://render.test/')
    stats=page.evaluate("""async()=>{
      const T=await import('three'), {GLTFLoader}=await import('/loaders/GLTFLoader.js')
      const {scene}=await new GLTFLoader().loadAsync('/model.glb')
      const meshes=[]
      scene.traverse(m=>{if(m.isMesh)meshes.push(m)})
      const bounds=new T.Box3().setFromObject(scene),size=bounds.getSize(new T.Vector3())
      const camera=new T.PerspectiveCamera(36,1,.01,5)
      camera.position.set(.53,.51,.83);camera.lookAt(0,.035,0)
      const dir=new T.DirectionalLight(0xffebd2,2.1)
      dir.position.set(1,2,1)
      scene.add(dir,new T.HemisphereLight(0xf5faff,0x9796a0,2.2))
      const renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true})
      renderer.setSize(740,740);renderer.setClearColor(0x151619)
      document.body.append(renderer.domElement);renderer.render(scene,camera)
      return [meshes.length,size.toArray(),renderer.info.render.triangles,meshes.every(m=>!!m.material.map)]
    }""")
    assert stats[0]==9 and abs(stats[1][1]-313/1400)<1e-6 and stats[2]==99275 and stats[3],stats
    page.screenshot(path=ART/'android-glb.png')
    page.close()
    print('PASS nine textured meshes rendered in Chrome',stats)


if __name__=='__main__':
    with sync_playwright() as p:
        chrome=p.chromium.launch(executable_path=os.environ['CHROMIUM'])
        webkit=p.webkit.launch()
        link(chrome,android,'android')
        link(webkit,apple,'apple')
        link(chrome,android+' SENTRYMobile/2.0','app')
        render(chrome)
        assert not errors,errors
        chrome.close()
        webkit.close()

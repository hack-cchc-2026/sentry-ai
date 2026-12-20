"""Regression checks for the offline HTML also embedded in SentryModeler.exe."""
import json,math,os,struct,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

page=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)

def check_glb(path):
    raw=path.read_bytes()
    magic,version,size,n,kind=struct.unpack_from('<5I',raw)
    assert (magic,version,size,kind)==(0x46546c67,2,len(raw),0x4e4f534a)
    tree=json.loads(raw[20:20+n])
    count,kind=struct.unpack_from('<II',raw,20+n)
    binary=raw[n+28:]
    assert count==len(binary)==tree['buffers'][0]['byteLength'] and kind==0x004e4942
    assert all('uri' not in x for x in tree['buffers'])
    a=tree['accessors'][0]
    points=list(struct.iter_unpack('<fff',binary[:a['count']*12]))
    assert all(math.isfinite(v) for p in points for v in p)
    axes=list(zip(*points))
    assert min(axes[1])==0 and max(axes[1])==242
    base=[p for p in points if p[1]==0]
    assert max(p[0] for p in base)-min(p[0] for p in base)==76
    assert max(p[2] for p in base)-min(p[2] for p in base)==62
    for primitive in tree['meshes'][0]['primitives']:
        index=tree['accessors'][primitive['indices']]
        view=tree['bufferViews'][index['bufferView']]
        assert index['count']%3==0
        ids=struct.unpack_from('<%dI'%index['count'],binary,view['byteOffset'])
        assert max(ids)<len(points)
    print('GLB bounds, vertex data and all mesh indices OK',flush=True)

def run(browser,w,h,fallback=False):
    c=browser.new_context(viewport={'width':w,'height':h},has_touch=w<760,is_mobile=w<760,
                          accept_downloads=True,reduced_motion='reduce')
    p=c.new_page()
    p.set_default_timeout(5000)
    errors=[];requests=[]
    p.on('console',lambda line:errors.append(line.text) if line.type=='error' and
         ('Shader Error' in line.text or 'GL_INVALID' in line.text) else None)
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('request',lambda r:requests.append(r.url) if r.url.startswith(('http:','https:')) else None)
    if fallback:
        p.add_init_script("""const old=HTMLCanvasElement.prototype.getContext;
          HTMLCanvasElement.prototype.getContext=function(k,...a){return k.includes('webgl')?null:old.call(this,k,...a)}""")
    p.goto(page.as_uri())
    engine='canvas' if fallback else 'webgl'
    expect(p.locator('#surface')).to_have_attribute('data-engine',engine)
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    p.wait_for_timeout(220)
    click=lambda key:p.locator('#'+key).click()
    def height(n):expect(p.locator('#heightValue')).to_have_value(str(n))
    def mark():
        p.wait_for_timeout(100)
        return p.locator('canvas').screenshot()
    def fill(key,n):
        p.locator('#'+key+'Value').fill(str(n))
        p.keyboard.press('Enter')
    initial=mark()
    assert p.evaluate("""()=>{const a=handle.getBoundingClientRect(),b=document.querySelector('.camera').getBoundingClientRect()
        return a.width>0 && (a.right<=b.left||a.left>=b.right||a.top>=b.bottom||a.bottom<=b.top)}""")
    p.screenshot(path=out/f'Modelado-{w}-{engine}.png')
    if fallback:
        expect(p.locator('.locations')).to_be_hidden()
        expect(p.locator('#credits')).to_be_hidden()
    else:
        expect(p.locator('#credits')).to_be_visible()
        assert p.evaluate("""()=>mapData.buildings.some(b=>b[0]==='mall') &&
            mapData.river.length>0 && mapData.distant.length>2000 &&
            atob(reliefData.data).length===reliefData.radii.length*reliefData.samples""")
        expect(p.locator('#city')).to_have_attribute('aria-pressed','true')
        if w in (1380,390):
            previous=initial
            for view in ['podium','crownView','isolate','city']:
                click(view)
                expect(p.locator('#'+view)).to_have_attribute('aria-pressed','true')
                assert p.locator('#credits').is_visible()==(view!='isolate')
                shot=mark()
                assert shot!=previous,view
                previous=shot
                height(300)
            p.mouse.move(w*.37,h*.31)
            p.mouse.down()
            p.mouse.move(w*.45,h*.35,steps=4)
            p.mouse.up()
            assert mark()!=previous
            click('city')
            expect(p.locator('#undo')).to_be_disabled()
    handle=p.locator('#handle').bounding_box()
    x=handle['x']+19
    y=handle['y']+handle['height']/2
    p.mouse.move(x,y);p.mouse.down()
    p.mouse.move(x,y+36,steps=7)
    assert float(p.input_value('#heightValue'))<300
    assert mark()!=initial,'no geometry change before releasing the pointer'
    p.mouse.up()
    click('undo');height(300)
    click('redo')
    assert float(p.input_value('#heightValue'))<300
    click('reset')
    original=p.evaluate('Array.from(Model.raw)')
    before=mark()
    for key,value in [('height',242),('width',76),('depth',62),('crown',21),('taper',23),('twist',42)]:
        fill(key,value)
        after=mark()
        assert after!=before,key
        before=after
    click('bronce')
    assert mark()!=before
    click('compare')
    expect(p.locator('#compare')).to_have_attribute('aria-pressed','true')
    click('b');height(300)
    click('a');height(242)
    click('copy');click('b');height(242)
    fill('height',175);click('a');height(242)
    click('plan');expect(p.locator('#handle')).to_be_hidden()
    plan=mark()
    click('front');assert mark()!=plan
    click('orbit');click('fit');click('compare')
    if w==1380:
        def save(key):
            click('save')
            with p.expect_download() as result:click(key)
            file=out/result.value.suggested_filename
            result.value.save_as(file)
            return file
        doc=save('json')
        saved=json.loads(doc.read_text(encoding='utf8'))
        assert saved['A']['height']==242 and saved['B']['height']==175
        check_glb(save('glb'))
        assert save('png').read_bytes()[:8]==bytes.fromhex('89504e470d0a1a0a')
        click('reset');height(300)
        p.set_input_files('#file',doc)
        height(242)
        click('b');height(175);click('a')
        for bad in [999,'42',None]:
            saved['A']['twist']=bad
            p.set_input_files('#file',dict(name='bad.json',mimeType='application/json',buffer=json.dumps(saved).encode()))
            expect(p.locator('#toast')).to_contain_text('inválido')
            height(242)
        fill('height',900);height(242)
        p.keyboard.press('Control+z');height(300)
        p.keyboard.press('Control+y');height(242)
    assert p.evaluate('Array.from(Model.raw)')==original
    assert not errors,errors
    assert not requests,requests
    print(browser.browser_type.name,w,h,engine,'live drag, 6 dimensions, undo/redo, A/B, finish, compare and views OK',flush=True)
    c.close()

with sync_playwright() as pw:
    chrome=pw.chromium.launch(executable_path=os.environ['CHROMIUM'])
    webkit=pw.webkit.launch()
    for args in [(chrome,1380,866),(chrome,1024,608),(webkit,390,844),(chrome,320,640),(chrome,820,640),(chrome,900,670,True)]:
        run(*args)
    chrome.close()
    webkit.close()

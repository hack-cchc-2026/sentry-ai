"""Exercise the public source files in a browser without uploading them."""
from pathlib import Path
from zipfile import ZipFile
from urllib.parse import urlsplit
import csv,io,os,sys,json,hashlib
from playwright.sync_api import sync_playwright,expect

src=Path(__file__).resolve().parent
work=src.parent.parent/'work'
out=work.parent/'outputs'
stage=work/'sentry-obra-movil/workspace'
archives=Path(sys.argv[1])
url='https://sentry-obra-movil.vercel.app'
live='--live' in sys.argv
def archive(name,sha):
    path=archives/name
    assert hashlib.sha256(path.read_bytes()).hexdigest()==sha
    return ZipFile(path)
def read(z,ending):
    key,=[k for k in z.namelist() if k.endswith(ending)]
    return z.read(key)
def rows(data):
    return list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))
def local(route):
    parsed=urlsplit(route.request.url)
    dest=(stage/('obra.html' if parsed.path=='/obra' else parsed.path.lstrip('/'))).resolve()
    if parsed.netloc!=urlsplit(url).netloc or stage not in dest.parents or not dest.is_file():
        return route.abort()
    route.fulfill(path=dest)
with archive('qr-obra-datos-reales.zip','4a471788caa6ae217154bb8fb17e4499569b7b66820b0751757a1b5bac2258d1') as z:
    nyc=rows(read(z,'nyc_parks_capital_project_tracker_2026-12-20.csv'))
    options=read(z,'comparativa_4_obras.csv')
    ids=[r['trackerid'] for r in rows(options)]
    data={key:next(r for r in nyc if r['trackerid']==key) for key in ids}
    records=[(key,kind,read(z,key+'/'+kind+'.csv')) for key in ids for kind in ['avance_medido','cronograma_fases']]
with archive('qr-obra-corpus.zip','44a66f079bdb81ed94c1943346d0bf2ab5a24ca8c17117d480c67f15e9162103') as z:
    noise=read(z,'noise_readings_snapshot.csv')
    mapfile=read(z,'osm_santiago/buildings.geojson')
assert len(rows(noise))==200 and len(json.loads(mapfile)['features'])==1059

def test(browser,width):
    context=browser.new_context(viewport=dict(width=width,height=875),is_mobile=width<700,has_touch=width<700)
    p=context.new_page()
    p.set_default_timeout(7000)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    if not live:p.route('https://**/*',local)
    p.goto(url+'/obra')
    def nav(title):
        p.locator('nav').get_by_role('button',name=title,exact=True).click()
    def fits():
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),p.locator('section:visible').inner_text()[:100]
    def send(selector,name,body,mime='text/csv'):
        p.locator(selector).set_input_files(dict(name=name,mimeType=mime,buffer=body))
        expect(p.locator(selector)).to_be_enabled()
    def shot(name):
        if width in (390,1360):p.screenshot(path=out/f'{name}-{width}.png')
    expect(p.locator('#reportHeight')).to_have_text('300 m')
    expect(p.locator('#nyc')).to_be_hidden()
    p.select_option('#parkPick','9966')
    expect(p.locator('#parkValue')).to_have_text('23,0 %')
    assert p.locator('#parkPick').evaluate("s=>getComputedStyle(s).backgroundColor==='rgb(37, 37, 40)' && getComputedStyle(s).appearance==='none'")
    for key,r in data.items():
        p.select_option('#parkPick',key)
        expect(p.locator('#parkTitle')).to_have_text(r['title'])
        actual=p.locator('#phaseList progress').evaluate_all('bars=>bars.map(b=>b.value)')
        assert actual==[float(r[col+'percentcomplete']) for col in ['design','procurement','construction']]
        if key=='9966':
            expect(p.locator('#phaseList')).to_contain_text('28 días antes')
            assert p.locator('#phaseList article').last.inner_text().count('Sin publicar')==2
            shot('NYC')
        fits()
    nav('Edificio 3D')
    expect(p.locator('#edificio h1')).to_have_text('Gran Torre Santiago')
    expect(p.locator('#height')).to_contain_text('300')
    p.click('#orbit')
    p.locator('#cut').fill('110')
    expect(p.locator('#height')).to_have_text('110 m')
    p.click('#reset')
    fits()
    requests=[]
    p.on('request',lambda r:requests.append(r.url) if r.url.startswith(('http:','https:')) else None)
    nav('Mis registros')
    for key,kind,raw in records:
        send('#csv',kind+'.csv',raw)
        expect(p.locator('#result')).to_contain_text(data[key]['title'])
        assert p.locator('#result progress').evaluate_all('bars=>bars.map(b=>b.value)')==[100,100,float(data[key]['constructionpercentcomplete'])]
        fits()
        if kind=='cronograma_fases' and key=='9966':
            expect(p.locator('#result')).to_contain_text('2027-07-01')
            shot('Fases')
    send('#csv','comparativa_4_obras.csv',options)
    assert p.locator('#result article').count()==4
    fits()
    send('#csv','duplicado.csv',options+b'\n'+options.splitlines()[1])
    expect(p.locator('#msg')).to_contain_text('duplicadas')
    assert not p.locator('#result article').count()
    nav('Planos')
    send('#sheet','buildings.geojson',mapfile,'application/geo+json')
    expect(p.locator('#map canvas')).to_be_visible()
    p.select_option('#map select',value='0')
    expect(p.locator('#map')).to_contain_text('Correo Central')
    expect(p.locator('#map')).to_contain_text('24964133')
    fits()
    shot('Santiago')
    # Exercise both image decoders using the same actual footprint view.
    for fmt in ['png','jpeg']:
        image=p.locator('#map canvas').screenshot(type=fmt)
        send('#sheet','Santiago.'+fmt,image,'image/'+fmt)
        expect(p.locator('#preview')).to_be_visible()
        send('#sheet','buildings.geojson',mapfile,'application/geo+json')
    send('#sheet','bad.geojson',mapfile[:30],'application/geo+json')
    expect(p.locator('#caption')).to_contain_text('No se pudo')
    assert not p.locator('#map canvas').count()
    nav('Ruido')
    buckets=[0]*9
    for row in rows(noise):
        if row['laeq_db_a']:
            assert row['observed_at_utc'].startswith('2026-12-19')
            idx=int(float(row['laeq_db_a'])//5)-8
            assert 0<=idx<len(buckets)
            buckets[idx]+=1
    assert [int(v) for v in p.locator('#histogram b').all_inner_texts()]==buckets
    send('#sound','noise_readings_snapshot.csv',noise)
    expect(p.locator('#noiseArchive')).to_be_hidden()
    expect(p.locator('#readings')).to_contain_text('34 sin lectura')
    readings=p.locator('#readings article').all_inner_texts()
    valid=[r for r in rows(noise) if r['laeq_db_a']]
    assert len(readings)==len(valid)==166
    for source,shown in zip(valid,readings):
        assert all(source[k] in shown for k in ['station_id','observed_at_utc','laeq_db_a'])
    fits()
    shot('Ruido')
    send('#sound','duplicado.csv',noise+b'\n'+noise.splitlines()[1])
    expect(p.locator('#msg')).to_contain_text('duplicada')
    assert not p.locator('#readings article').count()
    assert not requests,requests
    assert not errors,errors
    print(browser.browser_type.name,width,'4 NYC projects, 9 imports, 1059 footprints, PNG/JPEG, 166/200 readings, 0 HTTP after import',flush=True)
    context.close()
with sync_playwright() as pw:
    chromium=pw.chromium.launch(executable_path=os.environ['CHROMIUM'])
    webkit=pw.webkit.launch()
    for browser,width in [(webkit,390),(chromium,320),(chromium,412),(chromium,1024),(chromium,1360)]:
        test(browser,width)
    chromium.close()
    webkit.close()

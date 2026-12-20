"""Cross-check the four published projects and export only phase information."""
import csv, io, json, hashlib, sys, zipfile
from pathlib import Path
archive=Path(sys.argv[1])
if hashlib.sha256(archive.read_bytes()).hexdigest()!='4a471788caa6ae217154bb8fb17e4499569b7b66820b0751757a1b5bac2258d1':
    raise ValueError('Unexpected NYC Parks snapshot')
def rows(name):
    path,=[p for p in z.namelist() if name in p and p.endswith('.csv')]
    return list(csv.DictReader(io.StringIO(z.read(path).decode('utf-8-sig'))))
projects=[]
with zipfile.ZipFile(archive) as z:
    source=rows('nyc_parks_capital')
    for item in rows('comparativa'):
        key=item['trackerid']
        raw,=[r for r in source if r['trackerid']==key]
        report,=rows(key+'/avance')
        phases=rows(key+'/cronograma')
        assert raw['title']==item['title']==report['titulo']
        assert raw['currentphase']==report['fase_actual']=='construction'
        assert raw['lastupdated'][:10]==item['lastupdated']==report['ultima_actualizacion_informada']
        assert [p['fase'] for p in phases]==['design','procurement','construction']
        data=[]
        for p,label in zip(phases,['diseno','procuracion','construccion']):
            field=p['fase']+'percentcomplete'
            assert raw[field]==item[field]==report['porcentaje_'+label]==p['porcentaje_completado']
            assert key==p['proyecto_id']==report['proyecto_id']
            dates=[]
            for d,column in zip(['inicio','fin_previsto','fin_ajustado','fin_real'],['inicio','fin_prevista','fin_ajustada','fin_real']):
                date=raw[p['campos_origen_'+d]][:10]
                assert date==p['fecha_'+column]
                dates.append(date)
            data.append([float(raw[field]),*dates])
        projects.append(dict(id=key,name=raw['title'],area=raw['borough'],funding=int(raw['totalfunding'].strip('$').replace(',','')),updated=raw['lastupdated'][:10],phases=data))
assert [p['id'] for p in projects]==['9966','9368','9661','10454']
Path(__file__).with_name('parks.json').write_text(json.dumps(projects,indent=2)+'\n',encoding='utf8')
print(len(source),'source rows, 12 phases verified')

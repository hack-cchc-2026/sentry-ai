"""Compile only the approved subset of a pinned synthetic corpus."""
import csv, io, hashlib, json, sys, zipfile
from pathlib import Path
import ezdxf
from ezdxf.addons.drawing import Frontend, RenderContext, svg, layout

archive=Path(sys.argv[1])
assert hashlib.sha256(archive.read_bytes()).hexdigest()=='44a66f079bdb81ed94c1943346d0bf2ab5a24ca8c17117d480c67f15e9162103'
z=zipfile.ZipFile(archive)
def rows(name):
    path,=[x for x in z.namelist() if x.endswith('/'+name+'.csv')]
    return list(csv.DictReader(io.StringIO(z.read(path).decode('utf-8-sig'))))
out=Path(sys.argv[2])/'api/_lib'
out.mkdir(parents=True,exist_ok=True)
plans={r['revision_id']:r for r in rows('plan_revisions')}
cases={r['copy_id']:r for r in rows('qr_resolution_cases')}
copies={}
for r in rows('qr_labels'):
    p=plans[r['revision_id']]
    site,plan=p['project_id'],p['plan_code']
    current,=[v for v in plans.values() if v['project_id']==site and v['plan_code']==plan and v['is_current_approved']=='true']
    state='revoked' if r['revoked']=='true' else 'current_approved' if p==current else 'obsolete'
    key=r['copy_id']
    assert cases[key]['expected_result']==state and int(cases[key]['expected_http'])==(410 if state=='revoked' else 200)
    assert cases[key]['expected_current_approved_revision']==current['revision'] or state=='revoked'
    copies[key]=dict(site=site,plan=plan,title=p['title'],rev=p['revision'],current=current['revision'],state=state,approved=current['approved_on'],effective=current['effective_from'],by=current['approved_by'],drawing=p['revision_id'],latest=current['revision_id'],fingerprint=hashlib.sha256(r['payload'].encode()).hexdigest())
assert len(copies)==len(cases)==134
for ident,p in plans.items():
    raw=z.read('qr-obra-corpus/'+p['dxf_file'])
    assert hashlib.sha256(raw).hexdigest()==p['dxf_sha256']
    doc=ezdxf.read(io.StringIO(raw.decode().replace('\r\n','\n')))
    assert len(doc.modelspace())>0
    backend=svg.SVGBackend()
    Frontend(RenderContext(doc),backend).draw_layout(doc.modelspace())
    (out/(ident+'.svg')).write_text(backend.get_string(layout.Page(0,0)),encoding='utf8')
def take(name,keys):
    return [[r[k] for k in keys.split()] for r in rows(name)]
data=dict(copies=copies,stations=take('noise_monitoring_stations','station_name latitude longitude'),
          tasks=take('schedule_activities','project_id activity_name progress_date planned_pct_at_data_date observed_pct_at_data_date'),
          sound=take('readings','project_id device_id timestamp_utc laeq_1min_db_a data_quality'))
(out/'corpus.json').write_text(json.dumps(data),encoding='utf8')
print(len(plans),len(copies),len(data['sound']),len(data['stations']))

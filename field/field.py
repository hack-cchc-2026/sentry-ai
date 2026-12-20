"""Local synthetic site, fixed server-side memberships. No network identity claims."""
import hashlib
import io
import json
import math
import re
import sqlite3


import core_link
import wall

# (tenant, site, role, responsible manager), never derived from a URL
MEMBERS = {
    'ana': ('a','norte','inspector','luz'),
    'luz': ('a','norte','manager','luz'),
    'leo': ('a','sur','manager','leo'),
    'sol': ('b','norte','manager','sol')
}
REV = re.compile(r'R[1-9][0-9]{0,3}')

def require(ok, message='Sin permiso'):
    if not ok:
        raise ValueError(message)

def export_info(text):
    require(isinstance(text,str) and 0<len(text)<=100000 and text.isascii(), 'DXF inválido')
    try:
        import ezdxf
        doc = ezdxf.read(io.StringIO(text))
        lines = list(doc.modelspace())
        require(doc.units in (4,6) and lines and len(lines)<=500)
        segments=[]
        for entity in lines:
            require(entity.dxftype()=='LINE')
            for point in (entity.dxf.start, entity.dxf.end):
                require(point.z==0 and all(math.isfinite(v) and abs(v)<=1e9 for v in point))
            a,b=entity.dxf.start,entity.dxf.end
            require(math.hypot(a.x-b.x,a.y-b.y)>=1e-6)
            segments.append([a.x,a.y,b.x,b.y])
    except Exception as error:
        raise ValueError('Se requiere DXF 2D de líneas en mm o m') from error
    return dict(unit={4:'mm',6:'m'}[doc.units], lines=len(lines),segments=segments,
                sha256=hashlib.sha256(text.encode()).hexdigest())

def init(db):
    core_link.bootstrap(db)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS sites(
      tenant TEXT, site TEXT, state TEXT NOT NULL, PRIMARY KEY(tenant,site));
    CREATE TABLE IF NOT EXISTS drawings(
      tenant TEXT,site TEXT,plan TEXT,revision TEXT,sha TEXT NOT NULL,original TEXT NOT NULL,
      PRIMARY KEY(tenant,site,plan,revision));
    CREATE TABLE IF NOT EXISTS history(
      tenant TEXT, site TEXT, actor TEXT, action TEXT, item TEXT,
      recorded TEXT DEFAULT CURRENT_TIMESTAMP);
    """)
    for tenant,site,_,_ in MEMBERS.values():
        db.execute('INSERT OR IGNORE INTO sites VALUES(?,?,?)',
                   (tenant,site,json.dumps(dict(alerts=[],findings=[],plans={}))))
    db.commit()

def apply(db, actor, action, data):
    require(actor in MEMBERS)
    tenant,site,role,manager = MEMBERS[actor]
    scope = (tenant,site)
    core_link.configure(db)
    with db:
        db.execute('BEGIN' if action in ('read','wall') else 'BEGIN IMMEDIATE')
        s=core_link.current_state(db,actor,scope)
        alerts, findings = s['alerts'], s['findings']
        status = ''
        focus=None
        def pause(key,used,reason,element=None):
            nonlocal focus
            focus=key
            if not any(a['id']==key for a in alerts):
                alerts.append(dict(id=key,manager=manager,ack=False,used=used,
                    created_utc=db.execute('SELECT CURRENT_TIMESTAMP').fetchone()[0],
                    approved=s['current'],reason=reason,element=element,review=None))

        opened=None
        duplicate_ack=False
        archived=s['archived']
        item = data.get('id','')
        wall_result=None
        if action in ('wall','wall_review'):
            require(set(data)<=set(('action','case','revision')),'Solo se admite el caso de prueba')
            wall_result=wall.sample(scope,s['current'],data.get('case'))
            if action=='wall_review':
                require(data.get('revision')==s['current'] and wall_result['review'],
                        'No hay medición vigente que respalde el aviso')
                item=f"EL-01/{s['current']}/M-01/{wall_result['source']}"
                pause(item,s['current'],wall_result['reason'],'Muro M-01 · Prueba sintética')
                alert=next(a for a in alerts if a['id']==item)
                alert.setdefault('wall',wall_result)
                if alert['review']:
                    focus=None
                    status='Esta muestra ya fue revisada.'
        elif action=='open':
            rev = data.get('revision')
            require(isinstance(rev,str) and REV.fullmatch(rev),'Revisión desconocida')
            item = rev
            if rev==s['current']:
                status='Plano vigente'
                opened=rev
            elif rev in archived:
                status='Plano obsoleto · requiere revisión antes de continuar'
                item = f'EL-01/{rev}/{s["current"]}'
                pause(item,rev,'Plano obsoleto: la revisión abierta ya fue sustituida.')
            elif rev in s['plans'] and role=='manager':
                status='Propuesta sin aprobar · no usar para ejecutar'
                opened=rev
            else:
                status='Revisión desconocida · requiere revisión antes de continuar'
        elif action=='discrepancy':
            require(actor==manager)
            found=next((f for f in findings if f['id']==item),None)
            require(found and found['revision']==data.get('revision')==s['current'])
            reason=data.get('reason')
            require(isinstance(reason,str) and 4<=len(reason.strip())<=240,'Indica la discrepancia revisada')
            key=f"EL-01/{s['current']}/hallazgo-{item}"
            prior=next((a for a in alerts if a['id']==key),None)
            require(not prior or prior['reason']==reason.strip(),'Discrepancia ya registrada')
            pause(key,s['current'],reason.strip(),'Canalización · Hallazgo '+item)
            item=key
        elif action=='resolve':
            require(actor==manager)
            require(data.get('revision')==s['current'],'Revisión desactualizada. Verifica el plano vigente.')
            alert=next((a for a in alerts if a['id']==item and a['manager']==actor),None)
            require(alert and alert['approved']==s['current'] and not alert['review'])
            note=data.get('note')
            require(alert['ack'] and isinstance(note,str) and 4<=len(note.strip())<=300,
                    'Registra acuse y motivo de la revisión')
            alert['review']=dict(actor=actor,note=note.strip(),utc=db.execute('SELECT CURRENT_TIMESTAMP').fetchone()[0])
            status='Revisión registrada. Solo se habilita la confirmación en la aplicación.'
        elif action=='confirm':
            require(actor==manager)
            require(data.get('revision')==s['current'],'Revisión desactualizada. Verifica el plano vigente.')
            require(not any(a['approved']==s['current'] and not a['review'] for a in alerts),
                    'Pausa: requiere revisión')
            item=s['current']
            status='Plano confirmado en la aplicación. No autoriza trabajos.'
        elif action=='ack':
            require(actor==manager)
            alert=next((a for a in alerts if a['id']==item and a['manager']==actor),None)
            require(alert and alert['approved']==s['current'])
            if not alert['ack']:
                alert['ack']=True
                alert['ack_utc']=db.execute('SELECT CURRENT_TIMESTAMP').fetchone()[0]
            else:
                duplicate_ack=True
        elif action=='finding':
            phase=data.get('phase')
            require(phase in ['Antes','Durante'],'Etapa inválida')
            item=str(len(findings)+1)
            findings.append(dict(id=item,manager=manager,phase=phase,revision=s['current'],
                description='Canalización del pasillo · evidencia insuficiente',state='Hallazgo'))
        elif action in ('request','correct','review'):
            found=next((f for f in findings if f['id']==item),None)
            require(found)
            prior,after,allowed={
              'request':(('Hallazgo','En reinspección'),'Corrección solicitada','manager'),
              'correct':(('Corrección solicitada',),'Corrección registrada','inspector'),
              'review':(('Corrección registrada',),'En reinspección','manager')
            }[action]
            require(role==allowed and found['state'] in prior)
            if action=='correct':
                note=data.get('note')
                require(isinstance(note,str) and 0<len(note.strip())<=300,'Describe la corrección')
                found['note']=note
            found['state']=after
        elif action=='register':
            require(role=='manager')
            item=data.get('revision')
            require(isinstance(item,str) and REV.fullmatch(item) and int(item[1:])>int(s['current'][1:])
                    and item not in archived and item not in s['plans'],'Revisión inválida o duplicada')
            origin=data.get('origin')
            require(isinstance(origin,str) and 0<len(origin.strip())<=80,'Falta origen')
            info=export_info(data.get('text'))
            previous=data.get('previous',s['current'])
            require(previous==s['current'],'Cambió la revisión vigente')
            drawing=data['text']
            scale=data.get('scale','Sin verificar')
            require(scale in ('1:1 declarada','Sin verificar'),'Escala inválida')
            db.execute('INSERT INTO drawings VALUES(?,?,?,?,?,?)',
                (*scope,'EL-01',item,info['sha256'],drawing))
            s['plans'][item]=dict(info,id='EL-01',zone='Pasillo',origin=origin,
                previous=previous,scale=scale,state='Pendiente de aprobación')
            opened=item
            status='Propuesta sin aprobar · no usar para ejecutar'
        elif action=='publish':
            require(actor==manager)
            item=data.get('revision')
            require(isinstance(item,str) and REV.fullmatch(item),'Revisión inválida')
            target=s['plans'].get(item)
            require(target and target.get('previous')==s['current']==data.get('previous')
                    and target['state']=='Pendiente de aprobación','Propuesta desactualizada')
            require(data.get('confirmed') is True and data.get('sha256')==target['sha256'],
                    'Se requiere confirmación del encargado para este archivo')
            old=s['current']
            core_link.publish(db,scope,old,item)
            archived.append(old)
            s['current']=item
            pause(f'EL-01/{old}/{item}',old,'Plano obsoleto: se publicó una nueva revisión.')
            focus=None
            if old in s['plans']:
                s['plans'][old]['state']='Plano obsoleto'
            target.update(state='Plano vigente',approved_by=actor)
            for other in s['plans'].values():
                if other['state']=='Pendiente de aprobación' and other.get('previous')!=item:
                    other['state']='Requiere nueva comparación'
            status='Plano vigente · '+item
            opened=item
        else:
            require(action=='read')
            if data.get('watch') is True and data.get('known')!=s['current']:
                opened=s['current']
        if action not in ('read','wall') and not duplicate_ack:
            stored={key:s[key] for key in ('alerts','findings','plans')}
            db.execute('UPDATE sites SET state=? WHERE tenant=? AND site=?',(json.dumps(stored),*scope))
            db.execute('INSERT INTO history(tenant,site,actor,action,item) VALUES(?,?,?,?,?)',
                       (*scope,actor,action,item))
        public={r:{k:v for k,v in p.items() if k!='segments'}
                for r,p in s['plans'].items() if actor==manager or r==s['current']}
        view=None
        if opened and opened in public and 'segments' in s['plans'][opened]:
            view=dict(s['plans'][opened],revision=opened)
        pauses=[a for a in alerts if a['approved']==s['current'] and not a['review']]
        baseline=db.execute('''SELECT 1 FROM progress_baselines WHERE tenant=? AND project=?
            AND plan=? AND revision=? LIMIT 1''',(*core_link.SCOPES[scope],s['current'])).fetchone()
        coverage=('Línea base registrada. Sin evidencia validada vinculada a esta revisión de plano.'
                  if baseline else 'Sin línea base ni evidencia validada. Avance no calculable.')
        return dict(s,wall=wall_result,coverage=coverage,plans=public,view=view,focus=focus,pauses=pauses,alerts=alerts if actor==manager else [],site=site,role=role,status=status,manager=manager)

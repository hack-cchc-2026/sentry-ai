"""Server-owned fixture sessions. Deliberately no public identity or credential endpoint."""
from datetime import date
import json
import math
import uuid

import core_link
from field import MEMBERS, require
from assistant_local import retrieve


def initialize(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS installations(
        id TEXT PRIMARY KEY, actor TEXT NOT NULL, tenant TEXT NOT NULL, site TEXT NOT NULL,
        generation INTEGER NOT NULL DEFAULT 1, revoked INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE IF NOT EXISTS device_history(
        id TEXT, actor TEXT, event TEXT, generation INTEGER, utc TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS project_design(
        tenant TEXT, site TEXT, version INTEGER, revision TEXT, parcel TEXT, scene TEXT,
        actor TEXT, utc TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(tenant,site,version));
    CREATE TABLE IF NOT EXISTS messages(
        id INTEGER PRIMARY KEY, tenant TEXT, site TEXT, channel TEXT, author TEXT, body TEXT,
        parent INTEGER, citation TEXT, utc TEXT DEFAULT CURRENT_TIMESTAMP);
    """)


def enroll(db, actor):
    require(actor in MEMBERS)
    scope=MEMBERS[actor][:2]
    core_link.current_state(db,actor,scope)
    device=uuid.uuid4().hex
    with db:
        db.execute('INSERT INTO installations(id,actor,tenant,site) VALUES(?,?,?,?)',(device,actor,*scope))
        db.execute("INSERT INTO device_history(id,actor,event,generation) VALUES(?,?,'enroll',1)",(device,actor))
    return device,1


def authorize(db, session, actor):
    require(actor in MEMBERS)
    device,generation=session
    scope=MEMBERS[actor][:2]
    require(db.execute('''SELECT 1 FROM installations WHERE id=? AND generation=? AND actor=?
                        AND tenant=? AND site=? AND revoked=0''',(device,generation,actor,*scope)).fetchone())
    return core_link.current_state(db,actor,scope)


def transition(db, session, actor, event):
    require(event in ('renew','revoke'))
    device,generation=session
    with db:
        db.execute('BEGIN IMMEDIATE')
        authorize(db,session,actor)
        db.execute('UPDATE installations SET generation=generation+1,revoked=? WHERE id=?',
                   (event=='revoke',device))
        db.execute('INSERT INTO device_history(id,actor,event,generation) VALUES(?,?,?,?)',
                   (device,actor,event,generation+1))
    return device,generation+1


def label(value, limit):
    require(isinstance(value,str) and 0<len(value.strip())<=limit)
    return value.strip()


def validate_scene(scene):
    require(isinstance(scene,dict) and set(scene)=={'variants','names','northDeg','site','schema','units'})
    require(scene['schema']=='sentry-scene-1' and scene['units']=='m')
    require(isinstance(scene['site'],str) and len(scene['site'])<=80)
    def number(value,lo,hi):
        require(type(value) in (int,float) and lo<=value<=hi and math.isfinite(value))
    if scene['northDeg'] is not None:
        number(scene['northDeg'],0,359.99)
    for section in ('variants','names'):
        require(isinstance(scene[section],dict) and set(scene[section])=={'A','B'})
    for key,objects in scene['variants'].items():
        label(scene['names'][key],45)
        require(isinstance(objects,list) and len(objects)<=150)
        for obj in objects:
            require(isinstance(obj,dict) and set(obj)=={'label','kind','x','y','z','width','length','height','angle'})
            require(obj['kind'] in ('building','tree','roof','barrier','neighbor','pool'))
            label(obj['label'],60)
            for axis in ('x','y'):
                number(obj[axis],-10000,10000)
            number(obj['z'],-500,10000)
            for axis in ('length','width','height'):
                number(obj[axis],.01,1000)
            number(obj['angle'],0,359.99)


def design(db,actor,data):
    tenant,site,role,_=MEMBERS[actor]
    scope=tenant,site
    with db:
        db.execute('BEGIN IMMEDIATE' if data['action']!='design' else 'BEGIN')
        current=core_link.current_state(db,actor,scope)['current']
        row=db.execute('''SELECT version,revision,parcel,scene FROM project_design
                       WHERE tenant=? AND site=? ORDER BY version DESC LIMIT 1''',scope).fetchone()
        version,revision,parcel,scene=row or (0,current,'null','null')
        if data['action']!='design':
            require(role=='manager' and type(data.get('version')) is int and data['version']==version
                    and data.get('revision')==current,'Proyecto desactualizado. Vuelve a consultar.')
            if data['action']=='parcel':
                item=data.get('parcel')
                require(isinstance(item,dict) and set(item)=={'rol','folio','date','ref','source'})
                for value in item.values():
                    label(value,150)
                date.fromisoformat(item['date'])
                require(item['source'] in ('fictional','transcribed'))
                parcel,scene,revision=json.dumps(item),'null',current
            else:
                require(revision==current and parcel!='null','Actualiza el predio para esta revisión.')
                validate_scene(data.get('scene'))
                scene=json.dumps(data['scene'])
            version+=1
            db.execute('''INSERT INTO project_design(tenant,site,version,revision,parcel,scene,actor)
                        VALUES(?,?,?,?,?,?,?)''',(*scope,version,revision,parcel,scene,actor))
        return dict(project=site,version=version,revision=revision,current=current,
                    parcel=json.loads(parcel),scene=json.loads(scene),editable=role=='manager')


CHANNELS={'luz':('general','planos','ruido'),'ana':('general','planos'),
          'leo':('general',),'sol':('general',)}


def chat(db,actor,data):
    scope=MEMBERS[actor][:2]
    channel=data.get('channel')
    require(channel in CHANNELS.get(actor,()))
    params=(*scope,channel)
    with db:
        db.execute('BEGIN IMMEDIATE' if data['action']=='post' else 'BEGIN')
        core_link.current_state(db,actor,scope)
        if data['action']=='post':
            body=label(data.get('body'),600)
            parent=data.get('parent')
            if parent is not None:
                require(type(parent) is int and db.execute('''SELECT 1 FROM messages
                    WHERE tenant=? AND site=? AND channel=? AND id=? AND parent IS NULL''',(*params,parent)).fetchone())
            def add(author,text,source=None):
                db.execute('''INSERT INTO messages(tenant,site,channel,author,body,parent,citation)
                            VALUES(?,?,?,?,?,?,?)''',(*params,author,text,parent,source))
            add(actor,body)
            if body.lower().startswith('@sentry '):
                matches=retrieve(db,actor,body[8:],plan_only=True) if channel=='planos' else []
                # Channel grants cover plan references only, never site findings.
                doc=next((m for m in matches if m['reference'].startswith(('EL-01','Guía de revisión'))),None)
                add('SENTRY',doc['text'] if doc else 'Sin referencia disponible en este canal.',
                    doc['reference'] if doc else None)
        rows=db.execute('''SELECT id,author,body,parent,citation,utc FROM messages
                         WHERE tenant=? AND site=? AND channel=? ORDER BY id DESC LIMIT 200''',params)
        return dict(channels=CHANNELS[actor],messages=[dict(id=i,author=a,text=b,parent=p,citation=c,stamp=t)
                     for i,a,b,p,c,t in reversed(rows.fetchall())])

"""SENTRY v2. Isolated pilot workbooks. The browser never names a tenant or actor."""
import hashlib
import json
import re
import secrets
import sqlite3
import time

import field
import workspace
import materials
import budget
import membership
from shape import validate

TTL = 8*3600
SHARE = 3600
class Denied(Exception): pass
class Stale(Exception): pass


def allow(ok):
    if not ok:
        raise Denied()


def digest(raw):
    return hashlib.sha256(raw.encode('ascii')).hexdigest()


def token():
    return secrets.token_urlsafe(32)


def init(db):
    field.init(db)
    workspace.initialize(db)
    materials.init_materials(db)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS sessions (
        device TEXT PRIMARY KEY, generation INTEGER, actor TEXT, access TEXT,
        ticket TEXT UNIQUE, expires INTEGER, room TEXT, parent TEXT, created INTEGER);
    CREATE TABLE IF NOT EXISTS channel (
        tenant TEXT, site TEXT, owner TEXT, room TEXT UNIQUE, expires INTEGER,
        version INTEGER, scene TEXT, updated INTEGER, PRIMARY KEY(tenant,site));
    CREATE TABLE IF NOT EXISTS joins (
        room TEXT, proof TEXT, digits TEXT, expires INTEGER, decision TEXT,
        PRIMARY KEY(room,proof), UNIQUE(room,digits));
    CREATE TABLE IF NOT EXISTS drafts (
        tenant TEXT, site TEXT, scene TEXT, author TEXT, updated INTEGER, PRIMARY KEY(tenant,site));
    CREATE TABLE IF NOT EXISTS captures (
        tenant TEXT, site TEXT, seq INTEGER PRIMARY KEY, author TEXT,
        stamp TEXT DEFAULT CURRENT_TIMESTAMP, activity TEXT, total REAL, done REAL, unit TEXT, ref TEXT);
    """)
    db.commit()


def enroll(db, actor, access, now, room=None, parent=None):
    device,generation = workspace.enroll(db,actor)
    ticket = token()
    until = now + (SHARE if access=='viewer' else TTL)
    with db:
        db.execute('INSERT INTO sessions VALUES(?,?,?,?,?,?,?,?,?)',
                   (device,generation,actor,access,digest(ticket),until,room,parent,now))
    return ticket


def identity(db,ticket,now):
    allow(isinstance(ticket,str) and re.fullmatch('[A-Za-z0-9_-]{43}',ticket))
    s = db.execute('SELECT device,generation,actor,access,room,expires FROM sessions WHERE ticket=? AND expires>?',
                   (digest(ticket),now)).fetchone()
    allow(s)
    try:
        workspace.authorize(db,s[:2],s[2])
    except ValueError:
        raise Denied()
    membership.check_session(db,s[0],s[2],s[3],now)
    return s


def room_for(db,scope,now):
    return db.execute('''SELECT owner,room,expires,version,scene,updated FROM channel
        WHERE tenant=? AND site=? AND expires>?''',(*scope,now)).fetchone()


def stop(db,room):
    with db:
        db.execute("UPDATE sessions SET expires=0 WHERE access='viewer' AND room=?",(room,))
        db.execute('DELETE FROM joins WHERE room=?',(room,))
        db.execute('DELETE FROM channel WHERE room=?',(room,))


def offer(db,body,now,claim):
    room,proof=body['room'],body['proof']
    if len(room)==12:
        matches=db.execute('SELECT room FROM channel WHERE substr(room,1,12)=? AND expires>?',(room,now)).fetchall()
        allow(len(matches)==1)
        room=matches[0][0]
    allow(isinstance(room,str) and isinstance(proof,str) and re.fullmatch('[0-9a-f]{64}',proof))
    share=db.execute('SELECT tenant,site,owner FROM channel WHERE room=? AND expires>?',(room,now)).fetchone()
    allow(share)
    company,site,owner=share
    actor=db.execute("SELECT actor FROM sessions WHERE device=? AND expires>? AND access='manager'",(owner,now)).fetchone()
    allow(actor and field.MEMBERS[actor[0]][:2]==(company,site))
    fingerprint=digest(proof)
    row=db.execute('SELECT digits,decision FROM joins WHERE room=? AND proof=? AND expires>?',
                   (room,fingerprint,now)).fetchone()
    if not claim:
        if row:return {'digits':row[0]},None,False
        with db:
            db.execute('DELETE FROM joins WHERE expires<=?',(now,))
            allow(db.execute('SELECT COUNT(*) FROM joins WHERE room=?',(room,)).fetchone()[0]<6)
            digits=f'{secrets.randbelow(1000000):06d}'
            db.execute('INSERT INTO joins VALUES(?,?,?,?,NULL)',(room,fingerprint,digits,now+180))
        return {'digits':digits},None,True
    allow(row)
    if not row[1]:
        return {'waiting':True},None,False
    access=row[1]
    account=actor[0]
    if access=='inspector':
        account=next((a for a,m in field.MEMBERS.items() if m[:3]==(company,site,'inspector')),None)
        allow(account)
    with db:
        db.execute('DELETE FROM joins WHERE room=? AND proof=?',(room,fingerprint))
    session=enroll(db,account,access,now,room,owner)
    return {'linked':True},session,True


FIELDS={
    'grantMember':('device',),'revokeMember':('id',),
    'registerKeyBegin':(), 'registerKeyFinish':('credential',),
    'loginKeyBegin':(), 'loginKeyFinish':('credential',),
    'session':(), 'bootstrap':(), 'renew':(), 'logout':(), 'devices':(), 'revoke':('device',),
    'join':('room','proof'), 'claim':('room','proof'), 'approveView':('digits','room'),
    'approveInspection':('digits','room'), 'approveOwn':('digits','room'),
    'start':(), 'stop':('room',), 'sync':('room','version','scene'),
    'board':(), 'read':(), 'open':('revision',), 'ack':('id',),'resolve':('id','note','revision'),
    'register':('revision','previous','origin','text'), 'publish':('revision','previous','sha256','confirmed'),
    'finding':('phase',),'correct':('id','note'),'request':('id',),'review':('id',),
    'lot':('event','lot','request','data'), 'events':('lot',),
    'post':('body','channel'), 'history_channel':('channel',),
    'capture':('activity','total','done','unit','ref'),
    'requests':(), 'estimate':('input',), 'save':('id','input')
}
INSPECT={'board','read','open','finding','correct','post','history_channel','capture','events','lot'}
COMMON={'session','renew','logout','registerKeyBegin','registerKeyFinish'}


def operate(db,body,ticket='',*,bootstrap=False,activation=None,browser=None,now=None):
    now=int(time.time()) if now is None else now
    act=body.get('action')
    allow(type(act) is str and act in FIELDS and set(body)=={'action',*FIELDS[act]})
    # This additive table also applies to the first v2 snapshots.
    db.execute('CREATE TABLE IF NOT EXISTS activations (fingerprint TEXT PRIMARY KEY, device TEXT, revoked INTEGER)')
    membership.setup(db)
    if act in ('loginKeyBegin','loginKeyFinish'):
        return membership.ceremony(db,act,body,now,browser=browser)
    if act=='bootstrap':
        allow(bootstrap)
        if activation:
            prior=db.execute('SELECT device,revoked FROM activations WHERE fingerprint=?',(activation,)).fetchone()
            if prior:
                allow(not prior[1])
                old=db.execute("SELECT generation,expires FROM sessions WHERE device=?",(prior[0],)).fetchone()
                if old and old[1]>now:
                    workspace.transition(db,(prior[0],old[0]),'luz','revoke')
                    with db:
                        db.execute('UPDATE sessions SET ticket=NULL,expires=0 WHERE device=?',(prior[0],))
                    owned=db.execute('SELECT room FROM channel WHERE owner=?',(prior[0],)).fetchone()
                    if owned:stop(db,owned[0])
        key=enroll(db,'luz','manager',now)
        if activation:
            with db:
                db.execute('INSERT OR REPLACE INTO activations VALUES(?,?,0)',(activation,identity(db,key,now)[0]))
        return {'linked':True},key,True
    if act in ('join','claim'):
        allow(isinstance(body['room'],str) and re.fullmatch('[a-zA-Z0-9_-]{24}|[0-9A-F]{12}',body['room']))
        return offer(db,body,now,act=='claim')
    me=identity(db,ticket,now)
    dev,gen,actor,access,attached,until=me
    scope=field.MEMBERS[actor][:2]
    room=room_for(db,scope,now)
    manager=access=='manager' and field.MEMBERS[actor][2]=='manager'
    if access=='viewer':
        allow(room and room[1]==attached and act in ('session','logout'))
    allow(manager or act in COMMON or access=='inspector' and act in INSPECT)
    operator=membership.root(db,dev,manager)
    if act=='grantMember':
        allow(operator)
        return membership.grant(db,dev,body['device'],scope,now)
    if act=='revokeMember':
        allow(operator)
        return membership.revoke(db,dev,body['id'],scope,now)
    if act in ('registerKeyBegin','registerKeyFinish'):
        return membership.ceremony(db,act,body,now,device=dev)
    if act=='session':
        result=dict(access=access,device=dev,until=until,site=scope[1],generation=gen)
        if access!='viewer':
            result.update(operator=operator,company=scope[0],membership=membership.describe(db,dev,scope,now))
        if manager:
            draft=db.execute('SELECT scene,updated FROM drafts WHERE tenant=? AND site=?',scope).fetchone()
            if draft:result.update(draft=json.loads(draft[0]),saved=draft[1])
        if room:
            owner,ref,expiry,version,scene,updated=room
            result.update(room=ref,owner=owner==dev,expires=expiry,revision=version,
                          scene=json.loads(scene) if scene else None,updated=updated)
            if owner==dev:
                result['pending']=[r[0] for r in db.execute(
                    'SELECT digits FROM joins WHERE room=? AND expires>? AND decision IS NULL',(ref,now))]
                result['connections']=db.execute(
                    'SELECT count(*) FROM sessions WHERE room=? AND expires>?',(ref,now)).fetchone()[0]
        return result,None,False
    if act=='devices':
        members=membership.list_accounts(db,scope,now) if operator else []
        rows=db.execute('SELECT device,actor,access,created,expires,parent FROM sessions WHERE expires>?',(now,))
        devices=[dict(id=d,access=r,created=c,expires=e,
                      eligible=bool(operator and p==dev and r!='viewer' and not membership.account(db,d)))
                 for d,a,r,c,e,p in rows if field.MEMBERS[a][:2]==scope and d!=dev]
        return dict(devices=devices,members=members),None,False
    if act in ('logout','revoke','renew'):
        target=dev if act!='revoke' else body['device']
        row=db.execute('SELECT actor,generation FROM sessions WHERE device=? AND expires>?',(target,now)).fetchone()
        allow(row and field.MEMBERS[row[0]][:2]==scope and (target==dev or manager))
        if act=='revoke':
            allow(target!=dev)
            # Linked client sessions cannot remove the enrolling workstation.
            allow(not membership.root(db,target,True) or operator)
            binding=membership.account(db,target)
            if binding:
                allow(operator)
                return membership.revoke(db,dev,binding[0],scope,now)
        renew=act=='renew'
        _,generation=workspace.transition(db,(target,row[1]),row[0],'renew' if renew else 'revoke')
        new=token() if renew else ''
        member=membership.describe(db,dev,scope,now) if renew else None
        expiry=min(now+TTL,member['expires']) if member else now+TTL
        with db:
            db.execute('UPDATE sessions SET ticket=?,generation=?,expires=? WHERE device=?',
                       (digest(new) if new else None,generation,expiry if renew else 0,target))
        if act=='revoke':
            with db:
                db.execute('UPDATE activations SET revoked=1 WHERE device=?',(target,))
        if not renew and room and room[0]==target:
            stop(db,room[1])
        return {'ok':True},new if target==dev else None,True
    if act=='start':
        if room and room[0]!=dev:
            raise Stale()
        if room:return {'room':room[1]},None,False
        ref=secrets.token_hex(6).upper()+secrets.token_urlsafe(9)
        with db:
            db.execute('INSERT OR REPLACE INTO channel VALUES(?,?,?,?,?,0,NULL,?)',
                       (*scope,dev,ref,min(now+SHARE,until),now))
        return {'room':ref},None,True
    if act in ('stop','sync','approveView','approveOwn','approveInspection'):
        allow(room and room[0]==dev and room[1]==body['room'])
        if act=='stop':
            stop(db,room[1])
            return {'ok':True},None,True
        if act.startswith('approve'):
            choice={'approveView':'viewer','approveOwn':'manager','approveInspection':'inspector'}[act]
            with db:
                changed=db.execute('''UPDATE joins SET decision=? WHERE room=? AND digits=?
                  AND expires>? AND decision IS NULL''',(choice,room[1],body['digits'],now)).rowcount
                allow(changed==1)
            return {'ok':True},None,True
        if type(body['version']) is not int or body['version']!=room[3]:
            raise Stale()
        shape=None if body['scene'] is None else json.dumps(validate(body['scene']),allow_nan=False)
        with db:
            if shape:
                db.execute('INSERT OR REPLACE INTO drafts VALUES(?,?,?,?,?)',(*scope,shape,actor,now))
            db.execute('UPDATE channel SET version=version+1,scene=?,updated=? WHERE room=?',(shape,now,room[1]))
        return {'revision':room[3]+1},None,True
    if act=='board':
        drawing=field.apply(db,actor,'read',{})
        # Only return geometry for revisions already visible under the field policy.
        site=field.core_link.current_state(db,actor,scope)
        for revision,plan in drawing['plans'].items():
            plan['segments']=site['plans'][revision]['segments']
        lots=[]
        for lot,raw in db.execute('SELECT lot,payload FROM warehouse WHERE tenant=? AND site=? ORDER BY rowid DESC LIMIT 60',scope):
            stock=json.loads(raw)
            lots.append(dict(lot=lot,**stock))
        progress=[dict(id=i,activity=a,total=t,done=d,unit=u,ref=r,stamp=s) for i,a,t,d,u,r,s in db.execute(
            'SELECT seq,activity,total,done,unit,ref,stamp FROM captures WHERE tenant=? AND site=? ORDER BY seq DESC LIMIT 40',scope)]
        estimates=budget.handle(db,actor,'requests',{}) if manager else []
        return dict(plan=drawing,lots=lots,progress=progress,estimates=estimates,chat=workspace.chat(db,actor,dict(action='history_channel',channel='general'))),None,False
    if act=='capture':
        activity=workspace.label(body['activity'],80)
        unit=body['unit']
        field.require(unit in ('m²','m³','m','ud'))
        total,done=body['total'],body['done']
        field.require(all(type(n) in (int,float) for n in [total,done]) and 0<total<=1e8 and 0<=done<=total)
        with db:
            db.execute('INSERT INTO captures(tenant,site,author,activity,total,done,unit,ref) VALUES(?,?,?,?,?,?,?,?)',
                       (*scope,actor,activity,total,done,unit,budget.code(body['ref'])))
        return {'ok':True},None,True
    if act=='lot':
        allow(type(body['data']) is dict and not set(body['data']).intersection({'actor','event','tenant','request','lot'}))
        allow((body['event'] in ('receive','inspect','install'))==(access=='inspector'))
        materials.record(db,actor,body['lot'],body['event'],body['request'],**body['data'])
        return materials.dossier(db,actor,body['lot']),None,True
    if act=='events':return materials.dossier(db,actor,body['lot']),None,False
    if act in ('history_channel','post'):return workspace.chat(db,actor,body),None,act=='post'
    if act=='requests':return {'requests':budget.handle(db,actor,act,body)},None,False
    if act in ('estimate','save'):return budget.handle(db,actor,act,body),None,act=='save'
    return field.apply(db,actor,act,body),None,act!='read'

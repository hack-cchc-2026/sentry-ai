"""Post-pitch lot pilot. Trusted fixture actors only, no public route."""
import json
import core_link
from field import MEMBERS, require
from budget import code, number, init_budget
from workspace import label

# Approved synthetic specification for this fixture only.
SPEC = {('a','norte','panel'):('PANEL-R2','ud')}


def init_materials(db):
    init_budget(db)
    db.execute("""CREATE TABLE IF NOT EXISTS lot_events(
        tenant TEXT, site TEXT, lot TEXT, request TEXT, actor TEXT, event TEXT,
        details TEXT, balance INTEGER, available INTEGER, utc TEXT DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY(tenant,site,request),
        FOREIGN KEY(tenant,site,lot) REFERENCES warehouse(tenant,site,lot))""")


def record(db,actor,lot,event,request,**data):
    require(actor in MEMBERS)
    tenant,site,role,_=MEMBERS[actor]
    key=tenant,site,code(lot)
    code(request)
    require(event in ('receive','inspect','release','correct','install','hold','ack'))
    require(role==('manager' if event in ('release','correct','hold','ack') else 'inspector'))
    details=json.dumps(data,sort_keys=True,allow_nan=False)
    require(len(details)<=1600)
    core_link.configure(db)
    with db:
        db.execute('BEGIN IMMEDIATE')
        core_link.current_state(db,actor,key[:2])
        prior=db.execute('''SELECT lot,actor,event,details FROM lot_events
                         WHERE tenant=? AND site=? AND request=?''',(*key[:2],request)).fetchone()
        if prior:
            require(prior==(lot,actor,event,details),'Conflicto al repetir operación')
            return
        existing=db.execute('SELECT payload FROM warehouse WHERE tenant=? AND site=? AND lot=?',key).fetchone()
        today=db.execute('SELECT DATE(CURRENT_TIMESTAMP)').fetchone()[0]
        if event=='receive':
            require(not existing and set(data)=={'material','quantity'})
            material=code(data['material'])
            spec=SPEC.get((tenant,site,material))
            require(spec and number(data['quantity'])>0)
            item=dict(material=material,unidad=spec[1],cantidad=data['quantity'],reservado=0,
                      apto=False,ingreso=today,libre=today,reutilizable=False,
                      spec=spec[0],evidence=None,finding='Falta inspección')
        else:
            require(existing)
            item=json.loads(existing[0])
            spec=SPEC.get((tenant,site,item['material']))
            require(spec and item.get('spec')==spec[0])
            if event=='inspect':
                require(set(data)=={'spec','evidence','matches'} and type(data['matches']) is bool)
                require(data['spec']==spec[0])
                item['evidence']=code(data['evidence']) if data['evidence'] else None
                item['finding']=None if item['evidence'] and data['matches'] else 'Evidencia insuficiente o discrepancia'
                item['apto']=False
            elif event=='release':
                require(set(data)=={'spec','evidence','reason'} and not item['apto'] and
                        item['evidence'] and not item['finding'] and item['evidence']==data['evidence']
                        and spec[0]==data['spec'])
                label(data['reason'],240)
                item.update(apto=True,libre=today)
            elif event=='install':
                require(set(data)=={'quantity','zone'} and item['apto'])
                code(data['zone'])
                require(0<number(data['quantity'])<=item['cantidad']-item['reservado'])
                item['cantidad']-=data['quantity']
            elif event in ('correct','hold'):
                require(set(data)==({'reason','quantity'} if event=='correct' else {'reason'}))
                if event=='correct':
                    require(number(data['quantity'])>=item['reservado'])
                    item['cantidad']=data['quantity']
                item.update(apto=False,finding=label(data['reason'],240))
            else:
                require(not data and item['finding'])
        db.execute('''INSERT INTO warehouse VALUES(?,?,?,?) ON CONFLICT(tenant,site,lot)
                    DO UPDATE SET payload=excluded.payload''',(*key,json.dumps(item)))
        available=item['cantidad']-item['reservado'] if item['apto'] else 0
        db.execute('''INSERT INTO lot_events(tenant,site,lot,request,actor,event,details,balance,available)
                    VALUES(?,?,?,?,?,?,?,?,?)''',(*key,request,actor,event,details,item['cantidad'],available))
        db.execute('INSERT INTO history(tenant,site,actor,action,item) VALUES(?,?,?,?,?)',
                   (tenant,site,actor,'lot_'+event,lot))


def dossier(db,actor,lot):
    require(actor in MEMBERS)
    scope=MEMBERS[actor][:2]
    with db:
        db.execute('BEGIN')
        core_link.current_state(db,actor,scope)
        row=db.execute('SELECT payload FROM warehouse WHERE tenant=? AND site=? AND lot=?',
                       (*scope,code(lot))).fetchone()
        require(row)
        events=db.execute('''SELECT actor,event,details,balance,available,utc FROM lot_events
                           WHERE tenant=? AND site=? AND lot=? ORDER BY rowid''',(*scope,lot))
        return dict(stock=json.loads(row[0]),events=[
            dict(actor=a,event=e,details=json.loads(d),balance=b,available=q,utc=t) for a,e,d,b,q,t in events])

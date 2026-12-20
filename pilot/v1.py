"""Private synthetic pilot only. Single test site, no production identity."""
import hashlib, json, math, os, re, secrets, sqlite3, sys, time, zlib
from contextlib import closing
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, build_opener, HTTPRedirectHandler

sys.path.insert(0,str(Path(__file__).resolve().parent/'_lib'))
import field, workspace, assistant_local, budget, floor
from initial import snapshot
from base64 import b64decode

ORIGIN='https://sentry-obra-movil.vercel.app'
COOKIE='__Host-sentry-pilot'
OBJECT='pilot/norte-1.z'
READS={'pending','catalog','copy','read','wall','account','design','history_channel','ask','requests','estimate','floor','view'}
ACTIONS=READS|{'invite','approve','receipt','renew','revoke','parcel','scene','post','save','open','ack','wall_review','finding','request','review','resolve','confirm','register','publish','discrepancy','share'}
LIFETIME=7*86400

class StopRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

class Conflict(Exception): pass
class Denied(Exception): pass

def blob(content=None,etag=None):
    token=os.environ['BLOB_READ_WRITE_TOKEN']
    store=token.split('_')[3]
    if not re.fullmatch('[a-zA-Z0-9]+',store): raise RuntimeError()
    headers={'Authorization':'Bearer '+token}
    url='https://'+store.lower()+'.private.blob.vercel-storage.com/'+OBJECT+'?cache=0'
    if content is not None:
        url='https://vercel.com/api/blob/?pathname='+OBJECT
        headers.update({'x-api-version':'13','x-vercel-blob-store-id':store,
            'x-vercel-blob-access':'private','x-add-random-suffix':'0',
            'x-content-type':'application/octet-stream','x-allow-overwrite':'1' if etag else '0'})
        if etag: headers['x-if-match']=etag
    try:
        req=Request(url,data=content,headers=headers,method='GET' if content is None else 'PUT')
        with build_opener(StopRedirect()).open(req,timeout=10) as res:
            if content is not None: return
            return res.read(),res.headers['ETag']
    except HTTPError as error:
        if error.code==404 and content is None: return None,None
        if error.code in (409,412): raise Conflict()
        raise

def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()

def enrollment(data):
    pin=data.get('code')
    if not isinstance(pin,str) or not re.fullmatch('[0-9A-F]{16}',pin): raise Denied()
    key=digest(pin)
    if key not in os.environ.get('SENTRY_PILOT_CODES','').strip().split(','): raise Denied()
    return key

def operate(db,action,data,secret,key):
    now=int(time.time())
    if action in ('invite','pending','join','approve','claim'):
        db.execute("CREATE TABLE IF NOT EXISTS invitation(slot INTEGER PRIMARY KEY,owner TEXT,until INTEGER,request TEXT,accepted INTEGER)")
        invite=db.execute("SELECT owner,request,accepted FROM invitation WHERE slot=1 AND until>?",(now,)).fetchone()
    if action in ('join','claim'):
        proof=data.get('proof')
        if not invite or not isinstance(proof,str) or not re.fullmatch('[0-9a-f]{64}',proof): raise Denied()
        owner,request,accepted=invite
        if not db.execute("SELECT 1 FROM paired WHERE device=? AND expires>?",(owner,now)).fetchone(): raise Denied()
        key=digest(proof)
        if action=='join':
            if request: raise Conflict()
            with db: db.execute("UPDATE invitation SET request=? WHERE slot=1",(key,))
            return {'match':key[:8].upper()},None
        if request!=key or not accepted: raise Denied()
        with db: db.execute("DELETE FROM invitation")
        action='pair'
    if action=='pair':
        if db.execute('SELECT 1 FROM paired WHERE code=?',(key,)).fetchone(): raise Denied()
        actor='luz'
        device,generation=workspace.enroll(db,actor)
        secret=secrets.token_urlsafe(32)
        with db:
            db.execute('INSERT INTO paired VALUES(?,?,?,?,?,?)',(key,digest(secret),device,generation,actor,now+LIFETIME))
        return {'active':True},secret
    session=db.execute('SELECT device,generation,actor FROM paired WHERE token=? AND expires>?',(digest(secret),now)).fetchone()
    if not session: raise Denied()
    device,generation,actor=session
    try: workspace.authorize(db,(device,generation),actor)
    except ValueError: raise Denied()
    if action in ('invite','pending','approve'):
        if not db.execute('SELECT 1 FROM paired WHERE device=? AND code IN ('+','.join('?' for _ in os.environ['SENTRY_PILOT_CODES'].split(','))+')',(device,*os.environ['SENTRY_PILOT_CODES'].strip().split(','))).fetchone(): raise Denied()
        if action=='invite':
            with db: db.execute("INSERT OR REPLACE INTO invitation VALUES(1,?,?,NULL,0)",(device,now+900))
            return {'ready':True},None
        if not invite or invite[0]!=device: raise Denied()
        match=invite[1][:8].upper() if invite[1] else ''
        if action=='approve':
            if not match or data.get('match')!=match: raise Denied()
            with db: db.execute("UPDATE invitation SET accepted=1,until=? WHERE slot=1",(now+120,))
        return {'match':match},None
    if action in ('catalog' ,'copy','receipt'):
        # All paired test clients share the same isolated synthetic training library.
        folder=Path(__file__).resolve().parent/'_lib'
        corpus=json.loads((folder/'corpus.json').read_text())
        copies=corpus['copies']
        if action=='catalog':
            return {'ids':list(copies),'stations':corpus['stations']},None
        cid=data['copy']
        if 'payload' in data:
            cid=next((k for k,v in copies.items() if digest(data['payload'])==v['fingerprint']),None)
        if cid not in copies: raise Denied()
        item=copies[cid]
        if item['state']=='revoked': return {'state':'revoked'},None
        db.execute('CREATE TABLE IF NOT EXISTS receipts(copy TEXT PRIMARY KEY,actor TEXT,stamp TEXT)')
        if action=='receipt':
            field.require(item['state']=='obsolete' and field.MEMBERS[actor][2]=='manager')
            with db:
                db.execute('INSERT OR IGNORE INTO receipts VALUES(?,?,CURRENT_TIMESTAMP)',(cid,actor))
        receipt=db.execute('SELECT actor,stamp FROM receipts WHERE copy=?',(cid,)).fetchone()
        if action=='receipt': return {'receipt':receipt},None
        item.pop('fingerprint')
        site=item['site']
        return dict(item,id=cid,receipt=receipt,paused=item['state']=='obsolete',
            svg=(folder/(item['drawing']+'.svg')).read_text(encoding='utf8'),
            tasks=[r[1:] for r in corpus['tasks'] if r[0]==site],
            sound=[r[1:] for r in corpus['sound'] if r[0]==site]),None
    if action in ('renew' ,'revoke','account'):
        new=None
        if action!='account':
            device,generation=workspace.transition(db,(device,generation),actor,action)
            new=secrets.token_urlsafe(32) if action=='renew' else ''
            with db:
                db.execute('UPDATE paired SET token=?,generation=?,expires=? WHERE device=?',
                           (digest(new),generation,now+LIFETIME if new else 0,device))
        return dict(actor=actor,project='norte',active=action!='revoke',generation=generation,version='1.0',mobile=False),new
    if action in ('post','history_channel'): result=workspace.chat(db,actor,data)
    elif action in ('design','parcel','scene'):
        if action=='parcel': field.require(data.get('parcel',{}).get('source')=='fictional','Usa el caso ficticio.')
        result=workspace.design(db,actor,data)
    elif action=='floor': result=floor.example(data.get('case'))
    elif action in ('save','requests','estimate'): result=budget.handle(db,actor,action,data)
    elif action=='ask': result={'matches':assistant_local.retrieve(db,actor,data.get('question'))}
    elif action in ('share','view'):
        tool=data.get('tool')
        field.require(tool in ('noise','progress'))
        tenant,site,role,_=field.MEMBERS[actor]
        scope=(tenant,site,tool)
        row=db.execute('SELECT version,payload,stamp FROM views WHERE tenant=? AND site=? AND tool=? ORDER BY version DESC LIMIT 1',scope).fetchone()
        version,payload,stamp=row or (0,'null',None)
        if action=='share':
            obj=data['value']
            field.require(role=='manager' and type(data['version']) is int and data['version']==version,'Actualiza la vista antes de guardar.')
            if tool=='noise':
                field.require(set(obj)=={'point','threshold'} and obj['point'] in ('Perímetro norte','Acceso de obra') and type(obj['threshold']) in (int,float) and 0<=obj['threshold']<=160)
            else:
                field.require(set(obj)=={'level','mode','stage'} and obj['level'] in ('n1','n2','n3','n4','n5') and obj['mode'] in ('compare','plan','actual') and type(obj['stage']) is int and 0<=obj['stage']<=6 and (obj['stage']==3 or obj['mode']=='plan'))
            version+=1
            payload=json.dumps(obj)
            with db:
                db.execute('INSERT INTO views VALUES(?,?,?,?,?,?,CURRENT_TIMESTAMP)',(*scope,version,payload,actor))
            stamp=db.execute('SELECT CURRENT_TIMESTAMP').fetchone()[0]
        result=dict(version=version,value=json.loads(payload),stamp=stamp)
    else: result=field.apply(db,actor,action,data)
    return result,None

class handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,status,body,cookie=None):
        raw=json.dumps(body,allow_nan=False).encode()
        self.send_response(status)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Cache-Control','private, no-store')
        if cookie is not None:
            self.send_header('Set-Cookie',f'{COOKIE}={cookie}; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age={LIFETIME if cookie else 0}')
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self): self.reply(405,{})
    def do_POST(self):
        phase='request'
        try:
            if self.headers.get('Origin')!=ORIGIN or self.headers.get_content_type()!='application/json': raise Denied()
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=220000: return self.reply(413,{})
            data=json.loads(self.rfile.read(size))
            if type(data)!=dict or {'role','actor','tenant','project','permissions','workspace','enrollment'} & data.keys(): raise Denied()
            action=data.get('action')
            key=enrollment(data) if action=='pair' else None
            jar=SimpleCookie(self.headers.get('Cookie',''))
            secret=jar[COOKIE].value if COOKIE in jar else ''
            if action not in ('join','claim') and not key and (action not in ACTIONS or not re.fullmatch('[A-Za-z0-9_-]{43}',secret)): raise Denied()
            phase='read'
            raw,tag=blob()
            if raw is not None and not tag: raise RuntimeError('etag')
            if raw is None and not key: raise Denied()
            phase='rules'
            with closing(sqlite3.connect(':memory:')) as db:
                db.deserialize(zlib.decompress(raw if raw else b64decode(snapshot)))
                result,cookie=operate(db,action,data,secret,key)
                if action in ('copy','receipt') and result.get('state')=='revoked': return self.reply(410,result)
                if action not in READS:
                    phase='write'
                    compressed=zlib.compress(db.serialize())
                    if len(compressed)>3000000: return self.reply(413,{'error':'Prueba llena'})
                    blob(compressed,tag)
            self.reply(200,result,cookie)
        except Denied: self.reply(403,{'error':'Acceso no disponible'})
        except Conflict: self.reply(409,{'error':'Hubo otro cambio. Actualiza y vuelve a intentarlo.'})
        except (ValueError,KeyError,TypeError,AttributeError,sqlite3.IntegrityError) as e:
            if phase in ('request','rules'):
                self.reply(400,{'error':str(e)[:160] if type(e)==ValueError else 'Datos inválidos'})
            else: self.reply(503,{'error':'Servicio no disponible'})
        except Exception as e:
            print('pilot',phase,type(e).__name__,getattr(e,'code',None),flush=True)
            self.reply(503,{'error':'Servicio no disponible'})

"""Vercel HTTPS handler. Only pilot work spaces, never a public write route."""
import base64
import json
import re
import sqlite3
import sys
import time
import zlib
from contextlib import closing
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit

LIB=Path(__file__).resolve().parent/'_lib'
sys.path.insert(0,str(LIB))
import service
import membership
from store import blob,Conflict
from shape import make_code
CONFIG=json.loads((LIB/'config.json').read_text())
COOKIE='__Host-sentry-estudio'
ORIGIN=CONFIG['origin']
assert membership.ORIGIN==ORIGIN


class handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass

    def reply(self,status,body,cookie=None):
        raw=json.dumps(body,allow_nan=False,separators=(',',':')).encode()
        self.send_response(status)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cache-Control','private, no-store, max-age=0')
        if cookie is not None:
            self.send_header('Set-Cookie',f'{COOKIE}={cookie}; Secure; HttpOnly; SameSite=Strict; Path=/; Max-Age={service.TTL if cookie else 0}')
        if getattr(self,'remember',None):
            self.send_header('Set-Cookie',f'__Host-sentry-member={self.remember}; Secure; HttpOnly; SameSite=Strict; Path=/; Max-Age={membership.LIFETIME}')
        if getattr(self,'drop_activation',False):
            self.send_header('Set-Cookie','__Host-sentry-device=; Secure; HttpOnly; SameSite=Strict; Path=/; Max-Age=0')
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        self.reply(200,dict(version=2,release=CONFIG['release']))

    def do_POST(self):
        self.remember=None
        self.drop_activation=False
        phase='request'
        try:
            if (self.headers.get('Origin')!=ORIGIN or self.headers.get('Host')!=urlsplit(ORIGIN).netloc
                or self.headers.get_content_type()!='application/json'):
                raise service.Denied()
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=170000:return self.reply(413,{'error':'Archivo demasiado grande.'})
            body=json.loads(self.rfile.read(n))
            if type(body) is not dict:raise service.Denied()
            jar=SimpleCookie(self.headers.get('Cookie',''))
            def get(k):
                return jar[k].value if k in jar else ''
            check=get('__Host-sentry-check')
            qa=bool(check and service.digest(check)==CONFIG['qa'] and time.time()<CONFIG['until'])
            proof=get('__Host-sentry-device')
            enrolled=bool(proof and service.digest(proof)==CONFIG['owner']) or qa
            ticket=get(COOKIE)
            action=body.get('action')
            self.drop_activation=bool(proof and action in ('bootstrap','logout'))
            if action=='bootstrap' and not enrolled:
                raise service.Denied()
            if action in ('loginKeyBegin','loginKeyFinish') and not get('__Host-sentry-member'):
                raise service.Denied()
            if action not in ('bootstrap','join','claim','loginKeyBegin','loginKeyFinish') and not re.fullmatch('[A-Za-z0-9_-]{43}',ticket):
                raise service.Denied()
            obj='estudio/v2/'+('checks-'+CONFIG['checkSpace'] if qa else 'norte')+'.sqlite.z'
            for attempt in range(3):
                phase='storage'
                raw,etag=blob(obj)
                if raw is None and action!='bootstrap':raise service.Denied()
                if raw is not None and not etag:raise RuntimeError()
                with closing(sqlite3.connect(':memory:')) as db:
                    db.deserialize(zlib.decompress(raw if raw else (LIB/'init.z').read_bytes()))
                    db.execute('PRAGMA foreign_keys=ON')
                    db.execute('PRAGMA trusted_schema=OFF')
                    phase='rules'
                    result,cookie,write=service.operate(db,body,ticket,bootstrap=enrolled,browser=get('__Host-sentry-member'),
                        activation=CONFIG['owner'] if enrolled and not qa else None)
                    if action=='start':
                        url=ORIGIN+'/obra?panel=qr&room='+result['room']
                        result['qr']=base64.b64encode(make_code(url)).decode('ascii')
                    if action=='session' and result.get('owner'):
                        result['url']=ORIGIN+'/obra?panel=qr&room='+result['room']
                    if write:
                        phase='storage'
                        raw=zlib.compress(db.serialize())
                        if len(raw)>2500000:return self.reply(413,{'error':'Se alcanzó el límite del piloto.'})
                        try: blob(obj,raw,etag)
                        except Conflict:
                            if attempt<2:continue
                            raise
                    self.remember=result.pop('_remember',None)
                    return self.reply(200,dict(result,apiVersion=2),cookie)
        except service.Denied:
            self.reply(403,{'error':'Acceso no disponible o sesión vencida.'})
        except (service.Stale,Conflict):
            self.reply(409,{'error':'Hay otro cambio o emisor activo. Actualiza la sesión.'})
        except (ValueError,KeyError,TypeError,AttributeError,OverflowError,sqlite3.IntegrityError) as e:
            if phase=='storage':
                self.reply(503,{'error':'No se pudo acceder al almacén.'})
            else:
                self.reply(400,{'error':str(e)[:120] if phase=='rules' and type(e) is ValueError and str(e) else 'Datos incompatibles o acción no permitida.'})
        except Exception as e:
            print('studio',phase,type(e).__name__,getattr(e,'code',None),flush=True)
            self.reply(503,{'error':'Servicio temporalmente no disponible.'})

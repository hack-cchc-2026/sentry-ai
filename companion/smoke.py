"""Windows smoke test: fresh local SQLite, a real Web handler and the exact x64 client."""
import sys
sys.dont_write_bytecode=True
import argparse
from contextlib import closing
from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
import json
import os
from pathlib import Path
import sqlite3
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
from mock_api import MockGrant, response, init
from server import Handler

ROOT=Path(__file__).resolve().parent
EXE=ROOT/'SentryCompanion.exe'
PORT=8197
ORIGIN=f'http://127.0.0.1:{PORT}'

class TestHandler(Handler):
    def do_GET(self):
        if self.path!='/mock/v1/current':
            return super().do_GET()
        with closing(sqlite3.connect(self.server.db)) as db:
            status,body=response(db,self.server.grant)
        self.server.seen.append(status)
        self.respond(body,'text/plain',status)

def web(action,**args):
    with closing(HTTPConnection('127.0.0.1',PORT,timeout=5)) as c:
        c.request('POST','/api',json.dumps(dict(action=action,**args)),
                  {'Origin':ORIGIN,'Content-Type':'application/json'})
        r=c.getresponse()
        if r.status!=200:
            raise RuntimeError(f'Web HTTP {r.status}')
        return json.loads(r.read())

def check(server,runner,expected,fragments=()):
    server.seen.clear()
    run=subprocess.run([*runner,str(EXE),'--local-test'],capture_output=True,timeout=45)
    out=run.stdout.decode('ascii',errors='replace').replace('\r','')
    if (server.seen!=[expected] or run.returncode!=(0 if expected==200 else 4)
        or any(text not in out for text in fragments)
        or (expected!=200 and ('EL-01' in out or 'Norte' in out))):
        raise RuntimeError(f'Fallo EXE: salida={run.returncode}, HTTP={server.seen}, {out[:220]}, {run.stderr[:160]!r}')
    print('HTTP',expected,'|',out.strip(),flush=True)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--inspect',action='store_true',help='Mantener la vista local hasta pulsar Enter')
    if os.name!='nt':
        parser.add_argument('--wine',required=True,help='Ruta local al entorno de compatibilidad')
    options=parser.parse_args()
    runner=[] if os.name=='nt' else [options.wine]
    digest=sha256(EXE.read_bytes()).hexdigest()
    if digest!=(ROOT/'SHA256.txt').read_text().split()[0]:
        raise RuntimeError('Hash EXE distinto. No se ejecuta.')
    print('SHA256',digest,flush=True)
    if sqlite3.sqlite_version_info<(3,37,0):
        raise RuntimeError('Se requiere Python con SQLite 3.37 o posterior')
    with TemporaryDirectory(prefix='sentry-test-') as tmp:
        path=Path(tmp)/'synthetic.sqlite3'
        with closing(sqlite3.connect(path)) as db:
            db.executescript((ROOT/'fixture.sql').read_text(encoding='utf-8'))
            init(db)
        with HTTPServer(('127.0.0.1',PORT),TestHandler) as server:
            server.db=str(path)
            server.origin=ORIGIN
            server.actor='luz'
            server.allowed_actions={'read','open','ack'}
            server.grant=MockGrant(actor='luz')
            server.seen=[]
            thread=Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                view=web('read')
                if view['site']!='norte' or view['current']!='R4' or view['pauses']:
                    raise RuntimeError('Estado inicial inesperado')
                check(server,runner,200,['Norte','EL-01','vigente R4','Sin alertas pendientes'])
                web('open',revision='R3')
                alert,=web('open',revision='R3')['pauses']
                if alert['id']!='EL-01/R3/R4':
                    raise RuntimeError('Aviso web inesperado')
                print('WEB',view['site'],view['current'],alert['id'],flush=True)
                check(server,runner,200,['vigente R4',alert['id'],'Pendiente'])
                if options.inspect:
                    print('ABRIR',ORIGIN+'/',flush=True)
                    input('Comparar con el EXE. Enter para acusar recibo, probar rechazos y cerrar: ')
                web('ack',id=alert['id'])
                check(server,runner,200,[alert['id'],'Acuse registrado','Pausa: requiere revision'])
                for override in [dict(session_active=False),dict(actor='sol'),dict(project='sur'),
                                 dict(entitled=False),dict(enrolled=False),dict(version=0)]:
                    server.grant=MockGrant(**override)
                    check(server,runner,401 if 'session_active' in override else 403,['Sin acceso'])
            finally:
                server.shutdown()
                thread.join()
    if path.exists():
        raise RuntimeError('No se pudo limpiar la base de prueba')
    print('PASS', 'Windows' if not runner else 'Wine (no Windows nativo)',
          '| 3 lecturas, 6 rechazos, servidor cerrado, base temporal eliminada.')

if __name__=='__main__':
    main()

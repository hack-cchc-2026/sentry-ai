"""Explicit local fixture only, never an identity provider or production route."""
import sys
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from http.server import HTTPServer,BaseHTTPRequestHandler

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'field'))
from field import apply,init

@dataclass
class MockGrant:
    actor:str='ana'
    project:str='norte'
    session_active:bool=True
    entitled:bool=True
    enrolled:bool=True
    version:int=1

def response(db,grant):
    if not grant.session_active:
        return 401,b''
    if not grant.entitled or not grant.enrolled or grant.version!=1 or grant.project!='norte':
        return 403,b''
    try:
        state=apply(db,grant.actor,'read',{})
    except ValueError:
        return 403,b''
    if state['site']!=grant.project or state['manager']!='luz':
        return 403,b''
    pauses=state['pauses']
    alert=pauses[0]['id'] if pauses else '-'
    status=('ACK' if pauses[0]['ack'] else 'REVIEW') if pauses else 'NONE'
    return 200,('SENTRY2 norte EL-01 '+state['current']+' '+status+' '+alert+' NO_LINKED_CAPTURE\n').encode('ascii')

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path!='/mock/v1/current':
            self.send_error(404)
            return
        with closing(sqlite3.connect(self.server.path)) as db:
            status,body=response(db,self.server.grant)
        self.send_response(status)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Type','text/plain')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

def make(path,port=8197):
    with closing(sqlite3.connect(path)) as db:
        init(db)
    server=HTTPServer(('127.0.0.1',port),Handler)
    server.path=path
    server.grant=MockGrant()
    return server

if __name__=='__main__':
    make(sys.argv[1]).serve_forever()

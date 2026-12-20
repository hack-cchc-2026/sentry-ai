import json
import sqlite3
import sys
from budget import init_budget,handle
from contextlib import closing
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit
from field import apply,init,require,MEMBERS
from assistant_local import retrieve

class Handler(BaseHTTPRequestHandler):
    def respond(self,body,mime='application/json',code=200):
        raw=body if isinstance(body,bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if urlsplit(self.path).path=="/theme.js":
            return self.respond(Path(__file__).with_name("theme.js").read_bytes(),"text/javascript")
        if urlsplit(self.path).path=='/cambios' and MEMBERS[self.server.actor][2]=='manager':
            return self.respond(Path(__file__).with_name('changes.html').read_bytes(),'text/html')
        if urlsplit(self.path).path=='/wall.js':
            return self.respond(Path(__file__).with_name('wall.js').read_bytes(),'text/javascript')
        if urlsplit(self.path).path=='/drawing.js':
            return self.respond(Path(__file__).with_name('drawing.js').read_bytes(),'text/javascript')
        if urlsplit(self.path).path!='/':
            return self.send_error(404)
        self.respond(Path(__file__).with_name('index.html').read_bytes(),'text/html')

    def do_POST(self):
        try:
            require(self.path in ('/api','/api/v1') and self.headers.get('Origin')==self.server.origin)
            require(self.headers.get_content_type()=='application/json')
            size=int(self.headers.get('Content-Length','0'))
            require(0<size<=220000)
            data=json.loads(self.rfile.read(size))
            require(isinstance(data,dict))
            require(not {'tenant','actor','workspace','role','permissions','project','enrollment'} & data.keys())
            actor=self.server.actor
            action=data.get('action')
            allowed=getattr(self.server,'allowed_actions',None)
            if allowed is not None:
                require(isinstance(action,str) and action in allowed)
            require(isinstance(action,str))
            with closing(sqlite3.connect(self.server.db)) as db:
                if action in ('history_channel','post','design','parcel','scene','account','renew','revoke','floor'):
                    require(self.path=='/api/v1' and hasattr(self.server,'session'))
                    result=self.server.dispatch(db,actor,data)
                elif action in ('estimate','save','requests'):
                    result=handle(db,actor,action,data)
                elif action=='ask':
                    result={'matches':retrieve(db,actor,data.get('question'))}
                else:
                    result=apply(db,actor,action,data)
            self.respond(result)
        except (ValueError,TypeError,RecursionError,OverflowError) as e:
            self.respond({'error':str(e) if type(e)==ValueError else 'Solicitud inválida'},code=400)

def make(actor,port,db='site.sqlite3'):
    require(actor in MEMBERS)
    with closing(sqlite3.connect(db)) as conn:
        init(conn)
        init_budget(conn)
    app=HTTPServer(('127.0.0.1',port),Handler)
    app.db=db
    app.actor=actor
    app.origin='http://127.0.0.1:'+str(app.server_port)
    return app

if __name__=='__main__':
    app=make(sys.argv[1],int(sys.argv[2]),sys.argv[3] if len(sys.argv)>3 else 'site.sqlite3')
    print(app.origin,flush=True)
    app.serve_forever()

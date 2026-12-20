"""One local desktop per process. A second, opt-in, read-only listener for the phone."""
import ipaddress
import json
import re
import secrets
import socket
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'deps'))
import qrcode

PUBLIC = ('obra editor.html dxf.js estudio.css estudio.js workspace.css workspace.js '
          'parks.js parks.json studio.css costanera.js archive.js dossier.js torre.js '
          'trabajo.js imports.js scales.js avance.csv ruido.csv studio/mark.svg '
          'studio/ruido/noise-core.js Costanera.usdz Conjunto.jpg Santiago.png').split()
MIME = dict(html='text/html; charset=utf-8', js='text/javascript; charset=utf-8',
            css='text/css; charset=utf-8', json='application/json', csv='text/csv; charset=utf-8',
            usdz='model/vnd.usdz+zip', jpg='image/jpeg', png='image/png', svg='image/svg+xml')
LIMITS = dict(height=(100,420,.5), width=(25,120,.1), depth=(25,120,.1),
              crown=(4,70,.5), taper=(-30,45,1), twist=(-90,90,1))


def validate(data):
    # This is the only data eligible to leave the desktop besides public assets.
    if type(data) is not dict or set(data) != {*LIMITS, 'active', 'finish'}:
        raise ValueError
    if data['active'] not in ('A','B') or data['finish'] not in ('hielo','plata','bronce','grafito'):
        raise ValueError
    clean = dict(active=data['active'], finish=data['finish'])
    for key,(low,high,step) in LIMITS.items():
        n = data[key]
        if type(n) not in (int,float) or not low <= n <= high or abs(n/step-round(n/step)) > 1e-6:
            raise ValueError
        clean[key] = round(n, 1)
    return clean


def network():
    ranges = [ipaddress.ip_network(n) for n in ('192.168.0.0/16','10.0.0.0/8','172.16.0.0/12')]
    hosts = socket.gethostbyname_ex(socket.gethostname())[2]
    for block in ranges:
        for addr in hosts:
            if ipaddress.ip_address(addr) in block:
                return addr
    raise OSError('No private IPv4')


def make_code(link):
    qr = qrcode.QRCode(border=4)
    qr.add_data(link)
    qr.make(fit=True)
    rows = qr.get_matrix()
    cells = ''.join(f'M{x} {y}h1v1h-1z' for y,row in enumerate(rows)
                    for x,filled in enumerate(row) if filled)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {len(rows)} {len(rows)}" '
            f'shape-rendering="crispEdges"><rect width="100%" height="100%" fill="white"/>'
            f'<path d="{cells}"/></svg>').encode()


class Site(ThreadingHTTPServer):
    allow_reuse_address = False
    request_queue_size = 12

    def __init__(self, address, assets, remote=False):
        self.assets = assets
        self.remote = remote
        self.prefix = f'/{secrets.token_urlsafe(20)}/' if remote else '/'
        self.scope = ipaddress.ip_network(address+'/24', strict=False)
        self.progress, self.revision, self.scene = 0, 0, None
        self.mobile = None
        self.lock = threading.Lock()
        super().__init__((address, 0), Handler)
        self.host = f'{address}:{self.server_port}'
        self.url = f'http://{self.host}{self.prefix}obra?panel=qr'
        if remote:
            self.qr = make_code(self.url)

    def start(self):
        threading.Thread(target=self.serve_forever, args=(.1,), daemon=True).start()
        return self

    def verify_request(self, request, client_address):
        request.settimeout(6)
        return ipaddress.ip_address(client_address[0]) in self.scope

    def end_share(self):
        if self.mobile:
            self.mobile.shutdown()
            self.mobile.server_close()
            self.mobile = None

    def state(self):
        if self.remote:
            return dict(version=1, desktop=False, revision=self.revision, scene=self.scene)
        s = self.mobile
        return dict(version=1, desktop=True, url=s.url if s else None,
                    progress=s.progress if s else 0, live=bool(s and s.scene))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Never log the ephemeral access path.

    def respond(self, code, data=b'', kind='html', extra=None):
        self.send_response(code)
        self.send_header('Content-Type', MIME[kind])
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Permissions-Policy','camera=(), microphone=(), geolocation=()')
        self.send_header('Content-Security-Policy',
                         "default-src 'self'; frame-ancestors 'self'; style-src 'self' 'unsafe-inline'; "
                         "script-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
                         "base-uri 'none'; object-src 'none'; form-action 'none'")
        for k,v in (extra or {}).items():
            self.send_header(k,v)
        self.end_headers()
        if self.command != 'HEAD' and data:
            try:
                self.wfile.write(data)
            except (ConnectionError, TimeoutError):
                pass

    def info(self):
        return self.respond(200,json.dumps(self.server.state()).encode(),'json')

    def allowed(self):
        return (self.headers.get_all('Host') == [self.server.host] and
                self.headers.get('Sec-Fetch-Site') not in ('cross-site','same-site') and
                self.path.startswith(self.server.prefix))

    def do_GET(self):
        if not self.allowed():
            return self.respond(404)
        s = self.server
        name = self.path.partition('?')[0][len(s.prefix):]
        if name == 'v1/session':
            with s.lock:
                return self.info()
        if name == 'qr.svg' and not s.remote:
            with s.lock:
                return self.respond(200,s.mobile.qr,'svg') if s.mobile else self.respond(404)
        if name not in s.assets:
            return self.respond(404)
        if s.remote and self.command == 'GET' and name in ('obra','Costanera.usdz'):
            with s.lock:
                s.progress = max(s.progress, 2 if name.endswith('usdz') else 1)
        data = s.assets[name]
        kind = 'html' if name == 'obra' else name.split('.')[-1]
        if kind != 'usdz':
            return self.respond(200,data,kind)
        extra = {'Accept-Ranges':'bytes'}
        value = self.headers.get('Range')
        if value is None:
            return self.respond(200,data,kind,extra)
        size = len(data)
        match = re.fullmatch(r'bytes=(\d{0,12})-(\d{0,12})', value)
        if match and any(match.groups()):
            a,b = match.groups()
            start = int(a) if a else max(0,size-int(b))
            end = min(size-1,int(b)) if a and b else size-1
            if start <= end:
                extra['Content-Range'] = f'bytes {start}-{end}/{size}'
                return self.respond(206,data[start:end+1],kind,extra)
        return self.respond(416,extra={'Content-Range':f'bytes */{size}'})

    do_HEAD = do_GET

    def do_POST(self):
        s = self.server
        if (s.remote or not self.allowed() or self.path != '/v1/session' or
                self.headers.get('Origin') != 'http://'+s.host or
                self.headers.get_content_type() != 'application/json'):
            return self.respond(403)
        try:
            size = int(self.headers.get('Content-Length','0'))
            if not 0 < size <= 1024:
                return self.respond(413)
            body = json.loads(self.rfile.read(size))
            with s.lock:
                if body == {'action':'open'}:
                    if not s.mobile:
                        s.mobile = Site(network(),s.assets,True).start()
                elif body == {'action':'close'}:
                    s.end_share()
                elif type(body) is dict and set(body) == {'scene'} and s.mobile:
                    scene = None if body['scene'] is None else validate(body['scene'])
                    with s.mobile.lock:
                        s.mobile.scene = scene
                        s.mobile.revision += 1
                else:
                    return self.respond(400)
                return self.info()
        except (ValueError, RecursionError):
            return self.respond(400)
        except OSError:
            return self.respond(503)


if __name__ == '__main__':
    assets = {name:(ROOT/'web'/name).read_bytes() for name in PUBLIC}
    with Site('127.0.0.1', assets).start() as desktop:
        print(desktop.server_port, flush=True)
        try:
            sys.stdin.buffer.read(1)
        finally:
            desktop.shutdown()
            with desktop.lock:
                desktop.end_share()

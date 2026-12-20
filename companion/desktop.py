"""Local synthetic desktop session. Run with the companion or in browser-only mode."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT.parent / "deps")]
from contextlib import closing
from http.server import ThreadingHTTPServer
import sqlite3
from tempfile import TemporaryDirectory
from threading import Thread, RLock
from urllib.parse import urlsplit

from smoke import TestHandler, PORT, ORIGIN, MockGrant, init
from budget import init_budget
import workspace
from floor import example

FRONT = ROOT.parent / 'previews' / 'sentry-frontend'
MIME = {'.js': 'text/javascript', '.html': 'text/html', '.css': 'text/css',
        '.svg': 'image/svg+xml', '.csv': 'text/csv'}
PUBLIC = {
    '/studio/' + file.relative_to(FRONT).as_posix(): file
    for file in FRONT.rglob('*')
    if file.is_file() and file.suffix in MIME and file.resolve().is_relative_to(FRONT)
}
PUBLIC['/desktop'] = ROOT / 'desktop.html'
PUBLIC['/favicon.ico'] = FRONT / 'mark.svg'
PUBLIC['/scales.js'] = ROOT / 'scales.js'
PUBLIC['/account'] = ROOT / 'account.html'
MOBILE = ROOT.parent / 'phone' / 'dist'
if (MOBILE / 'index.html').is_file():
    PUBLIC['/mobile'] = MOBILE / 'index.html'
    for file in (MOBILE / '_expo').rglob('*.js'):
        PUBLIC['/' + file.relative_to(MOBILE).as_posix()] = file


class DesktopHandler(TestHandler):
    def log_message(self, *args):
        pass

    def end_headers(self):
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self' 'unsafe-inline'; "
                         "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
                         "media-src 'self' blob:; object-src 'none'; base-uri 'none'; "
                         "frame-ancestors 'self'; form-action 'self'; connect-src 'self'")
        self.send_header('Permissions-Policy', 'camera=(), microphone=(), geolocation=(), usb=()')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        super().end_headers()

    def authorized(self):
        with closing(sqlite3.connect(self.server.db)) as db:
            try:
                workspace.authorize(db,self.server.session,self.server.actor)
                return True
            except (ValueError,sqlite3.Error):
                return False

    def do_GET(self):
        if self.headers.get('Host') != ORIGIN[7:]:
            return self.send_error(403)
        path = urlsplit(self.path).path
        if path in PUBLIC:
            file = PUBLIC[path]
            return self.respond(file.read_bytes(), MIME[file.suffix])
        with self.server.lock:
            if not self.authorized():
                if path=='/mock/v1/current':
                    self.server.seen.append(403)
                return self.respond({},code=403)
            super().do_GET()

    def do_POST(self):
        if self.headers.get('Host') != ORIGIN[7:]:
            return self.send_error(403)
        self.connection.settimeout(5)
        with self.server.lock:
            if not self.authorized():
                return self.respond({'error':'Sesión revocada o sin acceso'},code=403)
            super().do_POST()


def session(path):
    with closing(sqlite3.connect(path)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='sites'").fetchone():
            db.executescript((ROOT / 'fixture.sql').read_text(encoding='utf-8'))
        init(db)
        init_budget(db)
        workspace.initialize(db)
        identity=workspace.enroll(db,'luz')
    server = ThreadingHTTPServer(('127.0.0.1', PORT), DesktopHandler)
    server.db, server.origin, server.actor = str(path), ORIGIN, 'luz'
    server.grant, server.seen = MockGrant(actor='luz'), []
    server.lock = RLock()
    server.session = identity
    def dispatch(db,actor,data):
        action=data['action']
        if action in ('post','history_channel'):
            return workspace.chat(db,actor,data)
        if action in ('design','scene','parcel'):
            return workspace.design(db,actor,data)
        if action=='floor':
            return example(data.get('case'))
        if action in ('renew','revoke'):
            server.session=workspace.transition(db,server.session,actor,action)
        return dict(actor=actor,project='norte',generation=server.session[1],
                    active=action!='revoke',version='0.3.0',mobile='/mobile' in PUBLIC)
    server.dispatch=dispatch
    return server


if __name__ == '__main__':
    with TemporaryDirectory(prefix='sentry-local-') as tmp, session(Path(tmp) / 'demo.db') as app:
        thread = Thread(target=app.serve_forever, daemon=True)
        thread.start()
        try:
            print(ORIGIN + '/desktop', flush=True)
            sys.stdin.readline()
        finally:
            app.shutdown()
            thread.join()

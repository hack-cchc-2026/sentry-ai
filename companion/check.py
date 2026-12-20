from threading import Thread
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from urllib.error import HTTPError
from contextlib import closing
import subprocess
import sys
import sqlite3
from mock_api import make,MockGrant,apply
from test_drawing import drawing

def run(body):
    return subprocess.run([sys.argv[1],'--fixture-stdin'],input=body,capture_output=True)
with TemporaryDirectory() as folder:
    path=folder+'/fixture.sqlite3'
    server=make(path,0)
    Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/mock/v1/current'
    def read():
        with urlopen(url,timeout=3) as r:
            return run(r.read())
    assert b'vigente R4' in read().stdout
    with closing(sqlite3.connect(path)) as db:
        plan=apply(db,'luz','register',dict(revision='R5',origin='synthetic',text=drawing()))
        apply(db,'luz','publish',dict(revision='R5',previous='R4',sha256=plan['view']['sha256'],confirmed=True))
    updated=read()
    assert b'vigente R5' in updated.stdout and b'EL-01/R4/R5' in updated.stdout
    for override in [dict(actor='sol'),dict(project='sur'),dict(session_active=False),
                     dict(entitled=False),dict(enrolled=False),dict(version=0)]:
        server.grant=MockGrant(**override)
        try:
            read()
            raise AssertionError('expected denial')
        except HTTPError as error:
            assert error.code==(401 if 'session_active' in override else 403)
    for body in [b'',b'X'*300,b'SENTRY1 norte EL-01 R4 NO_LINKED_CAPTURE extra',b'bad\0']:
        assert run(body).returncode!=0
    for key in ('R5/R5','R5/','../R5','R6/R5','R5/hallazgo-','R4/R5/extra'):
        result=run(f'SENTRY2 norte EL-01 R5 ACK EL-01/{key} NO_LINKED_CAPTURE\n'.encode())
        assert result.returncode and not result.stdout
    server.shutdown()
    server.server_close()
    print('PASS mock R4/R5, six policy denials and ten invalid responses')

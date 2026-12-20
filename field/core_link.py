"""Trusted local fixture adapter for PR #1. No browser-supplied actor or scope."""
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile

BUILD = Path(__file__).resolve().parents[1]/'build'
DEFAULT = BUILD/'Release'/'sentry.exe' if os.name=='nt' and (BUILD/'Release'/'sentry.exe').is_file() else BUILD/'sentry'
BINARY = Path(os.environ.get('SENTRY_BIN', DEFAULT))
# Local site aliases retain existing field fixtures. Each maps to one core plan.
SCOPES = {('a','norte'):('demo-a','torre','instalaciones'),
          ('a','sur'):('demo-a','sur','instalaciones'),
          ('b','norte'):('demo-b','torre','instalaciones')}
ACTORS = {'ana':('a-inspector','inspector'), 'luz':('a-foreman','foreman'),
          'leo':('a-other-foreman','foreman'), 'sol':('b-foreman','foreman')}

def configure(db):
    db.execute('PRAGMA foreign_keys=ON')
    db.execute('PRAGMA trusted_schema=OFF')
    db.execute('PRAGMA synchronous=FULL')
    db.execute('PRAGMA busy_timeout=4000')

def bootstrap(db):
    configure(db)
    tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not tables:
        # Use the one canonical initializer even for the in-memory unit tests.
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'core.sqlite3'
            subprocess.run([str(BINARY),'--db',str(path),'init-fixture'],check=True,
                           stdout=subprocess.DEVNULL)
            source=sqlite3.connect(path)
            try:
                source.backup(db)
            finally:
                source.close()
    elif not {'revisions','actors','progress_baselines','observations'}<=tables:
        raise ValueError('Se requiere una base sintética nueva o del PR #1')
    with db:
        db.execute("""INSERT OR IGNORE INTO revisions VALUES ('demo-a','sur','instalaciones','R4',1)""")

def current_state(db,actor,scope):
    import json
    tenant,project,plan=SCOPES[scope]
    identity,role=ACTORS[actor]
    if not db.execute('SELECT 1 FROM actors WHERE tenant=? AND actor=? AND role=?',
                      (tenant,identity,role)).fetchone():
        raise ValueError('Sin permiso para esta obra')
    state=json.loads(db.execute('SELECT state FROM sites WHERE tenant=? AND site=?',scope).fetchone()[0])
    rows=db.execute('''SELECT revision,approved FROM revisions
                       WHERE tenant=? AND project=? AND plan=? ORDER BY rowid''',SCOPES[scope]).fetchall()
    approved=[rev for rev,flag in rows if flag]
    if len(approved)!=1:
        raise ValueError('Sin revisión vigente')
    state['current']=approved[0]
    state['archived']=[rev for rev,flag in rows if not flag]
    return state

def publish(db,scope,old,new):
    params=SCOPES[scope]
    changed=db.execute('''UPDATE revisions SET approved=0 WHERE tenant=? AND project=?
                           AND plan=? AND revision=? AND approved=1''',(*params,old))
    if changed.rowcount!=1:
        raise ValueError('Cambió el plano vigente')
    db.execute('INSERT INTO revisions VALUES(?,?,?,?,1)',(*params,new))

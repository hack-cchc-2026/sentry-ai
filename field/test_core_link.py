import json
from pathlib import Path
import sqlite3
import subprocess
from tempfile import TemporaryDirectory
import unittest
from core_link import BINARY
from field import init,apply
from test_drawing import drawing

class SharedPlan(unittest.TestCase):
    def cli(self,*args,code=0):
        r=subprocess.run([str(BINARY),'--db',str(self.path),*args],capture_output=True,text=True)
        self.assertEqual(r.returncode,code,r.stderr)
        return json.loads(r.stderr if code else r.stdout)

    def setUp(self):
        directory=TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path=Path(directory.name)/'site.sqlite3'
        self.cli('init-fixture')
        self.db=sqlite3.connect(self.path)
        self.addCleanup(self.db.close)
        init(self.db)

    def test_revision_boundary(self):
        target=['torre','instalaciones']
        activity=['bandeja-nivel-03','instalacion-bandejas','2026-01-15']
        obs=['a-inspector','observe',*target,'R4',*activity,'0','metre','proof','request']
        self.cli(*obs)
        proposal=apply(self.db,'luz','register',dict(revision='R5',previous='R4',text=drawing(),origin='fixture'))
        self.assertEqual(self.cli('a-viewer','progress',*target,'R4',*activity)['progress']['observed']['quantity'],0)
        apply(self.db,'luz','publish',dict(revision='R5',previous='R4',confirmed=True,sha256=proposal['view']['sha256']))
        self.assertEqual(self.cli('a-viewer','plan',*target)['revision'],'R5')
        self.assertEqual(self.cli('b-inspector','plan',*target)['revision'],'R9')
        self.assertTrue(self.cli(*obs)['replayed'])
        self.assertEqual(self.cli(*obs[:-1],'fresh',code=5)['error'],'stale_plan')
        self.assertEqual(self.cli('a-viewer','progress',*target,'R5',*activity,code=4)['error'],'progress_baseline_not_found')
        self.assertEqual(self.db.execute('SELECT count(*) FROM observations WHERE revision="R5"').fetchone()[0],0)
        self.assertEqual(self.db.execute('PRAGMA foreign_key_check').fetchall(),[])

    def test_missing_role(self):
        self.db.execute("UPDATE actors SET role='viewer' WHERE actor='a-foreman'")
        self.db.commit()
        with self.assertRaises(ValueError):
            apply(self.db,'luz','read',{})

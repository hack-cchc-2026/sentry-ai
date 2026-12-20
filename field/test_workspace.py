import sqlite3
import unittest
from field import init
import workspace as ws


class Workspace(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        init(self.db)
        ws.initialize(self.db)

    def test_enrollment(self):
        session=ws.enroll(self.db,'luz')
        for actor in ('sol','ana','leo'):
            with self.assertRaises(ValueError):
                ws.authorize(self.db,session,actor)
        updated=ws.transition(self.db,session,'luz','renew')
        with self.assertRaises(ValueError):
            ws.authorize(self.db,session,'luz')
        ws.authorize(self.db,updated,'luz')
        revoked=ws.transition(self.db,updated,'luz','revoke')
        for old in (updated,revoked):
            with self.assertRaises(ValueError):
                ws.authorize(self.db,old,'luz')
        self.assertEqual(self.db.execute("SELECT event FROM device_history ORDER BY rowid").fetchall(),
                         [('enroll',),('renew',),('revoke',)])

    def test_channels(self):
        message=dict(channel='general',action='post',body='Prueba')
        item=ws.chat(self.db,'luz',message)['messages'][0]
        for actor in ('leo','sol'):
            self.assertFalse(ws.chat(self.db,actor,dict(action='history_channel',channel='general'))['messages'])
            with self.assertRaises(ValueError):
                ws.chat(self.db,actor,dict(message,parent=item['id']))
        for action in ('post','history_channel'):
            with self.assertRaises(ValueError):
                ws.chat(self.db,'ana',dict(message,channel='ruido',action=action))
        result=ws.chat(self.db,'ana',dict(message,channel='planos',body='@SENTRY plano vigente'))
        self.assertEqual(result['messages'][-1]['citation'],'EL-01 R4')

    def test_version(self):
        data=dict(action='parcel',version=0,revision='R4',
                  parcel=dict(source='fictional',rol='test',folio='test',date='2026-01-01',ref='1'))
        ws.design(self.db,'luz',data)
        with self.assertRaises(ValueError):
            ws.design(self.db,'luz',data)
        for actor in ('sol','leo'):
            self.assertIsNone(ws.design(self.db,actor,dict(action='design'))['parcel'])
        with self.assertRaises(ValueError):
            ws.design(self.db,'ana',dict(data,version=1))
        with self.assertRaises(ValueError):
            ws.design(self.db,'luz',dict(action='scene',revision='R4',version=1,scene={}))

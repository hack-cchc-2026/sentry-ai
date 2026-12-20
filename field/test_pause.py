import sqlite3
import unittest
from field import apply,init

class Pause(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        init(self.db)

    def act(self,actor,action,**extra):
        return apply(self.db,actor,action,extra)

    def test_obsolete(self):
        for rev in ['R4','R77']:
            self.assertFalse(self.act('ana','open',revision=rev)['pauses'])
        for _ in range(2):
            alert,=self.act('ana','open',revision='R3')['pauses']
        item=alert['id']
        args=dict(id=item,revision='R4',note='Revisado en R4')
        with self.assertRaises(ValueError):
            self.act('luz','resolve',**args)
        first,=self.act('luz','ack',id=item)['pauses']
        retry,=self.act('luz','ack',id=item)['pauses']
        self.assertEqual(first['ack_utc'],retry['ack_utc'])
        self.assertLessEqual(first['created_utc'],first['ack_utc'])
        self.assertEqual(self.db.execute("SELECT count(*) FROM history WHERE action='ack'").fetchone()[0],1)
        with self.assertRaises(ValueError):
            self.act('luz','confirm',revision='R4')
        for actor in ['ana','leo','sol']:
            with self.assertRaises(ValueError):
                self.act(actor,'resolve',**args)
        with self.assertRaises(ValueError):
            self.act('luz','resolve',**{**args,'revision':'R3'})
        self.assertFalse(self.act('luz','resolve',**args)['pauses'])
        self.act('luz','confirm',revision='R4')
        with self.assertRaises(ValueError):
            self.act('ana','confirm',revision='R4')
        self.assertEqual(self.db.execute("SELECT actor,item FROM history WHERE action='resolve'").fetchall(),
                         [('luz',item)])
        self.assertIn('obsoleto',self.act('ana','open',revision='R3')['status'])

    def test_discrepancy(self):
        self.assertFalse(self.act('ana','finding',phase='Antes')['pauses'])
        args=dict(id='1',revision='R4',reason='Trazado distinto en el pasillo')
        with self.assertRaises(ValueError):
            self.act('ana','discrepancy',**args)
        for _ in range(2):
            a,=self.act('luz','discrepancy',**args)['pauses']
        self.assertEqual(a['reason'],args['reason'])
        self.assertFalse(self.act('sol','read')['pauses'])
        self.act('luz','request',id='1')
        self.act('ana','correct',id='1',note='Cambio sintético')
        self.assertTrue(self.act('luz','review',id='1')['pauses'])

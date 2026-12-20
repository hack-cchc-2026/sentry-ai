import sqlite3
import unittest
from field import init
from materials import record,dossier,init_materials
from budget import compare


class Lots(unittest.TestCase):
    def test_two_lots(self):
        db=sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        init(db)
        init_materials(db)
        for lot in ('A','A','B'):
            record(db,'ana',lot,'receive','in-'+lot,material='panel',quantity=10)
        record(db,'luz','A','ack','ack')
        release=dict(spec='PANEL-R2',reason='Revisión de prueba',evidence='doc-B')
        with self.assertRaises(ValueError):
            record(db,'luz','A','release','bad',**release)
        with self.assertRaises(ValueError):
            record(db,'ana','A','install','bad',zone='sur',quantity=2)
        record(db,'ana','B','inspect','inspect',spec='PANEL-R2',evidence='doc-B',matches=True)
        for other in ('leo','sol'):
            with self.assertRaises(ValueError):
                dossier(db,other,'B')
            with self.assertRaises(ValueError):
                record(db,other,'B','release','bad',**release)
        record(db,'luz','B','release','ok',**release)
        for _ in range(2):
            record(db,'ana','B','install','use',zone='P1',quantity=3)
        a,b=[dossier(db,'luz',lot) for lot in 'AB']
        self.assertEqual(b['events'][-1]['details']['zone'],'P1')
        self.assertEqual(b['events'][-1]['balance'],7)
        cut=b['stock']['libre']
        data=dict(moneda='CLP',base='neto sin IVA',inicial=0,corte=cut,necesario=cut,precios={},
                  elementos=[dict(id='x',material='panel',unidad='ud',antes=0,después=8,rehacer=0)])
        line=compare(data,[a['stock'],b['stock']])['bodega'][0]
        self.assertEqual((line['físico'],line['disponible_apto']),(17,7))
        record(db,'luz','B','correct','fix',quantity=6,reason='Recuento')
        corrected=dossier(db,'ana','B')
        self.assertEqual([e['balance'] for e in corrected['events']],[10,10,10,7,6])
        self.assertFalse(corrected['stock']['apto'])

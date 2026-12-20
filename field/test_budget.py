from pathlib import Path
from unittest import TestCase
import sqlite3
import json
from seed_house import seed
from budget import handle,compare
from field import apply

class Budget(TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        seed(self.db)
        self.data=json.loads(Path(__file__).with_name('house.json').read_text(encoding='utf-8'))
        self.line=self.data['elementos'][0]
        self.price=self.data['precios']['panel']

    def call(self,action='estimate',actor='luz'):
        return handle(self.db,actor,action,dict(input=self.data,id='casa-1'))

    def test_house(self):
        r=self.call()
        cost=r['presupuesto']
        self.assertEqual((cost['inicial'],cost['total'],cost['diferencia']),(20000,30000,10000))
        self.assertEqual((cost['stock_conocido'],cost['compras_conocidas'],cost['pago_materiales_hoy']),(4000,4000,4000))
        self.assertEqual(r['bodega'][0]['proyectado'],-2)

    def test_reserved(self):
        m=self.call()['bodega'][0]
        self.assertEqual((m['físico'],m['reservas'],m['disponible_apto'],m['reutilizable_incluido']),(6,2,2,1))
        self.assertEqual(m['faltante'],2)
        self.db.execute("UPDATE warehouse SET payload='{}' WHERE tenant='b' OR site='sur'")
        self.db.commit()
        self.assertEqual(self.call()['bodega'][0],m)

    def test_no_price(self):
        del self.price['compra']
        r=self.call()['presupuesto']
        self.assertEqual(r['subtotal_conocido'],26000)
        self.assertIsNone(r['total'])
        self.assertIsNone(r['pago_materiales_hoy'])
        self.assertEqual(r['estado'],'Costo por cotizar')
        self.line['después']=2
        self.assertEqual(self.call()['presupuesto']['total'],26000)
        self.price['stock']=None
        self.assertIsNone(self.call()['presupuesto']['total'])

    def test_manual(self):
        self.line['después']=None
        r=self.call()
        self.assertIsNone(r['bodega'][0]['demanda'])
        self.assertIsNone(r['presupuesto']['total'])
        self.assertEqual(r['cambios'][0]['estado'],'Metrado pendiente')

    def test_aggregate(self):
        self.data['elementos'].append(dict(self.line,id='pieza-1',antes=3,después=2,rehacer=1))
        self.price['pago']='2026-05-10'
        r=self.call()
        self.assertEqual(r['cambios'][1]['quitar'],1)
        self.assertEqual(r['bodega'][0]['faltante'],3)
        self.assertEqual(r['presupuesto']['pago_materiales_hoy'],0)
        self.assertEqual(r['presupuesto']['diferencia'],12000)

    def test_save(self):
        prior=list(self.db.execute('SELECT * FROM warehouse'))
        self.call('save')
        self.call('save')
        self.assertEqual(len(self.call('requests')),1)
        self.assertEqual(self.call('requests',actor='leo'),[])
        self.assertEqual(self.call('requests',actor='sol'),[])
        self.assertEqual(list(self.db.execute('SELECT * FROM warehouse')),prior)
        self.assertEqual(self.db.execute("SELECT count(*) FROM history WHERE action='solicitud_sin_aprobar'").fetchone()[0],1)
        state=apply(self.db,'luz','read',{})
        self.assertEqual(state['current'],'R4')
        self.data['inicial']=3
        with self.assertRaises(ValueError):
            self.call('save')
        with self.assertRaises(ValueError):
            self.call(actor='ana')
        with self.assertRaises(ValueError):
            self.call(actor='sol')
        apply(self.db,'luz','publish',dict(previous='R4',revision='R5',
              confirmed=True,sha256=state['plans']['R5']['sha256']))
        with self.assertRaises(ValueError):
            self.call()

    def test_invalid(self):
        for key,bad in [('moneda','USD'),('base','IVA incluido'),('inicial',-1),('vigente','R3')]:
            original=self.data[key]
            self.data[key]=bad
            with self.assertRaises(ValueError):
                self.call()
            self.data[key]=original
        self.line['unidad']='m'
        with self.assertRaises(ValueError):
            self.call()

    def test_no_stock_record(self):
        self.db.execute('DELETE FROM warehouse')
        self.db.commit()
        result=self.call()
        self.assertIsNone(result['bodega'][0]['faltante'])
        self.assertIsNone(result['presupuesto']['total'])

    def test_revoked(self):
        self.db.execute("UPDATE actors SET role='viewer' WHERE actor='a-foreman'")
        self.db.commit()
        for op in ('requests','estimate','save'):
            with self.assertRaises(ValueError):
                self.call(op)

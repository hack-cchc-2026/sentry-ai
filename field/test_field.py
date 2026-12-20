import unittest
import io
from field import apply,init,sqlite3
import ezdxf

class Site(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        init(self.db)

    def call(self,actor,action,**data):
        return apply(self.db,actor,action,data)

    def test_alert(self):
        for rev,label in [('R4','vigente'),('R9','desconocida'),('R3','obsoleto'),('R3','obsoleto')]:
            r=self.call('ana','open',revision=rev)
            self.assertIn(label,r['status'])
            self.assertFalse(r['alerts'])
        alert,=self.call('luz','read')['alerts']
        for actor in ['ana','sol','leo']:
            self.assertFalse(self.call(actor,'read')['alerts'])
            with self.assertRaises(ValueError):
                self.call(actor,'ack',id=alert['id'])
        for _ in range(2):
            self.assertTrue(self.call('luz','ack',id=alert['id'])['alerts'][0]['ack'])
        self.call('ana','open',revision='R3')
        self.assertEqual(len(self.call('luz','read')['alerts']),1)

    def test_review(self):
        self.call('ana','finding',phase='Antes')
        for actor in ['sol','leo','ana']:
            with self.assertRaises(ValueError):
                self.call(actor,'request',id='1')
        self.call('luz','request',id='1')
        self.call('ana','correct',id='1',note='Ajuste de prueba')
        self.assertEqual(self.call('luz','review',id='1')['findings'][0]['state'],'En reinspección')
        self.assertEqual(self.db.execute('select count(*) from history').fetchone()[0],4)

    def test_dxf(self):
        doc=ezdxf.new('R2010',units=4)
        doc.modelspace().add_line((0,0),(100,0))
        out=io.StringIO()
        doc.write(out)
        for rev in ['R5','R6']:
            r=self.call('luz','register',origin='fixture',revision=rev,text=out.getvalue())
            self.assertEqual(r['plans'][rev]['unit'],'mm')
            self.assertEqual(r['current'],'R4')
        for rev,text in [('R6',out.getvalue()),('R7','invalid')]:
            with self.assertRaises(ValueError):
                self.call('luz','register',origin='fixture',revision=rev,text=text)
        self.assertFalse(self.call('sol','read')['plans'])

    def test_local(self):
        from assistant_local import retrieve,provider_options
        self.call('ana','finding',phase='Durante')
        for actor in ['ana','sol','leo']:
            state=self.call(actor,'read')
            self.assertEqual(bool(retrieve(self.db,actor,'evidencia')),actor=='ana')
            self.assertIn(state['current'],retrieve(self.db,actor,'plano vigente')[0]['reference'])
            self.assertFalse(retrieve(self.db,actor,'clima de mañana'))
        self.assertFalse(provider_options()['remote_enabled'])

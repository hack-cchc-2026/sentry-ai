import io
import sqlite3
import unittest
import ezdxf
from field import apply,init,export_info

def drawing(units=4,z=0):
    doc=ezdxf.new('R2010',units=units)
    doc.modelspace().add_line((0,0),(100,0,z))
    doc.modelspace().add_line((100,0),(100,80))
    out=io.StringIO()
    doc.write(out)
    return out.getvalue()

class Drawing(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        init(self.db)
        self.text=drawing()

    def register(self,revision,previous):
        view=apply(self.db,'luz','register',dict(revision=revision,previous=previous,
                   text=self.text,origin='Exportación sintética'))['view']
        return dict(revision=revision,previous=previous,sha256=view['sha256'],confirmed=True)

    def test_approval(self):
        request=self.register('R5','R4')
        self.assertEqual(self.db.execute('SELECT original FROM drawings').fetchone()[0],self.text)
        for actor in ['ana','sol','leo']:
            self.assertFalse(apply(self.db,actor,'read',{})['plans'])
            with self.assertRaises(ValueError):
                apply(self.db,actor,'publish',request)
        for bad in [dict(confirmed=False),dict(previous='R3'),dict(sha256='other')]:
            with self.assertRaises(ValueError):
                apply(self.db,'luz','publish',{**request,**bad})
        self.assertEqual(apply(self.db,'ana','read',{})['current'],'R4')
        conflict=self.register('R6','R4')
        apply(self.db,'luz','publish',request)
        with self.assertRaises(ValueError):
            apply(self.db,'luz','publish',conflict)
        self.assertEqual(apply(self.db,'ana','open',{'revision':'R5'})['view']['unit'],'mm')
        self.assertEqual(apply(self.db,'sol','read',{})['current'],'R9')

    def test_alert_after_two_publications(self):
        for old,new in [('R4','R5'),('R5','R6')]:
            apply(self.db,'luz','publish',self.register(new,old))
            for rev in ['R4',old]:
                response=apply(self.db,'ana','open',dict(revision=rev))
                self.assertIsNone(response['view'])
                self.assertIn('obsoleto',response['status'])
            if new=='R5':
                apply(self.db,'luz','ack',dict(id='EL-01/R4/R5'))
        s=apply(self.db,'luz','read',{})
        self.assertEqual([a['ack'] for a in s['alerts']],[True,False,False])
        self.assertEqual(s['plans']['R5']['state'],'Plano obsoleto')
        self.assertEqual(self.db.execute("SELECT item FROM history WHERE action='publish'").fetchall(),
                         [('R5',),('R6',)])

    def test_inputs(self):
        self.assertEqual(export_info(drawing(6))['unit'],'m')
        for bad in ['%PDF','AC1032',drawing(1),drawing(4,1)]:
            with self.assertRaises(ValueError):
                export_info(bad)

"""Local logic tests. No network listeners or device access."""
import unittest
from server import validate


class TestScene(unittest.TestCase):
    reference = dict(active='A',height=300,width=51.9,depth=51.9,crown=32,twist=0,
                     taper=0,finish='hielo')

    def test_valid(self):
        for finish in ('hielo','bronce','plata','grafito'):
            item=dict(self.reference,active='B',height=320.5,finish=finish,twist=-70)
            self.assertEqual(validate(item),item)

    def test_closed_fields(self):
        for bad in [[],None,{'scene':self.reference},dict(self.reference,notes='file'),
                    dict(self.reference,active='unknown'),dict(self.reference,finish='url'),
                    dict(self.reference,height=True),dict(self.reference,taper=False),
                    dict(self.reference,twist=1.01),dict(self.reference,height=300.2),
                    dict(self.reference,width=121),dict(self.reference,crown=0),
                    dict(self.reference,depth='40'),dict(self.reference,width=float('nan')),
                    dict(self.reference,width=float('inf'))]:
            with self.subTest(scene=bad), self.assertRaises(ValueError):
                validate(bad)


if __name__=='__main__':
    unittest.main()

import unittest
from floor import example, assess, POLICY

class Floor(unittest.TestCase):
    def test_registered_axes(self):
        self.assertIsNone(example('level')['fall_deg'])
        for case,sign,side in [('left',1,'izquierda'),('right',-1,'derecha')]:
            result=example(case)
            self.assertAlmostEqual(result['x_pct'],sign*2)
            self.assertAlmostEqual(result['y_pct'],.6)
            self.assertEqual(result['side'],side)
            self.assertAlmostEqual(result['height_m'],.14)
        self.assertAlmostEqual(example('left')['fall_deg'],253.3007558,places=5)
        self.assertAlmostEqual(example('noisy')['x_pct'],-2,delta=.1)
        self.assertIn('indeterminado',example('limit')['status'])

    def test_control(self):
        for case in ('tilted','unstable','unscaled','occluded'):
            self.assertFalse(example(case)['measurable'])
        control=dict(frame='site-xyz',units='m',scale=True,pose=True,gravity=True,control=True)
        points=[(x,y,.2) for x in range(4) for y in range(4)]
        result=assess([points]*3,registration=control,policy=POLICY)
        self.assertIsNone(result['height_m'])
        self.assertFalse(assess([points],registration=control,policy=POLICY)['measurable'])

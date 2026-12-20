from copy import deepcopy
import sqlite3
import unittest
from field import apply,init
from wall import PLAN,assess,fixture,sample

class WallGeometry(unittest.TestCase):
    def test_signed(self):
        for case,expected in [('right',60),('left',-60),('aligned',0),('small',8),('border',21)]:
            r=sample(PLAN['scope'],'R4',case)
            self.assertEqual(r['measurement']['midpoint_mm'],expected)
            self.assertEqual(r['review'],abs(expected)>22)
            self.assertFalse(r['clearance'])
        self.assertEqual(sample(PLAN['scope'],'R4','border')['status'],'uncertain')

    def test_tolerance_contact(self):
        for x in (18,18-1e-12,22,22+1e-12):
            obs=fixture('right')
            obs['corners']=[(x,y,z) for _,y,z in obs['corners']]
            self.assertEqual(assess(PLAN,obs,'R4')['status'],'uncertain')

    def test_rotation(self):
        m=sample(PLAN['scope'],'R4','rotated')
        self.assertEqual(m['measurement']['corner_mm'],[-45,45,45,-45])
        self.assertEqual(m['measurement']['midpoint_mm'],0)
        self.assertAlmostEqual(m['measurement']['yaw_deg'],1.718358,places=5)
        self.assertTrue(m['review'])

    def test_block(self):
        for case in ['scale','coverage','alignment','old','image','policy']:
            with self.subTest(case=case):
                result=sample(PLAN['scope'],'R4',case)
                self.assertIsNone(result['measurement'])
                self.assertFalse(result['review'])
        for bad in [dict(frame='wrong'),dict(authorized=False),dict(element='M-02'),
                    dict(coverage=.94),dict(controls=[]),dict(mm_per_unit=1.1),
                    dict(uncertainty_mm=10),dict(mm_per_unit=float('nan'))]:
            obs={**fixture('right'),**bad}
            self.assertIsNone(assess(PLAN,obs,'R4')['measurement'])
        obs=fixture('right')
        obs['corners'][0]=(60,400,0)
        self.assertIsNone(assess(PLAN,obs,'R4')['measurement'])

    def test_metric_scale_and_control(self):
        obs=fixture('left')
        original=deepcopy(obs)
        for key in ('corners','controls'):
            obs[key]=[[v/1000 for v in p] for p in obs[key]]
        obs['mm_per_unit']=1000
        obs['controls'][0][0]=.002
        before=deepcopy(obs)
        m=assess(PLAN,obs,'R4')['measurement']
        self.assertEqual(m['residual_mm'],2)
        self.assertEqual(m['uncertainty_mm'],4)
        self.assertEqual(m['midpoint_mm'],-60)
        self.assertEqual(obs,before)
        self.assertEqual(original,fixture('left'))

class WallRoute(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        init(self.db)

    def test_authority(self):
        for actor in ['sol','leo']:
            with self.assertRaises(ValueError):
                apply(self.db,actor,'wall',{'case':'right'})
        for case in ['old','aligned','image','scale','border','policy','small']:
            with self.assertRaises(ValueError):
                apply(self.db,'ana','wall_review',dict(case=case,revision='R4'))
        with self.assertRaises(ValueError):
            apply(self.db,'ana','wall_review',dict(case='right',revision='R4',tolerance_mm=0))
        with self.assertRaises(ValueError):
            apply(self.db,'ana','wall_review',dict(case='right',revision='R5'))
        self.assertFalse(apply(self.db,'luz','read',{})['alerts'])

    def test_review(self):
        apply(self.db,'ana','wall',dict(case='right'))
        self.assertFalse(apply(self.db,'luz','read',{})['alerts'])
        for _ in range(2):
            r=apply(self.db,'ana','wall_review',dict(case='right',revision='R4'))
            self.assertEqual(len(r['pauses']),1)
        alert,=apply(self.db,'luz','read',{})['alerts']
        self.assertEqual(alert['wall']['measurement']['midpoint_mm'],60)
        self.assertFalse(apply(self.db,'sol','read',{})['alerts'])
        with self.assertRaises(ValueError):
            apply(self.db,'luz','confirm',dict(revision='R4'))
        self.db.execute("UPDATE revisions SET approved=0 WHERE tenant='demo-a' AND revision='R4'")
        self.db.execute("INSERT INTO revisions VALUES('demo-a','torre','instalaciones','R5',1)")
        self.db.commit()
        self.assertIsNone(apply(self.db,'ana','wall',dict(case='right'))['wall']['measurement'])
        with self.assertRaises(ValueError):
            apply(self.db,'ana','wall_review',dict(case='right',revision='R4'))

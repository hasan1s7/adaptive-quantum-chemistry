"""Adversarial policy properties; independent of archived label outcomes."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_competitive_sets import screen, evaluate


class CompetitiveAuditTests(unittest.TestCase):
    def test_graph_can_retain_nonwinner_from_every_model(self):
        # A compromise can be possible under difference bounds without being
        # the minimum of any individual model. This falsifies graph==union.
        sets, diag = screen(['a','b','c'], [[0,2],[2,0],[1.5,1.5]], ['x','y'], 0, 0)
        self.assertEqual(sets['union_window'], {0,1})
        self.assertEqual(sets['difference_graph'], {0,1,2})
        self.assertEqual(diag['closure_max_change'], 0)

    def test_model_specific_offsets_leave_every_policy_unchanged(self):
        ids=['a','b','c']; x=[[0,2,1],[2,0,3],[1.5,1.5,2]]
        y=[[p[0]+2048,p[1]-512,p[2]+4] for p in x]
        a,_=screen(ids,x,['x','y','z'],0.25,1e-12)
        b,_=screen(ids,y,['x','y','z'],0.25,1e-12)
        self.assertEqual(a,b)

    def test_boundary_ties_are_retained(self):
        sets,_=screen(['a','b'],[[0,0],[0.02,0.02]],['x','y'],0.02,0)
        self.assertEqual(sets['difference_graph'],{0,1})
        self.assertEqual(sets['union_window'],{0,1})

    def test_references_cannot_change_policy_actions(self):
        p=dict(pool='p',group='g',split='development',ids=['a','b','c'],
               models=['x','y'],predictions=[[0,0],[1,1],[2,2]],reference=[0,1,2],unit='arbitrary')
        a,_=evaluate(p,0.1,1e-12)
        p['reference']=[2,1,0]
        b,_=evaluate(p,0.1,1e-12)
        self.assertEqual([r['retained_ids'] for r in a],[r['retained_ids'] for r in b])
        self.assertNotEqual([r['complete_retention'] for r in a],[r['complete_retention'] for r in b])

    def test_unanimous_wrong_models_are_not_a_physical_certificate(self):
        p=dict(pool='p',group='g',split='development',ids=['a','b'],models=['x','y'],
               predictions=[[0,0],[1,1]],reference=[1,0],unit='arbitrary')
        rows,_=evaluate(p,0,1e-12)
        row=next(r for r in rows if r['policy']=='difference_graph')
        self.assertFalse(row['complete_retention'])
        self.assertEqual(row['missed_competitive_ids'],['b'])

    def test_invalid_numbers_and_dimensions_fail_closed(self):
        for delta,eps in [(math.nan,0),(0,math.nan),(math.inf,0),(0,-1)]:
            with self.assertRaises(ValueError):
                screen(['a'],[[0]],['x'],delta,eps)
        with self.assertRaises(ValueError): screen(['a'],[[math.nan]],['x'],0,0)
        with self.assertRaises(ValueError): screen(['a'],[[0,1]],['x'],0,0)
        with self.assertRaises(ValueError): screen(['a','a'],[[0],[1]],['x'],0,0)

    def test_model_union_can_miss_reference_minimum(self):
        p=dict(pool='p',group='g',split='development',ids=['a','b','c'],models=['x','y'],
               predictions=[[0,2],[2,0],[3,3]],reference=[1,2,0],unit='arbitrary')
        rows,_=evaluate(p,0,1e-12)
        row=next(r for r in rows if r['policy']=='union_window')
        self.assertFalse(row['exact_minimum_retained'])
        self.assertEqual(row['retained'],2)


if __name__ == '__main__': unittest.main(verbosity=2)

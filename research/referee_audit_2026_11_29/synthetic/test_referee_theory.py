"""Adversarial certificate and work-accounting tests; no DFT or external calls."""
import copy
import math
import os
from pathlib import Path
import random
import sys
import unittest

from guarded_replay import load_frozen, choose_guarded, expected_unique_cost, simulate_guarded

REPO=Path(os.environ.get('ERKIDU_REPO',Path(__file__).resolve().parents[3]))
FROZEN=Path(os.environ.get('ERKIDU_FROZEN_SOURCE',REPO/'inputs/blindspot_source/run_research.py'))
sys.path.insert(0,str(REPO/'research/certificates'))
from relative_energy_certificate import DifferenceBounds
old=load_frozen(FROZEN)


class RefereeTests(unittest.TestCase):
    def test_invalid_numerical_tolerance_cannot_exclude_only_candidate(self):
        graph=DifferenceBounds.create(1,[])
        for tol in (float('nan'),float('inf'),-float('inf'),-1):
            with self.subTest(tol=tol), self.assertRaises(ValueError):
                graph.retention_certificate(0,numerical_tolerance=tol)
        self.assertEqual(graph.retention_certificate(0)['retained_nodes'],[0])

    def test_ensemble_max_closure_equals_unanimity_dominance(self):
        rng=random.Random(29112026)
        for _ in range(120):
            n=rng.randrange(2,10)
            predictions=[[rng.randint(-100,100)/10 for _ in range(n)] for _ in range(3)]
            edges=[(i,j,max(f[j]-f[i] for f in predictions)) for i in range(n) for j in range(n) if i!=j]
            graph=DifferenceBounds.create(n,edges)
            d,_=graph.closure()
            for i,j,w in edges:
                self.assertAlmostEqual(d[i][j],w,places=9)
            for delta in (0,.5,2):
                got=set(graph.retention_certificate(delta)['retained_nodes'])
                expected={i for i in range(n) if not any(all(f[i]>f[j]+delta+1e-10 for f in predictions) for j in range(n))}
                union={i for f in predictions for i in range(n) if f[i]<=min(f)+delta+1e-10}
                self.assertEqual(got,expected)
                self.assertTrue(union<=got)

    def test_union_window_can_be_strictly_smaller_than_graph(self):
        preds=[[0,2,1],[2,0,1]]
        graph=DifferenceBounds.create(3,[(i,j,max(f[j]-f[i] for f in preds)) for i in range(3) for j in range(3) if i!=j])
        self.assertEqual(graph.retention_certificate(0)['retained_nodes'],[0,1,2])
        self.assertEqual({i for f in preds for i in range(3) if f[i]==min(f)},{0,1})

    def test_unique_work_score_matches_independent_quadrature(self):
        state=old.PolicyState([0,.1,.2,.04],[-.05,.02,.10,.04],[.05,.18,.30,.04],{3},.025)
        for i in (0,1,2):
            costs=[]
            for t in range(6000):
                y=state.lower[i]+(t+.5)/6000*(state.upper[i]-state.lower[i])
                after=copy.deepcopy(state)
                old.update(after,i,y)
                costs.append(len(after.queried|set(old.retained(after))))
            self.assertAlmostEqual(expected_unique_cost(state,i,old),sum(costs)/len(costs),delta=.001)

    def test_budget_guard_and_complete_retention_on_valid_bounds(self):
        rng=random.Random(29311)
        for _ in range(60):
            case=old.generate_case(rng,'offset')
            for policy in ('boundary','widest','cheap_top','random','union_cost'):
                records,_=simulate_guarded(case,policy,.020,71,False,old)
                for r in records:
                    self.assertTrue(r['full_retention'])
                    self.assertLessEqual(r['total_queries_if_verify_shortlist'],r['initial_retained'])

    def test_guard_stops_before_excluded_candidate(self):
        state=old.PolicyState([0,1,2],[0,1,2],[.01,1.01,2.01],set(),.02)
        for policy in ('boundary','widest','cheap_top','random'):
            i=choose_guarded(state,policy,random.Random(1),old)
            self.assertEqual(i,0)
        old.update(state,0,0)
        self.assertIsNone(choose_guarded(state,'boundary',random.Random(1),old))

    def test_hidden_misspecification_is_not_cured_by_cost_guard(self):
        state=old.PolicyState([0,.2],[-.01,.19],[.01,.21],set(),.02)
        labels=[0,-1]
        i=choose_guarded(state,'boundary',random.Random(1),old)
        self.assertEqual(i,0)
        old.update(state,i,labels[i])
        self.assertFalse(state.observed_coverage_breach)
        self.assertIsNone(choose_guarded(state,'boundary',random.Random(1),old))
        self.assertFalse(old.score_retention(labels,old.retained(state),state.delta)['full_retention'])

if __name__=='__main__':
    unittest.main(verbosity=2)

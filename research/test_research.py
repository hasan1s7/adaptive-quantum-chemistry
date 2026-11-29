"""Substantive invariants: hidden labels, conditional retention, cost and scoring."""
import copy
import random
import unittest
from run_research import PolicyState, ExactOracle, choose_query, retained, update, hypothetical_survivors, score_retention, generate_case, simulate_case, POLICIES

class ScientificInvariants(unittest.TestCase):
    def test_simultaneous_coverage_implies_complete_retention(self):
        rng=random.Random(774)
        for _ in range(400):
            labels=[rng.uniform(-3,4) for _ in range(12)]
            state=PolicyState(labels.copy(),[y-rng.random() for y in labels],[y+rng.random() for y in labels],set(),rng.random())
            for _ in range(4):
                self.assertTrue(score_retention(labels,retained(state),state.delta)["full_retention"])
                before=set(retained(state))
                i=choose_query(state,"boundary",rng)
                update(state,i,labels[i])
                self.assertTrue(set(retained(state)) <= before)

    def test_unqueried_labels_do_not_change_next_action(self):
        state=PolicyState([0.01,0.04,0.07],[-.03,0.0,0.01],[.05,.08,.13],set(),.025)
        for policy in POLICIES:
            a=copy.deepcopy(state);b=copy.deepcopy(state)
            first_a=choose_query(a,policy,random.Random(7))
            first_b=choose_query(b,policy,random.Random(7))
            self.assertEqual(first_a,first_b)
            labels_a=[.01,.04,.07];labels_b=[.02,.06,.12]
            labels_b[first_a]=labels_a[first_a]
            oa=ExactOracle(labels_a,2);ob=ExactOracle(labels_b,2)
            update(a,first_a,oa.query(first_a));update(b,first_b,ob.query(first_b))
            self.assertEqual(choose_query(a,policy,random.Random(9)),choose_query(b,policy,random.Random(9)))

    def test_translation_invariance(self):
        case=generate_case(random.Random(73),"offset")
        shifted=copy.deepcopy(case)
        shifted["centers"]=[x+100 for x in case["centers"]]
        shifted["labels"]=[x+100 for x in case["labels"]]
        for policy in POLICIES:
            ra,ta=simulate_case(case,policy,.025,19,trace=True)
            rb,tb=simulate_case(shifted,policy,.025,19,trace=True)
            self.assertEqual([x['query_index'] for x in ta],[x['query_index'] for x in tb])
            self.assertEqual(ra,rb)

    def test_budget_enforced_and_duplicates_rejected(self):
        o=ExactOracle([0.,1.,2.],1)
        self.assertEqual(o.query(0),0.)
        with self.assertRaises(RuntimeError):o.query(1)
        o=ExactOracle([0.,1.],2);o.query(0)
        with self.assertRaises(RuntimeError):o.query(0)

    def test_analytic_hypothetical_score_matches_quadrature(self):
        s=PolicyState([0.,.1,.2],[-.05,.02,.10],[.05,.18,.30],set(),.025)
        for i in range(3):
            samples=4000
            total=0
            for t in range(samples):
                x=s.lower[i]+(t+.5)/samples*(s.upper[i]-s.lower[i])
                v=copy.deepcopy(s);update(v,i,x)
                total+=len(retained(v))
            self.assertAlmostEqual(hypothetical_survivors(s,i),total/samples,delta=.001)

    def test_observed_invalid_bound_falls_back_to_retain_all(self):
        s=PolicyState([0.,.2],[-.01,.19],[.01,.21],set(),.025)
        self.assertEqual(retained(s),[0])
        update(s,1,.005)
        self.assertTrue(s.observed_coverage_breach)
        self.assertEqual(retained(s),[0,1])

    def test_common_offsets_are_invisible_to_local_force_and_curvature(self):
        case=generate_case(random.Random(9),"offset")
        self.assertTrue(any(abs(a-b)>.01 for a,b in zip(case["labels"],case["centers"])))
        self.assertEqual(sum(case["force_errors"]),0)
        self.assertEqual(sum(case["curvature_errors"]),0)

if __name__=="__main__":unittest.main()

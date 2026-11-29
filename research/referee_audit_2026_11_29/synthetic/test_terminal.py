import unittest
import os
from pathlib import Path
from guarded_replay import load_frozen
from terminal_audit import finish_verification

old=load_frozen(Path(os.environ.get('ERKIDU_FROZEN_SOURCE',Path(__file__).resolve().parents[2]/'recovered/blindspot_source/run_research.py')))


class TerminalTests(unittest.TestCase):
    def test_hidden_omitted_label_not_queried_without_breach(self):
        oracle=old.ExactOracle([0,-1],2)
        result=finish_verification([-.01,.19],[.01,.21],[],[0],oracle)
        self.assertEqual(result['all_queried'],[0])
        self.assertFalse(result['fallback'])
        self.assertEqual(result['retained'],[0])
        self.assertFalse(old.score_retention([0,-1],result['retained'],.02)['full_retention'])

    def test_terminal_breach_forces_all_and_charges_every_input(self):
        oracle=old.ExactOracle([.5,-1,.2],3)
        result=finish_verification([-.01,.19,.19],[.01,.21,.21],[],[0],oracle)
        self.assertTrue(result['fallback'])
        self.assertEqual(result['retained'],[0,1,2])
        self.assertEqual(result['total_unique_queries'],3)
        self.assertEqual(result['observed_breach_indices'],[0])

    def test_preacquired_is_counted_once(self):
        oracle=old.ExactOracle([0,.01,.2],3)
        result=finish_verification([-.01,0,.19],[.01,.02,.21],[0],[0,1],oracle)
        self.assertEqual(result['all_queried'],[0,1])
        self.assertEqual(result['terminal_queries'],[1])
        self.assertEqual(result['total_unique_queries'],2)
        self.assertFalse(result['fallback'])


if __name__=='__main__':unittest.main(verbosity=2)

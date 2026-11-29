from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
from exact_spectral_screen import exact_symmetric_matrix
from integer_congruence import certify,verify,clear_denominators,int_hash


class IntegerCongruenceTests(unittest.TestCase):
    def test_exact_congruence_and_independent_reconstruction(self):
        h=exact_symmetric_matrix([[2,1,1],[1,2,1],[1,1,2]])
        proof=certify(h,F(1,2))
        self.assertTrue(proof['certified']);self.assertEqual(proof['method'],'exact_integer_congruence')
        self.assertTrue(verify(h,proof))

    def test_general_rational_shift(self):
        h=exact_symmetric_matrix([[F(7,3),F(2,5)],[F(2,5),F(11,7)]])
        proof=certify(h,F(13,10));self.assertTrue(proof['certified'])
        self.assertEqual(proof['method'],'exact_integer_congruence');self.assertTrue(verify(h,proof))

    def test_indefinite_singular_and_exact_tie_retained(self):
        for h,t in [([[1,2],[2,1]],0),([[1,1],[1,1]],0),([[1,0],[0,2]],1),([[0,0],[0,10]],9)]:
            self.assertFalse(certify(exact_symmetric_matrix(h),t)['certified'])

    def test_numerical_witness_is_not_trusted(self):
        h=exact_symmetric_matrix([[1,2],[2,1]])
        with patch('integer_congruence.np.linalg.cholesky',return_value=np.eye(2)):
            with patch('integer_congruence.np.linalg.solve',return_value=np.eye(2)):
                self.assertFalse(certify(h,0)['certified'])

    def test_proof_mutation_is_rejected(self):
        h=exact_symmetric_matrix([[2,1,1],[1,2,1],[1,1,2]])
        proof=certify(h,F(1,2));bad=deepcopy(proof)
        bad['strict_row_margins'][0]=str(int(bad['strict_row_margins'][0])+1)
        self.assertFalse(verify(h,bad))
        bad=deepcopy(proof);bad['q_integer'][0][0]=str(int(bad['q_integer'][0][0])+1)
        self.assertFalse(verify(h,bad))

    def test_singular_proposed_congruence_cannot_certify(self):
        h=exact_symmetric_matrix([[2,1,1],[1,2,1],[1,1,2]])
        with patch('integer_congruence.np.linalg.solve',return_value=np.zeros((3,3))):
            self.assertFalse(certify(h,F(1,2))['certified'])

    def test_denominator_clearing_is_exact(self):
        q=[[F(1,3),F(7,16)],[F(-9,7),F(1,2**80)]]
        integers,scale=clear_denominators(q)
        self.assertGreater(scale,0)
        self.assertEqual([[F(x,scale) for x in row] for row in integers],q)


if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(IntegerCongruenceTests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    Path(__file__).with_name('integer_test_results.json').write_text(json.dumps(dict(tests=result.testsRun,
      failures=len(result.failures),errors=len(result.errors),
      scope='Exact integer congruence implementation and deliberately corrupted/untrusted witness handling'),indent=2)+'\n')
    raise SystemExit(not result.wasSuccessful())

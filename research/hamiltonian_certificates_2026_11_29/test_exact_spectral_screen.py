"""Meaningful correctness checks independent of molecular outcome choices."""
from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
import unittest
import numpy as np

from exact_spectral_screen import (exact_symmetric_matrix, gershgorin_lower,
    variational_upper, certify_above, verify_certificate, screen)


class ExactSpectralCertificateTests(unittest.TestCase):
    def test_exact_spectrum_and_inclusive_boundary(self):
        h=exact_symmetric_matrix([[0,1],[1,0]])
        for t,expected in [(F(-2),True),(F(-1)-F(1,2**200),True),(F(-1),False),(F(0),False)]:
            cert=certify_above(h,t)
            self.assertEqual(cert.certified,expected)
            if expected:self.assertTrue(verify_certificate(h,cert))

    def test_excited_zero_residual_is_not_a_ground_certificate(self):
        h=exact_symmetric_matrix([[0,0],[0,10]])
        self.assertEqual(variational_upper(h,[0,1]),10)
        # |Hv-Ev|=0 for this exact excited eigenvector; E-|r| is not a lower
        # bound on the ground energy. The positive-definiteness test rejects it.
        self.assertFalse(certify_above(h,9).certified)
        self.assertEqual(gershgorin_lower(h),0)

    def test_variational_scaling_and_energy_shift(self):
        h=exact_symmetric_matrix([[F(-7,3),F(1,4)],[F(1,4),F(2,5)]])
        v=[F(2,7),F(3,8)]; u=variational_upper(h,v)
        self.assertEqual(u,variational_upper(h,[F(17)*x for x in v]))
        shifted=[[h[i][j]+(F(11,13) if i==j else 0) for j in range(2)] for i in range(2)]
        self.assertEqual(variational_upper(shifted,v),u+F(11,13))

    def test_valid_factorization_and_tampering(self):
        h=exact_symmetric_matrix([[2,1,1],[1,2,1],[1,1,2]])
        c=certify_above(h,F(1,2));self.assertEqual(c.method,'exact_rational_ldl')
        self.assertTrue(verify_certificate(h,c))
        changed=deepcopy(c);changed.d[0]+=F(1,2**150)
        self.assertFalse(verify_certificate(h,changed))

    def test_unsupported_input_is_rejected(self):
        for bad in [[[1,2],[3,4]],[[float('nan')]],[],[[1,2]]]:
            with self.assertRaises(ValueError):exact_symmetric_matrix(bad)
        with self.assertRaises(ValueError):variational_upper(exact_symmetric_matrix([[1]]),[0])
        with self.assertRaises(ValueError):screen([exact_symmetric_matrix([[1]])],[[1]],-1)

    def test_unknown_candidates_retained_and_ties_preserved(self):
        matrices=[exact_symmetric_matrix([[0,0],[0,5]]),
                  exact_symmetric_matrix([[F(1,1000),0],[0,4]]),
                  exact_symmetric_matrix([[2,0],[0,6]])]
        # The first trial vector is excited, the second is better, and all
        # delta-competitive matrices still have to be retained.
        result=screen(matrices,[[0,1],[1,0],[1,0]],F(1,1000))
        self.assertEqual(result['retained'],[0,1])
        tied=screen(matrices,[[1,0],[1,0],[1,0]],F(1,1000))
        self.assertEqual(tied['retained'],[0,1])

    def test_seeded_symmetric_matrices_against_independent_eigensolver(self):
        rng=np.random.default_rng(20261129)
        comparisons=0
        for n in [2,3,4,6]:
            for _ in range(6):
                a=rng.integers(-8,9,size=(n,n));h=a+a.T
                exact=exact_symmetric_matrix(h.tolist());e=float(np.linalg.eigvalsh(h.astype(float))[0])
                for threshold in [int(np.floor(e))-1,int(np.ceil(e))+1]:
                    c=certify_above(exact,threshold)
                    self.assertEqual(c.certified,e>threshold)
                    if c.certified:self.assertTrue(verify_certificate(exact,c))
                    comparisons+=1
        self.assertEqual(comparisons,48)


if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(ExactSpectralCertificateTests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    report={'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),
            'independent_symmetric_eigensolver_comparisons':48,
            'residual_only_false_ground_certificate_rejected':True,
            'limitations':'Tests check the exact finite-matrix implementation; no physical-error or scaling claim.'}
    Path(__file__).with_name('test_results.json').write_text(json.dumps(report,indent=2)+'\n')
    raise SystemExit(not result.wasSuccessful())

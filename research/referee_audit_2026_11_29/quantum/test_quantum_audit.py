"""Check the new diagnostic logic independently of archived reported outcomes."""
import unittest
from audit_quantum import METHODS, pair_diagnostic, geometry_deviations


class PairDiagnosticTests(unittest.TestCase):
    def test_offsets_do_not_change_energy_difference_evidence(self):
        a=dict(zip(METHODS,[100.,200.,300.]))
        b=dict(zip(METHODS,[101.,201.5,302.]))
        observed=pair_diagnostic(-500,-498,a,b)
        offsets=dict(zip(METHODS,[11.,-2.,50.]))
        shifted=pair_diagnostic(-407,-405,{m:a[m]+offsets[m] for m in METHODS},
                               {m:b[m]+offsets[m] for m in METHODS})
        self.assertEqual(observed,shifted)

    def test_endpoint_swap_preserves_coverage_width_and_miss(self):
        a=dict(zip(METHODS,[0.,2.,-1.]))
        b=dict(zip(METHODS,[1.,3.2,0.4]))
        forward=pair_diagnostic(-10,-8,a,b)
        reverse=pair_diagnostic(-8,-10,b,a)
        for k in ['covered','envelope_width','nearest_envelope_error']:
            self.assertEqual(forward[k],reverse[k])
        self.assertAlmostEqual(forward['envelope_low'],-reverse['envelope_high'])
        self.assertAlmostEqual(forward['reference_difference'],-reverse['reference_difference'])

    def test_zero_spread_can_have_nonzero_common_error(self):
        a={m:0. for m in METHODS};b={m:1. for m in METHODS}
        r=pair_diagnostic(0.,2.,a,b)
        self.assertFalse(r['covered'])
        self.assertEqual(r['envelope_width'],0.)
        self.assertEqual(r['nearest_envelope_error'],1.)
        self.assertIsNone(r['miss_to_width_ratio'])

    def test_boundary_ties_are_included(self):
        a={m:0. for m in METHODS};b=dict(zip(METHODS,[1.,2.,3.]))
        self.assertTrue(pair_diagnostic(0.,1.,a,b)['covered'])
        self.assertTrue(pair_diagnostic(0.,3.,a,b)['covered'])
        self.assertFalse(pair_diagnostic(0.,3.001,a,b)['covered'])

    def test_shared_anchor_only_imposes_zero_at_itself(self):
        a=dict(zip(METHODS,[1.,2.,3.]))
        r=pair_diagnostic(-4.,-4.,a,a)
        self.assertTrue(r['covered'])
        self.assertEqual(r['nearest_envelope_error'],0.)
        self.assertEqual(r['envelope_width'],0.)

    def test_unit_factor_does_not_change_coverage(self):
        a={m:0. for m in METHODS};b=dict(zip(METHODS,[1.,2.,3.]))
        raw=pair_diagnostic(0.,4.,a,b)
        scaled=pair_diagnostic(0.,4.,a,b,627.5)
        self.assertEqual(raw['covered'],scaled['covered'])
        self.assertEqual(scaled['nearest_envelope_error'],627.5)
        self.assertEqual(raw['miss_to_width_ratio'],scaled['miss_to_width_ratio'])

    def test_geometry_check_detects_changed_distance(self):
        g={'system':'H2','coordinate_value':.74,'atoms_angstrom':[['H',[0.,0.,0.]],['H',[0.,0.,.75]]]}
        self.assertAlmostEqual(geometry_deviations(g)[0],.01)


if __name__=='__main__': unittest.main()

"""Retrospective audit of method-spread bounds; no calibrated guarantee.

Run with the independent standard difference-bound engine on PYTHONPATH.
All energy differences are gauge invariant. Reference energies are used only
for diagnostics, never to build the initial constraints.
"""
import argparse
import hashlib
import json
from pathlib import Path

from relative_energy_certificate import DifferenceBounds


METHODS = ('PBE', 'PBE0', 'B3LYP')
DELTAS = (0.0, 0.001, 0.005)
TOL = 1e-10


def audit(study):
    rows = { (r['geometry_id'], r['method']): r for r in study['records'] }
    results = []
    for panel in study['curves']:
        ids = [p['geometry_id'] for p in panel['points']]
        energies = {m: [rows[(i, m)]['energy_hartree'] for i in ids] for m in METHODS}
        reference = [rows[(i, 'FCI')]['energy_hartree'] for i in ids]
        edges, pairs, violations = [], [], []
        for u in range(len(ids)):
            for v in range(len(ids)):
                if u == v:
                    continue
                upper = max(e[v] - e[u] for e in energies.values())
                edges.append((u, v, upper))
                gap = reference[v] - reference[u]
                if gap > upper + TOL:
                    violations.append({'from': ids[u], 'to': ids[v],
                                       'reference_difference_hartree': gap,
                                       'upper_bound_hartree': upper,
                                       'violation_hartree': gap - upper})
                if u < v:
                    lower = min(e[v] - e[u] for e in energies.values())
                    pairs.append({'from': ids[u], 'to': ids[v],
                                  'lower_hartree': lower, 'upper_hartree': upper,
                                  'reference_difference_hartree': gap,
                                  'contains_reference': lower - TOL <= gap <= upper + TOL})
        graph = DifferenceBounds.create(len(ids), edges)
        graph.closure()
        minimum = min(reference)
        screens = []
        for delta in DELTAS:
            cert = graph.retention_certificate(delta, TOL)
            retained = set(cert['retained_nodes'])
            competitive = {i for i, e in enumerate(reference) if e <= minimum + delta + TOL}
            screens.append({
                'delta_hartree': delta,
                'retained_geometry_ids': [ids[i] for i in sorted(retained)],
                'reference_competitive_geometry_ids': [ids[i] for i in sorted(competitive)],
                'excluded_reference_competitive_geometry_ids': [ids[i] for i in sorted(competitive - retained)],
                'complete_competitive_set_retained': competitive.issubset(retained),
                'conditional_certificate': cert,
                'physical_safety_established': False,
            })
        results.append({
            'panel_id': panel.get('panel_id', panel.get('id')),
            'system': panel['system'], 'basis': panel['basis'],
            'geometry_ids': ids, 'candidate_count': len(ids),
            'unordered_pair_count': len(pairs),
            'covered_unordered_pair_count': sum(p['contains_reference'] for p in pairs),
            'all_recorded_reference_differences_inside_bounds': not violations,
            'uniform_widening_to_include_observed_reference_hartree': max([0.0] + [v['violation_hartree'] for v in violations]),
            'pairwise_diagnostics': pairs,
            'violated_directed_bounds': violations,
            'screening_diagnostics': screens,
        })
    return {
        'analysis_id': 'relative-energy-envelope-audit-v1',
        'status': 'Retrospective development diagnostic; method envelopes are uncalibrated',
        'methods': list(METHODS), 'energy_unit': 'Hartree',
        'physical_certification_claim': False,
        'panels': results,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('study', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    payload = args.study.read_bytes()
    result = audit(json.loads(payload))
    result['input_sha256'] = hashlib.sha256(payload).hexdigest()
    result['analysis_source_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    result['analysis_protocol_sha256'] = hashlib.sha256(Path(__file__).with_name('analysis_protocol.json').read_bytes()).hexdigest()
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    for p in result['panels']:
        print(p['system'], p['basis'], f"pair coverage {p['covered_unordered_pair_count']}/{p['unordered_pair_count']}",
              'widening_mEh', 1000*p['uniform_widening_to_include_observed_reference_hartree'],
              [(s['delta_hartree'], len(s['retained_geometry_ids']), s['complete_competitive_set_retained']) for s in p['screening_diagnostics']])


if __name__ == '__main__':
    main()

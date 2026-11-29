"""Independent replay of archived quantum records and exhaustive anchor audit.

Only standard-library modules are used. No DFT, integral generation or fitting.
Usage: python audit_quantum.py STUDY_ROOT --out OUTPUT.json
"""
import argparse
import csv
import hashlib
import itertools
import json
import math
import re
from pathlib import Path

METHODS = ("PBE", "PBE0", "B3LYP")
TOL = 1e-10  # Hartree; unchanged from the recovered energy-envelope audit.


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pair_diagnostic(reference_a, reference_b, method_a, method_b, factor=1.0):
    """Directed b-minus-a difference. Multiplicative factor is only units."""
    ref = reference_b-reference_a
    values = {m: method_b[m]-method_a[m] for m in METHODS}
    low, high = min(values.values()), max(values.values())
    miss = max(low-ref, ref-high, 0.0)
    return {
        "reference_difference": ref*factor,
        "method_differences": {m: v*factor for m, v in values.items()},
        "envelope_low": low*factor, "envelope_high": high*factor,
        "envelope_width": (high-low)*factor,
        "nearest_envelope_error": miss*factor,
        "covered": low-TOL <= ref <= high+TOL,
        "min_absolute_method_error": min(abs(v-ref) for v in values.values())*factor,
        "method_errors": {m: (v-ref)*factor for m,v in values.items()},
        "miss_to_width_ratio": miss/(high-low) if high>low else None,
    }


def vector(a,b): return [y-x for x,y in zip(a,b)]
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def norm(v): return math.sqrt(dot(v,v))
def angle(a,b):
    return math.degrees(math.acos(max(-1.0,min(1.0,dot(a,b)/norm(a)/norm(b)))))


def geometry_deviations(g):
    xyz=[x[1] for x in g['atoms_angstrom']]
    x=g['coordinate_value']
    if g['system']=='H2': return [abs(norm(vector(*xyz))-x)]
    if g['system']=='H4':
        return [abs(norm(vector(xyz[0],xyz[1]))-x),
                abs(norm(vector(xyz[1],xyz[2]))-1.2)]
    if g['system']=='H2O2':
        oo=vector(xyz[0],xyz[1]); h1=vector(xyz[0],xyz[2]); h2=vector(xyz[1],xyz[3])
        unit=[v/norm(oo) for v in oo]
        proj=lambda v:[z-dot(v,unit)*u for z,u in zip(v,unit)]
        return [abs(norm(oo)-1.45),abs(norm(h1)-.97),abs(norm(h2)-.97),
                abs(angle(oo,h1)-100),abs(angle([-v for v in oo],h2)-100),
                abs(angle(proj(h1),proj(h2))-x)]
    raise ValueError('Unknown system')


def audit(root):
    root=Path(root)
    original=json.loads((root/'results/electronic_structure_results.json').read_text())
    data=json.loads((root/'results_resolved/electronic_structure_results.json').read_text())
    protocol=json.loads((root/'protocol.json').read_text())
    retry_protocol=json.loads((root/'retry_protocol.json').read_text())
    factor=data['metadata']['units']['HARTREE_TO_KCAL_MOL']
    geometries=protocol['geometries']
    lookup={(r['geometry_id'],r['method']):r for r in data['records']}
    original_lookup={(r['geometry_id'],r['method']):r for r in original['records']}
    assert len(lookup)==len(data['records']), 'Duplicate geometry-method records'
    expected={(g['geometry_id'],m) for g in geometries for m in protocol['methods']}
    assert set(lookup)==expected==set(original_lookup)
    assert data['geometries']==geometries==original['geometries']
    assert protocol==data['protocol']==original['protocol']
    assert all(r['converged'] for r in data['records'])
    assert all(math.isfinite(r['energy_hartree']) for r in data['records'])

    manifest=json.loads((root/'deliverable_manifest.json').read_text())
    manifest_checks=[]
    for rel,expected_file in manifest['files'].items():
        p=root/rel
        manifest_checks.append({'path':rel,'exists':p.is_file(),
             'matches':p.is_file() and p.stat().st_size==expected_file['bytes']
                     and sha(p)==expected_file['sha256']})
    assert all(r['matches'] for r in manifest_checks), 'Source manifest mismatch'
    assert sha(root/'run_electronic_structure.py')==protocol['code_sha256']
    assert sha(root/'retry_numerical.py')==retry_protocol['retry_source_sha256']
    assert sha(root/'protocol.json')==retry_protocol['primary_protocol_sha256']
    assert sha(root/'results/electronic_structure_results.json')==data['metadata']['numerical_amendment']['original_primary_results_sha256']

    anchor_by_panel={p['panel_id']:p['anchor_geometry_id'] for p in protocol['panels']}
    discrepancies=[]
    for (gid,m),r in lookup.items():
        anchor=anchor_by_panel[r['panel_id']]
        expected_relative=r['energy_hartree']-lookup[anchor,m]['energy_hartree']
        reference_relative=lookup[gid,'FCI']['energy_hartree']-lookup[anchor,'FCI']['energy_hartree']
        expected_error=(expected_relative-reference_relative)*factor
        discrepancies.append(abs(r['relative_energy_hartree']-expected_relative))
        discrepancies.append(abs(r['relative_error_kcal_mol']-expected_error)/factor)
        assert r['anchor_geometry_id']==anchor
    assert max(discrepancies)<1e-12

    retries=data['numerical_retries']
    failed=[r for r in original['records'] if not r['converged']]
    assert {r['geometry_id'] for r in failed}=={r['geometry_id'] for r in retries}
    for rr in retries:
        key=rr['geometry_id'],'FCI'
        old=original_lookup[key]
        new=lookup[key]
        assert old['converged'] is False and rr['resolved'] and new['converged']
        assert new['original_primary_converged'] is False
        assert new['original_primary_result']['energy_hartree']==old['energy_hartree']
        assert new['original_primary_result']['fci_residual_norm']==old['fci_residual_norm']
        assert abs(new['energy_hartree']-old['energy_hartree']-rr['energy_change_hartree'])<1e-14

    fci=[r for r in data['records'] if r['method']=='FCI']
    checks={
        'all_hashes_match': all(r['matches'] for r in manifest_checks),
        'original_nonconverged_count':len(failed),
        'retry_count':len(retries),
        'retry_attempt_count':sum(len(r['retry_attempts']) for r in retries),
        'all_retries_preserve_original_flags':True,
        'all_resolved_converged':all(r['converged'] for r in data['records']),
        'maximum_resolved_fci_residual_hartree':max(r['fci_residual_norm'] for r in fci),
        'maximum_resolved_abs_fci_spin_square':max(abs(r['spin_square']) for r in fci),
        'maximum_retry_energy_change_hartree':max(abs(r['energy_change_hartree']) for r in retries),
        'maximum_natural_occupation_sum_error':max(abs(sum(r['natural_occupations'])-sum(r['nelec'])) for r in fci),
        'all_fci_le_rhf_same_basis':all(r['energy_hartree']<=lookup[r['geometry_id'],'RHF']['energy_hartree']+1e-8 for r in fci),
        'max_derived_energy_discrepancy_hartree':max(discrepancies),
        'maximum_coordinate_deviation_distance_or_degree':max(v for g in geometries for v in geometry_deviations(g)),
    }
    assert checks['maximum_resolved_fci_residual_hartree']<=1e-9
    assert checks['maximum_resolved_abs_fci_spin_square']<=1e-6
    assert checks['maximum_coordinate_deviation_distance_or_degree']<1e-8

    scf_log_checks=[]
    for g in geometries:
        raw_log=(root/'results/logs'/f"{g['geometry_id']}.log").read_text()
        energies=[float(x) for x in re.findall(r'converged SCF energy =\s*([-+0-9.eE]+)',raw_log)]
        for m in ('RHF',)+METHODS:
            target=original_lookup[g['geometry_id'],m]['energy_hartree']
            scf_log_checks.append({'geometry_id':g['geometry_id'],'method':m,
                                  'energy_present':any(abs(e-target)<1e-9 for e in energies)})
    assert all(x['energy_present'] for x in scf_log_checks)

    panels=[]; all_pairs=[]; all_anchors=[]
    for p in protocol['panels']:
        panel=p['panel_id']; gs=[g for g in geometries if g['panel_id']==panel]
        ids=[g['geometry_id'] for g in gs]
        coordinates={g['geometry_id']:g['coordinate_value'] for g in gs}
        energy={gid: {m:lookup[gid,m]['energy_hartree'] for m in METHODS} for gid in ids}
        reference={gid:lookup[gid,'FCI']['energy_hartree'] for gid in ids}
        stable={gid:all(lookup[gid,m]['stability']['internal'] is True and
                        lookup[gid,m]['stability']['external'] is True for m in METHODS) for gid in ids}
        pp=[]
        for a,b in itertools.combinations(ids,2):
            row={'panel_id':panel,'a':a,'b':b,'a_coordinate':coordinates[a],'b_coordinate':coordinates[b],
                 'both_endpoints_orbitally_stable':stable[a] and stable[b],
                 **pair_diagnostic(reference[a],reference[b],energy[a],energy[b],factor)}
            pp.append(row);all_pairs.append(row)
        aa=[]
        for a in ids:
            rows=[]
            for b in ids:
                if a==b:continue
                rows.append({'target':b,'target_coordinate':coordinates[b],
                     'both_endpoints_orbitally_stable':stable[a] and stable[b],
                     **pair_diagnostic(reference[a],reference[b],energy[a],energy[b],factor)})
            ar={'panel_id':panel,'anchor':a,'anchor_coordinate':coordinates[a],
                'original_anchor':a==p['anchor_geometry_id'],'nonanchor_count':len(rows),
                'covered_count':sum(r['covered'] for r in rows),
                'uncovered_count':sum(not r['covered'] for r in rows),
                'max_envelope_miss_kcal_mol':max(r['nearest_envelope_error'] for r in rows),
                'rows':rows}
            aa.append(ar);all_anchors.append(ar)
        stable_pairs=[r for r in pp if r['both_endpoints_orbitally_stable']]
        original_a=next(a for a in aa if a['original_anchor'])
        panels.append({'panel_id':panel,'n_geometries':len(ids),
            'original_anchor':p['anchor_geometry_id'],
            'original_nonanchor_coverage':original_a['covered_count'],
            'original_nonanchor_total':original_a['nonanchor_count'],
            'unordered_pair_coverage':sum(r['covered'] for r in pp),'unordered_pairs':len(pp),
            'all_anchor_min_coverage_count':min(a['covered_count'] for a in aa),
            'all_anchor_max_coverage_count':max(a['covered_count'] for a in aa),
            'anchors_with_any_miss':sum(a['uncovered_count']>0 for a in aa),
            'orbitally_stable_geometry_count':sum(stable.values()),
            'orbitally_stable_pair_coverage':sum(r['covered'] for r in stable_pairs),
            'orbitally_stable_pairs':len(stable_pairs),
            'maximum_pair_envelope_miss_kcal_mol':max(r['nearest_envelope_error'] for r in pp),
        })
        assert sum(a['covered_count'] for a in aa)==2*sum(r['covered'] for r in pp)

    peroxide=next(a for a in all_anchors if a['panel_id']=='H2O2_sto3g' and a['original_anchor'])
    peak=max(peroxide['rows'],key=lambda r:r['nearest_envelope_error'])
    headline={'original_anchor':peroxide['anchor'],'target':peak['target'],
              'anchor_coordinate':peroxide['anchor_coordinate'],**peak}
    grids=data['grid_checks']
    grid_deltas=[abs(r['energy_hartree']-lookup[r['geometry_id'],r['method']]['energy_hartree']) for r in grids]
    assert all(abs(delta-abs(r['grid5_minus_grid4_hartree']))<1e-12 for delta,r in zip(grid_deltas,grids))
    grid_lookup={(r['geometry_id'],r['method']):r['energy_hartree'] for r in grids}
    headline_anchor=peroxide['anchor'];headline_target=peak['target']
    fine_grid=pair_diagnostic(lookup[headline_anchor,'FCI']['energy_hartree'],
                  lookup[headline_target,'FCI']['energy_hartree'],
                  {m:grid_lookup[headline_anchor,m] for m in METHODS},
                  {m:grid_lookup[headline_target,m] for m in METHODS},factor)
    fine_grid['maximum_difference_change_kcal_mol']=max(abs(fine_grid['method_differences'][m]-headline['method_differences'][m]) for m in METHODS)
    fine_grid['scope']='Archived level-5 endpoints only; comparison to original level 4 is numerical sensitivity, not full grid-convergence proof.'
    stability={'primary_scf_records':len(data['records'])-len(fci),
               'internal_unstable':sum(r.get('stability',{}).get('internal') is False for r in data['records']),
               'external_unstable':sum(r.get('stability',{}).get('external') is False for r in data['records']),
               'grid_sensitivity_records':len(grids),
               'grid_distinct_geometry_basis_cases':len({r['geometry_id'] for r in grids}),
               'max_grid5_minus_grid4_absolute_hartree':max(grid_deltas),
               'uks_sensitivity_records':len(data['uks_sensitivity']),
               'uks_distinct_geometry_basis_cases':len({r['geometry_id'] for r in data['uks_sensitivity']}),
               'uks_spin_square_range':[min(r['spin_square'] for r in data['uks_sensitivity']),max(r['spin_square'] for r in data['uks_sensitivity'])],
               'nuclear_forces_computed':False,'nuclear_hessians_computed':False,
               'interpretation':'Orbital-stability eigenvalues are electronic orbital-rotation Hessians, not nuclear forces or nuclear Hessians.'}
    return {'evidence_kind':'diagnostic','no_new_dft':True,'source_commit':'c4d7ec90c22e04b5c090dbbc3cc5dd954e966cd8',
        'input_sha256':{f:sha(root/f) for f in ['protocol.json','retry_protocol.json','run_electronic_structure.py','retry_numerical.py','results/electronic_structure_results.json','results_resolved/electronic_structure_results.json']},
        'units':'kcal/mol except fields explicitly labeled otherwise','hartree_to_kcal_mol':factor,
        'counts':{'geometry_basis_cases':len(geometries),'distinct_nuclear_coordinate_arrays':len({json.dumps(g['atoms_angstrom'],sort_keys=True) for g in geometries}),
                  'method_records':len(data['records']),'manifest_files_checked':len(manifest_checks),'scf_log_energy_matches':sum(r['energy_present'] for r in scf_log_checks),
                  'all_alternative_anchor_choices':len(all_anchors),'all_ordered_nonanchor_pairs':sum(a['nonanchor_count'] for a in all_anchors),'unordered_pairs':len(all_pairs)},
        'checks':checks,'stability_and_force_scope':stability,'original_peroxide_headline':headline,
        'original_peroxide_headline_grid5_sensitivity':fine_grid,
        'panel_summary':panels,'anchor_rows':all_anchors,'unordered_pair_rows':all_pairs,
        'limitations':['All data are exposed development evidence. All-anchor audit is not prospective validation.',
          'Pairwise points share geometries and methods; no independence assumption or population confidence claim.',
          'Finite-basis FCI is not a complete-basis or experimental reference. Peroxide is only STO-3G.',
          'An electronic orbital stability check does not evaluate nuclear gradients or Hessians.',
          'Raw energies and logs are recovered artifacts; replay audits them without reexecuting quantum calculations.']}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('study',type=Path);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args(); result=audit(args.study)
    args.out.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:result[k] for k in ['counts','checks','stability_and_force_scope','original_peroxide_headline','panel_summary']},indent=2))


if __name__=='__main__':main()

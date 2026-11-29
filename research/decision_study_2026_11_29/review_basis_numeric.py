"""Independent raw-energy review; never imports the study analyzer.

Expected minima, envelopes, decisions and costs are computed from per-case
records and archived energies BEFORE opening analysis.json. No chemistry runs.
"""
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, getcontext
import hashlib
import json
from pathlib import Path

getcontext().prec = 40
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
STUDY = ROOT/'research/basis_stress_2026_11_29'
PRIOR = ROOT/'research/electronic_structure/results_resolved/electronic_structure_results.json'
DFT = ('PBE', 'PBE0', 'B3LYP')
BASES = ('sto-3g', 'cc-pvdz', 'cc-pvtz')
ANGLES = list(range(0, 181, 15))
# Frozen run's conversion, calculated by its pinned SciPy physical constants.
# The initial review used 627.5094740631, a 3.23e-13 relative difference;
# this changed no decisions or displayed conclusions, but metadata is exact here.
KCAL = Decimal('627.5094740628974')
EPS = Decimal('1e-9')


def read(path):
    return json.loads(path.read_text(), parse_float=Decimal)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    protocol = read(STUDY/'protocol.json')
    if sha(PRIOR) != protocol['parent_sha256']:
        raise ValueError('Archived input hash differs from the frozen protocol')
    if sha(STUDY/'run_basis_stress.py') != protocol['runner_sha256']:
        raise ValueError('Runner hash differs from the frozen protocol')
    primary_files = sorted((STUDY/'results/cases').glob('primary_*.json'))
    primary = [read(path) for path in primary_files]
    if len(primary) != 39 or not all(c['completed'] for c in primary):
        raise ValueError('Expected 39 completed primary geometry-basis cases')
    records = {}
    for case in primary:
        for row in case['records']:
            key = (case['basis'], row['method'], case['angle_degree'])
            if key in records or not row['converged'] or row['energy_hartree'] is None:
                raise ValueError('Duplicate, missing or unconverged primary record: '+str(key))
            records[key] = row
    new_primary_count = len(records)
    for row in read(PRIOR)['records']:
        if row['geometry_id'].startswith('H2O2_') and row['method'] in (*DFT, 'FCI'):
            key = ('sto-3g', row['method'], int(row['coordinate_value']))
            if key in records or not row['converged']:
                raise ValueError('Duplicate or unconverged archived record: '+str(key))
            records[key] = row
    energy = {key: row['energy_hartree'] for key, row in records.items()}
    roster = {basis: sorted(c['angle_degree'] for c in primary if c['basis'] == basis)
              for basis in BASES}
    if any(roster[b] != ANGLES for b in BASES):
        raise ValueError('The declared full 13-angle roster is incomplete')
    if read(STUDY/'results/roster_decision.json')['TZ_angles_degree'] != ANGLES:
        raise ValueError('The declared TZ roster differs from the observed full roster')
    for basis in BASES:
        for method in protocol['methods'][basis]:
            if not all((basis, method, angle) in records for angle in ANGLES):
                raise ValueError('Missing declared method-energy entry')

    # All expected numerical results below use raw input values, not analyzer tables.
    curves = []
    for basis, method in [('sto-3g', 'FCI'), ('sto-3g', 'CCSD(T)'),
                          ('cc-pvdz', 'CCSD(T)'), ('cc-pvtz', 'CCSD(T)')]:
        values = {a: energy[basis, method, a] for a in ANGLES}
        low = min(values.values())
        differences = {m: (energy[basis, m, 0] - energy[basis, m, 90])*KCAL for m in DFT}
        reference = (values[0] - values[90])*KCAL
        left, right = min(differences.values()), max(differences.values())
        curves.append(dict(basis=basis,reference_method=method,
            sampled_minimum_angles_deg=[a for a in ANGLES if (values[a]-low)*KCAL <= EPS],
            reference_0_minus_90_kcal_mol=reference,dft_0_minus_90_kcal_mol=differences,
            envelope_low_kcal_mol=left,envelope_high_kcal_mol=right,
            envelope_width_kcal_mol=right-left,
            envelope_miss_kcal_mol=max(Decimal(0),left-reference,reference-right),
            skew_minus_trans_kcal_mol=(min(values[a] for a in [90,105,120,135])-values[180])*KCAL))
    bridge = max(abs(((energy['sto-3g','CCSD(T)',a]-energy['sto-3g','CCSD(T)',90])-
                      (energy['sto-3g','FCI',a]-energy['sto-3g','FCI',90]))*KCAL) for a in ANGLES)

    costs = {}
    reference_by_case = {}
    for basis in BASES:
        subset = [c for c in primary if c['basis'] == basis]
        dft = sum(t['wall_seconds'] for c in subset for t in c['components'] if t['name'] in DFT)
        reference = sum(t['wall_seconds'] for c in subset for t in c['components']
                        if t['name'] in ('RHF','CCSD','triples'))
        case_wall = sum(c['total_wall_seconds'] for c in subset)
        costs[basis] = dict(cases=len(subset),three_DFT_seconds=dft,
            full_reference_workflow_seconds=reference,total_case_wall_seconds=case_wall,
            wall_outside_named_components_seconds=case_wall-dft-reference,
            DFT_to_reference_ratio=dft/reference if dft else None)
        for case in subset:
            unique = sum(t['wall_seconds'] for t in case['components']
                         if t['name'] in ('RHF','CCSD','triples'))
            declared = records[basis,'CCSD(T)',case['angle_degree']]['reference_workflow_wall_seconds']
            if abs(unique-declared) > Decimal('1e-10'):
                raise ValueError('RHF + CCSD + triples workflow charge mismatch')
            reference_by_case[basis,case['angle_degree']] = unique

    policies = []
    comparisons = [('sto-3g','sto-3g','FCI'),('sto-3g','sto-3g','CCSD(T)'),
                   ('sto-3g','cc-pvtz','CCSD(T)'),('cc-pvdz','cc-pvdz','CCSD(T)'),
                   ('cc-pvdz','cc-pvtz','CCSD(T)'),('cc-pvtz','cc-pvtz','CCSD(T)')]
    for source, target, method in comparisons:
        target_minimum = min(energy[target,method,a] for a in ANGLES)
        minima = {m: min(energy[source,m,a] for a in ANGLES) for m in DFT}
        for delta in protocol['screening']['deltas_kcal_mol']:
            competitive = {a for a in ANGLES if (energy[target,method,a]-target_minimum)*KCAL <= delta+EPS}
            union = {a for a in ANGLES if any((energy[source,m,a]-minima[m])*KCAL <= delta+EPS for m in DFT)}
            domination = {a: [b for b in ANGLES if all((energy[source,m,a]-energy[source,m,b])*KCAL > delta+EPS for m in DFT)]
                          for a in ANGLES}
            unanimous = {a for a in ANGLES if not domination[a]}
            for label, retained in [('Union of three delta windows',union),('Unanimous dominance',unanimous)]:
                comparable = source != 'sto-3g'
                row = dict(source_basis=source,reference_basis=target,reference_method=method,
                    comparison='same_basis' if source == target else 'cross_basis',
                    delta_kcal_mol=delta,policy=label,angles_deg=ANGLES,
                    competitive_angles_deg=sorted(competitive),retained_angles_deg=sorted(retained),
                    omitted_competitive_angles_deg=sorted(competitive-retained),
                    complete_set_retained=competitive <= retained,
                    domination_witnesses={str(a):domination[a] for a in ANGLES if domination[a]} if label=='Unanimous dominance' else None,
                    comparable_current_run_cost=comparable)
                if comparable:
                    row['approximation_wall_seconds'] = costs[source]['three_DFT_seconds']
                    row['retained_reference_workflow_seconds'] = sum(reference_by_case[target,a] for a in retained)
                    row['full_reference_baseline_seconds'] = costs[target]['full_reference_workflow_seconds']
                evidence=[]
                for a in sorted(competitive-retained):
                    witness=domination[a][0] if domination[a] else None
                    evidence.append(dict(angle_deg=a,
                        reference_excess_above_minimum_kcal_mol=(energy[target,method,a]-target_minimum)*KCAL,
                        source_own_minimum_gaps_kcal_mol={m:(energy[source,m,a]-minima[m])*KCAL for m in DFT},
                        common_dominating_angle_deg=witness,
                        source_energy_advantages_over_witness_kcal_mol={m:(energy[source,m,a]-energy[source,m,witness])*KCAL for m in DFT} if witness is not None else None))
                row['competitive_omission_evidence']=evidence
                policies.append(row)

    # Open analyzer output only after computing every expected value above.
    analysis_path = STUDY/'analysis.json'
    if not analysis_path.exists():
        raise RuntimeError('Raw primary review complete; final analysis.json is not yet available')
    analysis = read(analysis_path)
    raw = read(STUDY/'results/raw_results.json')
    completion = read(STUDY/'results/run_completion.json')
    mismatches = []
    checked = 0

    def compare(actual, expected, name, tolerance=Decimal('2e-8')):
        nonlocal checked
        checked += 1
        if isinstance(expected,(Decimal,float)):
            equal = actual is not None and abs(Decimal(str(actual))-Decimal(str(expected))) <= tolerance
        else:
            equal = actual == expected
        if not equal:
            mismatches.append(dict(field=name,actual=actual,expected=expected))

    compare(raw['hartree_to_kcal_mol'],KCAL,'Hartree conversion',Decimal('0'))
    compare(analysis['raw_results_sha256'],sha(STUDY/'results/raw_results.json'),'raw source digest')
    compare(len([r for r in analysis['records'] if r['provenance']=='new_primary']),new_primary_count,'new primary record count')
    for row in analysis['records']:
        key=(row['basis'],row['method'],row['angle_deg'])
        compare(row['total_energy_hartree'],energy[key],str(key)+' energy',Decimal('0'))
    for summary in curves:
        source = next(c for c in analysis['curves'] if (c['basis'],c['reference_method']) == (summary['basis'],summary['reference_method']))
        point = next(p for p in source['points'] if p['angle_deg']==0)
        tag=summary['basis']+'/'+summary['reference_method']
        compare(source['angles_deg'],ANGLES,tag+' roster')
        compare(source['summary']['complete_declared_roster'],True,tag+' complete roster')
        compare(source['summary']['sampled_minimum_angles_deg'],summary['sampled_minimum_angles_deg'],tag+' minima')
        compare(source['summary']['skew_minus_trans_kcal_mol'],summary['skew_minus_trans_kcal_mol'],tag+' skew contrast')
        compare(point['reference_relative_kcal_mol'],summary['reference_0_minus_90_kcal_mol'],tag+' 0-90 reference')
        for key in ['envelope_low_kcal_mol','envelope_high_kcal_mol','envelope_width_kcal_mol','envelope_miss_kcal_mol']:
            compare(point[key],summary[key],tag+' '+key)
    st = next(c for c in analysis['curves'] if (c['basis'],c['reference_method'])==('sto-3g','FCI'))
    compare(st['summary']['method_statistics']['CCSD(T)']['max_abs_relative_error_kcal_mol'],bridge,'STO bridge')
    for policy in policies:
        identifiers=['source_basis','reference_basis','reference_method','delta_kcal_mol','policy']
        matches=[p for p in analysis['policies'] if all(p[k]==policy[k] for k in identifiers)]
        if len(matches)!=1:
            raise ValueError('Missing or duplicate analyzer policy: '+str({k:policy[k] for k in identifiers}))
        source=matches[0];tag='/'.join(str(policy[k]) for k in identifiers)
        for key in ['comparison','angles_deg','competitive_angles_deg','retained_angles_deg','omitted_competitive_angles_deg','complete_set_retained']:
            compare(source[key],policy[key],tag+' '+key)
        compare(source['cost']['available'],policy['comparable_current_run_cost'],tag+' comparable cost')
        if policy['comparable_current_run_cost']:
            for key in ['approximation_wall_seconds','retained_reference_workflow_seconds','full_reference_baseline_seconds']:
                compare(source['cost'][key],policy[key],tag+' '+key)
            # Policy-overhead timing itself is an observed measurement, not reproducible from energies.
            total=policy['approximation_wall_seconds']+policy['retained_reference_workflow_seconds']+source['cost']['policy_overhead_seconds']
            compare(source['cost']['total_component_replay_seconds'],total,tag+' replay sum')
            compare(source['cost']['ratio_to_full_reference'],total/policy['full_reference_baseline_seconds'],tag+' replay ratio')
            policy['observed_policy_overhead_seconds']=source['cost']['policy_overhead_seconds']
            policy['reconciled_total_component_replay_seconds']=total
            policy['reconciled_ratio_to_full_reference']=total/policy['full_reference_baseline_seconds']
    for basis, values in costs.items():
        source=next(c for c in analysis['component_costs'] if c['basis']==basis)
        for key in ['cases','three_DFT_seconds','full_reference_workflow_seconds','total_case_wall_seconds','DFT_to_reference_ratio']:
            compare(source[key],values[key],basis+' '+key)
    raw_by_id={c['case_id']:c for c in raw['cases']}
    for case in primary:
        compare(raw_by_id[case['case_id']],case,'consolidated case '+case['case_id'])
    phase_walls={phase:sum(c['total_wall_seconds'] for c in raw['cases'] if c['phase']==phase)
                 for phase in ['primary','feasibility','grid5_sensitivity']}
    for phase,total in phase_walls.items():
        compare(completion['phase_wall_seconds'][phase],total,phase+' phase wall')
    all_components=sum(t['wall_seconds'] for c in raw['cases'] for t in c['components'])
    compare(completion['all_recorded_components_wall_seconds'],all_components,'whole-study recorded components')
    report=dict(reviewed_utc=datetime.now(timezone.utc).isoformat(),
        methodology='Independent Decimal arithmetic from per-case and archived energies, calculated before loading analyzer tables. No quantum calculations; no analyzer functions imported.',
        tolerance_for_display_numeric_comparisons_kcal_mol=Decimal('2e-8'),
        rule_boundary_tolerance_kcal_mol=EPS,
        hartree_to_kcal_mol=KCAL,
        conversion_note='Uses the frozen run\'s recorded SciPy-constant conversion. An initial nominal conversion of 627.5094740631 differed by 3.23e-13 relatively and changed no decision; the exact metadata mismatch was reconciled before final review.',
        artifact_sha256={'review_script':sha(Path(__file__)),'protocol':sha(STUDY/'protocol.json'),
            'archived_parent':sha(PRIOR),'raw_results':sha(STUDY/'results/raw_results.json'),
            'analysis':sha(analysis_path)},new_primary_method_energy_entries=new_primary_count,
        geometry_basis_cases=len(primary),complete_rosters=roster,
        curve_summaries=curves,sto_bridge_max_anchored_error_kcal_mol=bridge,
        policy_checks=policies,component_costs=costs,phase_wall_seconds=phase_walls,
        total_run_wall_seconds=completion['total_run_wall_seconds'],
        recorded_method_components_seconds=all_components,
        total_wall_outside_recorded_components_seconds=completion['total_run_wall_seconds']-all_components,
        comparison_count=checked,mismatches=mismatches,passed=not mismatches,
        scope='One exposed molecule at fixed geometries. CCSD(T) is an approximate comparator. Costs include the named unique method components and stability/attempt work; molecular creation, T1/D1 calculation, file writing and other outside-component time are not a complete adaptive execution. Archived STO-3G costs are not mixed with the current host.')
    target=HERE/'BASIS_NUMERIC_REVIEW.json'
    target.write_text(json.dumps(report,indent=2,default=float,allow_nan=False)+'\n')
    print(json.dumps(dict(passed=report['passed'],comparisons=checked,policies=len(policies),
                         new_primary_records=new_primary_count,mismatches=mismatches,
                         output=str(target)),indent=2,default=float))
    if mismatches:
        raise SystemExit(1)


if __name__ == '__main__':
    main()

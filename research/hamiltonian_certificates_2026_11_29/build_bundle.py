"""Build concise inspection data without modifying frozen experiment outputs."""
from collections import Counter
from fractions import Fraction
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
data=json.loads((HERE/'results/study_results.json').read_text())


def rows_for(policy):
    rows=[]
    for i,case in enumerate(data['cases']):
        proof=policy['certificates'][i];geometry=case['geometry'];idx=case['hf_determinant_index']
        upper=Fraction.from_float(float.fromhex(case['canonical_matrix_binary64_hex'][idx][idx]))
        if i==policy['incumbent_index'] and policy['refinement'] is not None:
            value=policy['refinement']['exact_variational_upper']
            upper=min(upper,Fraction(int(value['numerator']),int(value['denominator'])))
        lower=proof['threshold'] if proof['certified'] else proof['gershgorin_lower']
        rows.append(dict(id=geometry['geometry_id'],label='H4 rectangle',coordinate=geometry['coordinate_value'],unit='Angstrom',
            dimension=case['dimension'],lower_hartree=lower['approximate'],lower_exact=lower['numerator']+'/'+lower['denominator'],
            lower_meaning='Proved strictly above screening threshold' if proof['certified'] else 'Unconditional exact Gershgorin bound',
            upper_hartree=float(upper),upper_exact=str(upper.numerator)+'/'+str(upper.denominator),
            reference_hartree=case['reference']['energy_hartree'],threshold_hartree=proof['threshold']['approximate'],
            threshold_exact=proof['threshold']['numerator']+'/'+proof['threshold']['denominator'],
            certificate_valid=proof['certified'],exclusion_certified=proof['certified'],
            decision='Exclude' if proof['certified'] else 'Retain: exclusion not certified',method=proof['method'],
            proof_seconds=proof['seconds'],verification_seconds=proof['verification_seconds'],
            construction_seconds=case['timings']['dense_assembly_seconds']+case['timings']['exact_matrix_conversion_seconds'],
            reference_seconds=case['reference']['kernel_seconds']+case['reference']['diagnostics_seconds'],
            reference_kernel_seconds=case['reference']['kernel_seconds'],reference_diagnostics_seconds=case['reference']['diagnostics_seconds'],
            certificate_hash=proof.get('factorization_sha256'),positive_pivots=proof.get('positive_pivot_count'),
            factorization_reconstruction=proof['independent_exact_reconstruction_passed'],
            source_file='results/study_results.json',matrix_file='results/matrices/'+geometry['geometry_id']+'.json'))
    return rows


policies=[]
for policy in data['policies']:
    item={k:policy[k] for k in ['mode','delta_hartree','incumbent_geometry_id','threshold','excluded_count',
                                 'retained_geometry_ids','all_reference_competitive_retained','accounting']}
    item['rows']=rows_for(policy)
    item['stage_counts']=dict(Counter(c['method'] for c in policy['certificates']))
    item['accounting']={**policy['accounting'],
       'all_reference_kernel_seconds':sum(c['reference']['kernel_seconds'] for c in data['cases']),
       'all_reference_diagnostics_seconds':sum(c['reference']['diagnostics_seconds'] for c in data['cases']),
       'retained_reference_kernel_seconds':sum(data['cases'][i]['reference']['kernel_seconds'] for i in policy['retained_indices']),
       'retained_reference_diagnostics_seconds':sum(data['cases'][i]['reference']['diagnostics_seconds'] for i in policy['retained_indices']),
       'proposed_workflow_reference_calls':len(policy['retained_indices']),
       'actual_study_reference_calls_including_audit':len(data['cases'])}
    assert abs(item['accounting']['all_reference_kernel_seconds']+item['accounting']['all_reference_diagnostics_seconds']+
               item['accounting']['shared_rhf_and_integrals_seconds']-item['accounting']['composed_full_fci_seconds'])<1e-12
    assert abs(item['accounting']['retained_reference_kernel_seconds']+item['accounting']['retained_reference_diagnostics_seconds']-
               item['accounting']['retained_reference_seconds'])<1e-12
    policies.append(item)
primary=policies[0]
bundle=dict(title='Direct Hamiltonian decision certificates',primary_tolerance_hartree=.001,
    primary_incumbent=primary['incumbent_geometry_id'],
    guarantee='Exact positive-definiteness proof for the explicitly recorded symmetric binary64 matrix, interpreted as exact dyadic rationals. Integral-generation, basis-set, geometry, and physical-model errors are not bounded.',
    decision_rule='Exclude i only if H_i - (U + delta) I is proved positive definite. U is a singlet variational upper bound on an incumbent.',
    main_result='Six of ten candidates excluded by exact finite-matrix proofs, all competitive candidates retained, and 15.407 times the composed full-FCI workflow cost.',
    workflow_reference_calls=4,audit_reference_calls=10,policy_reference_calls_not_needed=6,
    time_interpretation='Observed single-run component sums, not a repeated speed benchmark. Full setup and independent proof reconstruction are included. All ten reference energies were ultimately computed for audit.',
    primary_accounting=primary['accounting'],metadata=data['metadata'],verification=data['verification'],
    stage_counts_all_policies=dict(Counter(c['method'] for p in data['policies'] for c in p['certificates'])),
    rows=primary['rows'],policies=policies)
amendment_path=HERE/'results_integer_congruence/study_results.json'
if amendment_path.exists():
    amendment=json.loads(amendment_path.read_text())
    amended_policies=[]
    for policy in amendment['policies']:
        counterpart=next(p for p in policies if p['mode']==policy['mode'] and p['delta_hartree']==policy['delta_hartree'])
        rows=[]
        for original_row,proof in zip(counterpart['rows'],policy['proofs']):
            row=dict(original_row)
            row.update(method=proof['method'],certificate_valid=proof['certified'],exclusion_certified=proof['certified'],
                decision='Exclude' if proof['certified'] else 'Retain: exclusion not certified',
                proof_seconds=proof['seconds'],verification_seconds=proof['independent_verification_seconds'],
                certificate_hash=proof.get('b_integer_sha256'),positive_pivots=None,
                positive_congruence_margins=len(proof.get('strict_row_margins',[])),
                min_scaled_congruence_margin=proof.get('min_scaled_margin'),
                factorization_reconstruction=proof['independent_verification_passed'],
                source_file='results_integer_congruence/study_results.json')
            rows.append(row)
        amended_policies.append({**{k:v for k,v in policy.items() if k!='proofs'},'rows':rows})
    bundle['integer_amendment']=dict(status='Post-result verifier development on the same exposed matrices; original frozen study unchanged.',
        theorem='Strict Gershgorin margins of exact Q_int A_int Q_int^T prove positive definiteness. This also forces Q_int nonsingular, proving A positive definite. Numerical inverse quality is not assumed.',
        scope=bundle['guarantee'],whole_amendment_elapsed_seconds=amendment['whole_amendment_elapsed_seconds'],
        all_certificate_reconstructions_passed=amendment['all_certificate_reconstructions_passed'],policies=amended_policies)
(HERE/'results/dashboard_bundle.json').write_text(json.dumps(bundle,indent=2)+'\n')
files=[]
for file in sorted(HERE.rglob('*')):
    if not file.is_file() or '__pycache__' in file.parts or file.name=='deliverable_manifest.json':continue
    raw=file.read_bytes();files.append(dict(path=str(file.relative_to(HERE)),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
dependencies=[]
for file in [HERE.parent/'certificates/independent_dense_ed.py',HERE.parent/'electronic_structure/protocol.json']:
    dependencies.append(dict(path=str(file.relative_to(HERE.parent.parent)),sha256=hashlib.sha256(file.read_bytes()).hexdigest()))
(HERE/'deliverable_manifest.json').write_text(json.dumps(dict(files=files,repository_dependencies=dependencies),indent=2)+'\n')
print(json.dumps(dict(files=len(files),bundle_bytes=(HERE/'results/dashboard_bundle.json').stat().st_size,
    results_gzip_bytes=(HERE/'results/study_results.json.gz').stat().st_size,
    primary_stage_counts=primary['stage_counts'],all_stage_counts=bundle['stage_counts_all_policies'],
    all_reference_kernel_seconds=primary['accounting']['all_reference_kernel_seconds'],
    all_reference_diagnostics_seconds=primary['accounting']['all_reference_diagnostics_seconds']),indent=2))

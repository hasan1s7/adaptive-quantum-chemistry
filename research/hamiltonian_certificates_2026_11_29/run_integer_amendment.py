"""Fixed post-result verifier development; no reference outcomes used to screen."""
from datetime import datetime,timezone
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from time import perf_counter
import numpy as np
from exact_spectral_screen import exact_symmetric_matrix,variational_upper,rational
from integer_congruence import certify,verify

HERE=Path(__file__).resolve().parent
protocol=json.loads((HERE/'integer_amendment_protocol.json').read_text())
for filename,expected in protocol['code_sha256'].items():
    if hashlib.sha256((HERE/filename).read_bytes()).hexdigest()!=expected:raise RuntimeError('Source hash mismatch: '+filename)
started=perf_counter();out=HERE/'results_integer_congruence';out.mkdir(exist_ok=True)
matrices=[];records=[];matrix_start=perf_counter()
for width in protocol['widths_angstrom']:
    gid=f'H4_sto3g_a{width:.2f}'.replace('.','p')
    record=json.loads((HERE/'results/matrices'/f'{gid}.json').read_text());records.append(record)
    matrices.append(exact_symmetric_matrix([[float.fromhex(x) for x in row] for row in record['canonical_matrix_binary64_hex']]))
input_read_seconds=perf_counter()-matrix_start
policies=[]
for mode in protocol['modes']:
    start=perf_counter();upper=[]
    for h,record in zip(matrices,records):
        vector=[0]*len(h);vector[record['hf_determinant_index']]=1
        upper.append(variational_upper(h,vector))
    incumbent=min(range(len(upper)),key=lambda i:(upper[i],records[i]['geometry']['geometry_id']))
    refinement_seconds=0.
    if mode=='paired_incumbent':
        t=perf_counter();indices=records[incumbent]['paired_determinant_indices']
        a=np.asarray([[float(x) for x in row] for row in matrices[incumbent]])
        vals,vecs=np.linalg.eigh(a[np.ix_(indices,indices)])
        vector=[Fraction()]*len(a)
        for i,x in zip(indices,vecs[:,0]):vector[i]=rational(x)
        upper[incumbent]=min(upper[incumbent],variational_upper(matrices[incumbent],vector))
        refinement_seconds=perf_counter()-t
    threshold=min(upper)+Fraction(protocol['delta_hartree'])
    proofs=[];retained=[]
    for i,h in enumerate(matrices):
        proof=certify(h,threshold);t=perf_counter()
        valid=verify(h,proof) if proof['certified'] else None
        verify_seconds=perf_counter()-t
        if proof['certified'] and not valid:raise RuntimeError('Independent certificate verification failed')
        if not proof['certified']:retained.append(i)
        proof.update(geometry_id=records[i]['geometry']['geometry_id'],independent_verification_passed=valid,
                     independent_verification_seconds=verify_seconds)
        proofs.append(proof)
    policy=dict(mode=mode,delta_hartree=float(Fraction(protocol['delta_hartree'])),
        incumbent_geometry_id=records[incumbent]['geometry']['geometry_id'],
        upper_hartree=[float(x) for x in upper],threshold_numerator=str(threshold.numerator),
        threshold_denominator=str(threshold.denominator),threshold_hartree=float(threshold),
        retained_indices=retained,excluded_count=len(matrices)-len(retained),
        retained_geometry_ids=[records[i]['geometry']['geometry_id'] for i in retained],proofs=proofs,
        timings=dict(refinement_seconds=refinement_seconds,
            proposed_certificate_seconds=sum(p['seconds'] for p in proofs),
            independent_verification_seconds=sum(p['independent_verification_seconds'] for p in proofs),
            measured_policy_seconds=perf_counter()-start))
    policies.append(policy)
    (out/'decisions_before_reference_audit.json').write_text(json.dumps(dict(protocol=protocol,policies=policies),indent=2)+'\n')
# Only now open the prior full-reference audit for outcome/cost comparison.
original=json.loads((HERE/'results/study_results.json').read_text())
for p in policies:
    counterpart=next(x for x in original['policies'] if x['mode']==p['mode'] and x['delta_hartree']==p['delta_hartree'])
    p['same_exclusions_as_fraction_ldl']=p['retained_indices']==counterpart['retained_indices']
    p['all_reference_competitive_retained']=set(counterpart['reference_competitive_indices'])<=set(p['retained_indices'])
    previous=counterpart['accounting'];t=p['timings']['measured_policy_seconds']
    p['accounting']=dict(shared_rhf_and_integrals_seconds=previous['shared_rhf_and_integrals_seconds'],
        matrix_setup_seconds=previous['screening_matrix_setup_seconds'],measured_new_policy_seconds=t,
        retained_reference_seconds=previous['retained_reference_seconds'],
        composed_pipeline_seconds=previous['shared_rhf_and_integrals_seconds']+previous['screening_matrix_setup_seconds']+t+previous['retained_reference_seconds'],
        composed_full_fci_seconds=previous['composed_full_fci_seconds'],
        same_reference_kernel_and_diagnostics_charges_as_original=True,
        timing_scope='New verifier measured on stored matrices. Shared molecular setup/matrix/reference components reused from the original observed execution. Not a new end-to-end physical run or repeated benchmark.')
    p['accounting']['pipeline_to_full_fci_ratio']=p['accounting']['composed_pipeline_seconds']/p['accounting']['composed_full_fci_seconds']
    p['accounting']['fraction_policy_to_integer_policy_ratio']=counterpart['timings']['total_policy_seconds']/t
report=dict(protocol=protocol,finished_utc=datetime.now(timezone.utc).isoformat(),
    whole_amendment_elapsed_seconds=perf_counter()-started,input_file_read_and_conversion_seconds=input_read_seconds,
    policies=policies,all_certificate_reconstructions_passed=all(p['independent_verification_passed'] for x in policies for p in x['proofs'] if p['certified']))
(out/'study_results.json').write_text(json.dumps(report,indent=2)+'\n')
summary={k:v for k,v in report.items() if k!='policies'}
summary['policies']=[{k:v for k,v in p.items() if k!='proofs'} for p in policies]
(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))

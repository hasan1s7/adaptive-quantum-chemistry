"""Add portable incumbent vectors without changing any frozen study record."""
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
from pathlib import Path

import numpy as np

from verify_release_certificate import verify_release

HERE = Path(__file__).resolve().parent


def scalar(x):
    return dict(numerator=str(x.numerator),denominator=str(x.denominator))


def rational(x):
    return Fraction(int(x['numerator']),int(x['denominator']))


def descriptor(path):
    return dict(path=str(path.relative_to(HERE)),sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def main():
    original_path = HERE/'results/study_results.json'
    original = json.loads(original_path.read_text())
    witnesses = []
    for policy in original['policies']:
        if rational(policy['delta_exact']) != Fraction(1,1000):
            continue
        case = original['cases'][policy['incumbent_index']]
        indices = case['paired_determinant_indices']
        matrix = [[Fraction.from_float(float.fromhex(x)) for x in row]
                  for row in case['canonical_matrix_binary64_hex']]
        if policy['mode'] == 'paired_incumbent':
            small = np.asarray([[float(matrix[i][j]) for j in indices] for i in indices])
            vector = np.linalg.eigh(small)[1][:,0]
            frozen_upper = rational(policy['refinement']['exact_variational_upper'])
        else:
            vector = [float(i == case['hf_determinant_index']) for i in indices]
            frozen_upper = matrix[case['hf_determinant_index']][case['hf_determinant_index']]
        coefficients = [Fraction.from_float(float(x)) for x in vector]
        norm = sum(x*x for x in coefficients)
        upper = sum(coefficients[i]*matrix[indices[i]][indices[j]]*coefficients[j]
                    for i in range(6) for j in range(6))/norm
        if upper != frozen_upper:
            raise RuntimeError('Reconstructed upper differs from frozen upper: '+policy['mode'])
        delta = rational(policy['delta_exact'])
        if upper+delta != rational(policy['threshold']):
            raise RuntimeError('Reconstructed threshold differs from frozen threshold')
        witnesses.append(dict(mode=policy['mode'],incumbent_geometry_id=policy['incumbent_geometry_id'],
            spatial_orbitals=4,electrons_alpha_beta=[2,2],paired_indices=indices,
            paired_bitstrings=[case['determinant_bitstrings'][i] for i in indices],
            six_component_binary64_hex=[float(x).hex() for x in vector],
            norm_squared=scalar(norm),upper_exact=scalar(upper),frozen_upper_exact=scalar(frozen_upper),
            delta_exact=scalar(delta),threshold_exact=scalar(upper+delta)))
    matrix_records = []
    for case in original['cases']:
        gid = case['geometry']['geometry_id']
        matrix_records.append(dict(geometry_id=gid,**descriptor(HERE/'results/matrices'/f'{gid}.json')))
    sidecar = dict(schema_version=1,created_utc=datetime.now(timezone.utc).isoformat(),
        status='Additive post-result proof-portability repair. No frozen records or original timings changed.',
        scope='Exact exclusion for the ten recorded symmetric binary64 matrices interpreted as dyadic rationals, with target equal to the minimum Rayleigh quotient on the declared singlet subspace. No enclosure of integral, basis, geometry or physical-model error.',
        provenance='The paired proposal was reconstructed from its stored 6x6 matrix. Its exact quotient equals the frozen quotient. This sidecar stores the omitted dyadic vector so an independent checker needs no eigensolver.',
        frozen_original_source=descriptor(original_path),
        integer_proofs=descriptor(HERE/'results_integer_congruence/study_results.json'),
        matrix_records=matrix_records,incumbent_witnesses=witnesses,
        source_code={p.name:descriptor(p)['sha256'] for p in
                     [Path(__file__),HERE/'verify_release_certificate.py']})
    target = HERE/'incumbent_witnesses.json'
    target.write_text(json.dumps(sidecar,indent=2,allow_nan=False)+'\n')
    verified = verify_release(target)
    (HERE/'incumbent_witness_verification.json').write_text(json.dumps(verified,indent=2,allow_nan=False)+'\n')
    print(json.dumps(verified,indent=2,allow_nan=False))


if __name__ == '__main__':
    main()

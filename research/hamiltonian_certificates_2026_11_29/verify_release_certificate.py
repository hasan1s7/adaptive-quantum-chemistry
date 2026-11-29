"""Verify the complete finite-matrix exclusion claim using only the stdlib.

Inputs are the incumbent sidecar, hexadecimal matrix records, and existing
integer congruence witnesses. No eigensolver, PySCF, NumPy, reference energies,
or claimed numerical accuracy is needed. Retained candidates remain unresolved.
"""
from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
from itertools import combinations
import json
import math
from pathlib import Path
from time import perf_counter


def require(condition, message):
    if not condition:
        raise ValueError(message)


def exact(value):
    denominator = int(value['denominator'])
    require(denominator > 0, 'Rational denominator must be positive')
    return Fraction(int(value['numerator']), denominator)


def dyadic(value):
    number = float.fromhex(value)
    require(math.isfinite(number), 'Nonfinite binary64 input')
    return Fraction.from_float(number)


def integer_hash(matrix):
    encoded = json.dumps([[str(x) for x in row] for row in matrix],
                         separators=(',', ':')).encode()
    return hashlib.sha256(encoded).hexdigest()


def load_hashed(root, descriptor):
    raw = (root / descriptor['path']).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == descriptor['sha256'],
            'File digest mismatch: ' + descriptor['path'])
    return json.loads(raw)


def matrix_and_basis(record, norb, nelec):
    basis = [sum(1 << p for p in alpha) + sum(1 << (norb + p) for p in beta)
             for alpha in combinations(range(norb), nelec[0])
             for beta in combinations(range(norb), nelec[1])]
    require(record['determinant_bitstrings'] == basis, 'Determinant convention mismatch')
    matrix = [[dyadic(x) for x in row] for row in record['canonical_matrix_binary64_hex']]
    n = len(basis)
    require(record['dimension'] == n and len(matrix) == n and
            all(len(row) == n for row in matrix), 'Matrix dimension mismatch')
    require(all(matrix[i][j] == matrix[j][i] for i in range(n) for j in range(i)),
            'Matrix is not exactly symmetric')
    return matrix, basis


def spin_raise(vector, basis, norb):
    """Direct exact action of sum_p a^dagger_(p,alpha) a_(p,beta)."""
    output = {}
    for coefficient, bits in zip(vector, basis):
        if not coefficient:
            continue
        for p in range(norb):
            beta_mask, alpha_mask = 1 << (norb + p), 1 << p
            if not bits & beta_mask:
                continue
            sign = -1 if (bits & (beta_mask - 1)).bit_count() % 2 else 1
            without_beta = bits ^ beta_mask
            if without_beta & alpha_mask:
                continue
            sign *= -1 if (without_beta & (alpha_mask - 1)).bit_count() % 2 else 1
            destination = without_beta | alpha_mask
            output[destination] = output.get(destination, Fraction()) + sign * coefficient
    return {bits: value for bits, value in output.items() if value}


def verify_incumbent(witness, record):
    norb, nelec = witness['spatial_orbitals'], witness['electrons_alpha_beta']
    require(norb == 4 and nelec == [2, 2], 'This release targets the declared H4 sector')
    matrix, basis = matrix_and_basis(record, norb, nelec)
    paired = [i for i, bits in enumerate(basis)
              if (bits & ((1 << norb) - 1)) == (bits >> norb)]
    require(witness['paired_indices'] == paired and len(paired) == 6,
            'Paired support does not match the determinant basis')
    require(witness['paired_bitstrings'] == [basis[i] for i in paired],
            'Paired bitstring mismatch')
    coefficients = [dyadic(x) for x in witness['six_component_binary64_hex']]
    require(len(coefficients) == 6, 'Expected the six paired-subspace coefficients')
    vector = [Fraction()] * len(basis)
    for i, coefficient in zip(paired, coefficients):
        vector[i] = coefficient
    norm_squared = sum(x * x for x in vector)
    require(norm_squared > 0, 'Zero incumbent vector')
    require(not spin_raise(vector, basis, norb), 'Incumbent is not annihilated by S+')
    # All determinants have M_s=0. Together with S+v=0 this gives S^2 v=0.
    numerator = sum(vector[i] * matrix[i][j] * vector[j]
                    for i in range(len(vector)) for j in range(len(vector)))
    upper = numerator / norm_squared
    require(norm_squared == exact(witness['norm_squared']), 'Stored norm mismatch')
    require(upper == exact(witness['upper_exact']), 'Stored Rayleigh quotient mismatch')
    require(upper == exact(witness['frozen_upper_exact']), 'Frozen upper bound mismatch')
    delta = exact(witness['delta_exact'])
    require(delta >= 0, 'Negative competitive tolerance')
    threshold = upper + delta
    require(threshold == exact(witness['threshold_exact']), 'U + delta threshold mismatch')
    return upper, delta, threshold


def verify_positive_shift(matrix, threshold, proof):
    n = len(matrix)
    require(proof['certified'] is True and proof['dimension'] == n, 'Invalid proof status')
    proof_threshold = Fraction(int(proof['threshold_numerator']),
                               int(proof['threshold_denominator']))
    require(proof_threshold == threshold, 'Candidate uses a different threshold')
    shifted = [[matrix[i][j] - (threshold if i == j else 0)
                for j in range(n)] for i in range(n)]
    if proof['method'] == 'exact_gershgorin':
        require(all(row[i] - sum(abs(x) for j, x in enumerate(row) if j != i) > 0
                    for i, row in enumerate(shifted)), 'Failed direct Gershgorin proof')
        return
    require(proof['method'] == 'exact_integer_congruence', 'Unsupported proof method')
    a_scale, q_scale = int(proof['a_denominator_scale']), int(proof['q_denominator_scale'])
    require(a_scale > 0 and q_scale > 0, 'Nonpositive denominator scale')
    scaled = [[x * a_scale for x in row] for row in shifted]
    require(all(x.denominator == 1 for row in scaled for x in row),
            'A denominator scale does not clear every coefficient')
    a = [[x.numerator for x in row] for row in scaled]
    q = [[int(x) for x in row] for row in proof['q_integer']]
    require(len(q) == n and all(len(row) == n for row in q), 'Q dimension mismatch')
    require(integer_hash(a) == proof['a_integer_sha256'], 'A integer digest mismatch')
    require(integer_hash(q) == proof['q_integer_sha256'], 'Q integer digest mismatch')
    # Independent scalar loops: (Q A) Q^T. No matrix library is imported.
    qa = [[sum(q[i][k] * a[k][j] for k in range(n)) for j in range(n)] for i in range(n)]
    b = [[sum(qa[i][k] * q[j][k] for k in range(n)) for j in range(n)] for i in range(n)]
    require(all(b[i][j] == b[j][i] for i in range(n) for j in range(i)),
            'Congruence is not exactly symmetric')
    require(integer_hash(b) == proof['b_integer_sha256'], 'B integer digest mismatch')
    margins = [row[i] - sum(abs(x) for j, x in enumerate(row) if j != i)
               for i, row in enumerate(b)]
    require(all(x > 0 for x in margins), 'Congruence does not prove strict positivity')
    require([str(x) for x in margins] == proof['strict_row_margins'], 'Stored margin mismatch')
    # B > 0 forces Q nonsingular. Thus A > 0 by congruence; scales are positive.


def verify_release(sidecar_path):
    started = perf_counter()
    root = sidecar_path.parent
    sidecar = json.loads(sidecar_path.read_text())
    require(sidecar['schema_version'] == 1, 'Unsupported sidecar schema')
    source = load_hashed(root, sidecar['integer_proofs'])
    records = {}
    for descriptor in sidecar['matrix_records']:
        record = load_hashed(root, descriptor)
        gid = record['geometry']['geometry_id']
        require(gid == descriptor['geometry_id'] and gid not in records, 'Duplicate/mismatched matrix')
        records[gid] = record
    require(len(records) == 10, 'The declared release has ten candidates')
    matrices = {gid: matrix_and_basis(record, 4, [2, 2])[0]
                for gid, record in records.items()}
    reports = []
    modes = [w['mode'] for w in sidecar['incumbent_witnesses']]
    require(sorted(modes) == ['paired_incumbent', 'rhf_incumbent'], 'Witness modes mismatch')
    for witness in sidecar['incumbent_witnesses']:
        matching = [p for p in source['policies'] if p['mode'] == witness['mode']]
        require(len(matching) == 1, 'Expected one policy for each incumbent mode')
        policy = matching[0]
        require(policy['incumbent_geometry_id'] == witness['incumbent_geometry_id'],
                'Incumbent identity mismatch')
        upper, delta, threshold = verify_incumbent(witness, records[witness['incumbent_geometry_id']])
        require(Fraction(int(policy['threshold_numerator']), int(policy['threshold_denominator']))
                == threshold, 'Policy threshold differs from verified U + delta')
        proofs = policy['proofs']
        require(len(proofs) == len(records) and
                {p['geometry_id'] for p in proofs} == set(records), 'Candidate roster mismatch')
        excluded, retained = [], []
        for proof in proofs:
            gid = proof['geometry_id']
            require(type(proof['certified']) is bool, 'Proof status must be boolean')
            if not proof['certified']:
                retained.append(gid)
                continue
            verify_positive_shift(matrices[gid], threshold, proof)
            excluded.append(gid)
        require(len(retained) == len(policy['retained_geometry_ids']) and
                set(retained) == set(policy['retained_geometry_ids']) and
                len(excluded) == policy['excluded_count'], 'Recorded decision set mismatch')
        reports.append(dict(mode=witness['mode'],incumbent_rayleigh_verified=True,
                            spin_raise_exactly_zero=True,threshold_equals_upper_plus_delta=True,
                            upper_exact=str(upper),delta_exact=str(delta),threshold_exact=str(threshold),
                            certified_exclusions=excluded,unresolved_retained=retained))
    return dict(verified=True,scope=sidecar['scope'],matrix_count=len(records),policies=reports,
                certificate_count=sum(len(p['certified_exclusions']) for p in reports),
                verification_seconds=perf_counter()-started,
                timing_scope='Additional post-result portability audit; frozen operational timings are unchanged.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sidecar',nargs='?',type=Path,
                        default=Path(__file__).with_name('incumbent_witnesses.json'))
    args = parser.parse_args()
    print(json.dumps(verify_release(args.sidecar.resolve()),indent=2,allow_nan=False))

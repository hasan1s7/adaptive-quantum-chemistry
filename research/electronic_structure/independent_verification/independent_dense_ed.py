"""Independent fixed-Ms determinant Hamiltonian construction and diagonalization.

No PySCF imports. Spatial integrals must be in an orthonormal basis, with chemist
ERI convention (pq|rs). Spin-orbitals are alpha 0..n-1, beta n..2n-1.
"""
import hashlib
import itertools
import json
import math
from pathlib import Path
import time

import numpy as np


def determinant_basis(norb, nelec):
    na, nb = nelec
    return [sum(1 << p for p in alpha) + sum(1 << (norb+p) for p in beta)
            for alpha in itertools.combinations(range(norb), na)
            for beta in itertools.combinations(range(norb), nb)]


def annihilate(bits, orbital):
    mask = 1 << orbital
    if not bits & mask:
        return None
    sign = -1 if (bits & (mask-1)).bit_count() % 2 else 1
    return bits ^ mask, sign


def create(bits, orbital):
    mask = 1 << orbital
    if bits & mask:
        return None
    sign = -1 if (bits & (mask-1)).bit_count() % 2 else 1
    return bits | mask, sign


def act(bits, operations):
    """Operations listed in order of application, rightmost operator first."""
    sign = 1
    for creation, orbital in operations:
        result = create(bits,orbital) if creation else annihilate(bits,orbital)
        if result is None:
            return None
        bits, factor = result
        sign *= factor
    return bits, sign


def hamiltonian(h1, eri, nelec, max_determinants=1200):
    h1 = np.asarray(h1, dtype=float)
    eri = np.asarray(eri, dtype=float)
    n = len(h1)
    assert h1.shape == (n,n) and eri.shape == (n,n,n,n)
    assert np.isfinite(h1).all() and np.isfinite(eri).all()
    basis = determinant_basis(n,nelec)
    if len(basis) > max_determinants:
        raise ValueError(f'Dense verifier limit: {len(basis)} determinants > {max_determinants}')
    lookup = {bits:i for i,bits in enumerate(basis)}
    matrix = np.zeros((len(basis),len(basis)))
    # Use every nonzero integral; no numerical coefficient truncation.
    one_terms = [(p,q,h1[p,q]) for p in range(n) for q in range(n) if h1[p,q] != 0]
    two_terms = [(p,q,r,s,.5*eri[p,q,r,s]) for p in range(n) for q in range(n)
                 for r in range(n) for s in range(n) if eri[p,q,r,s] != 0]
    for column,bits in enumerate(basis):
        for p,q,coefficient in one_terms:
            for spin in [0,n]:
                outcome = act(bits,[(False,q+spin),(True,p+spin)])
                if outcome is not None:
                    dest,sign = outcome
                    matrix[lookup[dest],column] += coefficient*sign
        for p,q,r,s,coefficient in two_terms:
            for sigma in [0,n]:
                for tau in [0,n]:
                    outcome = act(bits,[(False,q+sigma),(False,s+tau),(True,r+tau),(True,p+sigma)])
                    if outcome is not None:
                        dest,sign = outcome
                        matrix[lookup[dest],column] += coefficient*sign
    return matrix,basis


def spin_square(vector,basis,norb,nelec):
    # <S^2> = ||S+ psi||^2 + Ms(Ms+1), with S+ = sum_p a†pα apβ.
    raised = {}
    for coefficient,bits in zip(vector,basis):
        for p in range(norb):
            result = act(bits,[(False,p+norb),(True,p)])
            if result is not None:
                dest,sign = result
                raised[dest] = raised.get(dest,0) + coefficient*sign
    ms = (nelec[0]-nelec[1])/2
    return float(sum(abs(c)**2 for c in raised.values()) + ms*(ms+1))


def diagonalize(h1,eri,nelec,enuc=0):
    started = time.perf_counter()
    matrix,basis = hamiltonian(h1,eri,nelec)
    hermiticity_error = float(np.max(np.abs(matrix-matrix.T)))
    if hermiticity_error > 1e-10:
        raise ValueError(f'Non-Hermitian assembled Hamiltonian: {hermiticity_error}')
    eigenvalues,eigenvectors = np.linalg.eigh(matrix)
    energy = float(eigenvalues[0])
    vector = eigenvectors[:,0]
    return dict(determinants=len(basis),electronic_energy_hartree=energy,
                nuclear_repulsion_hartree=float(enuc),total_energy_hartree=energy+enuc,
                eigen_residual_norm=float(np.linalg.norm(matrix@vector-energy*vector)),
                hermiticity_error=hermiticity_error,
                ground_spin_square=spin_square(vector,basis,len(h1),nelec),
                dense_construction_and_diagonalization_seconds=time.perf_counter()-started)


def operator_self_checks():
    one = diagonalize([[-.7]],[[[[.6]]]],(1,1),.3)
    assert abs(one['total_energy_hartree']-(-.5))<1e-12
    h = np.array([[-1,.2],[.2,-.3]])
    one_e = diagonalize(h,np.zeros((2,2,2,2)),(1,0),.1)
    assert abs(one_e['total_energy_hartree']-(np.linalg.eigvalsh(h)[0]+.1))<1e-12
    assert abs(one_e['ground_spin_square']-.75)<1e-12
    u,t = 4.,1.
    repulsion = np.zeros((2,2,2,2));repulsion[0,0,0,0]=u;repulsion[1,1,1,1]=u
    hubbard = diagonalize([[0,-t],[-t,0]],repulsion,(1,1))
    exact = (u-math.sqrt(u*u+16*t*t))/2
    assert abs(hubbard['total_energy_hartree']-exact)<1e-12
    assert abs(hubbard['ground_spin_square'])<1e-12
    return {'one_orbital_two_electron':'passed','one_electron_hopping':'passed','two_site_Hubbard_singlet':'passed'}


def verify_fixture(path):
    raw=Path(path).read_bytes(); fixture=json.loads(raw)
    h1=fixture.get('h1',fixture.get('h1_hartree'))
    eri=fixture.get('eri',fixture.get('eri_chemist_hartree'))
    nelec=tuple(fixture['nelec'])
    enuc=fixture.get('Enuc',fixture.get('nuclear_repulsion_hartree'))
    expected=fixture.get('FCI_total_energy',fixture.get('reference_total_energy_hartree'))
    result=diagonalize(h1,eri,nelec,enuc)
    result.update(fixture=str(path),fixture_sha256=hashlib.sha256(raw).hexdigest(),
                  reference_total_energy_hartree=expected,
                  absolute_difference_hartree=abs(result['total_energy_hartree']-expected))
    if 'mo_coefficients' in fixture and 'ao_overlap' in fixture:
        coefficients=np.asarray(fixture['mo_coefficients'])
        overlap=np.asarray(fixture['ao_overlap'])
        ortho_error=float(np.max(np.abs(coefficients.T@overlap@coefficients-np.eye(len(h1)))))
        result['mo_orthonormality_error']=ortho_error
        if ortho_error>1e-9:raise ValueError('Exported orbital basis is not orthonormal')
    if 'reference_spin_square' in fixture:
        result['reference_spin_square']=fixture['reference_spin_square']
        result['spin_square_difference']=abs(result['ground_spin_square']-fixture['reference_spin_square'])
    result['passed']=result['absolute_difference_hartree']<=1e-9
    return result


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('fixtures',nargs='*');parser.add_argument('--output')
    args=parser.parse_args()
    result={'method':'Independent fermionic creation/annihilation algebra; NumPy dense diagonalization; no PySCF solver calls',
            'limits':'Cross-checks eigensolver/fermion conventions on exported integrals, not independent integral evaluation or complete-basis chemical accuracy',
            'operator_self_checks':operator_self_checks(),
            'fixtures':[verify_fixture(path) for path in args.fixtures]}
    if args.output:Path(args.output).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
    if any(not f['passed'] for f in result['fixtures']):raise SystemExit(1)

"""Executed direct decision certificates for the exposed H4 development scan.

Run with the recorded PySCF interpreter.  All timestamps/timings are measurements,
not fixtures; exact matrix coefficients and thresholds are portable inputs.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
from fractions import Fraction
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import sys
from time import perf_counter

import numpy as np
import pyscf
from pyscf import ao2mo, fci, gto, lib, scf

from exact_spectral_screen import (exact_symmetric_matrix, rational, gershgorin_lower,
    variational_upper, certify_above, verify_certificate)

HERE=Path(__file__).resolve().parent
RESEARCH=HERE.parent
spec=importlib.util.spec_from_file_location('independent_dense_ed',RESEARCH/'certificates/independent_dense_ed.py')
ed=importlib.util.module_from_spec(spec); spec.loader.exec_module(ed)


def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n')


def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def scalar(x): return {'numerator':str(x.numerator),'denominator':str(x.denominator),'approximate':float(x)}


def setup_case(geometry,out):
    start=perf_counter(); gid=geometry['geometry_id']
    mol=gto.M(atom=geometry['atoms_angstrom'],unit='Angstrom',basis='sto-3g',
              charge=0,spin=0,symmetry=False,verbose=4,
              output=str(out/'logs'/f'{gid}.log'))
    setup_seconds=perf_counter()-start
    t=perf_counter(); attempts=[]; solvers=[]
    for guess in ['minao','atom']:
        mf=scf.RHF(mol); mf.conv_tol=1e-11; mf.conv_tol_grad=1e-8;mf.max_cycle=200;mf.chkfile=None
        s=perf_counter(); energy=mf.kernel(dm0=mf.get_init_guess(key=guess))
        attempts.append(dict(initialization=guess,energy_hartree=float(energy),converged=bool(mf.converged),seconds=perf_counter()-s))
        if mf.converged: solvers.append(mf)
    if not solvers: raise RuntimeError(f'Both predefined SCF initializations failed: {gid}')
    mf=min(solvers,key=lambda x:x.e_tot); scf_seconds=perf_counter()-t
    t=perf_counter(); mo=mf.mo_coeff; h1=mo.T@mf.get_hcore()@mo
    eri=ao2mo.restore(1,ao2mo.kernel(mol,mo),mo.shape[1]);enuc=float(mol.energy_nuc())
    transform_seconds=perf_counter()-t
    t=perf_counter(); raw,basis=ed.hamiltonian(h1,eri,mol.nelec)
    raw_asymmetry=float(np.max(np.abs(raw-raw.T)))
    if raw_asymmetry>1e-10:raise RuntimeError(f'Hermiticity gate failed: {gid}')
    # Define a concrete symmetric binary64 matrix, then certify those exact
    # dyadic entries. These operations do NOT bound physical integral errors.
    matrix=np.array((raw+raw.T)*0.5,copy=True)
    matrix[np.diag_indices_from(matrix)]+=enuc
    assembly_seconds=perf_counter()-t
    t=perf_counter(); exact=exact_symmetric_matrix(matrix.tolist()); exact_seconds=perf_counter()-t
    norb=len(h1); nocc=mol.nelec[0]; occ=(1<<nocc)-1
    hf_index=basis.index(occ+(occ<<norb)); vector=[0]*len(basis);vector[hf_index]=1
    paired=[i for i,b in enumerate(basis) if (b&((1<<norb)-1)) == (b>>norb)]
    # Every closed-shell paired determinant is annihilated by S+ exactly.
    assert all(ed.act(basis[i],[(False,p+norb),(True,p)]) is None for i in paired for p in range(norb))
    record=dict(geometry=geometry,dimension=len(basis),determinant_bitstrings=basis,
       canonical_matrix_binary64_hex=[[float(x).hex() for x in row] for row in matrix],
       canonical_matrix_definition='Binary64 round((raw+raw.T)/2), then add binary64 nuclear repulsion to each diagonal; every resulting float is an exact dyadic rational for the certificate.',
       raw_hermiticity_error=raw_asymmetry,scf_energy_hartree=float(mf.e_tot),scf_attempts=attempts,
       hf_determinant_index=hf_index,paired_determinant_indices=paired,paired_basis_spin_raise_is_exactly_zero=True,
       hf_matrix_diagonal_difference_hartree=float(matrix[hf_index,hf_index]-mf.e_tot),
       mo_orthonormality_error=float(np.max(np.abs(mo.T@mol.intor('int1e_ovlp')@mo-np.eye(norb)))),
       timings=dict(molecule_setup_seconds=setup_seconds,rhf_seconds=scf_seconds,
                    integral_transform_seconds=transform_seconds,dense_assembly_seconds=assembly_seconds,
                    exact_matrix_conversion_seconds=exact_seconds))
    save(out/'integrals'/f'{gid}.json',dict(h1_hartree=h1.tolist(),eri_chemist_hartree=eri.tolist(),
       nuclear_repulsion_hartree=enuc,nelec=list(mol.nelec),norb=norb,geometry=geometry,mo_coefficients=mo.tolist(),
       ao_overlap=mol.intor('int1e_ovlp').tolist(),rhf_energy_hartree=float(mf.e_tot)))
    return dict(mol=mol,mf=mf,h1=h1,eri=eri,enuc=enuc,matrix=matrix,exact=exact,basis=basis,
                hf_vector=vector,paired=paired,record=record)


def certificate_record(c,verified,verification_seconds):
    result=dict(certified=c.certified,method=c.method,threshold=scalar(c.threshold),
      dimension=c.dimension,seconds=c.elapsed_seconds,verification_seconds=verification_seconds,
      independent_exact_reconstruction_passed=verified,first_nonpositive_pivot=c.first_nonpositive_pivot,
      gershgorin_lower=scalar(c.lower_bound))
    if c.d is not None:
        result['positive_pivot_count']=len(c.d)
        result['pivots']=[scalar(x) for x in c.d]
        encoded=json.dumps({'l':[[str(x) for x in row] for row in c.l],'d':[str(x) for x in c.d]},separators=(',',':')).encode()
        result['factorization_sha256']=hashlib.sha256(encoded).hexdigest()
        result['largest_rational_integer_bits']=max(max(x.numerator.bit_length(),x.denominator.bit_length()) for row in c.l for x in row)
    return result


def run_policy(cases,mode,delta):
    start=perf_counter(); t=perf_counter()
    uppers=[variational_upper(x['exact'],x['hf_vector']) for x in cases]
    initial_upper_seconds=perf_counter()-t
    incumbent=min(range(len(cases)),key=lambda i:(uppers[i],cases[i]['record']['geometry']['geometry_id']))
    refinement_seconds=0.; refinement=None
    if mode=='paired_incumbent':
        t=perf_counter(); case=cases[incumbent]; indices=case['paired']
        small=case['matrix'][np.ix_(indices,indices)]
        values,vectors=np.linalg.eigh(small)
        vector=[Fraction()]*len(case['basis'])
        for i,v in zip(indices,vectors[:,0]):vector[i]=rational(v)
        u=variational_upper(case['exact'],vector)
        if u<uppers[incumbent]:uppers[incumbent]=u
        refinement_seconds=perf_counter()-t
        refinement=dict(geometry_id=case['record']['geometry']['geometry_id'],subspace_dimension=len(indices),
                        numerical_ritz_value=float(values[0]),exact_variational_upper=scalar(u),
                        normalized_vector_not_required=True,spin_singlet_by_paired_support=True)
    threshold=min(uppers)+rational(delta)
    certificates=[]; retained=[]
    for i,case in enumerate(cases):
        c=certify_above(case['exact'],threshold)
        verified=None;vtime=0.
        if c.certified:
            t=perf_counter(); verified=verify_certificate(case['exact'],c); vtime=perf_counter()-t
            if not verified:raise RuntimeError('Certificate reconstruction failed')
        else:retained.append(i)
        item=certificate_record(c,verified,vtime)
        item['geometry_id']=case['record']['geometry']['geometry_id'];certificates.append(item)
    return dict(mode=mode,delta_hartree=float(rational(delta)),delta_exact=scalar(rational(delta)),
                incumbent_index=incumbent,incumbent_geometry_id=cases[incumbent]['record']['geometry']['geometry_id'],
                threshold=scalar(threshold),variational_upper_hartree=[float(x) for x in uppers],
                retained_indices=retained,retained_geometry_ids=[cases[i]['record']['geometry']['geometry_id'] for i in retained],
                excluded_count=len(cases)-len(retained),refinement=refinement,
                timings=dict(initial_variational_seconds=initial_upper_seconds,refinement_seconds=refinement_seconds,
                  certificates_seconds=sum(c['seconds'] for c in certificates),
                  independent_certificate_verification_seconds=sum(c['verification_seconds'] for c in certificates),
                  total_policy_seconds=perf_counter()-start),certificates=certificates)


def reference(case):
    t=perf_counter(); solver=fci.direct_spin0.FCI(case['mol']);solver.conv_tol=1e-12
    solver.conv_tol_residual=1e-9;solver.max_cycle=400;solver.max_space=40;solver.lindep=1e-20
    e,v=solver.kernel(case['h1'],case['eri'],len(case['h1']),case['mol'].nelec,ecore=case['enuc'])
    kernel_seconds=perf_counter()-t
    t=perf_counter(); h2=solver.absorb_h1e(case['h1'],case['eri'],len(case['h1']),case['mol'].nelec,.5)
    residual=float(np.linalg.norm(solver.contract_2e(h2,v,len(case['h1']),case['mol'].nelec)-(e-case['enuc'])*v))
    ss=float(fci.spin_op.spin_square(v,len(case['h1']),case['mol'].nelec)[0]);diag_seconds=perf_counter()-t
    t=perf_counter(); vals,vecs=np.linalg.eigh(case['matrix']); dense_seconds=perf_counter()-t
    return dict(energy_hartree=float(e),converged=bool(solver.converged),residual_norm_hartree=residual,
                spin_square=ss,kernel_seconds=kernel_seconds,diagnostics_seconds=diag_seconds,
                dense_ground_energy_hartree=float(vals[0]),dense_spin_square=ed.spin_square(vecs[:,0],case['basis'],len(case['h1']),case['mol'].nelec),
                dense_reference_difference_hartree=float(vals[0]-e),dense_eigensolve_seconds=dense_seconds)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=HERE/'results');args=parser.parse_args()
    out=args.output;out.mkdir(parents=True,exist_ok=True);(out/'logs').mkdir(exist_ok=True)
    protocol=json.loads((HERE/'protocol.json').read_text())
    if digest(HERE/'run_study.py')!=protocol['run_code_sha256'] or digest(HERE/'exact_spectral_screen.py')!=protocol['certificate_code_sha256']:
        raise RuntimeError('Frozen source hashes do not match; write an explicit amendment')
    lib.num_threads(2);started=perf_counter()
    save(out/'start.json',dict(utc=datetime.now(timezone.utc).isoformat(),protocol_sha256=digest(HERE/'protocol.json'),
              python=platform.python_version(),pyscf=pyscf.__version__,numpy=np.__version__,threads=2))
    original=json.loads((RESEARCH/'electronic_structure/protocol.json').read_text())
    geometries=[g for g in original['geometries'] if g['system']=='H4']
    assert [g['coordinate_value'] for g in geometries]==protocol['widths_angstrom']
    cases=[]
    for geometry in geometries:
        case=setup_case(geometry,out);cases.append(case)
        save(out/'matrices'/f"{geometry['geometry_id']}.json",case['record'])
        print(json.dumps(dict(stage='matrix',geometry=geometry['geometry_id'],dimension=case['record']['dimension'])),flush=True)
    primary=run_policy(cases,'paired_incumbent','0.001')
    save(out/'primary_before_references.json',primary)
    print(json.dumps(dict(stage='primary_certificates',retained=primary['retained_geometry_ids'])),flush=True)
    # Acquire primary retained references first; excluded references are then
    # opened for audit, never for choosing the screening threshold.
    retained=primary['retained_indices'];reference_order=retained+[i for i in range(len(cases)) if i not in retained]
    for i in reference_order:
        cases[i]['record']['reference']=reference(cases[i])
        save(out/'reference_checkpoint.json',[x['record'] for x in cases])
        print(json.dumps(dict(stage='reference',geometry=cases[i]['record']['geometry']['geometry_id'],retained_in_primary=i in retained)),flush=True)
    policies=[primary]
    for mode in ['rhf_incumbent','paired_incumbent']:
        for delta in ['0','0.001','0.005']:
            if mode=='paired_incumbent' and delta=='0.001':continue
            policies.append(run_policy(cases,mode,delta))
    energies=[x['record']['reference']['energy_hartree'] for x in cases];best=min(energies)
    shared=sum(sum(x['record']['timings'][k] for k in ['molecule_setup_seconds','rhf_seconds','integral_transform_seconds']) for x in cases)
    assembly=sum(x['record']['timings']['dense_assembly_seconds']+x['record']['timings']['exact_matrix_conversion_seconds'] for x in cases)
    full_fci=sum(x['record']['reference']['kernel_seconds']+x['record']['reference']['diagnostics_seconds'] for x in cases)
    dense=sum(x['record']['reference']['dense_eigensolve_seconds'] for x in cases)
    for p in policies:
        competitive=[i for i,e in enumerate(energies) if e<=best+p['delta_hartree']+1e-12]
        p['reference_competitive_indices']=competitive
        p['reference_competitive_geometry_ids']=[cases[i]['record']['geometry']['geometry_id'] for i in competitive]
        p['all_reference_competitive_retained']=set(competitive)<=set(p['retained_indices'])
        p['exact_reference_minimum_retained']=energies.index(best) in p['retained_indices']
        retained_fci=sum(cases[i]['record']['reference']['kernel_seconds']+cases[i]['record']['reference']['diagnostics_seconds'] for i in p['retained_indices'])
        p['accounting']=dict(reference_calls_avoided=len(cases)-len(p['retained_indices']),
           shared_rhf_and_integrals_seconds=shared,screening_matrix_setup_seconds=assembly,
           observed_policy_and_verification_seconds=p['timings']['total_policy_seconds'],retained_reference_seconds=retained_fci,
           composed_pipeline_seconds=shared+assembly+p['timings']['total_policy_seconds']+retained_fci,
           composed_full_fci_seconds=shared+full_fci,
           pipeline_to_full_fci_ratio=(shared+assembly+p['timings']['total_policy_seconds']+retained_fci)/(shared+full_fci),
           incremental_dense_eigensolve_all_seconds=dense,
           timing_scope='Component-sum comparison from recorded single executions, not a paired repeated timing trial; molecular/integral setup included, certificate reconstruction included; installation, file serialization and this retrospective audit excluded.')
    report=dict(protocol=protocol,metadata=dict(finished_utc=datetime.now(timezone.utc).isoformat(),
       total_experiment_elapsed_seconds=perf_counter()-started,python=platform.python_version(),pyscf=pyscf.__version__,numpy=np.__version__,threads=2),
       cases=[x['record'] for x in cases],policies=policies,
       verification=dict(all_competitive_retained=all(x['all_reference_competitive_retained'] for x in policies),
           all_fci_converged=all(x['record']['reference']['converged'] for x in cases),
           max_fci_residual=max(x['record']['reference']['residual_norm_hartree'] for x in cases),
           max_abs_dense_reference_difference=max(abs(x['record']['reference']['dense_reference_difference_hartree']) for x in cases),
           max_abs_dense_ground_spin_square=max(abs(x['record']['reference']['dense_spin_square']) for x in cases)))
    save(out/'study_results.json',report)
    with gzip.open(out/'study_results.json.gz','wb') as f:f.write((out/'study_results.json').read_bytes())
    summary=dict(metadata=report['metadata'],verification=report['verification'],policies=[{k:p[k] for k in ['mode','delta_hartree','excluded_count','retained_geometry_ids','all_reference_competitive_retained','accounting']} for p in policies])
    save(out/'summary.json',summary);print(json.dumps(summary,indent=2),flush=True)


if __name__=='__main__':main()

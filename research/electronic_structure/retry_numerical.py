#!/usr/bin/env python3
"""Explicit fixed-Hamiltonian numerical retries. Original outputs stay unchanged."""
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='2'
from datetime import datetime,timezone
import hashlib,json,time
from pathlib import Path
import numpy as np
from pyscf import gto,fci,ao2mo,lib
from run_electronic_structure import ROOT,save,clean,digest,run_scf,derive
lib.num_threads(2)

def one_retry(mol,rhf,rhf_record,setting):
    start=time.perf_counter();mo=rhf.mo_coeff;norb=mo.shape[1]
    h1=mo.T@rhf.get_hcore()@mo;eri=ao2mo.kernel(mol,mo);enuc=float(mol.energy_nuc())
    transform=time.perf_counter()-start
    solver=fci.direct_spin0.FCI(mol)
    solver.conv_tol=1e-12;solver.conv_tol_residual=1e-9;solver.max_cycle=300
    solver.lindep=setting['lindep'];solver.max_space=setting['max_space']
    t=time.perf_counter();energy,ci=solver.kernel(h1,eri,norb,mol.nelec,ecore=enuc);kernel=time.perf_counter()-t
    wall=time.perf_counter()-start;t=time.perf_counter()
    ss,mult=fci.spin_op.spin_square(ci,norb,mol.nelec)
    occ=np.linalg.eigvalsh(solver.make_rdm1(ci,norb,mol.nelec))[::-1]
    h2=solver.absorb_h1e(h1,eri,norb,mol.nelec,0.5)
    residual=float(np.linalg.norm(solver.contract_2e(h2,ci,norb,mol.nelec)-(energy-enuc)*ci))
    return {'method':'FCI','ansatz':'full configuration interaction, spin-singlet solver','energy_hartree':float(energy),
        'converged':bool(solver.converged),'wall_seconds':wall,'solver_seconds':kernel,'orbital_transform_seconds':transform,
        'diagnostics_seconds':time.perf_counter()-t,'dependency_rhf_wall_seconds':rhf_record['wall_seconds'],
        'combined_rhf_fci_wall_seconds':rhf_record['wall_seconds']+wall,'dependency_rhf_solver_seconds':rhf_record['solver_seconds'],
        'combined_solver_workflow_seconds':rhf_record['solver_seconds']+wall,'spin_square':float(ss),'multiplicity_from_spin_square':float(mult),
        'fci_residual_norm':residual,'natural_occupations':occ.tolist(),'ci_vector_norm':float(np.linalg.norm(ci)),
        'determinants_ms0':int(ci.size),'norb':norb,'nelec':list(mol.nelec),'stability':{'internal':None,'external':None,'status':'not_applicable'},
        'attempts':[],'numerical_retry_setting':setting}

def valid(row):
    residual=row.get('fci_residual_norm')
    return bool(row.get('converged')) and residual is not None and 0<=residual<=1e-9 and abs(row.get('spin_square',1))<=1e-6

def main():
    amendment=json.loads((ROOT/'retry_protocol.json').read_text())
    if amendment['retry_source_sha256']!=digest(Path(__file__)):raise RuntimeError('Retry source differs from frozen amendment')
    if not (ROOT/'results/run_completion.json').exists():raise RuntimeError('Primary run must finish first')
    primary=json.loads((ROOT/'results/electronic_structure_results.json').read_text())
    protocol=primary['protocol'];out=ROOT/'retry_results';out.mkdir(exist_ok=True);(out/'logs').mkdir(exist_ok=True)
    selected=[r for r in primary['records'] if r['method']=='FCI' and not valid(r)]
    retries=[];replacement={};run_start=time.perf_counter()
    save(out/'start.json',{'utc':datetime.now(timezone.utc).isoformat(),'retry_protocol_sha256':digest(ROOT/'retry_protocol.json'),'selected_geometry_ids':[r['geometry_id'] for r in selected]})
    for original in selected:
        gid=original['geometry_id'];g=next(g for g in primary['geometries'] if g['geometry_id']==gid)
        mol=gto.M(atom=g['atoms_angstrom'],unit='Angstrom',basis=g['basis'],charge=0,spin=0,symmetry=False,verbose=4,max_memory=2000,output=str(out/'logs'/f'{gid}.log'))
        rhf,rhfr=run_scf(mol,'RHF',do_stability=True)
        if rhf is None:raise RuntimeError('RHF dependency failed in retry '+gid)
        attempts=[]
        for setting in amendment['ordered_retry_settings']:
            row=one_retry(mol,rhf,rhfr,setting)
            row.update({k:g[k] for k in ('geometry_id','panel_id','system','basis','coordinate_name','coordinate_value','coordinate_unit')})
            attempts.append(row)
            if valid(row):break
        final=attempts[-1]
        entry={'geometry_id':gid,'original_primary_result':original,'retry_attempts':attempts,
            'resolved':valid(final),'energy_change_hartree':final['energy_hartree']-original['energy_hartree'],
            'fresh_rhf_dependency':rhfr,'total_retry_wall_seconds':rhfr['wall_seconds']+sum(a['wall_seconds']+a['diagnostics_seconds'] for a in attempts)}
        retries.append(entry)
        if valid(final):
            replacement[gid]=dict(final,original_primary_result=original,original_primary_converged=bool(original.get('converged')),
                resolution_source='fixed_hamiltonian_numerical_retry',retry_protocol_sha256=digest(ROOT/'retry_protocol.json'))
        save(out/'retry_records.json',retries)
        print(json.dumps({'retry_geometry':gid,'resolved':valid(final),'residual':final['fci_residual_norm'],'energy_change_hartree':entry['energy_change_hartree']}),flush=True)
        mol.stdout.close()
    resolved=[]
    for row in primary['records']:
        if row['method']=='FCI' and row['geometry_id'] in replacement:resolved.append(replacement[row['geometry_id']])
        else:resolved.append(dict(row,resolution_source='original_primary'))
    target=ROOT/'results_resolved';target.mkdir(exist_ok=True)
    payload=derive(protocol,primary['geometries'],resolved,primary['grid_checks'],primary.get('uks_sensitivity',[]),target)
    payload['metadata']['numerical_amendment']={'protocol':amendment,'protocol_sha256':digest(ROOT/'retry_protocol.json'),
        'original_primary_results_sha256':digest(ROOT/'results/electronic_structure_results.json'),
        'retry_source_sha256':digest(Path(__file__)),'explanation':'Original requested results and convergence flags are retained. Only failed numerical FCI solves are resolved using the same physical Hamiltonian and tighter Davidson linear-dependence thresholds; no geometry, basis, functional, anchor or endpoint changed.'}
    payload['numerical_retries']=retries
    v=payload['verification'];v['all_original_primary_converged']=primary['verification']['all_primary_converged']
    v['all_resolved_records_converged']=all(r.get('converged') for r in resolved)
    v['all_primary_converged']=primary['verification']['all_primary_converged']
    v['numerical_retry_selected_count']=len(selected);v['numerical_retry_resolved_count']=len(replacement)
    v['all_resolved_fci_residuals_le_1e_9']=all(valid(r) for r in resolved if r['method']=='FCI')
    v['numerical_retry_max_absolute_energy_change_hartree']=max((abs(r['energy_change_hartree']) for r in retries),default=0.)
    v['total_additional_retry_wall_seconds']=sum(r['total_retry_wall_seconds'] for r in retries)
    save(target/'electronic_structure_results.json',payload)
    (target/'electronic-structure.js').write_text('window.ERKIDU_ELECTRONIC_STRUCTURE='+json.dumps(clean(payload),separators=(',',':'),allow_nan=False)+';\n')
    save(target/'summary.json',{'metadata':payload['metadata'],'envelope_summary':payload['envelope_summary'],'timing_summary':payload['timing_summary'],'verification':v})
    save(out/'completion.json',{'utc':datetime.now(timezone.utc).isoformat(),'wall_seconds':time.perf_counter()-run_start,'resolved':len(replacement),'selected':len(selected)})
    print(json.dumps({'finished':True,'resolved':len(replacement),'selected':len(selected),'verification':v},indent=2),flush=True)

if __name__=='__main__':main()

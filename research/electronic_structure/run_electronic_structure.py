#!/usr/bin/env python3
"""Matched-geometry electronic-structure calculations; local CPU PySCF.

Primary geometry manifest and choices are frozen in protocol.json before execution.
No trained model, policy fitting, molecular dynamics or experimental validation.
"""
import os
for _key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[_key]="2"
import argparse
from datetime import datetime,timezone
import hashlib
import json
import math
from pathlib import Path
import platform
import time
import traceback
import numpy as np
import scipy
from scipy.constants import physical_constants
import pyscf
from pyscf import gto,scf,dft,fci,ao2mo,lib

lib.num_threads(2)
ROOT=Path(__file__).resolve().parent
HARTREE_EV=float(physical_constants['Hartree energy in eV'][0])
HARTREE_KCAL_MOL=float(physical_constants['Hartree energy'][0]*physical_constants['Avogadro constant'][0]/4184)
METHODS=("RHF","PBE","PBE0","B3LYP","FCI")

def clean(value):
    if isinstance(value,dict):return {str(k):clean(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [clean(v) for v in value]
    if isinstance(value,np.ndarray):return clean(value.tolist())
    if isinstance(value,np.generic):return value.item()
    if isinstance(value,float) and not math.isfinite(value):return None
    return value

def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(clean(data),indent=2,sort_keys=True,allow_nan=False)+"\n")

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def create_molecule(geometry,out):
    return gto.M(atom=geometry['atoms_angstrom'],unit='Angstrom',basis=geometry['basis'],
        charge=0,spin=0,symmetry=False,verbose=4,max_memory=2000,
        output=str(out/'logs'/f"{geometry['geometry_id']}.log"))

def make_scf(mol,method,grid):
    mf=scf.RHF(mol) if method=='RHF' else dft.RKS(mol)
    if method!='RHF':
        mf.xc=method
        mf.grids.level=grid
    mf.conv_tol=1e-10
    mf.conv_tol_grad=1e-7
    mf.max_cycle=160
    mf.chkfile=None
    return mf

def run_scf(mol,method,grid=4,do_stability=True):
    start=time.perf_counter()
    attempts=[]
    candidates=[]
    for guess in ('minao','atom'):
        mf=make_scf(mol,method,grid)
        t=time.perf_counter()
        try:
            energy=float(mf.kernel(dm0=mf.get_init_guess(key=guess)))
            attempts.append({'initialization':guess,'energy_hartree':energy,'converged':bool(mf.converged),'cycles':int(mf.cycles),'wall_seconds':time.perf_counter()-t})
            if mf.converged:candidates.append(mf)
        except Exception as exc:
            attempts.append({'initialization':guess,'converged':False,'error':repr(exc),'wall_seconds':time.perf_counter()-t})
    if not candidates:
        # One predeclared second-order fallback; no silent change of ansatz.
        mf=make_scf(mol,method,grid).newton()
        t=time.perf_counter()
        try:
            energy=float(mf.kernel())
            attempts.append({'initialization':'newton_minao_fallback','energy_hartree':energy,'converged':bool(mf.converged),'wall_seconds':time.perf_counter()-t})
            if mf.converged:candidates.append(mf)
        except Exception as exc:
            attempts.append({'initialization':'newton_minao_fallback','converged':False,'error':repr(exc),'wall_seconds':time.perf_counter()-t})
    if not candidates:
        return None,{'method':method,'energy_hartree':None,'converged':False,'attempts':attempts,'wall_seconds':time.perf_counter()-start,'solver_seconds':sum(a['wall_seconds'] for a in attempts),'stability':{'internal':None,'external':None,'status':'SCF did not converge'}}
    best=min(candidates,key=lambda x:x.e_tot)
    stability={'internal':None,'external':None,'status':'not_requested'}
    stability_wall=0.0
    if do_stability:
        for restart in range(3):
            t=time.perf_counter()
            try:
                orb_i,orb_e,stable_i,stable_e=best.stability(internal=True,external=True,return_status=True)
                stability={'internal':bool(stable_i),'external':bool(stable_e),'status':'checked','internal_follow_attempts':restart}
            except Exception as exc:
                stability={'internal':None,'external':None,'status':'unavailable','error':repr(exc)}
                stability_wall+=time.perf_counter()-t
                break
            stability_wall+=time.perf_counter()-t
            if stable_i or restart==2:break
            candidate=make_scf(mol,method,grid)
            t=time.perf_counter()
            try:
                energy=float(candidate.kernel(dm0=candidate.make_rdm1(orb_i,best.mo_occ)))
                attempts.append({'initialization':f'internal_stability_follow_{restart+1}','energy_hartree':energy,'converged':bool(candidate.converged),'cycles':int(candidate.cycles),'wall_seconds':time.perf_counter()-t})
                if candidate.converged and candidate.e_tot<=best.e_tot+1e-9:
                    best=candidate
                else:break
            except Exception as exc:
                attempts.append({'initialization':f'internal_stability_follow_{restart+1}','converged':False,'error':repr(exc),'wall_seconds':time.perf_counter()-t})
                break
    nocc=mol.nelectron//2
    gap=float(best.mo_energy[nocc]-best.mo_energy[nocc-1]) if nocc<len(best.mo_energy) else None
    record={'method':method,'ansatz':'restricted closed-shell','energy_hartree':float(best.e_tot),'converged':bool(best.converged),
        'wall_seconds':time.perf_counter()-start,'solver_seconds':sum(a['wall_seconds'] for a in attempts),'stability_seconds':stability_wall,
        'stability':stability,'attempts':attempts,'orbital_energies_hartree':best.mo_energy.tolist(),
        'homo_lumo_gap_hartree':gap,'spin_square':0.0,'spin_square_note':'Restricted closed-shell determinant by construction.',
        'grid_level':grid if method!='RHF' else None,'grid_points':int(len(best.grids.weights)) if method!='RHF' and best.grids.weights is not None else None}
    return best,record

def run_fci(mol,rhf,rhf_record,export_path=None):
    start=time.perf_counter()
    mo=rhf.mo_coeff
    norb=mo.shape[1]
    h1=mo.T@rhf.get_hcore()@mo
    eri=ao2mo.kernel(mol,mo)
    enuc=float(mol.energy_nuc())
    transform_seconds=time.perf_counter()-start
    solver=fci.direct_spin0.FCI(mol)
    solver.conv_tol=1e-12
    solver.conv_tol_residual=1e-9
    solver.max_cycle=300
    solver.max_space=40
    t=time.perf_counter()
    energy,ci=solver.kernel(h1,eri,norb,mol.nelec,ecore=enuc)
    kernel_seconds=time.perf_counter()-t
    calculation_wall=time.perf_counter()-start
    t=time.perf_counter()
    ss,multiplicity=fci.spin_op.spin_square(ci,norb,mol.nelec)
    rdm=solver.make_rdm1(ci,norb,mol.nelec)
    occ=np.linalg.eigvalsh(rdm)[::-1]
    h2=solver.absorb_h1e(h1,eri,norb,mol.nelec,0.5)
    hci=solver.contract_2e(h2,ci,norb,mol.nelec)
    residual=float(np.linalg.norm(hci-(energy-enuc)*ci))
    diagnostics_seconds=time.perf_counter()-t
    if export_path:
        save(export_path,{'orbital_basis':'Full RHF molecular-orbital space, orthonormal under AO overlap','h1_hartree':h1,
            'eri_chemist_hartree':ao2mo.restore(1,eri,norb),'nuclear_repulsion_hartree':enuc,'norb':norb,
            'nelec':list(mol.nelec),'reference_total_energy_hartree':float(energy),'reference_spin_square':float(ss),
            'mo_coefficients':mo,'ao_overlap':mol.intor('int1e_ovlp'),'basis':mol.basis,
            'atoms_angstrom':[[mol.atom_symbol(i),mol.atom_coord(i,unit='Angstrom').tolist()] for i in range(mol.natm)],
            'solver':'PySCF direct_spin0.FCI','pyscf_version':pyscf.__version__,
            'two_electron_integral_convention':'(pq|rs) chemist notation; H2=1/2 sum_pqrs,sigma,tau (pq|rs) a†(p,sigma) a†(r,tau) a(s,tau) a(q,sigma)'})
    return {'method':'FCI','ansatz':'full configuration interaction, spin-singlet solver','energy_hartree':float(energy),
        'converged':bool(solver.converged),'wall_seconds':calculation_wall,'solver_seconds':kernel_seconds,
        'orbital_transform_seconds':transform_seconds,'diagnostics_seconds':diagnostics_seconds,
        'dependency_rhf_wall_seconds':rhf_record['wall_seconds'],'combined_rhf_fci_wall_seconds':rhf_record['wall_seconds']+calculation_wall,
        'dependency_rhf_solver_seconds':rhf_record['solver_seconds'],'combined_solver_workflow_seconds':rhf_record['solver_seconds']+calculation_wall,
        'spin_square':float(ss),'multiplicity_from_spin_square':float(multiplicity),'fci_residual_norm':residual,
        'natural_occupations':occ.tolist(),'ci_vector_norm':float(np.linalg.norm(ci)),
        'determinants_ms0':int(ci.size),'norb':norb,'nelec':list(mol.nelec),
        'stability':{'internal':None,'external':None,'status':'not_applicable'},'attempts':[]}

def run_uks_sensitivity(mol,method):
    start=time.perf_counter()
    rhf=scf.RHF(mol);rhf.conv_tol=1e-10;rhf.max_cycle=160;rhf.chkfile=None;rhf.kernel()
    coefficients=rhf.mo_coeff
    nocc=mol.nelectron//2
    alpha=coefficients.copy();beta=coefficients.copy()
    theta=0.2;c,s=math.cos(theta),math.sin(theta)
    for orbitals,sign in ((alpha,1),(beta,-1)):
        h,l=coefficients[:,nocc-1],coefficients[:,nocc]
        orbitals[:,nocc-1]=c*h+sign*s*l
        orbitals[:,nocc]=-sign*s*h+c*l
    occupations=np.zeros(coefficients.shape[1]);occupations[:nocc]=1
    mf=dft.UKS(mol);mf.xc=method;mf.grids.level=4;mf.conv_tol=1e-10;mf.conv_tol_grad=1e-7;mf.max_cycle=160;mf.chkfile=None
    dm=mf.make_rdm1((alpha,beta),(occupations,occupations))
    energy=mf.kernel(dm0=dm)
    ss,multiplicity=mf.spin_square()
    return {'method':'UKS_'+method,'functional':method,'energy_hartree':float(energy),'converged':bool(mf.converged),
        'spin_square':float(ss),'multiplicity_from_spin_square':float(multiplicity),'wall_seconds':time.perf_counter()-start,
        'initialization':'Opposite alpha/beta HOMO-LUMO orbital rotations by +/-0.2 radians from fresh RHF orbitals',
        'scope':'Sensitivity only; unrestricted Sz=0 determinant may be spin contaminated; not substituted for the primary RKS results.'}

def derive(protocol,geometries,records,grid_checks,uks_checks,out):
    indexed={(r['geometry_id'],r['method']):r for r in records}
    curves=[]
    envelope_summary=[]
    for panel in protocol['panels']:
        anchor=panel['anchor_geometry_id']
        ref_anchor=indexed.get((anchor,'FCI'),{})
        points=[]
        for g in [g for g in geometries if g['panel_id']==panel['panel_id']]:
            ref=indexed.get((g['geometry_id'],'FCI'),{})
            if not ref.get('converged') or not ref_anchor.get('converged'):continue
            ref_rel=ref['energy_hartree']-ref_anchor['energy_hartree']
            p={'geometry_id':g['geometry_id'],'x':g['coordinate_value'],'reference_relative_kcal_mol':ref_rel*HARTREE_KCAL_MOL,'methods':{}}
            for method in METHODS:
                row=indexed.get((g['geometry_id'],method))
                base=indexed.get((anchor,method))
                if row is None or base is None or not row.get('converged') or not base.get('converged'):continue
                relative=row['energy_hartree']-base['energy_hartree']
                row.update({'reference_energy_hartree':ref['energy_hartree'],'relative_energy_hartree':relative,
                    'reference_relative_energy_hartree':ref_rel,'relative_error_kcal_mol':(relative-ref_rel)*HARTREE_KCAL_MOL,
                    'absolute_error_hartree':row['energy_hartree']-ref['energy_hartree'],'anchor_geometry_id':anchor})
                if method!='FCI':p['methods'][method]={'relative_kcal_mol':relative*HARTREE_KCAL_MOL,'relative_error_kcal_mol':row['relative_error_kcal_mol'],'converged':True,'stability':row['stability']}
            values=[p['methods'][m]['relative_kcal_mol'] for m in ('PBE','PBE0','B3LYP') if m in p['methods']]
            if len(values)==3:
                low,high=min(values),max(values);target=p['reference_relative_kcal_mol']
                p.update({'envelope_low_kcal_mol':low,'envelope_high_kcal_mol':high,
                    'envelope_contains_reference':low-1e-7<=target<=high+1e-7,
                    'envelope_miss_kcal_mol':max(0.0,low-target,target-high),
                    'envelope_width_kcal_mol':high-low,'is_anchor':g['geometry_id']==anchor})
            points.append(p)
        curves.append(dict(panel,points=points))
        scored=[p for p in points if not p.get('is_anchor') and 'envelope_contains_reference' in p]
        method_stats={}
        for method in ('RHF','PBE','PBE0','B3LYP'):
            vals=[p['methods'][method]['relative_error_kcal_mol'] for p in points if not p.get('is_anchor') and method in p['methods']]
            method_stats[method]={'n':len(vals),'mean_absolute_relative_error_kcal_mol':float(np.mean(np.abs(vals))) if vals else None,'max_absolute_relative_error_kcal_mol':float(max(map(abs,vals))) if vals else None}
        envelope_summary.append({'panel_id':panel['panel_id'],'n_nonanchor_complete_points':len(scored),
            'covered_points':sum(p['envelope_contains_reference'] for p in scored),'uncovered_points':sum(not p['envelope_contains_reference'] for p in scored),
            'max_envelope_miss_kcal_mol':max((p['envelope_miss_kcal_mol'] for p in scored),default=None),
            'method_statistics':method_stats,'interpretation':'Descriptive inclusion within min/max of three fixed anchored RKS curves; not a confidence or prediction interval.'})
    timing=[]
    for method in METHODS:
        rr=[r for r in records if r['method']==method]
        timing.append({'method':method,'calculations':len(rr),'converged':sum(bool(r.get('converged')) for r in rr),
            'total_wall_seconds':sum(r['wall_seconds'] for r in rr),'median_wall_seconds':float(np.median([r['wall_seconds'] for r in rr])) if rr else None,
            'total_solver_seconds':sum(r['solver_seconds'] for r in rr),
            'total_combined_rhf_fci_wall_seconds':sum(r.get('combined_rhf_fci_wall_seconds',0) for r in rr) if method=='FCI' else None})
    fcis=[r for r in records if r['method']=='FCI' and r.get('converged')]
    comparisons=[]
    for r in fcis:
        hf=indexed.get((r['geometry_id'],'RHF'))
        if hf and hf.get('converged'):comparisons.append(r['energy_hartree']<=hf['energy_hartree']+1e-8)
    verification={'primary_geometries':len({r['geometry_id'] for r in records}),'primary_method_records':len(records),
        'all_primary_converged':all(r.get('converged',False) for r in records),
        'fci_below_or_equal_rhf':all(comparisons),'fci_rhf_comparisons':len(comparisons),
        'max_fci_residual_norm':max((r['fci_residual_norm'] for r in fcis),default=None),
        'max_abs_fci_spin_square':max((abs(r['spin_square']) for r in fcis),default=None),
        'max_natural_occupation_electron_sum_error':max((abs(sum(r['natural_occupations'])-sum(r['nelec'])) for r in fcis),default=None),
        'grid_checks':len(grid_checks),'max_grid4_grid5_energy_difference_hartree':max((abs(r['grid5_minus_grid4_hartree']) for r in grid_checks if r.get('grid5_minus_grid4_hartree') is not None),default=None),
        'internal_unstable_primary_records':[r['geometry_id']+':'+r['method'] for r in records if r.get('stability',{}).get('internal') is False],
        'external_unstable_primary_records':[r['geometry_id']+':'+r['method'] for r in records if r.get('stability',{}).get('external') is False]}
    payload={'title':'Matched-geometry electronic-structure study','metadata':{'evidence_kind':'Executed local electronic-structure calculations; descriptive development study',
        'pyscf_version':pyscf.__version__,'libxc_version':dft.libxc.__version__,'numpy_version':np.__version__,'scipy_version':scipy.__version__,
        'python_version':platform.python_version(),'threads':lib.num_threads(),'protocol_sha256':digest(ROOT/'protocol.json'),
        'code_sha256':digest(Path(__file__)),'units':{'absolute_energy':'Hartree','relative_energy':'kcal/mol of molecules','geometry':'Angstrom','HARTREE_TO_EV':HARTREE_EV,'HARTREE_TO_KCAL_MOL':HARTREE_KCAL_MOL},
        'limitations':['FCI solves the chosen finite-basis nonrelativistic clamped-nuclei Hamiltonian to the recorded numerical tolerance; it is not experimental truth or a complete-basis result.',
            'STO-3G is a minimal basis; chemical-accuracy, MLIP-validation and industrial-performance claims are unsupported.',
            'All DFT calculations use a restricted closed-shell ansatz. External instabilities are recorded; unrestricted alternatives were not substituted.',
            'The DFT envelope is descriptive, not statistically calibrated uncertainty. Anchor points are excluded from envelope inclusion counts.',
            'Wall times reflect this small local workload and include reported workflow components; they do not establish a general computational-cost hierarchy.',
            'Geometries are fixed unrelaxed scans; no equilibrium, barrier or thermochemical accuracy outside the defined scans is claimed.']},
        'protocol':protocol,'geometries':geometries,'records':records,'curves':curves,'envelope_summary':envelope_summary,'timing_summary':timing,'grid_checks':grid_checks,'uks_sensitivity':uks_checks,'verification':verification}
    save(out/'electronic_structure_results.json',payload)
    (out/'electronic-structure.js').write_text('window.ERKIDU_ELECTRONIC_STRUCTURE='+json.dumps(clean(payload),separators=(',',':'),allow_nan=False)+';\n')
    save(out/'summary.json',{'metadata':payload['metadata'],'envelope_summary':envelope_summary,'timing_summary':timing,'verification':verification})
    return payload

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=ROOT/'results');ap.add_argument('--skip-grid-checks',action='store_true');args=ap.parse_args()
    protocol=json.loads((ROOT/'protocol.json').read_text())
    if protocol['code_sha256']!=digest(Path(__file__)):raise RuntimeError('Source differs from frozen protocol')
    if protocol['pyscf_version']!=pyscf.__version__:raise RuntimeError('PySCF version differs from frozen protocol')
    out=args.out;out.mkdir(exist_ok=True,parents=True);(out/'logs').mkdir(exist_ok=True);(out/'xyz').mkdir(exist_ok=True);(out/'integral_exports').mkdir(exist_ok=True)
    geometries=protocol['geometries'];records=[];grid_checks=[];uks_checks=[];run_start=time.perf_counter()
    save(out/'run_start.json',{'utc':datetime.now(timezone.utc).isoformat(),'protocol_sha256':digest(ROOT/'protocol.json'),'code_sha256':digest(Path(__file__))})
    for index,geometry in enumerate(geometries):
        gid=geometry['geometry_id']
        xyz=str(len(geometry['atoms_angstrom']))+'\n'+gid+'; fixed geometry in Angstrom\n'+'\n'.join(a+' '+' '.join(f'{x:.12f}' for x in xyz) for a,xyz in geometry['atoms_angstrom'])+'\n'
        (out/'xyz'/f'{gid}.xyz').write_text(xyz)
        mol=create_molecule(geometry,out);rhf=None;rhf_record=None
        for method in METHODS:
            t=time.perf_counter()
            try:
                if method=='FCI':
                    if rhf is None:raise RuntimeError('No converged RHF orbital dependency for full-space FCI')
                    exp=out/'integral_exports'/f'{gid}.json' if gid in protocol['independent_integral_export_geometries'] else None
                    row=run_fci(mol,rhf,rhf_record,exp)
                else:
                    mf,row=run_scf(mol,method,grid=4,do_stability=True)
                    if method=='RHF':rhf,rhf_record=mf,row
            except Exception as exc:
                row={'method':method,'energy_hartree':None,'converged':False,'error':repr(exc),'traceback':traceback.format_exc(),'wall_seconds':time.perf_counter()-t,'solver_seconds':0.,'stability':{'internal':None,'external':None,'status':'failed'},'attempts':[]}
            row.update({k:geometry[k] for k in ('geometry_id','panel_id','system','basis','coordinate_name','coordinate_value','coordinate_unit')})
            records.append(row)
        save(out/'raw_records_checkpoint.json',records)
        print(json.dumps({'completed_geometry':index+1,'total':len(geometries),'id':gid,'converged_methods':sum(r.get('converged',False) for r in records[-5:]),'elapsed_seconds':time.perf_counter()-run_start}),flush=True)
        mol.stdout.close()
    if not args.skip_grid_checks:
        for gid in protocol['grid_check_geometry_ids']:
            geometry=next(g for g in geometries if g['geometry_id']==gid)
            mol=gto.M(atom=geometry['atoms_angstrom'],unit='Angstrom',basis=geometry['basis'],charge=0,spin=0,symmetry=False,verbose=4,max_memory=2000,output=str(out/'logs'/f'{gid}_grid5.log'))
            for method in ('PBE','PBE0','B3LYP'):
                mf,row=run_scf(mol,method,grid=5,do_stability=True)
                base=next(r for r in records if r['geometry_id']==gid and r['method']==method)
                row.update({'geometry_id':gid,'grid5_minus_grid4_hartree':row['energy_hartree']-base['energy_hartree'] if row.get('converged') and base.get('converged') else None})
                grid_checks.append(row)
            print(json.dumps({'completed_grid5_check':gid,'elapsed_seconds':time.perf_counter()-run_start}),flush=True)
            mol.stdout.close()
    for gid in protocol.get('uks_sensitivity_geometry_ids',[]):
        geometry=next(g for g in geometries if g['geometry_id']==gid)
        mol=gto.M(atom=geometry['atoms_angstrom'],unit='Angstrom',basis=geometry['basis'],charge=0,spin=0,symmetry=False,verbose=4,max_memory=2000,output=str(out/'logs'/f'{gid}_uks.log'))
        for method in ('PBE','PBE0','B3LYP'):
            t=time.perf_counter()
            try:row=run_uks_sensitivity(mol,method)
            except Exception as exc:row={'method':'UKS_'+method,'converged':False,'error':repr(exc),'wall_seconds':time.perf_counter()-t}
            row.update({'geometry_id':gid,'system':geometry['system'],'basis':geometry['basis']})
            uks_checks.append(row)
        print(json.dumps({'completed_uks_sensitivity':gid,'elapsed_seconds':time.perf_counter()-run_start}),flush=True)
        mol.stdout.close()
    data=derive(protocol,geometries,records,grid_checks,uks_checks,out)
    save(out/'run_completion.json',{'utc':datetime.now(timezone.utc).isoformat(),'wall_seconds':time.perf_counter()-run_start,'verification':data['verification']})
    print(json.dumps({'complete':True,'output':str(out/'electronic_structure_results.json'),'wall_seconds':time.perf_counter()-run_start,'verification':data['verification']},indent=2),flush=True)

if __name__=='__main__':main()

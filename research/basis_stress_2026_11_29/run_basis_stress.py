#!/usr/bin/env python3
"""Locally frozen peroxide basis/reference falsification study.

This is deterministic development evidence on an exposed molecular system.
No policy fitting, independent chemical validation, or certified CCSD(T) error.
"""
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='4'
import argparse
from datetime import datetime, timezone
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
from pyscf import gto, scf, dft, cc, lib

lib.num_threads(4)
ROOT=Path(__file__).resolve().parent
PARENT=ROOT.parent/'electronic_structure/results_resolved/electronic_structure_results.json'
KCAL=float(physical_constants['Hartree energy'][0]*physical_constants['Avogadro constant'][0]/4184)
DFT_METHODS=('PBE','PBE0','B3LYP')
METHODS=('RHF','CCSD','CCSD(T)',*DFT_METHODS)

def utc(): return datetime.now(timezone.utc).isoformat()
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def clean(x):
    if isinstance(x,dict): return {str(k):clean(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)): return [clean(v) for v in x]
    if isinstance(x,np.ndarray): return clean(x.tolist())
    if isinstance(x,np.generic): return clean(x.item())
    if isinstance(x,float) and not math.isfinite(x): return None
    return x
def save(path,x):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(clean(x),indent=2,sort_keys=True,allow_nan=False)+'\n')
    temp.replace(path)

def make_protocol():
    prior=json.loads(PARENT.read_text())
    geometries=sorted([g for g in prior['geometries'] if g['system']=='H2O2'],key=lambda g:g['coordinate_value'])
    assert [g['coordinate_value'] for g in geometries]==list(range(0,181,15))
    geometry_checks=[]
    for g in geometries:
        atoms=g['atoms_angstrom']; xyz=np.array([a[1] for a in atoms])
        oo=np.linalg.norm(xyz[1]-xyz[0]); oh=[np.linalg.norm(xyz[2]-xyz[0]),np.linalg.norm(xyz[3]-xyz[1])]
        axis=(xyz[1]-xyz[0])/oo
        a=xyz[2]-xyz[0];b=xyz[3]-xyz[1]
        a-=axis*np.dot(a,axis);b-=axis*np.dot(b,axis)
        phi=np.degrees(np.arccos(np.clip(np.dot(a,b)/np.linalg.norm(a)/np.linalg.norm(b),-1,1)))
        assert abs(phi-g['coordinate_value'])<1e-5
        assert abs(oo-1.45)<1e-10 and max(abs(v-.97) for v in oh)<1e-10
        geometry_checks.append({'geometry_id':g['geometry_id'],'recovered_torsion_degree':phi,'OO_angstrom':oo,'OH_angstrom':oh})
    return {
        'study_id':'erkidu_peroxide_basis_stress_2026_11_29',
        'frozen_utc':utc(),
        'status':'Local protocol freeze, not external preregistration',
        'prior_data_exposure':'All original STO-3G geometries and FCI/DFT energies are exposed. New DZ/TZ outcomes have not been evaluated before this freeze. Feasibility point is explicit and repeated in the primary roster.',
        'parent_file':str(PARENT.relative_to(ROOT.parent)), 'parent_sha256':sha(PARENT),
        'runner_sha256':sha(__file__), 'threads':4,'pyscf_version':pyscf.__version__,
        'geometries':geometries,'geometry_checks':geometry_checks,
        'physical_model':{'charge':0,'spin':0,'symmetry':False,'all_electron':True,'frozen_core':False,'ECP':False,'relativity':'nonrelativistic','coordinates':'fixed, no optimization'},
        'bases':['sto-3g','cc-pvdz','cc-pvtz'],
        'methods':{'sto-3g':['RHF','CCSD','CCSD(T)'],'cc-pvdz':list(METHODS),'cc-pvtz':list(METHODS)},
        'scf':{'energy_tolerance_hartree':1e-10,'gradient_tolerance':1e-7,'max_cycle':200,'guesses':['minao','atom'],'choose':'lowest converged energy','fallback':'one Newton/minao if neither guess converges','stability':'internal and external for all primary RHF/DFT; at most two internal-follow restarts; no unrestricted substitution'},
        'ccsd':{'energy_tolerance_hartree':1e-9,'amplitude_tolerance':1e-7,'max_cycle':200,'diis_space':8,'frozen':None,'density_fitting':False,'retry':'if unconverged, continue same Hamiltonian from last amplitudes for200 cycles with DIIS space12 and iterative_damping0.5; keep original record'},
        'diagnostics':{'T1_warning':0.02,'D1_warning':0.05,'interpretation':'heuristic warning thresholds; no exclusion of flagged results and no certificate of CCSD(T) accuracy'},
        'DFT':{'grid_level':4,'libxc_aliases':list(DFT_METHODS),'grid_sensitivity':{'level':5,'angles_degree':[0,90,120],'bases':['cc-pvdz','cc-pvtz'],'methods':list(DFT_METHODS),'only_if_primary_case_available':True,'stability':'not repeated for grid sensitivity'}},
        'feasibility':{'angle_degree':90,'basis':'cc-pvtz','methods':list(METHODS),'purpose':'full-case wall-time estimate; reported separately, not used as primary row','sequence':'feasibility first, complete STO-3G bridge and DZ scan, then timing-only TZ roster choice'},
        'budget':{'maximum_run_wall_seconds':3600,'full_TZ_if':'elapsed +13*feasibility_case_wall +18*max_DFT_wall <=3000 seconds','fallback7_if':'elapsed +7*feasibility_case_wall +18*max_DFT_wall <=3500 seconds','fallback7_angles':[0,30,60,90,120,150,180],'otherwise_diagnostic_angles':[0,90,120,180],'hard_stop':'before starting any case after deadline; preserve all completed rows and mark missing; no response-based geometry selection'},
        'primary_endpoints':['sampled reference minimum angle','minimum of available skew angles90/105/120/135 minus180deg energy','same-basis anchored90deg errors against CCSD(T)','0vs90 DFT envelope miss and width as function of basis','complete competitive-set retention at0.1/0.5/1kcal/mol','cross-basis screening against cc-pVTZ CCSD(T) on common executed roster'],
        'screening':{'deltas_kcal_mol':[0.1,0.5,1.0],'policies':['each functional top1/top2','each functional delta window','union of3functional delta windows','unanimous dominance','retain_all'],'rule':'Unanimous dominance excludes i iff one j is more than delta below i under every functional. Strict comparisons have1e-9kcal floating tolerance. No fitted parameters. Top-k ties ordered by angle.', 'reported_endpoints':['complete set retention','any acceptable retained','exact minimum retained','competitive inputs retained/total','retained count','omitted angles'],'cost_scope':'Component-sum replay using measured unique primary DFT and RHF+CCSD+triples work. Includes method dependencies, initializations, retries and stability. Not a live adaptive workflow or general industrial speedup.'},
        'reference_qualification':'STO-3G FCI is finite-basis reference. CCSD(T) in DZ/TZ is an approximate comparator, not a certified bound or CBS/experimental truth. No statistically independent observations or uncertainty intervals inferred from deterministic scan points.',
        'no_go_criteria':['Convergence failure makes corresponding scientific comparison unavailable; do not impute an energy.','Any incomplete common roster is labelled; never compare minima from unequal rosters as like-for-like.','Screen omissions are reported even if they improve apparent cost.','Finite-basis shared discrepancy does not establish a new physical mechanism or a new discovery of correlated errors.']
    }

def make_scf(mol,method,grid):
    mf=scf.RHF(mol) if method=='RHF' else dft.RKS(mol)
    if method!='RHF': mf.xc=method; mf.grids.level=grid
    mf.conv_tol=1e-10; mf.conv_tol_grad=1e-7; mf.max_cycle=200; mf.chkfile=None
    return mf

def run_scf(mol,method,grid=4,stability=True):
    start=time.perf_counter(); attempts=[]; objects=[]
    for guess in ('minao','atom'):
        mf=make_scf(mol,method,grid);t=time.perf_counter()
        try:
            e=mf.kernel(dm0=mf.get_init_guess(key=guess))
            attempts.append({'guess':guess,'energy_hartree':float(e),'converged':bool(mf.converged),'cycles':int(mf.cycles),'wall_seconds':time.perf_counter()-t})
            if mf.converged: objects.append(mf)
        except Exception as exc: attempts.append({'guess':guess,'converged':False,'error':repr(exc),'wall_seconds':time.perf_counter()-t})
    if not objects:
        mf=make_scf(mol,method,grid).newton(); t=time.perf_counter()
        try:
            e=mf.kernel(); attempts.append({'guess':'Newton/minao','energy_hartree':float(e),'converged':bool(mf.converged),'wall_seconds':time.perf_counter()-t})
            if mf.converged: objects.append(mf)
        except Exception as exc: attempts.append({'guess':'Newton/minao','converged':False,'error':repr(exc),'wall_seconds':time.perf_counter()-t})
    state={'internal':None,'external':None,'status':'not checked'}; stime=0.
    if not objects: return None,{'method':method,'converged':False,'energy_hartree':None,'attempts':attempts,'stability':state,'wall_seconds':time.perf_counter()-start}
    mf=min(objects,key=lambda x:x.e_tot)
    if stability:
        for follow in range(3):
            t=time.perf_counter()
            try:
                oi,oe,si,se=mf.stability(internal=True,external=True,return_status=True)
                state={'internal':bool(si),'external':bool(se),'status':'checked','internal_follow_attempts':follow}
                stime+=time.perf_counter()-t
                if si or follow==2:break
                candidate=make_scf(mol,method,grid);t=time.perf_counter();e=candidate.kernel(dm0=candidate.make_rdm1(oi,mf.mo_occ))
                attempts.append({'guess':f'internal-follow-{follow+1}','energy_hartree':float(e),'converged':bool(candidate.converged),'cycles':int(candidate.cycles),'wall_seconds':time.perf_counter()-t})
                if candidate.converged and candidate.e_tot<=mf.e_tot+1e-9:mf=candidate
                else:break
            except Exception as exc:
                stime+=time.perf_counter()-t;state={'internal':None,'external':None,'status':'error','error':repr(exc)};break
    nocc=mol.nelectron//2
    return mf,{'method':method,'converged':bool(mf.converged),'energy_hartree':float(mf.e_tot),'attempts':attempts,'stability':state,'stability_wall_seconds':stime,'wall_seconds':time.perf_counter()-start,'HOMO_LUMO_gap_hartree':float(mf.mo_energy[nocc]-mf.mo_energy[nocc-1]),'grid_level':None if method=='RHF' else grid,'grid_points':None if method=='RHF' else int(len(mf.grids.weights))}

def run_case(geometry,basis,phase,out,include_dft=True,grid_only=False):
    angle=geometry['coordinate_value'];cid=f'{phase}_{basis}_{angle:03d}';start=time.perf_counter()
    log=out/'logs'/f'{cid}.log';log.parent.mkdir(parents=True,exist_ok=True)
    mol=gto.M(atom=geometry['atoms_angstrom'],unit='Angstrom',basis=basis,charge=0,spin=0,symmetry=False,verbose=4,max_memory=2400,output=str(log))
    rows=[];components=[]
    def add(row):
        row.update({'case_id':cid,'phase':phase,'basis':basis,'angle_degree':angle,'geometry_id':geometry['geometry_id'],'nuclear_coordinates_sha256':hashlib.sha256(json.dumps(geometry['atoms_angstrom'],sort_keys=True).encode()).hexdigest(),'nao':mol.nao_nr(),'electrons':mol.nelectron,'log':str(log.relative_to(out))})
        rows.append(row);save(out/'cases'/f'{cid}.json',{'records':rows,'components':components,'completed':False})
    if not grid_only:
        rhf,rhfrow=run_scf(mol,'RHF');components.append({'name':'RHF','wall_seconds':rhfrow['wall_seconds']});add(rhfrow)
        if rhf is not None:
            t=time.perf_counter();mycc=cc.CCSD(rhf,frozen=None);mycc.conv_tol=1e-9;mycc.conv_tol_normt=1e-7;mycc.max_cycle=200;mycc.diis_space=8
            attempts=[]
            try:
                mycc.kernel();attempts.append({'converged':bool(mycc.converged),'correlation_energy_hartree':float(mycc.e_corr),'iterations':int(mycc.cycles),'wall_seconds':time.perf_counter()-t})
                if not mycc.converged:
                    retry=time.perf_counter();mycc.diis_space=12;mycc.iterative_damping=.5;mycc.kernel(t1=mycc.t1,t2=mycc.t2)
                    attempts.append({'kind':'damped continuation','converged':bool(mycc.converged),'correlation_energy_hartree':float(mycc.e_corr),'iterations':int(mycc.cycles),'wall_seconds':time.perf_counter()-retry})
                ctime=time.perf_counter()-t;components.append({'name':'CCSD','wall_seconds':ctime})
                diag={'T1':float(cc.ccsd.get_t1_diagnostic(mycc.t1)),'D1':float(cc.ccsd.get_d1_diagnostic(mycc.t1)),'max_abs_t1':float(np.max(np.abs(mycc.t1))),'max_abs_t2':float(np.max(np.abs(mycc.t2)))}
                diag['warning']=diag['T1']>.02 or diag['D1']>.05
                add({'method':'CCSD','energy_hartree':float(mycc.e_tot),'correlation_energy_hartree':float(mycc.e_corr),'converged':bool(mycc.converged),'diagnostics':diag,'attempts':attempts,'wall_seconds':ctime,'dependency_RHF_wall_seconds':rhfrow['wall_seconds']})
                if mycc.converged:
                    t=time.perf_counter();triples=float(mycc.ccsd_t());ttime=time.perf_counter()-t;components.append({'name':'triples','wall_seconds':ttime})
                    add({'method':'CCSD(T)','energy_hartree':float(mycc.e_tot+triples),'converged':True,'triples_correction_hartree':triples,'diagnostics':diag,'wall_seconds':ttime,'wall_scope':'triples step only; total reference workflow includes unique RHF and CCSD components','reference_workflow_wall_seconds':rhfrow['wall_seconds']+ctime+ttime,'RHF_stability':rhfrow['stability']})
            except Exception as exc:
                components.append({'name':'CCSD_or_triples_failed','wall_seconds':time.perf_counter()-t});add({'method':'CCSD(T)','converged':False,'energy_hartree':None,'error':repr(exc),'traceback':traceback.format_exc(),'attempts':attempts,'wall_seconds':time.perf_counter()-t})
    if include_dft:
        for method in DFT_METHODS:
            _,row=run_scf(mol,method,grid=5 if grid_only else 4,stability=not grid_only)
            components.append({'name':method,'wall_seconds':row['wall_seconds']});add(row)
    elapsed=time.perf_counter()-start
    result={'case_id':cid,'phase':phase,'basis':basis,'angle_degree':angle,'records':rows,'components':components,'total_wall_seconds':elapsed,'completed':True}
    save(out/'cases'/f'{cid}.json',result)
    print(json.dumps({'case':cid,'wall_seconds':elapsed,'converged':sum(r['converged'] for r in rows),'records':len(rows)}),flush=True)
    mol.stdout.close()
    return result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--freeze',action='store_true');ap.add_argument('--run',action='store_true');args=ap.parse_args()
    if args.freeze:
        assert not (ROOT/'protocol.json').exists(),'Refuse to overwrite frozen protocol'
        protocol=make_protocol();save(ROOT/'protocol.json',protocol)
        save(ROOT/'freeze.json',{'frozen_utc':protocol['frozen_utc'],'protocol_sha256':sha(ROOT/'protocol.json'),'runner_sha256':sha(__file__),'parent_sha256':sha(PARENT)})
        print(json.dumps({'frozen':True,'protocol_sha256':sha(ROOT/'protocol.json'),'runner_sha256':sha(__file__)}));return
    if not args.run:ap.error('Use --freeze or --run')
    protocol=json.loads((ROOT/'protocol.json').read_text());seal=json.loads((ROOT/'freeze.json').read_text())
    assert sha(__file__)==seal['runner_sha256'] and sha(ROOT/'protocol.json')==seal['protocol_sha256'] and sha(PARENT)==seal['parent_sha256']
    out=ROOT/'results';out.mkdir(exist_ok=True);assert not (out/'run_start.json').exists(),'Existing run retained; do not overwrite'
    start=time.perf_counter();deadline=start+3600;geoms=protocol['geometries'];byangle={g['coordinate_value']:g for g in geoms};cases=[]
    save(out/'run_start.json',{'started_utc':utc(),'protocol_sha256':sha(ROOT/'protocol.json'),'runner_sha256':sha(__file__),'environment':{'python':platform.python_version(),'pyscf':pyscf.__version__,'numpy':np.__version__,'scipy':scipy.__version__,'libxc':dft.libxc.__version__,'threads':lib.num_threads(),'cpu_count':os.cpu_count()},'scope':'Includes feasibility, all successful/failed primary and sensitivity calculations; installation and postprocessing excluded.'})
    try:
        feasible=run_case(byangle[90],'cc-pvtz','feasibility',out);cases.append(feasible)
        for basis in ('sto-3g','cc-pvdz'):
            for g in geoms:
                if time.perf_counter()>deadline:break
                cases.append(run_case(g,basis,'primary',out,include_dft=basis!='sto-3g'))
        elapsed=time.perf_counter()-start;estimate=feasible['total_wall_seconds'];dftmax=max(r['wall_seconds'] for r in feasible['records'] if r['method'] in DFT_METHODS)
        if elapsed+13*estimate+18*dftmax<=3000:angles=list(range(0,181,15));branch='full13'
        elif elapsed+7*estimate+18*dftmax<=3500:angles=[0,30,60,90,120,150,180];branch='fallback7'
        else:angles=[0,90,120,180];branch='diagnostic4; primary full-TZ screening unavailable'
        save(out/'roster_decision.json',{'decision_utc':utc(),'elapsed_before_TZ_seconds':elapsed,'feasibility_case_wall_seconds':estimate,'max_feasibility_DFT_wall_seconds':dftmax,'selected_branch':branch,'TZ_angles_degree':angles,'rule_uses':'Only elapsed execution times, never computed energies or screening outcomes'})
        for angle in angles:
            if time.perf_counter()>deadline:break
            cases.append(run_case(byangle[angle],'cc-pvtz','primary',out))
        for basis in ('cc-pvdz','cc-pvtz'):
            for angle in (0,90,120):
                if time.perf_counter()>deadline:break
                if not any(c['phase']=='primary' and c['basis']==basis and c['angle_degree']==angle for c in cases):continue
                cases.append(run_case(byangle[angle],basis,'grid5_sensitivity',out,grid_only=True))
    except Exception as exc:
        save(out/'fatal_error.json',{'utc':utc(),'error':repr(exc),'traceback':traceback.format_exc()});raise
    finally:
        allcases=[json.loads(p.read_text()) for p in sorted((out/'cases').glob('*.json'))]
        save(out/'raw_results.json',{'study_id':protocol['study_id'],'protocol_sha256':sha(ROOT/'protocol.json'),'hartree_to_kcal_mol':KCAL,'cases':allcases})
        save(out/'run_completion.json',{'completed_utc':utc(),'total_run_wall_seconds':time.perf_counter()-start,'completed_cases':sum(c.get('completed',False) for c in allcases),'all_recorded_components_wall_seconds':sum(t['wall_seconds'] for c in allcases for t in c['components']),'phase_wall_seconds':{phase:sum(c.get('total_wall_seconds',0) for c in allcases if c['phase']==phase) for phase in ('feasibility','primary','grid5_sensitivity')},'hard_deadline_reached':time.perf_counter()>deadline})

if __name__=='__main__': main()

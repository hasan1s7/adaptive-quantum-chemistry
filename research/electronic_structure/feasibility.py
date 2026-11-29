"""Timing-only development checks; not primary-study observations."""
import os
for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:
    os.environ[key]='2'
import json, math, time
from pathlib import Path
import numpy as np
import pyscf
from pyscf import gto,scf,dft,fci,lib,ao2mo
lib.num_threads(2)
ROOT=Path(__file__).parent
theta=math.radians(100);phi=math.radians(110);d=1.45;r=.97
h2o2=[('O',[-d/2,0,0]),('O',[d/2,0,0]),('H',[-d/2+r*math.cos(theta),r*math.sin(theta),0]),('H',[d/2-r*math.cos(theta),r*math.sin(theta)*math.cos(phi),r*math.sin(theta)*math.sin(phi)])]
systems=[('H2', [('H',[0,0,-.37]),('H',[0,0,.37])]),('H4_square',[('H',[-.6,-.6,0]),('H',[.6,-.6,0]),('H',[.6,.6,0]),('H',[-.6,.6,0])]),('H2O2',h2o2)]
results=[]
for name,atoms in systems:
    mol=gto.M(atom=atoms,unit='Angstrom',basis='sto-3g',charge=0,spin=0,verbose=3,output=str(ROOT/f'feasibility_{name}.log'),max_memory=2000,symmetry=False)
    mf=scf.RHF(mol);mf.conv_tol=1e-10;mf.conv_tol_grad=1e-7;mf.max_cycle=150
    t=time.perf_counter();e=mf.kernel();hfwall=time.perf_counter()-t
    print(json.dumps({'system':name,'method':'RHF','E_Ha':e,'converged':mf.converged,'seconds':hfwall}),flush=True)
    solver=fci.FCI(mf,singlet=True);solver.conv_tol=1e-10;solver.max_cycle=200
    t=time.perf_counter();ef,ci=solver.kernel();fwall=time.perf_counter()-t
    ss,mult=fci.spin_op.spin_square(ci,mol.nao_nr(),mol.nelec)
    print(json.dumps({'system':name,'method':'FCI','E_Ha':ef,'converged':bool(solver.converged),'S2':float(ss),'seconds':fwall,'orbitals':mol.nao_nr(),'electrons':mol.nelectron}),flush=True)
    ks=dft.RKS(mol);ks.xc='PBE0';ks.grids.level=4;ks.conv_tol=1e-10;ks.conv_tol_grad=1e-7;ks.max_cycle=150
    t=time.perf_counter();ek=ks.kernel();kwall=time.perf_counter()-t
    print(json.dumps({'system':name,'method':'PBE0','E_Ha':ek,'converged':ks.converged,'seconds':kwall}),flush=True)
    results.append({'system':name,'basis':'sto-3g','atoms':atoms,'RHF':{'energy_Ha':e,'wall_seconds':hfwall,'converged':bool(mf.converged)},'FCI':{'energy_Ha':ef,'wall_seconds':fwall,'converged':bool(solver.converged),'S2':ss},'PBE0':{'energy_Ha':ek,'wall_seconds':kwall,'converged':bool(ks.converged)}})
    (ROOT/'feasibility_results.json').write_text(json.dumps({'evidence_kind':'development feasibility','pyscf':pyscf.__version__,'threads':2,'results':results},indent=2)+'\n')

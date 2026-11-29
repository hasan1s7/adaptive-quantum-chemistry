"""Create the explicit geometry manifest before primary execution."""
from datetime import datetime,timezone
import hashlib,json,math
from pathlib import Path
import pyscf
from pyscf import dft

root=Path(__file__).resolve().parent
def tag(x):return f'{x:.2f}'.replace('.','p')
def rounded(atoms):return [[a,[round(float(v),12) for v in xyz]] for a,xyz in atoms]
geometries=[];panels=[]
h2_grid=[.50,.60,.74,.90,1.10,1.30,1.60,2.00,2.50,3.00]
for basis,short in [('sto-3g','sto3g'),('cc-pvdz','ccpvdz')]:
    pid='H2_'+short
    anchor=pid+'_R'+tag(.74)
    panels.append({'panel_id':pid,'title':'H₂ bond stretch / '+basis,'system':'H2','basis':basis,'anchor_geometry_id':anchor,'coordinate_name':'H-H distance','coordinate_unit':'Angstrom'})
    for value in h2_grid:
        geometries.append({'geometry_id':pid+'_R'+tag(value),'panel_id':pid,'system':'H2','basis':basis,'coordinate_name':'H-H distance','coordinate_value':value,'coordinate_unit':'Angstrom','atoms_angstrom':rounded([('H',[0,0,-value/2]),('H',[0,0,value/2])]),'charge':0,'spin':0})
pid='H4_sto3g';b=1.2
panels.append({'panel_id':pid,'title':'H₄ rectangle distortion / sto-3g','system':'H4','basis':'sto-3g','anchor_geometry_id':pid+'_a'+tag(.8),'coordinate_name':'Rectangle width a; height b=1.2 Å','coordinate_unit':'Angstrom'})
for value in [.8,.9,1.,1.1,1.2,1.3,1.4,1.6,1.8,2.]:
    geometries.append({'geometry_id':pid+'_a'+tag(value),'panel_id':pid,'system':'H4','basis':'sto-3g','coordinate_name':'Rectangle width a; height b=1.2 Å','coordinate_value':value,'coordinate_unit':'Angstrom','atoms_angstrom':rounded([('H',[-value/2,-b/2,0]),('H',[value/2,-b/2,0]),('H',[value/2,b/2,0]),('H',[-value/2,b/2,0])]),'charge':0,'spin':0})
pid='H2O2_sto3g';d=1.45;r=.97;theta=math.radians(100)
panels.append({'panel_id':pid,'title':'H₂O₂ unrelaxed torsion / sto-3g','system':'H2O2','basis':'sto-3g','anchor_geometry_id':pid+'_phi'+tag(90),'coordinate_name':'H-O-O-H torsion','coordinate_unit':'degree'})
for value in range(0,181,15):
    phi=math.radians(value)
    atoms=[('O',[-d/2,0,0]),('O',[d/2,0,0]),('H',[-d/2+r*math.cos(theta),r*math.sin(theta),0]),('H',[d/2-r*math.cos(theta),r*math.sin(theta)*math.cos(phi),r*math.sin(theta)*math.sin(phi)])]
    geometries.append({'geometry_id':pid+'_phi'+tag(value),'panel_id':pid,'system':'H2O2','basis':'sto-3g','coordinate_name':'H-O-O-H torsion','coordinate_value':value,'coordinate_unit':'degree','atoms_angstrom':rounded(atoms),'charge':0,'spin':0})

xc={}
for name in ['PBE','PBE0','B3LYP']:
    hybrid,terms=dft.libxc.parse_xc(name)
    xc[name]={'input_string':name,'parsed_hybrid_tuple':[float(v) for v in hybrid],'libxc_terms':[[int(k),float(v)] for k,v in terms],'hybrid_coefficient':float(dft.libxc.hybrid_coeff(name))}
assert xc['B3LYP']['libxc_terms']==[[402,1.0]],'Unexpected B3LYP configuration'
protocol={'protocol_id':'erkidu-real-electronic-structure-v1','frozen_utc':datetime.now(timezone.utc).isoformat(),
    'status':'Locally frozen before primary 43-geometry scan, after explicitly labeled timing/implementation feasibility. No claim of external preregistration or independent validation.',
    'code_sha256':hashlib.sha256((root/'run_electronic_structure.py').read_bytes()).hexdigest(),
    'pyscf_version':pyscf.__version__,'libxc_version':dft.libxc.__version__,'threads':2,
    'primary_endpoint':'Matched-geometry relative-energy error against spin-singlet FCI in the same finite basis, with a fixed coordinate anchor per panel.',
    'secondary_endpoint':'Whether the anchored FCI curve lies between the minimum and maximum of the three anchored RKS DFT curves. This ensemble envelope is descriptive, not a confidence interval; exclude anchors from counts.',
    'methods':['RHF','PBE','PBE0','B3LYP','FCI'],'functional_definitions':xc,
    'b3lyp_convention':'PySCF B3LYP alias resolves to LibXC402, Gaussian-style B3LYP; distinct from B3LYP5/VWN5 alias. Exact library/version/ID retained.',
    'hamiltonian':'Nonrelativistic all-electron clamped-nuclei Coulomb Hamiltonian; neutral molecules; spin-singlet FCI; no pseudopotentials or frozen core.',
    'primary_dft_grid_level':4,'grid_check_level':5,
    'scf_protocol':{'ansatz':'Restricted closed-shell for RHF and primary RKS DFT','initial_guesses':['minao','atom'],'selection':'lowest-energy converged restricted result; if no start converges, one Newton fallback','conv_tol':1e-10,'conv_tol_grad':1e-7,'max_cycle':160,'stability':'Assess internal and external stability; at most two internal follow-and-reoptimize attempts. External instabilities are flagged, not silently changed to unrestricted solutions.'},
    'fci_protocol':{'solver':'direct_spin0.FCI','conv_tol':1e-12,'conv_tol_residual':1e-9,'max_cycle':300,'max_space':40,'orbital_basis':'Complete selected RHF molecular-orbital space','diagnostics':['spin_square','natural occupation spectrum','CI vector norm','explicit Hamiltonian residual norm']},
    'h2o2_internal_coordinates':{'OO_Angstrom':1.45,'OH_Angstrom':.97,'HOO_angle_degrees':100,'torsion_degrees':list(range(0,181,15)),'geometry_optimization':False},
    'panels':panels,'geometries':geometries,
    'grid_check_geometry_ids':['H2_sto3g_R0p74','H2_ccpvdz_R3p00','H4_sto3g_a1p20','H2O2_sto3g_phi0p00','H2O2_sto3g_phi90p00','H2O2_sto3g_phi180p00'],
    'uks_sensitivity_geometry_ids':['H2_sto3g_R3p00','H4_sto3g_a1p20','H2O2_sto3g_phi90p00'],
    'uks_sensitivity_protocol':'Separate UKS PBE/PBE0/B3LYP single points with opposite alpha/beta HOMO-LUMO rotations +/-0.2 radians from fresh RHF orbitals, Sz=0. Report spin_square and convergence. Never replace primary RKS curves.',
    'independent_integral_export_geometries':['H2_sto3g_R0p74','H4_sto3g_a1p20','H4_sto3g_a0p80'],
    'timing_protocol':'Record wall time, SCF attempts, stability work, FCI orbital transform, FCI kernel, and FCI diagnostics separately. FCI depends on recorded RHF orbitals; report combined RHF+FCI wall cost as well as incremental FCI cost. Fixed-order local timings, not generalized scaling benchmarks.',
    'verification_gates':{'FCI_le_RHF_Hartree_tolerance':1e-8,'FCI_spin_square_abs_max':1e-6,'FCI_residual_norm_max':1e-7,'natural_occupation_sum_error_max':1e-8,'grid_difference_review_threshold_Hartree':1e-5},
    'claims_excluded':['chemical accuracy from STO-3G','complete-basis truth','experimental validation','MLIP validation','novel discovery of static correlation','calibrated confidence from the DFT envelope','guaranteed computational savings'],
    'official_sources':['https://pyscf.org/user/install.html','https://pyscf.org/user/ci.html','https://pyscf.org/pyscf_api_docs/pyscf.fci.html','https://pyscf.org/user/dft.html']}
(root/'protocol.json').write_text(json.dumps(protocol,indent=2,sort_keys=True)+'\n')
print(json.dumps({'frozen':True,'geometries':len(geometries),'primary_records':len(geometries)*5,'protocol_sha256':hashlib.sha256((root/'protocol.json').read_bytes()).hexdigest()},indent=2))

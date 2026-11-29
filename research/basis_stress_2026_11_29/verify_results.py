#!/usr/bin/env python3
"""Check source identity, physical record consistency and reported endpoints."""
from datetime import datetime,timezone
import hashlib
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())

def main():
    protocol=load(ROOT/'protocol.json');seal=load(ROOT/'freeze.json')
    raw=load(ROOT/'results/raw_results.json');data=load(ROOT/'analysis.json')
    start=load(ROOT/'results/run_start.json');end=load(ROOT/'results/run_completion.json')
    checks=[]
    def check(name,condition,details=None):
        checks.append({'name':name,'passed':bool(condition),'details':details})
        if not condition:raise AssertionError(name)
    check('Frozen runner/protocol and original physical input match their seals',
        sha(ROOT/'run_basis_stress.py')==seal['runner_sha256'] and sha(ROOT/'protocol.json')==seal['protocol_sha256'] and sha(ROOT.parent/'electronic_structure/results_resolved/electronic_structure_results.json')==seal['parent_sha256'])
    check('Scientific protocol predates the instrumented calculation run',datetime.fromisoformat(protocol['frozen_utc'])<datetime.fromisoformat(start['started_utc']))
    cases=raw['cases'];primary=[c for c in cases if c['phase']=='primary'];records=[r for c in primary for r in c['records']]
    check('No failed or partial primary cases hidden',all(c['completed'] for c in cases) and all(r['converged'] and math.isfinite(r['energy_hartree']) for r in records),{'primary_cases':len(primary),'primary_records':len(records)})
    check('AO dimensions are consistent with declared H2O2 bases',all(r['nao']=={'sto-3g':12,'cc-pvdz':38,'cc-pvtz':88}[r['basis']] and r['electrons']==18 for r in records))
    expected={g['coordinate_value']:hashlib.sha256(json.dumps(g['atoms_angstrom'],sort_keys=True).encode()).hexdigest() for g in protocol['geometries']}
    check('All bases use the frozen common nuclear coordinates',all(r['nuclear_coordinates_sha256']==expected[r['angle_degree']] for r in records))
    discrepancies=[]
    for c in primary:
        ix={r['method']:r for r in c['records']}
        if 'CCSD(T)' in ix and 'CCSD' in ix:
            discrepancies.extend([abs(ix['CCSD']['energy_hartree']-(ix['RHF']['energy_hartree']+ix['CCSD']['correlation_energy_hartree'])),abs(ix['CCSD(T)']['energy_hartree']-(ix['CCSD']['energy_hartree']+ix['CCSD(T)']['triples_correction_hartree']))])
    check('CCSD and triples energies reproduce from their recorded components',max(discrepancies,default=0)<1e-11,{'max_identity_error_hartree':max(discrepancies,default=0)})
    check('No double counting in unique within-case timing components',all(sum(t['wall_seconds'] for t in c['components'])<=c['total_wall_seconds']+1e-6 for c in cases))
    check('Whole-run time includes all measured case times',sum(c['total_wall_seconds'] for c in cases)<=end['total_run_wall_seconds']+1e-6)
    point_count=0
    for curve in data['curves']:
        anchor=next(p for p in curve['points'] if p['angle_deg']==90)['reference_total_energy_hartree']
        low=min(p['reference_total_energy_hartree'] for p in curve['points'])
        for p in curve['points']:
            assert abs(p['reference_relative_kcal_mol']-(p['reference_total_energy_hartree']-anchor)*data['hartree_to_kcal_mol'])<1e-8
            assert abs(p['reference_gap_kcal_mol']-(p['reference_total_energy_hartree']-low)*data['hartree_to_kcal_mol'])<1e-8
            point_count+=1
    check('Anchor-relative energies and own-minimum gaps remain distinct and reconstruct correctly',True,{'curve_points':point_count})
    policy_count=0
    ix={(r['basis'],r['angle_deg'],r['method']):r for r in data['records']}
    for p in data['policies']:
        ref={a:ix[(p['reference_basis'],a,p['reference_method'])]['total_energy_hartree'] for a in p['angles_deg']};minimum=min(ref.values())
        competitive={a for a,e in ref.items() if (e-minimum)*data['hartree_to_kcal_mol']<=p['delta_kcal_mol']+1e-8}
        retained=set(p['retained_angles_deg'])
        assert competitive==set(p['competitive_angles_deg'])
        assert p['complete_set_retained']==competitive.issubset(retained)
        assert set(p['omitted_competitive_angles_deg'])==competitive-retained
        if p['cost']['available']:
            c=p['cost'];assert abs(c['total_component_replay_seconds']-(c['approximation_wall_seconds']+c['retained_reference_workflow_seconds']+c['policy_overhead_seconds']))<1e-9
        policy_count+=1
    check('All reported retention endpoints and cost decompositions reproduce from raw references',True,{'policy_rows':policy_count})
    report={'status':'passed','checked_utc':datetime.now(timezone.utc).isoformat(),'checks':checks,'passed':len(checks),'scientific_scope':'Record consistency and prescribed endpoint verification, not independent chemical validation, certified CCSD(T) accuracy or statistical calibration.'}
    (ROOT/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'passed':len(checks),'policy_rows':policy_count,'primary_records':len(records)}))

if __name__=='__main__':main()

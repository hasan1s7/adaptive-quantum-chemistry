#!/usr/bin/env python3
"""Prespecified descriptive endpoints; no policy fitting or iid inference."""
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import statistics
import time

ROOT=Path(__file__).resolve().parent
PARENT=ROOT.parent/'electronic_structure/results_resolved/electronic_structure_results.json'
DFT=('PBE','PBE0','B3LYP')
BASES=('sto-3g','cc-pvdz','cc-pvtz')
EPS=1e-9

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,indent=2,sort_keys=True,allow_nan=False)+'\n')
def finite(x):return isinstance(x,(int,float)) and math.isfinite(x)
def good(r):return bool(r.get('converged')) and finite(r.get('total_energy_hartree'))

def normalize(row, provenance='new_primary'):
    return {'basis':row['basis'],'angle_deg':row['angle_degree'],'method':row['method'],
        'total_energy_hartree':row.get('energy_hartree'),'converged':row.get('converged',False),
        'wall_seconds':row.get('wall_seconds'),'wall_scope':row.get('wall_scope','method including documented attempts and stability'),
        'reference_workflow_wall_seconds':row.get('reference_workflow_wall_seconds'),
        'stability':row.get('stability') or row.get('RHF_stability'),'cc_diagnostics':row.get('diagnostics'),
        'triples_correction_hartree':row.get('triples_correction_hartree'),'provenance':provenance,
        'case_id':row.get('case_id'),'phase':row.get('phase'),'geometry_id':row.get('geometry_id'),
        'log':row.get('log'),'attempts':row.get('attempts',[]),'error':row.get('error')}

def choose_policy(kind,method,k,angles,energies,delta):
    if kind=='retain_all':return list(angles)
    if kind=='top_k':return sorted(angles,key=lambda a:(energies[method][a],a))[:k]
    if kind=='window':
        low=min(energies[method].values());return [a for a in angles if energies[method][a]<=low+delta+EPS]
    if kind=='union':
        lows={m:min(energies[m].values()) for m in DFT}
        return [a for a in angles if any(energies[m][a]<=lows[m]+delta+EPS for m in DFT)]
    if kind=='unanimous':
        return [a for a in angles if not any(all(energies[m][a]-energies[m][b]>delta+EPS for m in DFT) for b in angles)]
    raise ValueError(kind)

def build(raw,protocol,prior):
    kcal=raw['hartree_to_kcal_mol'];cases=raw['cases'];primary=[c for c in cases if c['phase']=='primary']
    records=[normalize(r) for c in primary for r in c['records']]
    for row in prior['records']:
        if row.get('system')!='H2O2' and not row['geometry_id'].startswith('H2O2_'):continue
        if row['method'] not in (*DFT,'FCI'):continue
        angle=next(g['coordinate_value'] for g in protocol['geometries'] if g['geometry_id']==row['geometry_id'])
        archived=dict(row,basis='sto-3g',angle_degree=angle,phase='archived')
        records.append(normalize(archived,'archived_exposed_original'))
    idx={(r['basis'],r['angle_deg'],r['method']):r for r in records}
    roster=json.loads((ROOT/'results/roster_decision.json').read_text()) if (ROOT/'results/roster_decision.json').exists() else {}
    expected={'sto-3g':list(range(0,181,15)),'cc-pvdz':list(range(0,181,15)),'cc-pvtz':roster.get('TZ_angles_degree',[])}
    curves=[]
    for basis,ref in [('sto-3g','FCI'),('sto-3g','CCSD(T)'),('cc-pvdz','CCSD(T)'),('cc-pvtz','CCSD(T)')]:
        angles=sorted(a for (b,a,m),r in idx.items() if b==basis and m==ref and good(r))
        if not angles or 90 not in angles:continue
        anchor=idx[(basis,90,ref)]['total_energy_hartree'];emin=min(idx[(basis,a,ref)]['total_energy_hartree'] for a in angles)
        methods=sorted({m for b,a,m in idx if b==basis and a in angles and good(idx[(b,a,m)])})
        minima={m:min(idx[(basis,a,m)]['total_energy_hartree'] for a in angles if (basis,a,m) in idx and good(idx[(basis,a,m)])) for m in methods}
        points=[]
        for angle in angles:
            r=idx[(basis,angle,ref)];target=(r['total_energy_hartree']-anchor)*kcal
            p={'angle_deg':angle,'is_anchor':angle==90,'reference_total_energy_hartree':r['total_energy_hartree'],'reference_relative_kcal_mol':target,'reference_gap_kcal_mol':(r['total_energy_hartree']-emin)*kcal,'methods':{}}
            for method in methods:
                q=idx.get((basis,angle,method));base=idx.get((basis,90,method))
                if not q or not base or not good(q) or not good(base):continue
                relative=(q['total_energy_hartree']-base['total_energy_hartree'])*kcal
                p['methods'][method]={'total_energy_hartree':q['total_energy_hartree'],'relative_kcal_mol':relative,'own_minimum_gap_kcal_mol':(q['total_energy_hartree']-minima[method])*kcal,'relative_error_kcal_mol':relative-target,'converged':q['converged'],'stability':q['stability'],'cc_diagnostics':q['cc_diagnostics']}
            values=[p['methods'][m]['relative_kcal_mol'] for m in DFT if m in p['methods']]
            if len(values)==3:
                lo,hi=min(values),max(values);miss=max(0.,lo-target,target-hi)
                p.update({'envelope_low_kcal_mol':lo,'envelope_high_kcal_mol':hi,'envelope_width_kcal_mol':hi-lo,'envelope_miss_kcal_mol':miss,'envelope_contains_reference':lo-EPS<=target<=hi+EPS})
            points.append(p)
        scored=[p for p in points if not p['is_anchor'] and 'envelope_contains_reference' in p]
        skew=[a for a in angles if a in (90,105,120,135)]
        contrast=(min(idx[(basis,a,ref)]['total_energy_hartree'] for a in skew)-idx[(basis,180,ref)]['total_energy_hartree'])*kcal if skew and 180 in angles else None
        summary={'sampled_minimum_angles_deg':[a for a in angles if (idx[(basis,a,ref)]['total_energy_hartree']-emin)*kcal<=EPS],'available_skew_angles_deg':skew,'skew_minus_trans_kcal_mol':contrast,'nonanchor_points':len(scored),'envelope_exclusions':sum(not p['envelope_contains_reference'] for p in scored),'complete_declared_roster':angles==expected[basis],
            'method_statistics':{m:{'sampled_minimum_angles_deg':[a for a in angles if (basis,a,m) in idx and good(idx[(basis,a,m)]) and (idx[(basis,a,m)]['total_energy_hartree']-minima[m])*kcal<=EPS], 'max_abs_relative_error_kcal_mol':max(abs(p['methods'][m]['relative_error_kcal_mol']) for p in points if m in p['methods']), 'mean_abs_relative_error_kcal_mol':statistics.mean(abs(p['methods'][m]['relative_error_kcal_mol']) for p in points if m in p['methods'] and not p['is_anchor'])} for m in methods}}
        curves.append({'basis':basis,'reference_method':ref,'reference_qualification':'Exact within specified finite basis and recorded numerical tolerance' if ref=='FCI' else 'Approximate correlated comparator; nonvariational, not certified/CBS/experimental truth','anchor_angle_deg':90,'angles_deg':angles,'points':points,'summary':summary})

    definitions=[]
    for method in DFT:
        definitions.extend([('top_k',method,1,f'{method} top 1'),('top_k',method,2,f'{method} top 2'),('window',method,None,f'{method} delta window')])
    definitions.extend([('union',None,None,'Union of three delta windows'),('unanimous',None,None,'Unanimous dominance'),('retain_all',None,None,'Retain all')])
    policies=[]
    for source_basis in BASES:
        comparisons=[(source_basis,'FCI' if source_basis=='sto-3g' else 'CCSD(T)')]
        if source_basis=='sto-3g':comparisons.append(('sto-3g','CCSD(T)'))
        if source_basis!='cc-pvtz':comparisons.append(('cc-pvtz','CCSD(T)'))
        for target_basis,ref in comparisons:
            angles=sorted(a for a in expected.get(target_basis,[]) if good(idx.get((target_basis,a,ref),{})) and all(good(idx.get((source_basis,a,m),{})) for m in DFT))
            if not angles:continue
            energies={m:{a:idx[(source_basis,a,m)]['total_energy_hartree']*kcal for a in angles} for m in DFT}
            refs={a:idx[(target_basis,a,ref)]['total_energy_hartree']*kcal for a in angles};rmin=min(refs.values())
            exact={a for a in angles if refs[a]<=rmin+EPS}
            costs_comparable=source_basis!='sto-3g' and ref=='CCSD(T)' and all(finite(idx[(target_basis,a,ref)].get('reference_workflow_wall_seconds')) for a in angles)
            basecost=sum(idx[(target_basis,a,ref)]['reference_workflow_wall_seconds'] for a in angles) if costs_comparable else None
            for delta in protocol['screening']['deltas_kcal_mol']:
                competitive={a for a in angles if refs[a]<=rmin+delta+EPS}
                for kind,method,k,label in definitions:
                    t=time.perf_counter();retained=set(choose_policy(kind,method,k,angles,energies,delta));overhead=time.perf_counter()-t
                    required=[] if kind=='retain_all' else ([method] if method else list(DFT))
                    approximate_work=sum(idx[(source_basis,a,m)]['wall_seconds'] for a in angles for m in required) if costs_comparable else None
                    retained_work=sum(idx[(target_basis,a,ref)]['reference_workflow_wall_seconds'] for a in retained) if costs_comparable else None
                    total=approximate_work+retained_work+overhead if costs_comparable else None
                    policies.append({'source_basis':source_basis,'reference_basis':target_basis,'reference_method':ref,'comparison':'same_basis' if source_basis==target_basis else 'cross_basis','angles_deg':angles,'complete_declared_roster':angles==expected[target_basis],'analysis_status':'diagnostic_partial_TZ' if target_basis=='cc-pvtz' and len(expected[target_basis])==4 else 'declared_roster','delta_kcal_mol':delta,'policy':label,'policy_kind':kind,'method':method,'k':k,'retained_angles_deg':sorted(retained),'competitive_angles_deg':sorted(competitive),'omitted_competitive_angles_deg':sorted(competitive-retained),'retained_count':len(retained),'pool_size':len(angles),'competitive_count':len(competitive),'competitive_retained_count':len(competitive&retained),'complete_set_retained':competitive<=retained,'any_acceptable_retained':bool(competitive&retained),'exact_minimum_retained':bool(exact&retained),'cost':{'available':costs_comparable,'unavailable_reason':None if costs_comparable else 'Archived STO-3G timings were measured on a different run/host, or correlated workflow timing is unavailable.','approximation_wall_seconds':approximate_work,'retained_reference_workflow_seconds':retained_work,'policy_overhead_seconds':overhead,'total_component_replay_seconds':total,'full_reference_baseline_seconds':basecost,'ratio_to_full_reference':total/basecost if total is not None and basecost else None,'scope':'Sum of measured components with shared dependencies counted once; fixed-policy replay, not an executed adaptive schedule.'}})

    grid=[]
    for c in cases:
        if c['phase']!='grid5_sensitivity':continue
        for row in c['records']:
            main=idx.get((row['basis'],row['angle_degree'],row['method']))
            if good(main or {}) and row['converged'] and finite(row.get('energy_hartree')):
                grid.append({'basis':row['basis'],'angle_deg':row['angle_degree'],'method':row['method'],'grid5_minus_grid4_hartree':row['energy_hartree']-main['total_energy_hartree'],'grid5_minus_grid4_kcal_mol':(row['energy_hartree']-main['total_energy_hartree'])*kcal})
    grid_contrasts=[]
    for basis in ('cc-pvdz','cc-pvtz'):
        for method in DFT:
            z={r['angle_deg']:r for r in grid if r['basis']==basis and r['method']==method}
            if 0 in z and 90 in z:grid_contrasts.append({'basis':basis,'method':method,'grid_change_0_minus_90_kcal_mol':z[0]['grid5_minus_grid4_kcal_mol']-z[90]['grid5_minus_grid4_kcal_mol']})
    quality={}
    for basis in BASES:
        ccrows=[r for r in records if r['basis']==basis and r['method']=='CCSD(T)' and good(r)]
        if not ccrows:continue
        quality[basis]={'converged_CCSDT_records':len(ccrows),'T1_max':max(r['cc_diagnostics']['T1'] for r in ccrows),'D1_max':max(r['cc_diagnostics']['D1'] for r in ccrows),'heuristic_warning_angles_deg':[r['angle_deg'] for r in ccrows if r['cc_diagnostics']['warning']],'internally_unstable_RHF_angles_deg':[r['angle_deg'] for r in ccrows if r['stability'] and r['stability'].get('internal') is False],'externally_unstable_RHF_angles_deg':[r['angle_deg'] for r in ccrows if r['stability'] and r['stability'].get('external') is False]}
    component_costs=[]
    for basis in BASES:
        subset=[c for c in primary if c['basis']==basis]
        dft=sum(t['wall_seconds'] for c in subset for t in c['components'] if t['name'] in DFT)
        reference=sum(t['wall_seconds'] for c in subset for t in c['components'] if t['name'] in ('RHF','CCSD','triples','CCSD_or_triples_failed'))
        component_costs.append({'basis':basis,'cases':len(subset),'three_DFT_seconds':dft,'full_reference_workflow_seconds':reference,'DFT_to_reference_ratio':dft/reference if reference and dft else None,'total_case_wall_seconds':sum(c.get('total_wall_seconds',0) for c in subset)})
    def point(basis,ref,angle):
        curve=next((c for c in curves if c['basis']==basis and c['reference_method']==ref),None)
        return next((p for p in curve['points'] if p['angle_deg']==angle),None) if curve else None
    leads=[dict(basis=b,reference_method=r,point=point(b,r,0)) for b,r in [('sto-3g','FCI'),('sto-3g','CCSD(T)'),('cc-pvdz','CCSD(T)'),('cc-pvtz','CCSD(T)')] if point(b,r,0)]
    data={'study_id':protocol['study_id'],'title':'Peroxide basis and reference sensitivity: the decision consequences of a moving energy surface','evidence_classification':'Executed deterministic development study on one exposed molecule','protocol_sha256':sha(ROOT/'protocol.json'),'parent_sha256':sha(PARENT),'raw_results_sha256':sha(ROOT/'results/raw_results.json'),'hartree_to_kcal_mol':kcal,'anchor_angle_deg':90,'geometries':protocol['geometries'],'records':records,'curves':curves,'policies':policies,'lead_contrasts':leads,'CCSDT_diagnostics':quality,'grid_checks':grid,'grid_contrasts':grid_contrasts,'component_costs':component_costs,'roster_decision':roster,'run_accounting':json.loads((ROOT/'results/run_completion.json').read_text()),'limitations':[
        'One exposed molecule and dependent fixed-geometry scan points; no independent chemical validation or iid confidence intervals.',
        'CCSD(T) is approximate and nonvariational. Diagnostics are warning signals, not certified accuracy bounds.',
        'STO-3G, cc-pVDZ and cc-pVTZ differ in orbital basis; neither TZ nor this rigid scan is complete-basis or experimental ground truth.',
        'A narrow range across functionals has no nominal coverage level. Relative energies use common90-degree anchor, screening uses each method\u2019s own minimum.',
        'Cost figures are component-sum replays of current-run wall times, including measured dependencies and attempts, not production speedups.',
        'All primary, feasibility, sensitivity and failed records are retained; no failed energy is imputed.'
    ]}
    return data

def main():
    protocol=json.loads((ROOT/'protocol.json').read_text());raw=json.loads((ROOT/'results/raw_results.json').read_text());prior=json.loads(PARENT.read_text())
    data=build(raw,protocol,prior);save(ROOT/'analysis.json',data)
    fields=['basis','angle_deg','method','total_energy_hartree','converged','wall_seconds','reference_workflow_wall_seconds','provenance','phase','internal_stable','external_stable','T1','D1','triples_correction_hartree']
    with (ROOT/'energies.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for row in data['records']:
            item={k:row.get(k) for k in fields};st=row.get('stability') or {};diag=row.get('cc_diagnostics') or {}
            item.update(internal_stable=st.get('internal'),external_stable=st.get('external'),T1=diag.get('T1'),D1=diag.get('D1'));w.writerow(item)
    print(json.dumps({'records':len(data['records']),'curves':len(data['curves']),'policy_rows':len(data['policies']),'minima':[{k:c[k] for k in ('basis','reference_method','summary')} for c in data['curves']],'component_costs':data['component_costs']},indent=2))

if __name__=='__main__': main()

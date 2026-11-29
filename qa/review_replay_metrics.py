"""Independent displayed-data reconciliation against recovered input records."""
import json
from pathlib import Path

ROOT = Path('/workspace/scratch/794895689605')
DIST = Path('/workspace/sites/erkidu-blindspot-lab/dist')

def assigned_json(name):
    text = (DIST / name).read_text()
    return json.loads(text.split('=', 1)[1].strip().rstrip(';'))

summary = assigned_json('research-summary.js')
lab = assigned_json('data.js')
pools = json.loads((ROOT/'evidence/pools.json').read_text())
labels = json.loads((ROOT/'evidence/references_private.json').read_text())['labels']
pool_map = {p['pool_id']: p for p in pools}
model_index = dict(mace=0, chgnet=1, m3gnet=2)
delta = summary['observed']['cohort']['delta_eV_atom']
assert delta == .020
observed_cases = 0
for c in lab['cases']:
    if c['kind'] != 'observed development':
        continue
    p = pool_map[c['id']]
    assert c['decisionTolerance'] == delta*1000
    original = {d['candidate_id']:d for d in p['candidates']}
    assert set(original) == {d['id'] for d in c['candidates']}
    for d in c['candidates']:
        assert labels[d['id']] == d['reference']
        for name,i in [('MACE',0),('CHGNet',1),('M3GNet',2)]:
            expected = round((original[d['id']]['predictions_eV_atom'][i]-min(x['predictions_eV_atom'][i] for x in p['candidates']))*1000,1)
            assert expected == d['models'][name], (c['id'],d['id'],name)
    observed_cases += 1

totals_checked = 0
for row in summary['observed']['frontiers']:
    counts = {part:dict(pools=0,candidates=0,retained=0,competitive_candidates=0,retained_competitive_candidates=0,excluded_competitive_candidates=0,acceptable_candidate_presence_pools=0,winner_retention_pools=0,full_retention_pools=0) for part in row['by_split']}
    for p in pools:
        cs = p['candidates']
        ids = {d['candidate_id'] for d in cs}
        if row['family'] == 'retain_all':
            kept = ids
        elif row['family'] == 'top_k':
            m = model_index[row['model']]
            kept = {d['candidate_id'] for d in sorted(cs,key=lambda d:(d['predictions_eV_atom'][m],d['candidate_id']))[:row['k']]}
        else:
            use_models = range(3) if row['family']=='union_window' else [model_index[row['model']]]
            low = {m:min(d['predictions_eV_atom'][m] for d in cs) for m in use_models}
            kept = {d['candidate_id'] for d in cs if any(d['predictions_eV_atom'][m]<=low[m]+row['window_eV_atom']+1e-12 for m in use_models)}
        reference_min = min(labels[cid] for cid in ids)
        competitive = {cid for cid in ids if labels[cid]<=reference_min+delta+1e-12}
        exact = {cid for cid in ids if labels[cid]<=reference_min+1e-12}
        values = dict(pools=1,candidates=len(ids),retained=len(kept),competitive_candidates=len(competitive),retained_competitive_candidates=len(kept&competitive),excluded_competitive_candidates=len(competitive-kept),acceptable_candidate_presence_pools=int(bool(kept&competitive)),winner_retention_pools=int(bool(kept&exact)),full_retention_pools=int(competitive<=kept))
        for part in ['all',p['split']]:
            for key,value in values.items():counts[part][key]+=value
    for part, values in counts.items():
        for key,value in values.items():
            assert value == row['by_split'][part][key], (row['policy'],part,key,value,row['by_split'][part][key])
            totals_checked += 1

synthetic_rows = 0
for scenario in summary['synthetic']['scenarios']:
    for row in scenario['rows']:
        assert abs(row['mean_total_queries_if_verify_shortlist']-row['mean_reference_queries']-row['mean_unqueried_retained_candidates'])<1e-10
        assert 0<=row['mean_unqueried_retained_candidates']<=row['mean_retained_candidates']<=16
        if row['policy']=='retain_all':
            assert row['mean_reference_queries']==0
            assert row['mean_retained_candidates']==16
            assert row['full_retention_rate']==1
        synthetic_rows += 1

result = {'status':'passed','observed_cases_reconciled':observed_cases,'frontier_policies_reconciled':len(summary['observed']['frontiers']),'displayed_integer_totals_reconciled':totals_checked,'synthetic_cost_rows_reconciled':synthetic_rows,'primary_tolerance_meV_atom':delta*1000,'scope':'Independent arithmetic reconciliation of displayed data against recovered records; not new chemical validation'}
(ROOT/'qa/review_replay_metrics_results.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))

"""Targeted independent properties and trace accounting for root's screen audit."""
import collections
import importlib.util
import json
from pathlib import Path
import random
import sys


def run(root):
    root=Path(root)
    module_path=root/'audit_competitive_sets.py'
    spec=importlib.util.spec_from_file_location('reviewed_competitive_audit',module_path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    report=json.loads((root/'outputs/competitive_audit.json').read_text())
    checks={}
    tested=0
    rng=random.Random(20261129)
    for n in range(1,9):
        ids=[f'i{i}' for i in range(n)]
        for _ in range(15):
            pred=[[rng.randrange(-40,41)/4 for m in range(3)] for i in range(n)]
            offset=[rng.randrange(-40,41)/4 for m in range(3)]
            for delta in (0,.25,1.5):
                a,da=mod.screen(ids,pred,['a','b','c'],delta,1e-12)
                shifted=[[pred[i][m]+offset[m] for m in range(3)] for i in range(n)]
                b,db=mod.screen(ids,shifted,['a','b','c'],delta,1e-12)
                assert a==b, 'A model-specific constant changed screening'
                # Integer-quarter arithmetic makes this triangle test exact.
                w=[[max(pred[v][m]-pred[u][m] for m in range(3)) for v in range(n)] for u in range(n)]
                assert all(w[u][v]<=w[u][k]+w[k][v] for u in range(n) for v in range(n) for k in range(n))
                assert da['closure_max_change']==0
                tested+=1
    checks['model_offset_invariance_and_exact_triangle_cases']=tested
    # Graph is a conservative superset of union, not identically the same set.
    keep,diag=mod.screen(['A','B','C'],[[0,5],[5,0],[3,3]],['x','y'],0.,1e-12)
    assert keep['union_window']=={0,1}
    assert keep['difference_graph']=={0,1,2}
    checks['strict_graph_union_example_passed']=True
    # References must never change retained sets.
    pool={'pool':'synthetic','group':'g','split':'test','unit':'eV/atom',
          'ids':['A','B','C'],'predictions':[[0,5],[5,0],[3,3]],'models':['x','y'],'reference':[1,2,3]}
    a,_=mod.evaluate(pool,.02,1e-12)
    pool['reference']=[-100,200,100]
    b,_=mod.evaluate(pool,.02,1e-12)
    assert {r['policy']:r['retained_ids'] for r in a}=={r['policy']:r['retained_ids'] for r in b}
    checks['reference_perturbation_does_not_change_selections']=True
    all_rows=report['oxide']['rows']+report['quantum']['rows']
    for r in all_rows:
        assert r['retained']==len(r['retained_ids'])==len(set(r['retained_ids']))
        assert r['competitive_retained']==r['competitive']-len(r['missed_competitive_ids'])
        assert r['complete_retention']==(not r['missed_competitive_ids'])
        assert not set(r['retained_ids'])&set(r['missed_competitive_ids'])
    checks['trace_accounting_rows']=len(all_rows)
    assert len(report['oxide']['rows'])==103*15
    assert len(report['quantum']['rows'])==4*3*15
    assert report['equivalence']['pool_operating_points']==103+4*3
    checks['row_and_condition_denominators_correct']=True
    # Cross-check published aggregates against the detailed traces.
    for source,summaries in [('oxide',report['oxide']['summary']),('quantum',report['quantum']['summary'])]:
        for key,policies in summaries.items():
            for policy,summary in policies.items():
                rows=[r for r in report[source]['rows'] if r['policy']==policy and
                      ((source=='oxide' and (key=='all' or r['split']==key)) or
                       (source=='quantum' and r['delta']==float(key)))]
                assert summary['pools']==len(rows)
                assert summary['retained']==sum(len(r['retained_ids']) for r in rows)
                assert summary['competitive_retained']==sum(r['competitive']-len(r['missed_competitive_ids']) for r in rows)
                assert summary['complete_retention_pools']==sum(not r['missed_competitive_ids'] for r in rows)
    checks['all_partition_and_tolerance_aggregates_match_traces']=True
    return {'evidence_kind':'diagnostic','checks':checks,'all_passed':True,
            'scope':'No DFT rerun; targeted invariances and trace accounting, not independent predictive validation.'}


if __name__=='__main__':
    result=run(sys.argv[1]);Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

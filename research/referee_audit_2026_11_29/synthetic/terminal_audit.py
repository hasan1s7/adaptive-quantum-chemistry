"""Complete committed-shortlist verification and observed-breach fallback audit.

Separate post-v1 diagnostic. Does not fit acquisition rules or new thresholds.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
from statistics import mean

from guarded_replay import POLICIES, load_frozen, simulate_guarded

INPUT_SHA256='ce1c20c706050fc31ef4b8246d814dc55aa439314aae6bc906711004ae2d9d06'


def finish_verification(lower,upper,acquired,committed,oracle,tolerance=1e-12):
    """Only returned oracle values can trigger fallback; omitted labels stay hidden."""
    n=len(lower)
    breach_ids=[]
    acquired=list(acquired)
    for i in acquired:
        y=oracle.query(i)
        if not lower[i]-tolerance <= y <= upper[i]+tolerance:
            breach_ids.append(i)
    fallback=bool(breach_ids)
    terminal=[]
    if not fallback:
        for i in sorted(set(committed)-set(acquired)):
            y=oracle.query(i)
            terminal.append(i)
            if not lower[i]-tolerance <= y <= upper[i]+tolerance:
                breach_ids.append(i)
                fallback=True
                break
    fallback_queries=[]
    if fallback:
        for i in range(n):
            if i not in oracle.calls:
                oracle.query(i)
                fallback_queries.append(i)
    retained=list(range(n)) if fallback else sorted(set(committed))
    return {'retained':retained,'fallback':fallback,'observed_breach_indices':breach_ids,
            'acquired':acquired,'terminal_queries':terminal,'fallback_queries':fallback_queries,
            'total_unique_queries':len(oracle.calls), 'all_queried':list(oracle.calls)}


def run(old,inputs,v1):
    previous={(r['scenario'],r['pool'],r['policy'],r['budget']):r for r in v1['per_pool']}
    all_rows=[]
    summaries=[]
    for name,cases,misspecified in [('bounded_offset',inputs['offset'],False),('bounded_curvature',inputs['curvature'],False),('misspecified_offset',inputs['offset'],True)]:
        rows=[]
        for pool,case in enumerate(cases):
            radii=[2*s+0.002 for s in case['spreads']] if misspecified else case['radii']
            lower=[c-r for c,r in zip(case['centers'],radii)]
            upper=[c+r for c,r in zip(case['centers'],radii)]
            for pi,policy in enumerate(POLICIES):
                records,path=simulate_guarded(case,policy,.020,20261128+pool*1009+pi,misspecified,old)
                for record in records:
                    budget=record['budget']
                    original=previous[(name,pool,policy,budget)]
                    for k in ('total_queries_if_verify_shortlist','full_retention','reference_queries','retained','observed_breach'):
                        assert record[k]==original[k],(name,pool,policy,budget,k)
                    state=path[budget]
                    oracle=old.ExactOracle(case['labels'],16)
                    result=finish_verification(lower,upper,state['queries'],state['retained'],oracle)
                    score=old.score_retention(case['labels'],result['retained'],.020)
                    if not misspecified:
                        assert result['total_unique_queries']==record['total_queries_if_verify_shortlist']
                        assert score['full_retention']
                    if result['fallback']:
                        assert result['total_unique_queries']==16
                        assert score['full_retention']
                    rows.append({'scenario':name,'pool':pool,'policy':policy,'budget':budget,
                                 'preterminal_full_retention':record['full_retention'],
                                 'preterminal_work_count':record['total_queries_if_verify_shortlist'],
                                 'terminal_full_retention':score['full_retention'],
                                 'terminal_total_unique_work':result['total_unique_queries'],
                                 'fallback':result['fallback'],
                                 'terminal_additional_fallback':result['fallback'] and not record['observed_breach'],
                                 'missed_candidate_indices':score['missed_ids'],
                                 'trace':result})
        indexed={(r['pool'],r['policy'],r['budget']):r for r in rows}
        ss=[]
        for policy in POLICIES:
            for budget in old.BUDGETS:
                rr=[r for r in rows if r['policy']==policy and r['budget']==budget]
                diffs=[r['terminal_total_unique_work']-indexed[(r['pool'],'cheap_top',budget)]['terminal_total_unique_work'] for r in rr]
                baseline=[r['terminal_total_unique_work']-indexed[(r['pool'],'cheap_top',0)]['terminal_total_unique_work'] for r in rr]
                ss.append({'policy':policy,'budget':budget,'pools':len(rr),
                           'preterminal_full_retention_count':sum(r['preterminal_full_retention'] for r in rr),
                           'terminal_full_retention_count':sum(r['terminal_full_retention'] for r in rr),
                           'mean_terminal_total_unique_work':mean(r['terminal_total_unique_work'] for r in rr),
                           'mean_preterminal_work_count':mean(r['preterminal_work_count'] for r in rr),
                           'terminal_additional_fallback_count':sum(r['terminal_additional_fallback'] for r in rr),
                           'total_fallback_count':sum(r['fallback'] for r in rr),
                           'mean_extra_work_vs_terminal_cheap_top':mean(diffs),
                           'mean_extra_work_vs_no_acquisition_terminal':mean(baseline),
                           'pools_less_work_than_terminal_cheap_top':sum(d<0 for d in diffs),
                           'pools_equal_work_to_terminal_cheap_top':sum(d==0 for d in diffs),
                           'pools_more_work_than_terminal_cheap_top':sum(d>0 for d in diffs)})
        summaries.append({'scenario':name,'rows':ss})
        all_rows.extend(rows)
    return {'evidence_kind':'diagnostic','description':'Executed complete-work replay on frozen synthetic inputs; original v1 outputs retained.',
            'frozen_input_sha256':INPUT_SHA256,'fresh_dft_jobs':0,
            'counterfactual_terminal_paths':len(all_rows),
            'synthetic_lookup_calls_across_all_counterfactual_budgets':sum(r['terminal_total_unique_work'] for r in all_rows),
            'scenarios':summaries,'per_pool':all_rows}


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--frozen-source',type=Path,required=True)
    p.add_argument('--inputs',type=Path,required=True)
    p.add_argument('--v1',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    raw=gzip.decompress(a.inputs.read_bytes())
    assert hashlib.sha256(raw).hexdigest()==INPUT_SHA256
    result=run(load_frozen(a.frozen_source),json.loads(raw),json.loads(a.v1.read_bytes()))
    result['analysis_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    result['protocol_sha256']=hashlib.sha256(Path(__file__).with_name('terminal_protocol.json').read_bytes()).hexdigest()
    encoded=json.dumps(result,indent=2,allow_nan=False).encode()
    with a.output.open('xb') as f: f.write(gzip.compress(encoded,mtime=0))
    summary={k:v for k,v in result.items() if k!='per_pool'}
    a.output.with_name('terminal_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='scenarios'},indent=2))
    for s in summary['scenarios']:
        print(s['scenario'])
        for r in s['rows']:
            if r['budget'] in (0,4) and r['policy'] in ('boundary','cheap_top','union_cost'):
                print(r)


if __name__=='__main__': main()

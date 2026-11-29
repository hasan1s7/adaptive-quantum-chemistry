"""Development diagnostic on frozen synthetic inputs; no physical calculations.

Uses the archived generator and original policy scores, with a current-retained
query guard. The extra union_cost score directly optimizes hypothetical one-step
unique verification work. All unseen labels stay in ExactOracle/evaluation.
"""
from __future__ import annotations
import argparse
import gzip
import hashlib
import importlib.util
import json
import random
import sys
from pathlib import Path
from statistics import mean

SOURCE_SHA256 = '2ce1542250a0766e64e832b7874dde916fec5f015425d7add0d379c8a503ca3d'
POLICIES = ('boundary', 'widest', 'cheap_top', 'random', 'union_cost')


def load_frozen(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError('Frozen synthetic source mismatch')
    spec = importlib.util.spec_from_file_location('frozen_blindspot_research', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def expected_unique_cost(state, i, old):
    """Hypothetical uniform label, NOT a calibrated expected physical cost."""
    lo, hi = state.lower[i], state.upper[i]
    width = hi - lo
    other_upper = min((u for j, u in enumerate(state.upper) if j != i), default=float('inf'))
    if width <= old.TOL:
        lower, upper = state.lower.copy(), state.upper.copy()
        lower[i] = upper[i] = lo
        after = old.PolicyState(state.centers, lower, upper, state.queried | {i}, state.delta)
        return float(len(after.queried | set(old.retained(after))))
    total = len(state.queried) + 1.0
    for j, lower in enumerate(state.lower):
        if j == i or j in state.queried:
            continue
        threshold = lower - state.delta
        if other_upper + old.TOL < threshold:
            continue
        total += min(1.0, max(0.0, (hi - threshold) / width))
    return total


def choose_guarded(state, policy, rng, old):
    if state.observed_coverage_breach:
        return None
    available = [i for i in old.retained(state) if i not in state.queried]
    if not available:
        return None
    if policy == 'boundary':
        return min(available, key=lambda i: (round(old.hypothetical_survivors(state, i), 12), state.centers[i], i))
    if policy == 'widest':
        return min(available, key=lambda i: (-round(state.upper[i] - state.lower[i], 12), state.centers[i], i))
    if policy == 'cheap_top':
        return min(available, key=lambda i: (state.centers[i], i))
    if policy == 'random':
        return rng.choice(available)
    if policy == 'union_cost':
        i = min(available, key=lambda i: (round(expected_unique_cost(state, i, old), 12), state.centers[i], i))
        current = len(state.queried | set(old.retained(state)))
        return i if expected_unique_cost(state, i, old) < current - old.TOL else None
    raise ValueError(policy)


def simulate_guarded(case, policy, delta, seed, misspecified, old):
    radii = [2 * s + 0.002 for s in case['spreads']] if misspecified else case['radii']
    state = old.PolicyState(case['centers'].copy(), [c-r for c, r in zip(case['centers'], radii)],
                            [c+r for c, r in zip(case['centers'], radii)], set(), delta)
    initial = set(old.retained(state))
    labels = case['labels']
    covered = all(lo-old.TOL <= y <= hi+old.TOL for lo, y, hi in zip(state.lower, labels, state.upper))
    oracle = old.ExactOracle(labels, max(old.BUDGETS))
    rng = random.Random(seed)
    records, trace = [], []
    stopped = False
    for budget in range(max(old.BUDGETS)+1):
        i = None
        if budget and not stopped:
            i = choose_guarded(state, policy, rng, old)
            if i is None:
                stopped = True
            else:
                old.update(state, i, oracle.query(i))
        keep = set(old.retained(state))
        score = old.score_retention(labels, sorted(keep), delta)
        total = len(state.queried | keep)
        if covered:
            assert keep <= initial
            assert state.queried <= initial
            assert total <= len(initial)
            assert score['full_retention']
        row = dict(score, policy=policy, budget=budget, initial_retained=len(initial),
                   pool_coverage=covered, reference_queries=len(oracle.calls),
                   total_queries_if_verify_shortlist=total,
                   unqueried_retained=len(keep-state.queried),
                   observed_breach=state.observed_coverage_breach, candidates=len(labels))
        if budget in old.BUDGETS:
            records.append(row)
        trace.append({'max_budget_step':budget, 'query_index':i, 'queries':list(oracle.calls),
                      'retained':sorted(keep), 'unique_verification_work':total,
                      'observed_breach':state.observed_coverage_breach,
                      'full_retention':score['full_retention']})
    return records, trace


def run(old, archived):
    seed, count, delta = 20261128, 256, 0.020
    rng_offset, rng_curvature = random.Random(seed), random.Random(seed+1)
    offsets = [old.generate_case(rng_offset, 'offset') for _ in range(count)]
    curvature = [old.generate_case(rng_curvature, 'curvature') for _ in range(count)]
    outputs = []
    all_rows = []
    for name, cases, misspecified in [('bounded_offset', offsets, False), ('bounded_curvature', curvature, False), ('misspecified_offset', offsets, True)]:
        saved = next(s for s in archived['synthetic']['scenarios'] if s['name'] == name)
        # Exact saved first-pool predictions/labels independently ground RNG recovery.
        assert saved['traces'][0]['centers'] == cases[0]['centers']
        assert saved['traces'][0]['reference_energies_evaluation_only'] == cases[0]['labels']
        rows, traces = [], []
        for pool, case in enumerate(cases):
            for pi, policy in enumerate(POLICIES):
                rr, trace = simulate_guarded(case, policy, delta, seed+pool*1009+pi, misspecified, old)
                for r in rr:
                    r.update(scenario=name, pool=pool)
                rows.extend(rr)
                if pool == 0:
                    traces.append({'pool':pool, 'policy':policy, 'steps':trace})
        summaries = []
        for policy in POLICIES:
            for budget in old.BUDGETS:
                group = [r for r in rows if r['policy']==policy and r['budget']==budget]
                summary = {'policy':policy, 'budget':budget, 'pools':count}
                for key in ['reference_queries', 'retained', 'total_queries_if_verify_shortlist', 'full_retention', 'observed_breach', 'pool_coverage']:
                    summary['mean_'+key] = mean(r[key] for r in group)
                paired = [next(r for r in rows if r['pool']==g['pool'] and r['policy']=='cheap_top' and r['budget']==budget) for g in group]
                diffs = [g['total_queries_if_verify_shortlist']-c['total_queries_if_verify_shortlist'] for g,c in zip(group,paired)]
                summary.update(paired_mean_extra_work_vs_guarded_cheap_top=mean(diffs),
                               pools_lower_work_than_guarded_cheap_top=sum(x<0 for x in diffs),
                               pools_equal_work_to_guarded_cheap_top=sum(x==0 for x in diffs),
                               pools_higher_work_than_guarded_cheap_top=sum(x>0 for x in diffs))
                saved_row = next((r for r in saved['rows'] if r['policy']==policy and r['budget']==budget), None)
                if saved_row is not None:
                    summary['archived_unguarded_total_work'] = saved_row['mean_total_queries_if_verify_shortlist']
                    summary['archived_unguarded_full_retention'] = saved_row['full_retention_rate']
                summaries.append(summary)
        outputs.append({'scenario':name, 'rows':summaries, 'first_pool_traces':traces})
        all_rows.extend(rows)
    return {'evidence_kind':'diagnostic', 'description':'Executed replay on frozen synthetic inputs; revised stopping/query-domain policies, exposed development evidence.',
            'seed':seed, 'distinct_synthetic_pools':512, 'scenario_pools':768,
            'guarded_policy_paths':count*3*len(POLICIES), 'scored_budget_checkpoints':len(all_rows),
            'unique_synthetic_acquisition_lookups':sum(r['reference_queries'] for r in all_rows if r['budget']==8),
            'fresh_dft_jobs':0, 'physical_claims':False, 'scenarios':outputs, 'per_pool':all_rows}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--frozen-source',type=Path,required=True)
    parser.add_argument('--archived-results',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    old=load_frozen(args.frozen_source)
    raw=args.archived_results.read_bytes()
    archived=json.loads(gzip.decompress(raw) if args.archived_results.suffix=='.gz' else raw)
    out=run(old,archived)
    out['source_sha256']=SOURCE_SHA256
    out['archived_results_sha256']=hashlib.sha256(raw).hexdigest()
    out['analysis_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    out['protocol_sha256']=hashlib.sha256(Path(__file__).with_name('cost_protocol.json').read_bytes()).hexdigest()
    with args.output.open('x') as f: json.dump(out,f,indent=2,allow_nan=False)
    print(json.dumps({k:v for k,v in out.items() if k not in ('scenarios','per_pool')},indent=2))
    for scenario in out['scenarios']:
        print(scenario['scenario'])
        for r in scenario['rows']:
            if r['budget']==4: print(r['policy'], r['mean_total_queries_if_verify_shortlist'],r['mean_full_retention'],r['paired_mean_extra_work_vs_guarded_cheap_top'])


if __name__=='__main__': main()

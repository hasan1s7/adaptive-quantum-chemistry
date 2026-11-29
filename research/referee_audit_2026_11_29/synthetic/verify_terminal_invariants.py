"""Check stage-complete equality and expose silent failures in saved diagnostics."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path


def main():
    p=argparse.ArgumentParser()
    p.add_argument('result',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    raw=a.result.read_bytes()
    data=json.loads(gzip.decompress(raw))
    rows=[r for r in data['per_pool'] if r['scenario']=='misspecified_offset']
    baseline={r['pool']:r for r in rows if r['policy']=='cheap_top' and r['budget']==0}
    for r in rows:
        b=baseline[r['pool']]
        assert (r['terminal_total_unique_work'],r['terminal_full_retention'],r['trace']['retained'])==(b['terminal_total_unique_work'],b['terminal_full_retention'],b['trace']['retained'])
    failures=[r for r in baseline.values() if not r['terminal_full_retention']]
    assert len(rows)==6400
    assert [r['pool'] for r in failures]==[104,203,212]
    result={'evidence_kind':'diagnostic','terminal_output_compressed_sha256':hashlib.sha256(raw).hexdigest(),
            'misspecified_per_pool_terminal_equality_assertions':len(rows),
            'all_match_zero_acquisition_retained_set_cost_and_success':True,
            'silent_failure_pool_count':len(failures),'silent_failure_traces':failures,'fresh_dft_jobs':0}
    a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(f'{len(rows)} exact per-pool terminal equalities; 3 silent failure traces preserved')


if __name__=='__main__':main()

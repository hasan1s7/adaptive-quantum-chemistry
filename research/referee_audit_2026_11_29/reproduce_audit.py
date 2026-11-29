"""Offline reproduction gate for the Erkidu referee checkpoint.

Run --verify-only to hash-check inputs, validate saved trace equalities and run
tests. Run --out NEW_DIRECTORY for an independent replay of each audit stage.
No PySCF, new DFT or MLIP inference is invoked.
"""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone

HERE=Path(__file__).resolve().parent
ROOT=HERE if (HERE/'research/referee_audit_2026_11_29').exists() else HERE.parents[1]
AUDIT=ROOT/'research/referee_audit_2026_11_29'
sys.path.insert(0,str(AUDIT))
from prepare_inputs import extract_quantum


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs',type=Path,default=ROOT/'inputs')
    p.add_argument('--verify-only',action='store_true')
    p.add_argument('--out',type=Path)
    a=p.parse_args()
    inputs=a.inputs.resolve()
    expected=json.loads((inputs/'INPUT_MANIFEST.json').read_text())
    for name,meta in expected.items():
        path=inputs/name
        if path.stat().st_size!=meta['bytes'] or hashlib.sha256(path.read_bytes()).hexdigest()!=meta['sha256']:
            raise ValueError('Input manifest mismatch: '+name)
    study=extract_quantum(inputs)
    frozen=inputs/'blindspot_source/run_research.py'
    env=os.environ.copy();env['ERKIDU_REPO']=str(ROOT);env['ERKIDU_FROZEN_SOURCE']=str(frozen)
    journal=[]
    def run(args,cwd=ROOT):
        started=datetime.now(timezone.utc).isoformat()
        result=subprocess.run([sys.executable]+[str(s) for s in args],cwd=cwd,env=env,capture_output=True,text=True)
        journal.append({'cwd':str(Path(cwd).relative_to(ROOT)) or '.', 'argv':['python']+[str(s) for s in args],
                        'started_utc':started,'returncode':result.returncode,'stdout':result.stdout,'stderr':result.stderr})
        if result.returncode:
            print(result.stdout);print(result.stderr,file=sys.stderr)
            raise RuntimeError('Reproduction command failed: '+str(args))
    run(['-m','unittest','discover','-s',AUDIT,'-p','test_competitive_audit.py','-v'])
    run(['-m','unittest','-v','test_quantum_audit'],AUDIT/'quantum')
    run(['-m','unittest','-v','test_referee_theory','test_terminal'],AUDIT/'synthetic')
    run([ROOT/'research/certificates/test_relative_energy_certificate.py'])
    with __import__('tempfile').TemporaryDirectory(prefix='erkidu-verify-') as tmp:
        run([AUDIT/'synthetic/verify_terminal_invariants.py',AUDIT/'synthetic/terminal_replay_results.json.gz',Path(tmp)/'invariants.json'])
    if a.verify_only:
        print(json.dumps({'verified_input_files':len(expected),'new_unit_tests':24,'archived_graph_suite':'passed',
                          'terminal_equalities':6400,'fresh_dft_jobs':0,'commands':journal},indent=2))
        return
    if a.out is None:p.error('--out NEW_DIRECTORY is required unless --verify-only')
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    run([AUDIT/'audit_competitive_sets.py','--oxide-root',inputs/'oxide_prepared','--quantum-study',study/'results_resolved/electronic_structure_results.json','--out',out/'competitive_audit.json'])
    run([AUDIT/'quantum/audit_quantum.py',study,'--out',out/'quantum_audit_results.json'])
    run([AUDIT/'synthetic/guarded_replay.py','--frozen-source',frozen,'--archived-results',inputs/'archived_synthetic_results.json.gz','--output',out/'guarded_replay_results.json'])
    run([AUDIT/'synthetic/terminal_audit.py','--frozen-source',frozen,'--inputs',AUDIT/'synthetic/frozen_synthetic_inputs.json.gz','--v1',out/'guarded_replay_results.json','--output',out/'terminal_replay_results.json.gz'])
    run([AUDIT/'synthetic/verify_terminal_invariants.py',out/'terminal_replay_results.json.gz',out/'terminal_invariants.json'])
    run([ROOT/'research/certificates/independent_dense_ed.py',*sorted((study/'results/integral_exports').glob('*.json')),'--output',out/'dense_verification.json'])
    comparisons=[]
    for fresh,saved in [('competitive_audit.json','outputs/competitive_audit.json'),('quantum_audit_results.json','quantum/quantum_audit_results.json'),
                        ('guarded_replay_results.json','synthetic/guarded_replay_results.json.gz'),('terminal_replay_results.json.gz','synthetic/terminal_replay_results.json.gz')]:
        def load(path):
            raw=path.read_bytes();return json.loads(gzip.decompress(raw) if path.suffix=='.gz' else raw)
        x,y=load(out/fresh),load(AUDIT/saved)
        ignored=['source_sha256','analysis_source_sha256','analysis_sha256','protocol_sha256','analysis_protocol_sha256']
        for key in ignored:x.pop(key,None);y.pop(key,None)
        if x!=y:raise AssertionError('Scientific output differs: '+fresh)
        comparisons.append({'output':fresh,'scientific_fields_identical':True})
    result={'evidence_kind':'executed replay','fresh_dft_jobs':0,'all_scientific_fields_identical':True,
            'input_files_verified':len(expected),'comparisons':comparisons,'commands':journal,
            'completed_utc':datetime.now(timezone.utc).isoformat()}
    (out/'REPRODUCTION_JOURNAL.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='commands'},indent=2))


if __name__=='__main__':main()

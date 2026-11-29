"""Recover only pinned public evidence, verify hashes, and prepare audit inputs.

Needs git and access to the named public repository. Never runs chemistry,
changes a remote ref, modifies a frozen source, or regenerates a protocol.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import zipfile

REPO='https://github.com/hasan1s7/adaptive-quantum-chemistry.git'
QUANTUM='c4d7ec90c22e04b5c090dbbc3cc5dd954e966cd8'
OXIDE='16bd708bacd656ce3b04a763818db46dfddffbc5'
SYNTHETIC='ab79921423cf7cf73455b0f240bac69c14c3d097'
QUANTUM_ARCHIVE_SHA='3b885c39e2c14e75f9af75d440c84d589e2d40dc84dd3cbc0420a8fa3db73beb'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def extract_quantum(inputs):
    archive=inputs/'original_quantum_reproducibility.zip'
    if sha(archive)!=QUANTUM_ARCHIVE_SHA: raise ValueError('Original quantum archive hash mismatch')
    dest=inputs/'quantum_archive'
    if not dest.exists():
        with zipfile.ZipFile(archive) as z:
            for member in z.infolist():
                path=Path(member.filename)
                if path.is_absolute() or '..' in path.parts:raise ValueError('Unsafe archive member')
            z.extractall(dest)
    return dest/'research/electronic_structure'


def recover(inputs,git_dir=None):
    inputs.mkdir(parents=True,exist_ok=True)
    if any(inputs.iterdir()):raise FileExistsError('Use an empty inputs directory; existing evidence is not overwritten')
    with tempfile.TemporaryDirectory(prefix='erkidu-evidence-') as temporary:
        repo=Path(git_dir).resolve() if git_dir else Path(temporary)
        if not git_dir:
            subprocess.run(['git','init',str(repo)],check=True,capture_output=True)
            subprocess.run(['git','-C',str(repo),'remote','add','origin',REPO],check=True)
            for commit in [QUANTUM,OXIDE,SYNTHETIC]:
                subprocess.run(['git','-C',str(repo),'fetch','--depth','1','--filter=blob:none','origin',commit],check=True)
        def get(commit,path):return subprocess.check_output(['git','-C',str(repo),'show',f'{commit}:{path}'])
        for name in ['pools.json','references_private.json','split_assignments.json','preregistered_protocol.json','preparation_seal.json']:
            p=inputs/'oxide_prepared'/name;p.parent.mkdir(exist_ok=True);p.write_bytes(get(OXIDE,'results/decision_engine/oxide_prepared/'+name))
        for name in ['run_research.py','test_research.py','protocol.json']:
            p=inputs/'blindspot_source'/name;p.parent.mkdir(exist_ok=True);p.write_bytes(get(SYNTHETIC,'research/blindspot_lab/'+name))
        manifest=json.loads(get(QUANTUM,'blindspot/download-manifest.8bea576e838d5a3a.json'))
        asset=manifest['assets']['reproduction'];parts=[]
        for part in asset['parts']:
            content=get(QUANTUM,'blindspot/'+part['path'].split('?')[0])
            if len(content)!=part['bytes'] or hashlib.sha256(content).hexdigest()!=part['sha256']:
                raise ValueError('Historical archive part mismatch')
            parts.append(content)
        content=b''.join(parts)
        if hashlib.sha256(content).hexdigest()!=asset['sha256'] or len(content)!=asset['bytes']:
            raise ValueError('Historical archive mismatch')
        (inputs/'original_quantum_reproducibility.zip').write_bytes(content)
        (inputs/'archived_synthetic_results.json.gz').write_bytes(get(QUANTUM,'blindspot/research-results.json.gz'))
    manifest={str(p.relative_to(inputs)):{'sha256':sha(p),'bytes':p.stat().st_size}
              for p in sorted(inputs.rglob('*')) if p.is_file()}
    (inputs/'INPUT_MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'files':len(manifest),'pinned_sources':[QUANTUM,OXIDE,SYNTHETIC],'fresh_dft_jobs':0}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=Path('inputs'))
    p.add_argument('--git-dir',type=Path)
    args=p.parse_args();recover(args.out,args.git_dir)

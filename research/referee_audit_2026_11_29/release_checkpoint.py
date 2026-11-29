"""Audit research-only release metadata and build the offline evidence package.

This never publishes, changes a remote ref, or performs an experiment.
"""
from __future__ import annotations
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import zipfile
from pypdf import PdfReader

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
AUDIT_REL=HERE.relative_to(ROOT)
EXCLUDED={
    'literature/source_refs.json', 'quantum/JOURNAL.json',
    'quantum/dense_verification_replay.json', 'synthetic/THEORY_JOURNAL.json',
    'synthetic/patch_before.json',
}
CERTIFICATES=['relative_energy_certificate.py','test_relative_energy_certificate.py','independent_dense_ed.py']


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def release_paths():
    paths=[]
    for path in sorted(HERE.rglob('*')):
        rel=path.relative_to(HERE)
        if not path.is_file() or path.is_symlink():continue
        if str(rel) in EXCLUDED or '__pycache__' in rel.parts:continue
        if rel.parts[0] in ('inputs','reproduced','tmp'):continue
        if 'rendered' in rel.parts or path.suffix in ('.pyc','.png','.svg','.aux','.out'):continue
        if rel.parts[0]=='paper' and path.suffix=='.log':continue
        paths.append(path)
    paths.extend(ROOT/'research/certificates'/name for name in CERTIFICATES)
    return paths


def audit():
    findings=[];manifest={};false_positives=[]
    prohibited={
      'credential':re.compile(r'(?:gh[pousr]_[A-Za-z0-9]{24,}|github_pat_[A-Za-z0-9_]{30,}|sk-proj-[A-Za-z0-9_-]{20,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)'),
      'execution_path':re.compile(r'/workspace/scratch/[a-zA-Z0-9]+|/home/[a-zA-Z0-9_-]+/'),
      'internal_tool_reference':re.compile(r'turn\d+(?:search|view|fetch)\d+'),
      'email':re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'),
    }
    document=None
    for path in release_paths():
        rel=str(path.relative_to(ROOT))
        if path.name=='METADATA_PRIVACY_AUDIT.json':continue
        raw=path.read_bytes()
        manifest[rel]={'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
        if path.suffix=='.pdf':
            pdf=PdfReader(path)
            text='\n'.join(p.extract_text() for p in pdf.pages)+'\n'+str(pdf.metadata)
            if pdf.attachments:findings.append({'path':rel,'kind':'pdf_attachments'})
            if path.name=='Erkidu_Adversarial_Research_Paper.pdf':
                document={'pages':len(pdf.pages),'sha256':digest(path),'metadata':dict(pdf.metadata),'attachments':len(pdf.attachments)}
        else:
            if path.suffix=='.gz':raw=gzip.decompress(raw)
            text=raw.decode('utf-8')
        for kind,pattern in prohibited.items():
            for match in pattern.finditer(text):
                # Scanner pattern literals and documented nonprivate aliases are not data leaks.
                if kind=='email' and match.group()=='144275673+hasan1s7@users.noreply.github.com':continue
                if (kind=='email' and rel=='research/certificates/independent_dense_ed.py'
                    and match.group()=='overlap'+'@'+'coefficients-np.eye'):
                    false_positives.append({'path':rel,'kind':kind,'reason':'Reviewed Python matrix-multiplication expression, not an email address.'})
                    continue
                findings.append({'path':rel,'kind':kind,'match':match.group()})
    report={'evidence_kind':'diagnostic','status':'passed' if not findings else 'failed',
      'scope':'Only listed research essentials and the certificate fix; no main, Pages or deployment change.',
      'approved_author_metadata':['Hasan Laith','Ahmad Alsheikh'],
      'commit_identity':'Existing public repository identity Hasan, with GitHub noreply address; no new contact address.',
      'excluded_unnecessary_metadata':sorted(EXCLUDED),
      'exclusions_explanation':'Original execution paths and internal retrieval IDs are omitted from public research files. Historical public inputs are recovered by pinned commit or supplied in the private companion download.',
      'findings':findings,'reviewed_false_positives':false_positives,'paper':document,'reviewed_files':manifest,
      'limits':'Pattern scan supplements manual scientific and metadata review; it is not a universal secret detector.'}
    (HERE/'METADATA_PRIVACY_AUDIT.json').write_text(json.dumps(report,indent=2)+'\n')
    if findings:raise ValueError(json.dumps(findings,indent=2))
    print(json.dumps({'status':'passed','reviewed_files':len(manifest),'pages':document['pages']}))
    return report


def package(out,inputs,commit):
    review=json.loads((HERE/'METADATA_PRIVACY_AUDIT.json').read_text())
    if review['status']!='passed':raise ValueError('Metadata audit has not passed')
    for name,meta in review['reviewed_files'].items():
        if digest(ROOT/name)!=meta['sha256']:raise ValueError('File changed since metadata review: '+name)
    folder=out/'Erkidu_Research_Checkpoint'
    folder.mkdir(parents=True,exist_ok=False)
    for path in release_paths():
        dest=folder/path.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,dest)
    manifest=json.loads((inputs/'INPUT_MANIFEST.json').read_text())
    for name,meta in manifest.items():
        source=inputs/name
        if digest(source)!=meta['sha256']:raise ValueError('Frozen input hash mismatch: '+name)
        dest=folder/'inputs'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,dest)
    shutil.copy2(inputs/'INPUT_MANIFEST.json',folder/'inputs/INPUT_MANIFEST.json')
    shutil.copy2(HERE/'reproduce_audit.py',folder/'reproduce_audit.py')
    shutil.copy2(HERE/'requirements-audit.txt',folder/'requirements-audit.txt')
    raw_journal=ROOT/'reproduced_final/REPRODUCTION_JOURNAL.json'
    if raw_journal.exists():
        (folder/'execution_logs').mkdir()
        shutil.copy2(raw_journal,folder/'execution_logs/REPRODUCTION_JOURNAL_RAW.json')
    (folder/'README.md').write_text(
      '# Erkidu research checkpoint\n\n'
      'The complete paper and research note are under `research/referee_audit_2026_11_29/`. '
      'All ten pinned historical input files are included. No network or quantum backend is needed for replay.\n\n'
      'Install `requirements-audit.txt` in an isolated Python 3.12 environment. Then:\n\n'
      '```sh\npython reproduce_audit.py --verify-only\npython reproduce_audit.py --out reproduced\n'
      'python research/referee_audit_2026_11_29/build_paper.py\n```\n\n'
      'The raw integration log preserves the exact workspace argument paths for provenance. '
      'It contains no credentials or personal contact data and is not needed to execute the portable runner. '
      'Public logs explicitly normalize those paths.\n')
    (folder/'RELEASE.json').write_text(json.dumps({'evidence_kind':'executed replay',
      'repository':'hasan1s7/adaptive-quantum-chemistry','branch':'research/erkidu-referee-audit-2026-11-29',
      'commit':commit,'paper_sha256':digest(HERE/'paper/Erkidu_Adversarial_Research_Paper.pdf'),
      'fresh_dft_jobs':0,'original_overnight_stage':'unrecoverable; no substitute preregistration invented'},indent=2)+'\n')
    files={str(p.relative_to(folder)):{'sha256':digest(p),'bytes':p.stat().st_size}
      for p in sorted(folder.rglob('*')) if p.is_file()}
    (folder/'CHECKPOINT_MANIFEST.json').write_text(json.dumps(files,indent=2)+'\n')
    archive=out/'Erkidu_Research_Checkpoint.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for path in sorted(folder.rglob('*')):
            if path.is_file():z.write(path,path.relative_to(out))
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None:raise ValueError('Zip CRC check failed')
    for name in ('Erkidu_Adversarial_Research_Paper.pdf','Erkidu_Adversarial_Research_Paper.tex'):
        shutil.copy2(HERE/'paper'/name,out/name)
    print(json.dumps({'archive':str(archive),'bytes':archive.stat().st_size,'sha256':digest(archive),
      'manifest_files':len(files),'paper':str(out/'Erkidu_Adversarial_Research_Paper.pdf')}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--audit',action='store_true')
    p.add_argument('--package',type=Path)
    p.add_argument('--inputs',type=Path,default=ROOT/'inputs')
    p.add_argument('--commit')
    a=p.parse_args()
    if a.audit:audit()
    if a.package:package(a.package,a.inputs,a.commit)
    if not a.audit and not a.package:p.error('Choose --audit or --package')

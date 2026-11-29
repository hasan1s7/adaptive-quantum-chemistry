#!/usr/bin/env python3
"""Build the public evidence bundle and integrity-checked research downloads.

The calculations and analysis must already be complete. This script does not
execute chemistry, change frozen records, or turn observed differences into
uncertainty bounds.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PUBLIC = ROOT / ('dist' if (ROOT / 'dist').exists() else 'blindspot')
OUT = ROOT / 'output/release'
BASIS = ROOT / 'research/basis_stress_2026_11_29'
CERT = ROOT / 'research/hamiltonian_certificates_2026_11_29'
AUDIT = ROOT / 'research/referee_audit_2026_11_29'
GITHUB = 'https://github.com/hasan1s7/adaptive-quantum-chemistry/'
PART_BYTES = 131072


def read(path):
    return json.loads(path.read_text())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, obj, compact=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, allow_nan=False,
                               indent=None if compact else 2,
                               separators=(',', ':') if compact else None)+'\n')


def href(path):
    return GITHUB+'blob/main/'+path


def make_bundle():
    b = read(BASIS/'analysis.json')
    c = read(CERT/'results/dashboard_bundle.json')
    integer = read(CERT/'results_integer_congruence/summary.json')
    fast = next(p for p in integer['policies'] if p['mode']=='paired_incumbent')
    curves = {(p['basis'], p['reference_method']):p for p in b['curves']}
    st, dz, tz = [curves[k] for k in [('sto-3g','FCI'),('cc-pvdz','CCSD(T)'),('cc-pvtz','CCSD(T)')]]
    p0 = lambda curve: next(p for p in curve['points'] if p['angle_deg']==0)
    minimum = lambda curve: ', '.join(f'{v:g}°' for v in curve['summary']['sampled_minimum_angles_deg'])
    for p in c['policies']:
        for row in p['rows']:
            row['source_href']='download.html?asset=certificate-records'
    for row in c['rows']:
        row['source_href']='download.html?asset=certificate-records'
    for p in c['integer_amendment']['policies']:
        for row in p['rows']:
            row['source_href']='download.html?asset=integer-records'
    c.update({
        'source_base_href': GITHUB+'blob/main/research/hamiltonian_certificates_2026_11_29/',
        'source_href': 'download.html?asset=certificate-records',
        'notes': [
            'The stored symmetric binary64 matrices are the exact mathematical objects being certified. Integral, orbital-transformation, matrix-assembly and basis errors are not enclosed.',
            'Only the original paired-incumbent 1 mHa certificate decisions preceded the new FCI audit. Secondary analyses and the integer-congruence amendment are development work on exposed inputs.',
            'All ten FCI energies were eventually computed for audit. Six exclusions mean six references are unnecessary in the proposed screened workflow; they do not mean those audit calculations were never run.'
        ]
    })
    terminal = read(AUDIT/'synthetic/terminal_summary.json')
    cost_rows=[]
    for scenario in terminal['scenarios']:
        for row in scenario['rows']:
            cost_rows.append({
                'id':f"{scenario['scenario']}:{row['policy']}:{row['budget']}",
                'group':f"Earlier synthetic audit: {scenario['scenario'].replace('_',' ')}",
                'label':f"{row['policy'].replace('_',' ')} · acquisition budget {row['budget']}",
                'evidence':'Executed replay of frozen synthetic inputs',
                'policy':row['policy'], 'budget':row['budget'],
                'total_cost':row['mean_terminal_total_unique_work'],
                'baseline_cost':16, 'unit':'mean unique lookups per pool',
                'success':row['terminal_full_retention_count'], 'total':row['pools'],
                'outcome':f"Complete competitive set retained in {row['terminal_full_retention_count']} of {row['pools']} pools",
                'scope':'Includes initial queries, verification of the proposed retained set, and triggered full fallback. Synthetic lookup counts are not physical seconds or new DFT jobs.',
                'source_href':href('research/referee_audit_2026_11_29/synthetic/terminal_summary.json')
            })
    bundle={
        'schema_version':1,'updated':'2026-11-29',
        'lead':{
            'heading':'Basis sensitivity, exact exclusions, and their measured cost',
            'summary':f"The peroxide sampled minimum changes from {minimum(st)} in STO-3G FCI to {minimum(dz)} in cc-pVDZ and {minimum(tz)} in cc-pVTZ CCSD(T). On a separate H₄ scan, exact matrix proofs exclude six of ten candidates, but the faster certificate workflow still costs {fast['accounting']['pipeline_to_full_fci_ratio']:.2f} times full reference evaluation in the recorded component comparison.",
            'findings':[
                {'title':'The earlier result changes under a stronger basis',
                 'text':f"At the original 0°−90° contrast, the distance from the three-functional envelope falls from {p0(st)['envelope_miss_kcal_mol']:.4f} kcal/mol in STO-3G to {p0(dz)['envelope_miss_kcal_mol']:.4f} in cc-pVDZ and {p0(tz)['envelope_miss_kcal_mol']:.4f} in cc-pVTZ. This high-energy discrepancy is distinct from near-minimum retention.",
                 'source_href':'#molecular'},
                {'title':'A saved proof supports each exclusion',
                 'text':'A variational singlet incumbent and exact positive-definiteness checks retain widths 0.8, 0.9, 1.8 and 2.0 Å. The initial HF incumbent is 0.8 Å; the later FCI audit finds its minimum at 2.0 Å. The proof concerns only the stored finite matrices.',
                 'source_href':'#certificates'},
                {'title':'Faster proof construction still does not save total work',
                 'text':f"The exact-integer amendment reproduces all six exclusions. Its observed policy plus verification takes {fast['timings']['measured_policy_seconds']:.3f} s; the composed workflow is {fast['accounting']['composed_pipeline_seconds']:.3f} s against {fast['accounting']['composed_full_fci_seconds']:.3f} s for all references. These are recorded component sums, not repeated performance trials.",
                 'source_href':'#costs'}
            ]
        },
        'basis':{
            'anchor_deg':b['anchor_angle_deg'], 'hartree_to_kcal_mol':b['hartree_to_kcal_mol'],
            'records':b['records'], 'policies':b['policies'],
            'source_href':'download.html?asset=basis-analysis',
            'notes':b['limitations']+[
                'Geometry identifiers retain an original sto3g provenance token. The basis and case_id fields identify the actual calculation.',
                'The original envelope miss decreases from STO-3G to the larger bases, but the cc-pVDZ to cc-pVTZ trend is not monotonic. These calculations do not establish complete-basis convergence.',
                'The basis study uses nonvariational CCSD(T) comparators. These energies are not variational incumbents for the separate exact-matrix proof.',
                'The 0.1, 0.5 and 1.0 kcal/mol tolerances were all declared. Changing a display does not fit or retrain a screening rule.'
            ]
        },
        'certificates':c,
        'costs':{'rows':cost_rows,'notes':[
            'Physical computation times and synthetic lookup counts are different units and are never combined.',
            'Functional times in the new molecular study include the recorded initial-guess, retry and orbital-stability work. They are diagnostic-inclusive workflows, not isolated DFT energy-kernel benchmarks.',
            'Peroxide policy times are measured component-cost replays. Whole-case totals also include molecular construction, record I/O and small post-CC diagnostic overhead not assigned separately to policies; this is not a timed end-to-end adaptive run.',
            'Exact proof verification and ordinary numerical reference energies provide different numerical assurance. The cost comparison is implementation evidence, not a matched-assurance complexity theorem.'
        ]},
        'provenance':{
            'protocol_href':href('research/basis_stress_2026_11_29/protocol.json'),
            'records_href':'download.html?asset=reproduction',
            'code_href':GITHUB+'tree/main/research/decision_study_2026_11_29',
            'links':[
                {'label':'Exact-matrix protocol','href':href('research/hamiltonian_certificates_2026_11_29/protocol.json')},
                {'label':'Integer amendment','href':href('research/hamiltonian_certificates_2026_11_29/integer_amendment_protocol.json')},
                {'label':'Earlier adversarial paper','href':href('research/referee_audit_2026_11_29/paper/Erkidu_Adversarial_Research_Paper.pdf')},
                {'label':'Historical quantum paper','href':'download.html?asset=paper-original'}
            ],
            'limitations':[
                'These are development studies on one exposed peroxide scan and ten exposed H₄ geometries. They are not an independent chemical-family test.',
                'Peroxide coordinates are fixed. There are no optimized stationary points, nuclear-force arrays, free energies, or experimental comparisons in these new studies.',
                'No complete-basis or physical energy enclosure is supplied. A successful finite-matrix certificate cannot be transported to a different Hamiltonian without further bounds.',
                'The calculations were locally precommitted by hashes, not externally preregistered. The integer implementation was explicitly developed after the original proof-cost result.',
                'No end-to-end acceleration has been measured. Some declared simple policies reduce component-cost replay at particular tolerances, but those outcomes do not establish complete retention at other tolerances or on independent chemistry.'
            ],
            'basis_protocol_sha256':b['protocol_sha256'],
            'basis_analysis_sha256':sha((BASIS/'analysis.json').read_bytes()),
            'certificate_summary_sha256':sha((CERT/'results/summary.json').read_bytes()),
            'integer_summary_sha256':sha((CERT/'results_integer_congruence/summary.json').read_bytes())
        }
    }
    write_json(PUBLIC/'decision-study-data.json',bundle,compact=True)
    shutil.copyfile(BASIS/'energies.csv',PUBLIC/'basis-energies.csv')
    return bundle


def add_download(manifest,key,path,title,mime):
    data=path.read_bytes(); digest=sha(data)
    record={'filename':path.name,'title':title,'mime':mime,'bytes':len(data),'sha256':digest,'parts':[]}
    for i,offset in enumerate(range(0,len(data),PART_BYTES)):
        part=data[offset:offset+PART_BYTES]
        partpath=Path('download-parts')/f'{key}-{digest[:12]}-{i:03}.bin'
        (PUBLIC/partpath).parent.mkdir(parents=True,exist_ok=True)
        (PUBLIC/partpath).write_bytes(part)
        record['parts'].append({'path':partpath.as_posix(),'bytes':len(part),'sha256':sha(part)})
    manifest['assets'][key]=record


def package_source():
    OUT.mkdir(parents=True,exist_ok=True)
    files=[]
    source_roots=[ROOT/'research',ROOT/'scripts',ROOT/'qa']
    for source in source_roots:
        for p in source.rglob('*'):
            if not p.is_file() or any(x in p.parts for x in ('__pycache__','.git','node_modules')):continue
            if p.suffix=='.pyc' or p.name in ('release_manifest.json',):continue
            files.append(p)
    for p in PUBLIC.rglob('*'):
        if not p.is_file() or 'download-parts' in p.parts or p.suffix in ('.zip','.pdf'):continue
        files.append(p)
    if (ROOT/'package.json').exists():files.append(ROOT/'package.json')
    paper=ROOT/'output/pdf/Erkidu-Decision-Evidence.pdf'
    files.append(paper)
    files=sorted(set(files))
    entries=[{'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in files]
    manifest={'title':'Erkidu decision evidence source package','date':'2026-11-29',
              'scope':'Executed source and records. Runtime dependencies are pinned; no environment, credentials or virtual environment is included.',
              'files':entries}
    write_json(OUT/'source-manifest.json',manifest)
    target=OUT/'Erkidu-Decision-Evidence-Source.zip'
    with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        def put(name,data):
            info=zipfile.ZipInfo(name,date_time=(2026,11,29,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16
            z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
        for p in files:put(p.relative_to(ROOT).as_posix(),p.read_bytes())
        put('SOURCE_MANIFEST.json',(OUT/'source-manifest.json').read_bytes())
    with zipfile.ZipFile(target) as z:
        for item in entries:
            assert sha(z.read(item['path']))==item['sha256'],item['path']
    return target,manifest


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--bundle-only',action='store_true');args=parser.parse_args()
    bundle=make_bundle()
    if args.bundle_only:
        print(json.dumps({'bundle_bytes':(PUBLIC/'decision-study-data.json').stat().st_size,'records':len(bundle['basis']['records']),'policies':len(bundle['basis']['policies'])}));return
    source,source_manifest=package_source()
    manifest=read(PUBLIC/'download-manifest.json')
    if 'paper-original' not in manifest['assets']:manifest['assets']['paper-original']=manifest['assets']['paper']
    if 'reproduction-original' not in manifest['assets']:manifest['assets']['reproduction-original']=manifest['assets']['reproduction']
    assets=[
        ('paper',ROOT/'output/pdf/Erkidu-Decision-Evidence.pdf','Exact exclusion and basis sensitivity — research report','application/pdf'),
        ('reproduction',source,'Complete executed research source and records','application/zip'),
        ('page-data',PUBLIC/'decision-study-data.json','Machine-readable research workbench data','application/json'),
        ('basis-analysis',BASIS/'analysis.json','Complete peroxide basis and screening analysis','application/json'),
        ('certificate-records',CERT/'results/study_results.json','Original exact Hamiltonian proof records','application/json'),
        ('integer-records',CERT/'results_integer_congruence/study_results.json','Exact integer-congruence proof records','application/json')]
    for key,path,title,mime in assets:add_download(manifest,key,path,title,mime)
    write_json(PUBLIC/'download-manifest.json',manifest)
    # Immutable parts are retained for earlier cached download manifests.
    # Never delete a previously published part merely because the stable
    # manifest now describes a newer source package.
    checks=[]
    for key,asset in manifest['assets'].items():
        joined=b''.join((PUBLIC/part['path']).read_bytes() for part in asset['parts'])
        assert len(joined)==asset['bytes'] and sha(joined)==asset['sha256'],key
        checks.append({'asset':key,'bytes':len(joined),'sha256':sha(joined),'verified':True})
    release={'date':'2026-11-29','source_file_count':len(source_manifest['files']),
             'source_zip':str(source.relative_to(ROOT)),'source_zip_sha256':sha(source.read_bytes()),
             'downloads':checks,'canonical_page_data_sha256':sha((PUBLIC/'decision-study-data.json').read_bytes())}
    write_json(HERE/'release_manifest.json',release)
    print(json.dumps(release,indent=2))


if __name__=='__main__':main()

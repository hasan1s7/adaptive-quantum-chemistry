#!/usr/bin/env python3
"""Restore omitted large research records from the verified release package.

Only missing files under research/ are written. Existing files are never
overwritten. A local ZIP can be supplied. While public archive release is pending, the
network path stops after its manifest and requires the local --zip option.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import urllib.request
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
PAGE='https://hasan1s7.github.io/adaptive-quantum-chemistry/blindspot/'


def digest(data):return hashlib.sha256(data).hexdigest()


def get(relative):
    name=PurePosixPath(relative)
    if name.is_absolute() or '..' in name.parts or ':' in relative:raise ValueError('Invalid relative download path')
    with urllib.request.urlopen(PAGE+relative,timeout=60) as response:
        data=response.read(100_000_001)
    if len(data)>100_000_000:raise ValueError('Unexpected download size')
    return data


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--zip',type=Path);args=parser.parse_args()
    release=json.loads((HERE/'release_manifest.json').read_text())
    if args.zip:
        data=args.zip.read_bytes()
    else:
        manifest=json.loads(get('download-manifest.json'))
        asset=manifest['assets']['reproduction']
        if asset.get('status')=='pending_publication':
            raise SystemExit('Source archive awaits public release; supply this release ZIP with --zip.')
        if asset['sha256']!=release['source_zip_sha256']:
            raise ValueError('Hosted release changed. Supply this revision’s ZIP with --zip.')
        parts=[]
        for part in asset['parts']:
            block=get(part['path'])
            if len(block)!=part['bytes'] or digest(block)!=part['sha256']:raise ValueError('Part failed integrity check')
            parts.append(block)
        data=b''.join(parts)
        if len(data)!=asset['bytes']:raise ValueError('Archive size mismatch')
    if digest(data)!=release['source_zip_sha256']:raise ValueError('Archive digest does not match this source release')
    restored=[];verified=[];existing_different=[]
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        manifest=json.loads(z.read('SOURCE_MANIFEST.json'))
        for item in manifest['files']:
            path=PurePosixPath(item['path'])
            if path.is_absolute() or '..' in path.parts:raise ValueError('Invalid archive path')
            if not path.parts or path.parts[0]!='research':continue
            contents=z.read(item['path'])
            if len(contents)!=item['bytes'] or digest(contents)!=item['sha256']:raise ValueError('Source hash mismatch')
            destination=ROOT/Path(*path.parts)
            if destination.exists():
                (verified if digest(destination.read_bytes())==item['sha256'] else existing_different).append(item['path'])
                continue
            destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(contents);restored.append(item['path'])
    print(json.dumps({'restored_missing_files':restored,'existing_matching_files':len(verified),
                     'existing_different_files_preserved':existing_different},indent=2))


if __name__=='__main__':main()

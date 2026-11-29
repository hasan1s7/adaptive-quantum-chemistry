import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('../',import.meta.url));
const dist=fs.existsSync(path.join(root,'dist/index.html'))?path.join(root,'dist'):path.join(root,'blindspot');
const assets=JSON.parse(fs.readFileSync(path.join(dist,'asset-manifest.json')));
const manifest=JSON.parse(fs.readFileSync(path.join(dist,assets.assets['download-manifest.json'].file)));
const source=fs.readFileSync(path.join(dist,assets.assets['download.js'].file),'utf8');
const html=fs.readFileSync(path.join(dist,'download.html'),'utf8');
const sha=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const checks=[];
async function check(name,fn){try{const details=await fn();checks.push({name,passed:true,...details});}catch(error){checks.push({name,passed:false,error:error.message});}}
async function boot(key){
  const elements=new Map(),calls=[],blobs=[];let digests=0;
  for(const match of html.matchAll(/<([a-z][a-z0-9]*)\b[^>]*\bid="([^"]+)"[^>]*>/g)){
    const attrs={};for(const a of match[0].matchAll(/([\w-]+)="([^"]*)"/g))attrs[a[1]]=a[2];
    elements.set(match[2],{textContent:'',href:attrs.href||'',hidden:/\bhidden\b/.test(match[0]),attrs,addEventListener(){},classList:{add(){}},removeAttribute(name){delete this.attrs[name];delete this[name];}});
  }
  const get=id=>{assert.ok(elements.has(id),`Missing DOM element ${id}`);return elements.get(id);};
  const fetcher=async request=>{
    calls.push(request);const file=request.split('?')[0];assert.ok(!file.includes('reproduction-f7ce25f89423-'),'Pending archive transport requested.');
    const bytes=fs.readFileSync(path.join(dist,file));
    return {ok:true,status:200,json:async()=>JSON.parse(bytes),arrayBuffer:async()=>bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.length)};
  };
  vm.runInNewContext(source,{document:{getElementById:get},location:{search:'?asset='+key,reload(){}},URLSearchParams,Uint8Array,Blob,
    fetch:fetcher,crypto:{subtle:{digest(...args){digests++;return crypto.webcrypto.subtle.digest(...args);}}},
    URL:{createObjectURL(blob){blobs.push(blob);return 'blob:verified-test';},revokeObjectURL(){}},window:{addEventListener(){}}});
  const end=Date.now()+10000;
  while(!get('download-status').textContent.startsWith('Ready.')&&get('download-alternatives').hidden&&get('download-retry').hidden){
    if(Date.now()>end)throw new Error('Download preparation did not finish.');
    await new Promise(resolve=>setImmediate(resolve));
  }
  return {get,calls,blobs,digests};
}
for(const [key,asset] of Object.entries(manifest.assets).filter(([key])=>key!=='reproduction'))await check(`Available download: ${key}`,async()=>{
  const run=await boot(key);assert.equal(run.get('download-status').textContent,'Ready. File integrity verified.');
  assert.equal(run.blobs.length,1);assert.equal(run.get('download-file').download,asset.filename);
  const bytes=Buffer.from(await run.blobs[0].arrayBuffer());assert.equal(bytes.length,asset.bytes);assert.equal(sha(bytes),asset.sha256);
  assert.equal(run.calls.length,asset.parts.length+1);
  assert.equal(run.get('download-methods').href,['paper-original','reproduction-original'].includes(key)?'relative-energy-reliability.html':'decision-evidence.html');
  return {bytes:bytes.length,sha256:asset.sha256,requests:run.calls.length};
});
await check('Pending source archive makes no part request, digest, or download',async()=>{
  const run=await boot('reproduction');assert.equal(run.calls.length,1);assert.equal(run.digests,0);assert.equal(run.blobs.length,0);
  assert.equal(run.get('download-title').textContent,'Source archive awaiting public release');
  assert.equal(run.get('download-file').hidden,true);assert.equal(run.get('download-retry').hidden,true);assert.equal(run.get('download-alternatives').hidden,false);
  assert.ok(!run.get('download-file').href);
  return {requests:run.calls,digest_calls:0,download_blobs:0};
});
await check('Pending-page alternatives resolve to available records, existing pages, or published source',()=>{
  const alternatives=html.match(/<div id="download-alternatives"[^>]*>([\s\S]*?)<\/div>/)?.[1];assert.ok(alternatives);
  const links=[...alternatives.matchAll(/href="([^"]+)"/g)].map(m=>m[1]);assert.ok(links.length>0);
  for(const href of links){
    const url=new URL(href,'https://example.test/');
    if(url.host==='github.com'){assert.equal(url.pathname,'/hasan1s7/adaptive-quantum-chemistry');continue;}
    assert.equal(url.host,'example.test');assert.ok(fs.existsSync(path.join(dist,url.pathname.slice(1))));
    if(url.pathname.endsWith('download.html')){const a=manifest.assets[url.searchParams.get('asset')];assert.ok(a&&a.status!=='pending_publication'&&a.parts.length>0);}
  }
  return {links:links.length};
});
await check('Restore helper stops after the pending manifest, without another fetch',()=>{
  const code=`import importlib.util,json,sys\nfrom pathlib import Path\np=Path(sys.argv[1]);mfile=Path(sys.argv[2])\nspec=importlib.util.spec_from_file_location('pending_restore',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)\ncalls=[]\ndef get(relative):\n calls.append(relative)\n assert relative=='download-manifest.json',relative\n return mfile.read_bytes()\nm.get=get\nsys.argv=[str(p)]\ntry:m.main();raise AssertionError('Restore did not stop')\nexcept SystemExit as error:assert str(error)=='Source archive awaits public release; supply this release ZIP with --zip.',str(error)\nassert calls==['download-manifest.json'],calls\nprint(json.dumps({'requests':calls,'message':'Source archive awaits public release; supply this release ZIP with --zip.'}))\n`;
  return JSON.parse(execFileSync('python',['-c',code,path.join(root,'research/decision_study_2026_11_29/restore_records.py'),path.join(dist,'download-manifest.json')],{encoding:'utf8'}));
});
const report={kind:'Internal public-variant download behavior QA; no network requests or chemistry calculations; not browser/visual validation or external peer review.',
  script_sha256:sha(Buffer.from(source)),manifest_sha256:sha(fs.readFileSync(path.join(dist,assets.assets['download-manifest.json'].file))),
  passed:checks.filter(c=>c.passed).length,total:checks.length,status:checks.every(c=>c.passed)?'passed':'failed',checks};
fs.writeFileSync(new URL('./public_download_behavior_results.json',import.meta.url),JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify(report,null,2));if(report.status!=='passed')process.exitCode=1;

import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';

const root=fileURLToPath(new URL('../',import.meta.url));
const preferred=path.join(root,'dist');
const dist=fs.existsSync(path.join(preferred,'index.html'))?preferred:path.join(root,'blindspot');
const read=name=>fs.readFileSync(path.join(dist,name));
const sha=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const escape=value=>value.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
const result={kind:'Internal public-release asset integrity QA with one explicitly pending source archive; not external peer review or browser/visual validation.',reproduction_command:'node qa/verify_asset_references.mjs',checks:[]};
const passed=name=>result.checks.push({name,passed:true});

try{
  const manifest=JSON.parse(read('asset-manifest.json')),assets=manifest.assets;
  const required=['app.js','styles.css','research-loader.js','download-manifest.json','download.js','decision-study.js','decision-study.css','decision-study-data.manifest.json'];
  for(const source of required)assert.ok(assets[source],`Missing required asset ${source}`);
  for(const [source,entry] of Object.entries(assets)){
    assert.equal(sha(read(source)),entry.source_sha256,`${source}: authored source changed`);
    assert.equal(sha(read(entry.file)),entry.sha256,`${entry.file}: content mismatch`);
    assert.equal(read(entry.file).length,entry.bytes);
    assert.ok(entry.file.includes('.'+entry.sha256.slice(0,16)+'.'));
  }
  passed('Every authored and immutable asset has matching source, content, size, and filename hashes');
  const downloadKeys=new Set();
  for(const [page,entry] of Object.entries(manifest.pages)){
    const html=read(page).toString('utf8');assert.equal(sha(Buffer.from(html)),entry.sha256,`${page}: page hash mismatch`);
    for(const source of Object.keys(assets))assert.ok(!new RegExp(`\\b(?:src|href)=["'](?:\\./)?${escape(source)}(?:\\?[^"']*)?["']`).test(html),`${page}: unversioned ${source}`);
    for(const tag of html.match(/<a\b[^>]*>/gi)||[]){
      const match=tag.match(/\bhref=["']((?:\.\/)?download\.html\?[^"']*)["']/);
      if(match){
        assert.ok(!/\sdownload(?:\s|=|>)/i.test(tag),`${page}: reconstruction page must open normally`);
        const key=new URL(match[1].replaceAll('&amp;','&'),'https://example.test/').searchParams.get('asset');
        if(key)downloadKeys.add(key);
      }
    }
  }
  const main=read('index.html').toString(),historical=read('workbench-v5.html').toString(),download=read('download.html').toString();
  assert.ok(main.includes(`src="${assets['decision-study.js'].file}"`));
  assert.ok(main.includes(`href="${assets['decision-study.css'].file}"`));
  assert.ok(historical.includes(`src="${assets['research-loader.js'].file}"`));
  assert.ok(historical.includes(`href="${assets['styles.css'].file}"`));
  assert.ok(historical.includes('asset=paper-original'));assert.ok(historical.includes('asset=reproduction-original'));
  assert.ok(download.includes(`src="${assets['download.js'].file}"`));
  assert.ok(download.includes(`href="${assets['styles.css'].file}"`));
  assert.ok(read(assets['research-loader.js'].file).toString().includes(`script.src = '${assets['app.js'].file}';`));
  assert.ok(read(assets['download.js'].file).toString().includes(`fetch('${assets['download-manifest.json'].file}')`));
  passed('Current page, historical workbench, and download page reference their versioned scripts and styles');
  const dataParts=[];
  for(const [source,entry] of Object.entries(manifest.archives)){
    assert.equal(sha(read(source)),entry.sha256,`${source}: archive source mismatch`);
    if(source==='decision-study-data.json'){
      const descriptor=JSON.parse(read(entry.request));
      assert.equal(entry.request,assets['decision-study-data.manifest.json'].file);
      assert.equal(descriptor.format,'erkidu-scientific-records-chunks');
      assert.equal(descriptor.filename,source);assert.equal(descriptor.bytes,read(source).length);assert.equal(descriptor.sha256,entry.sha256);
      assert.deepEqual(descriptor.parts,entry.parts);
      assert.ok(descriptor.parts.length>0);
      const parts=descriptor.parts.map(part=>{
        assert.match(part.path,/^decision-study-data\.part-\d{3,}\.[a-f0-9]{16}\.bin$/);
        const bytes=read(part.path);assert.ok(bytes.length>0&&bytes.length<=131072);assert.equal(bytes.length,part.bytes);assert.equal(sha(bytes),part.sha256);
        assert.ok(part.path.includes('.'+part.sha256.slice(0,16)+'.'));dataParts.push(part.path);return bytes;
      });
      assert.deepEqual(Buffer.concat(parts),read(source));
      assert.ok(read(assets['decision-study.js'].file).toString().includes(`const DATA_URL = '${entry.request}';`));
      result.scientific_record_parts=parts.length;result.scientific_record_bytes=descriptor.bytes;
    }else{
      assert.ok(entry.request.endsWith('?sha256='+entry.sha256));
      assert.ok(read(assets['research-loader.js'].file).toString().includes(`readArchive('${entry.request}')`));
    }
  }
  assert.ok(manifest.archives['decision-study-data.json'],'No immutable scientific-record manifest is published.');
  passed('Scientific-record chunks reconstruct the exact canonical bytes and the legacy archives remain SHA-pinned');
  const downloadManifest=JSON.parse(read(assets['download-manifest.json'].file)),downloadParts=new Set();
  for(const key of downloadKeys)assert.ok(downloadManifest.assets[key],`Visible download link has no manifest asset: ${key}`);
  const pending=JSON.parse(fs.readFileSync(path.join(root,'qa/public_archive_status.json')));
  const expectedAvailable=['paper','paper-original','reproduction-original','page-data','basis-analysis','certificate-records','integer-records'];
  assert.deepEqual(Object.keys(downloadManifest.assets).sort(),[...expectedAvailable,'reproduction'].sort());
  const blockedPrefix='reproduction-'+pending.sha256.slice(0,12)+'-';
  assert.ok(!fs.readdirSync(path.join(dist,'download-parts')).some(name=>name.startsWith(blockedPrefix)),'Pending source-archive transport must be absent.');
  for(const name of fs.readdirSync(dist).filter(name=>/^download-manifest\.[a-f0-9]+\.json$/.test(name))){
    const saved=JSON.parse(read(name));
    assert.ok(!Object.values(saved.assets).some(asset=>(asset.parts||[]).some(part=>part.path.includes(blockedPrefix))),`${name}: points to pending source-archive parts`);
  }
  let pendingCount=0,availableCount=0;
  for(const [key,asset] of Object.entries(downloadManifest.assets)){
    if(asset.status==='pending_publication'){
      assert.equal(key,'reproduction');assert.equal(asset.available,false);assert.deepEqual(asset.parts,[]);
      for(const field of ['filename','mime','bytes','sha256'])assert.equal(asset[field],pending[field]);
      assert.ok(asset.unavailable_reason);pendingCount++;continue;
    }
    assert.ok(expectedAvailable.includes(key));assert.ok(Array.isArray(asset.parts)&&asset.parts.length>0);availableCount++;
    const chunks=asset.parts.map(part=>{
      const request=new URL(part.path,'https://example.test/'),filename=part.path.split('?')[0],bytes=read(filename);
      assert.equal(request.searchParams.get('sha256'),part.sha256);assert.equal(sha(bytes),part.sha256);assert.equal(bytes.length,part.bytes);
      downloadParts.add(filename);return bytes;
    });
    const bytes=Buffer.concat(chunks);assert.equal(bytes.length,asset.bytes,`${key}: reconstructed size mismatch`);assert.equal(sha(bytes),asset.sha256,`${key}: reconstructed digest mismatch`);
  }
  assert.equal(pendingCount,1);assert.equal(availableCount,7);
  result.available_download_asset_count=availableCount;result.pending_download_asset_count=pendingCount;
  result.pending_source_archive={filename:pending.filename,bytes:pending.bytes,sha256:pending.sha256,status:'pending_publication'};
  passed('All seven available downloads reconstruct fully; only reproduction is explicitly pending with no source-archive transport');
  assert.ok(read(assets['research-loader.js'].file).toString().includes("cache: 'no-cache'"));
  assert.ok(read(assets['download.js'].file).toString().includes("cache:'no-cache'"));
  assert.ok(read(assets['decision-study.js'].file).toString().includes("cache:'no-cache'"));
  const published=[...new Set(['asset-manifest.json',...Object.values(assets).map(x=>x.file),...Object.keys(manifest.pages),...dataParts,...downloadParts])];
  const before=published.map(name=>sha(read(name)));
  execFileSync(process.execPath,[path.join(root,'scripts','build-assets.mjs')],{cwd:root,stdio:'pipe'});
  assert.deepEqual(published.map(name=>sha(read(name))),before,'Repeat build must be byte-identical');
  passed('A repeated build preserves every checked published byte');
  Object.assign(result,{status:'passed',asset_count:Object.keys(assets).length,page_count:Object.keys(manifest.pages).length,download_asset_count:Object.keys(downloadManifest.assets).length,published_files_checked:published.length,asset_manifest_sha256:sha(read('asset-manifest.json'))});
}catch(error){
  result.status='failed';result.checks.push({passed:false,error:error.message});process.exitCode=1;
}
result.harness_sha256=sha(fs.readFileSync(fileURLToPath(import.meta.url)));
fs.writeFileSync(new URL('./verify_asset_references_results.json',import.meta.url),JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify(result,null,2));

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
const manifest=JSON.parse(read('asset-manifest.json'));
const expected=['app.js','styles.css','research-loader.js','download-manifest.json','download.js'];
assert.deepEqual(Object.keys(manifest.assets),expected);
for(const [source,entry] of Object.entries(manifest.assets)){
  assert.equal(sha(read(source)),entry.source_sha256,`${source}: authored source changed`);
  assert.equal(sha(read(entry.file)),entry.sha256,`${entry.file}: content mismatch`);
  assert.equal(read(entry.file).length,entry.bytes);
  assert.ok(entry.file.includes('.'+entry.sha256.slice(0,16)+'.'));
}
const assets=manifest.assets;
for(const [page,entry] of Object.entries(manifest.pages)){
  const html=read(page).toString('utf8');assert.equal(sha(Buffer.from(html)),entry.sha256);
  assert.ok(!/\b(?:src|href)=["'](?:\.\/)?(?:app\.js|styles\.css|research-loader\.js|download\.js)["']/.test(html),`${page}: unversioned frontend asset`);
  for(const tag of html.match(/<a\b[^>]*>/gi)||[]){
    if(/href=["']download\.html\?asset=/.test(tag))assert.ok(!/\sdownload(?:\s|=|>)/i.test(tag),`${page}: reconstruction page must open normally`);
  }
}
assert.ok(read('index.html').toString().includes(`src="${assets['research-loader.js'].file}"`));
assert.ok(read('index.html').toString().includes(`href="${assets['styles.css'].file}"`));
assert.ok(read('download.html').toString().includes(`src="${assets['download.js'].file}"`));
assert.ok(read('download.html').toString().includes(`href="${assets['styles.css'].file}"`));
assert.ok(read(assets['research-loader.js'].file).toString().includes(`script.src = '${assets['app.js'].file}';`));
assert.ok(read(assets['download.js'].file).toString().includes(`fetch('${assets['download-manifest.json'].file}')`));
for(const [source,entry] of Object.entries(manifest.archives)){
  assert.equal(sha(read(source)),entry.sha256);
  assert.ok(entry.request.endsWith('?sha256='+entry.sha256));
  assert.ok(read(assets['research-loader.js'].file).toString().includes(`readArchive('${entry.request}')`));
}
const downloadManifest=JSON.parse(read(assets['download-manifest.json'].file));
for(const asset of Object.values(downloadManifest.assets))for(const part of asset.parts){
  const request=new URL(part.path,'https://example.test/');
  assert.equal(request.searchParams.get('sha256'),part.sha256);
  assert.equal(sha(read(part.path.split('?')[0])),part.sha256);
}
assert.ok(read(assets['research-loader.js'].file).toString().includes("cache: 'no-cache'"));
assert.ok(read(assets['download.js'].file).toString().includes("cache:'no-cache'"));
const published=['asset-manifest.json',...Object.values(assets).map(x=>x.file),...Object.keys(manifest.pages)];
const before=published.map(name=>sha(read(name)));
execFileSync(process.execPath,[path.join(root,'scripts','build-assets.mjs')],{cwd:root,stdio:'pipe'});
assert.deepEqual(published.map(name=>sha(read(name))),before,'Repeat build must be byte-identical');
console.log('PASS: 5 hashed assets, source/content hashes, HTML references, loader/app linkage, download/manifest linkage, normal reconstruction navigation, SHA-pinned data/part requests, and byte-identical rebuild.');

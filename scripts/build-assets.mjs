import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';

// Authored files keep their stable names. Published HTML points only to these
// immutable, content-derived copies. Keep previous copies for cached HTML.
const root=fileURLToPath(new URL('../',import.meta.url));
const preferred=path.join(root,'dist');
const dist=fs.existsSync(path.join(preferred,'index.html'))?preferred:path.join(root,'blindspot');
const sha256=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const assets={},archives={};
function emit(source,transform=bytes=>bytes){
  const authored=fs.readFileSync(path.join(dist,source));
  const bytes=Buffer.from(transform(authored));
  const sha=sha256(bytes),ext=path.extname(source);
  const filename=source.slice(0,-ext.length)+'.'+sha.slice(0,16)+ext;
  fs.writeFileSync(path.join(dist,filename),bytes);
  assets[source]={file:filename,bytes:bytes.length,sha256:sha,source_sha256:sha256(authored)};
  return filename;
}
function replaceOnce(bytes,before,after){
  const source=bytes.toString('utf8');
  if(source.split(before).length!==2)throw new Error('Expected exactly one build reference: '+before);
  return source.replace(before,after);
}
const app=emit('app.js');
emit('styles.css');
// Pin the new research interface and its records to one immutable release.
// A cached script must never fetch a newer scientific record at a stable URL.
if(fs.existsSync(path.join(dist,'decision-study.js'))){
  if(!fs.existsSync(path.join(dist,'decision-study-data.json')))throw new Error('Research page build requires dist/decision-study-data.json.');
  const source='decision-study-data.json',bytes=fs.readFileSync(path.join(dist,source));
  const partSize=131072,parts=[];
  for(let offset=0,index=0;offset<bytes.length;offset+=partSize,index++){
    const part=bytes.subarray(offset,offset+partSize),sha=sha256(part);
    const filename=`decision-study-data.part-${String(index).padStart(3,'0')}.${sha.slice(0,16)}.bin`;
    fs.writeFileSync(path.join(dist,filename),part);
    parts.push({path:filename,bytes:part.length,sha256:sha});
  }
  const descriptor={schema_version:1,format:'erkidu-scientific-records-chunks',filename:source,bytes:bytes.length,sha256:sha256(bytes),parts};
  fs.writeFileSync(path.join(dist,'decision-study-data.manifest.json'),JSON.stringify(descriptor,null,2)+'\n');
  const researchData=emit('decision-study-data.manifest.json');
  archives[source]={request:researchData,bytes:bytes.length,sha256:descriptor.sha256,parts};
  emit('decision-study.css');
  emit('decision-study.js',bytes=>replaceOnce(bytes,"const DATA_URL = 'decision-study-data.json';",`const DATA_URL = '${researchData}';`));
}
emit('research-loader.js',bytes=>{
  let output=replaceOnce(bytes,"script.src = 'app.js';",`script.src = '${app}';`);
  for(const source of ['lab-data.json.gz','research-results.json.gz','electronic-study.json.gz']){
    const contents=fs.readFileSync(path.join(dist,source)),sha=sha256(contents);
    const request=source+'?sha256='+sha;
    archives[source]={request,bytes:contents.length,sha256:sha};
    output=replaceOnce(Buffer.from(output),`readArchive('${source}')`,`readArchive('${request}')`);
  }
  return output;
});
const manifest=emit('download-manifest.json',bytes=>{
  const data=JSON.parse(bytes.toString('utf8'));
  for(const asset of Object.values(data.assets))for(const part of asset.parts){
    part.path+=(part.path.includes('?')?'&':'?')+'sha256='+part.sha256;
  }
  return JSON.stringify(data,null,2)+'\n';
});
emit('download.js',bytes=>replaceOnce(bytes,"fetch('download-manifest.json')",`fetch('${manifest}')`));
const escape=s=>s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
const pages={};
for(const filename of fs.readdirSync(dist).filter(n=>n.endsWith('.html')).sort()){
  const file=path.join(dist,filename);let html=fs.readFileSync(file,'utf8');
  for(const [source,asset] of Object.entries(assets)){
    const ext=path.extname(source),stem=source.slice(0,-ext.length);
    const reference=new RegExp(`\\b(href|src)\\s*=\\s*(["'])(?:\\./)?${escape(stem)}(?:\\.[a-f0-9]{8,64})?${escape(ext)}(?:\\?[^"'<>]*)?\\2`,'g');
    html=html.replace(reference,(_,attribute,quote)=>`${attribute}=${quote}${asset.file}${quote}`);
  }
  // These links open a reconstruction page; its verified Blob is downloaded
  // only after preparation. Never download the HTML navigation target itself.
  html=html.replace(/<a\b[^>]*>/gi,tag=>/\bhref\s*=\s*["'](?:\.\/)?download\.html\?asset=/.test(tag)?tag.replace(/\s+download(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+))?/gi,''):tag);
  if(html!==fs.readFileSync(file,'utf8'))fs.writeFileSync(file,html);
  pages[filename]={sha256:sha256(Buffer.from(html))};
}
fs.writeFileSync(path.join(dist,'asset-manifest.json'),JSON.stringify({schema_version:1,hash_algorithm:'sha256',filename_hash_characters:16,assets,archives,pages},null,2)+'\n');
console.log('Published asset references:');
for(const [source,asset] of Object.entries(assets))console.log(`${source} -> ${asset.file}`);

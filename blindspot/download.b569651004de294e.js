(() => {
  'use strict';
  const $=id=>document.getElementById(id);
  const hex=buffer=>Array.from(new Uint8Array(buffer),x=>x.toString(16).padStart(2,'0')).join('');
  const digest=async bytes=>hex(await crypto.subtle.digest('SHA-256',bytes));
  $('download-retry').addEventListener('click',()=>location.reload());
  async function prepare(){
    const key=new URLSearchParams(location.search).get('asset')||'paper';
    $('download-methods').href=['paper-original','reproduction-original'].includes(key)?'relative-energy-reliability.html':'decision-evidence.html';
    const response=await fetch('download-manifest.e4d267b95bc24133.json');
    if(!response.ok)throw new Error('The file record is unavailable.');
    const manifest=await response.json(),asset=manifest.assets[key];
    if(!asset)throw new Error('This research file was not found.');
    $('download-title').textContent=asset.title;
    $('download-meta').textContent=`${asset.filename} · ${(asset.bytes/1000000).toFixed(2)} MB`;
    if(asset.status==='pending_publication'){
      $('download-title').textContent='Source archive awaiting public release';
      $('download-status').textContent='The source archive is awaiting public release. The paper, individual research records, and published source files remain available below.';
      $('download-file').hidden=true;
      $('download-file').removeAttribute('href');
      $('download-file').removeAttribute('download');
      $('download-retry').hidden=true;
      $('download-alternatives').hidden=false;
      return;
    }
    if(!Array.isArray(asset.parts)||!asset.parts.length)throw new Error('This research file was not found.');
    $('download-status').textContent='Preparing and checking the file…';
    const parts=await Promise.all(asset.parts.map(async part=>{
      const r=await fetch(part.path,{cache:'no-cache'});if(!r.ok)throw new Error('A file component could not be loaded.');
      const bytes=new Uint8Array(await r.arrayBuffer());
      if(bytes.byteLength!==part.bytes||await digest(bytes)!==part.sha256)throw new Error('A file component failed its integrity check. Please retry.');
      return bytes;
    }));
    const joined=new Uint8Array(asset.bytes);let offset=0;
    for(const part of parts){joined.set(part,offset);offset+=part.byteLength;}
    if(offset!==asset.bytes||await digest(joined)!==asset.sha256)throw new Error('The complete file failed its integrity check. Please retry.');
    const link=$('download-file');link.href=URL.createObjectURL(new Blob([joined],{type:asset.mime}));link.download=asset.filename;link.textContent=asset.mime==='application/pdf'?'Download PDF':asset.mime==='application/zip'?'Download ZIP':'Download data';link.removeAttribute('aria-disabled');
    $('download-status').textContent='Ready. File integrity verified.';
    window.addEventListener('pagehide',()=>URL.revokeObjectURL(link.href),{once:true});
  }
  prepare().catch(error=>{$('download-status').textContent=error.message||'The download could not be prepared.';$('download-status').classList.add('download-error');$('download-retry').hidden=false;});
})();

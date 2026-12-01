'use strict';
// No secret or paper text in this script: source and ciphertext are public.
// Authenticated encryption: PBKDF2-HMAC-SHA256(650k) -> 32B ChaCha20 + 32B HMAC-SHA256.
const CONFIG={iterations:650000,salt:'3539e5ffa608487027ca541fc9973be4',version:'ERKIDU-VAULT-V1'};
const $=id=>document.getElementById(id);
const te=new TextEncoder(),td=new TextDecoder('utf-8',{fatal:true});
const hex=s=>Uint8Array.from(s.match(/../g).map(c=>parseInt(c,16)));
const unb64=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
const concat=(...args)=>{const r=new Uint8Array(args.reduce((a,b)=>a+b.length,0));let p=0;for(const a of args){r.set(a,p);p+=a.length;}return r};
const constantTimeEq=(a,b)=>{if(a.length!==b.length)return false;let r=0;for(let i=0;i<a.length;i++)r|=a[i]^b[i];return r===0};
function chacha20(key,nonce,input){if(key.length!==32||nonce.length!==12)throw Error('Cipher parameters invalid');
 const load=(a,i)=>(a[i]|a[i+1]<<8|a[i+2]<<16|a[i+3]<<24)>>>0;
 const state=new Uint32Array(16);state.set([0x61707865,0x3320646e,0x79622d32,0x6b206574]);for(let i=0;i<8;i++)state[4+i]=load(key,4*i);
 state[13]=load(nonce,0);state[14]=load(nonce,4);state[15]=load(nonce,8);
 const rot=(x,n)=>(x<<n)|(x>>>(32-n));
 function qr(x,a,b,c,d){x[a]=(x[a]+x[b])>>>0;x[d]=rot(x[d]^x[a],16);x[c]=(x[c]+x[d])>>>0;x[b]=rot(x[b]^x[c],12);x[a]=(x[a]+x[b])>>>0;x[d]=rot(x[d]^x[a],8);x[c]=(x[c]+x[d])>>>0;x[b]=rot(x[b]^x[c],7);}
 const out=new Uint8Array(input.length);let counter=1;
 for(let off=0;off<input.length;off+=64){state[12]=counter++;if(counter===0)throw Error('Counter overflow');const x=new Uint32Array(state);
  for(let j=0;j<10;j++){qr(x,0,4,8,12);qr(x,1,5,9,13);qr(x,2,6,10,14);qr(x,3,7,11,15);qr(x,0,5,10,15);qr(x,1,6,11,12);qr(x,2,7,8,13);qr(x,3,4,9,14)}
  for(let j=0;j<16;j++){const v=(x[j]+state[j])>>>0;for(let k=0;k<4;k++){const pos=off+j*4+k;if(pos<input.length)out[pos]=input[pos]^((v>>>(8*k))&255)}}
 }return out;
}
let keys=null,papers=[],opened=null,inactivity=null;
async function derive(password){const seed=await crypto.subtle.importKey('raw',te.encode(password),'PBKDF2',false,['deriveBits']);return new Uint8Array(await crypto.subtle.deriveBits({name:'PBKDF2',hash:'SHA-256',salt:hex(CONFIG.salt),iterations:CONFIG.iterations},seed,512));}
async function decryptBytes(path){if(!keys)throw Error('Locked');const resp=await fetch(path,{cache:'no-store'});if(!resp.ok)throw Error('Document unavailable');const p=await resp.json();if(p.v!==1)throw Error('Unsupported vault version');const nonce=unb64(p.nonce),cipher=unb64(p.ct),tag=unb64(p.mac);if(nonce.length!==12||tag.length!==32)throw Error('Invalid envelope');const macKey=await crypto.subtle.importKey('raw',keys.slice(32),{name:'HMAC',hash:'SHA-256'},false,['verify']);const message=concat(te.encode(CONFIG.version),nonce,cipher);if(!await crypto.subtle.verify('HMAC',macKey,tag,message))throw Error('Authentication failed');return chacha20(keys.slice(0,32),nonce,cipher);}
async function decrypt(path){return td.decode(await decryptBytes(path));}
function lock(){keys?.fill(0);keys=null;opened=null;papers=[];clearTimeout(inactivity);inactivity=null;$('pass').value='';$('search').value='';$('cards').replaceChildren();$('readerBody').textContent='';$('locked').hidden=false;$('unlocked').hidden=true;$('reader').hidden=true;$('gateStatus').textContent='Archive locked. Encrypted papers remain on the server.';$('gateStatus').classList.remove('error');window.scrollTo(0,0);}
function tick(){clearTimeout(inactivity);if(keys)inactivity=setTimeout(lock,15*60*1000);}
function safeName(s){return(s||'erkidu-paper').toLowerCase().replace(/[^a-z0-9-]+/g,'-').replace(/^-|-$/g,'').slice(0,80)||'erkidu-paper';}
function viewRows(){const term=$('search').value.toLowerCase().trim(),category=$('category').value;const rows=papers.filter(p=>(category==='all'||p.field===category)&&(!term||[p.title,p.summary,p.tags.join(' '),p.status].join(' ').toLowerCase().includes(term)));const target=$('cards');target.replaceChildren();$('empty').hidden=rows.length>0;for(const p of rows){const b=document.createElement('button');b.className='card';b.type='button';const meta=document.createElement('div');meta.className='meta';const tag=document.createElement('span');tag.textContent=p.field.toUpperCase();const date=document.createElement('span');date.textContent=p.year;meta.append(tag,date);const h=document.createElement('h3');h.textContent=p.title;const desc=document.createElement('p');desc.textContent=p.summary;const foot=document.createElement('span');foot.className='foot';foot.textContent=`${p.status.toUpperCase()}  /  READ FULL PAPER ↗`;b.append(meta,h,desc,foot);b.addEventListener('click',()=>openPaper(p));target.append(b);}}
async function openPaper(p){tick();$('gateStatus').classList.remove('error');$('readerBody').textContent='Decrypting document…';$('unlocked').hidden=true;$('reader').hidden=false;$('readerTitle').textContent=p.title;$('readerDescription').textContent=p.summary;$('readerCategory').textContent=p.field.toUpperCase();$('readerMetadata').textContent=`${p.year} · ${p.status} · Full-text transcription · Source: ${p.source}`;window.scrollTo(0,0);try{opened={...p,body:await decrypt(`./vault/${p.id}.json`)};$('readerBody').textContent=opened.body;}catch(e){opened=null;$('readerBody').textContent='Unable to authenticate or load this paper. Archive may be corrupt.';}}
function back(){opened=null;$('readerBody').textContent='';$('reader').hidden=true;$('unlocked').hidden=false;tick();}
$('unlockForm').addEventListener('submit',async event=>{event.preventDefault();const password=$('pass').value,btn=$('unlock');btn.disabled=true;btn.textContent='Deriving decryption key…';$('gateStatus').classList.remove('error');try{const attempt=await derive(password);keys=attempt;const manifest=JSON.parse(await decrypt('./vault/manifest.json'));if(manifest.schema!==1||!Array.isArray(manifest.papers)||manifest.papers.some(p=>!/^p\d{2}$/.test(p.id)))throw Error('Invalid manifest');papers=manifest.papers;$('countLabel').textContent=`${papers.length} RESEARCH MANUSCRIPTS`;$('paperCount').textContent=String(papers.length).padStart(2,'0');$('locked').hidden=true;$('unlocked').hidden=false;$('pass').value='';viewRows();tick();}catch(e){keys?.fill(0);keys=null;papers=[];$('gateStatus').textContent='Incorrect passphrase or archive integrity failure.';$('gateStatus').classList.add('error');}finally{btn.disabled=false;btn.innerHTML='Unlock archive <span aria-hidden="true">→</span>';}});
$('lockNow').addEventListener('click',lock);$('search').addEventListener('input',()=>{viewRows();tick()});$('category').addEventListener('change',()=>{viewRows();tick()});$('back').addEventListener('click',back);
$('downloadText').addEventListener('click',()=>{if(!opened)return;const blob=new Blob([opened.body],{type:'text/plain;charset=utf-8'});const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=`${safeName(opened.title)}.txt`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1500);tick()});
$('printPaper').addEventListener('click',()=>{if(!opened)return;window.print();tick()});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!$('reader').hidden)back()});

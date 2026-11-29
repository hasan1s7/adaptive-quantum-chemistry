import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
import zlib from 'node:zlib';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
const preferred=fileURLToPath(new URL('../dist',import.meta.url));
const root=fs.existsSync(preferred+'/index.html')?preferred:fileURLToPath(new URL('../blindspot',import.meta.url));
// The retained v5 workbench owns this legacy app and its DOM/event contract.
const workbench=fs.existsSync(root+'/workbench-v5.html')?'workbench-v5.html':'index.html';
const html=fs.readFileSync(root+'/'+workbench,'utf8'),source=fs.readFileSync(root+'/app.js','utf8');
const data=JSON.parse(zlib.gunzipSync(fs.readFileSync(root+'/lab-data.json.gz'))),research=JSON.parse(zlib.gunzipSync(fs.readFileSync(root+'/research-results.json.gz')));
const deep=v=>JSON.parse(JSON.stringify(v));
function boot({candidate=data,study=null}={}){
 const elements=new Map(),downloads=[],blobs=new Map();let count=0;
 class El{
  constructor(tag='',id=''){Object.assign(this,{tag,id,value:'',checked:false,disabled:false,hidden:false,open:false,textContent:'',children:[],listeners:{},attrs:{},parts:{},parentElement:{getBoundingClientRect:()=>({width:316,height:315})}});}
  set innerHTML(v){this._html=String(v);if(this.tag==='select'){let opts=[...this._html.matchAll(/<option\b([^>]*)>(.*?)<\/option>/gs)];let o=opts.find(m=>/\bselected\b/.test(m[1]))||opts[0];this.value=o?(/\bvalue="([^"]*)"/.exec(o[1])?.[1]??o[2]):'';}}
  get innerHTML(){return this._html||'';} addEventListener(t,fn){(this.listeners[t]??=[]).push(fn);}fire(t,e={}){for(let fn of this.listeners[t]||[])fn({target:this,...e});}click(){if(this.download)downloads.push({name:this.download,blob:blobs.get(this.href)});this.fire('click');}
  append(...v){this.children.push(...v);}replaceChildren(...v){this.children=v;}setAttribute(k,v){this.attrs[k]=String(v);}getBoundingClientRect(){return{width:316,height:300};}getContext(){return null;}setPointerCapture(){}querySelector(s){return this.parts[s]??=(new El(s));}
 }
 for(const m of html.matchAll(/<([a-z][a-z0-9]*)\b[^>]*\bid="([^"]+)"[^>]*>/g)){let el=new El(m[1],m[2]);el.value=/\bvalue="([^"]*)"/.exec(m[0])?.[1]??'';el.checked=/\bchecked\b/.test(m[0]);el.hidden=/\bhidden\b/.test(m[0]);if(el.tag==='select'){let rest=html.slice(m.index+m[0].length);el.innerHTML=rest.slice(0,rest.indexOf('</select>'));}elements.set(el.id,el);}
 const window={ERKIDU_LAB_DATA:deep(candidate),ERKIDU_RESEARCH:deep(research),addEventListener(){},print(){}};if(study)window.ERKIDU_ELECTRONIC_STRUCTURE=deep(study);
 const context=vm.createContext({window,document:{getElementById:id=>{assert.ok(elements.has(id),'Missing DOM '+id);return elements.get(id);},createElement:tag=>new El(tag),createElementNS:(ns,tag)=>new El(tag)},Blob,URL:{createObjectURL:b=>{let u='blob:'+ ++count;blobs.set(u,b);return u;},revokeObjectURL(){}},setTimeout(){},ResizeObserver:class{observe(){}},requestAnimationFrame(){},devicePixelRatio:1});vm.runInContext(source,context,{filename:'app.js'});
 return{get:id=>elements.get(id),window,downloads,change(id,value){const e=elements.get(id);e.value=String(value);e.fire(id==='data-search'?'input':'change');},api:window.ErkiduLab};
}
const checks=[];async function check(name,fn){try{await fn();checks.push({name,passed:true});}catch(error){checks.push({name,passed:false,error:String(error.stack||error)});}}
await check('Readiness, historical endpoint distinction, and M3GNet top-one default',()=>{let h=boot();assert.equal(h.api.version,'research-workbench-v2');assert.equal(h.api.recordedInputCount,367);assert.equal(h.api.recordedPoolCount,103);let p=research.observed.frontiers[+h.get('observed-policy').value];assert.equal(p.model,'m3gnet');assert.equal(p.k,1);let output=h.get('observed-detail').innerHTML;for(let t of ['103 / 103','80 / 103','45 / 103'])assert.ok(output.includes(t),t);assert.ok(h.get('electronic-study').hidden);assert.ok(!html.includes('finish-challenge'));});
await check('Filters and export preserve exact source values and exclude constructed data',async()=>{let h=boot();let observed=data.cases.filter(p=>p.kind==='observed development');const expected=observed.flatMap(p=>{let m=Math.min(...p.candidates.map(c=>c.reference));return p.candidates.filter(c=>(c.reference-m)*1000<=20+1e-8&&Object.values(c.models).every(g=>g>20+1e-8));});h.change('data-status','shared_miss');assert.equal(h.api.getDataSelection().length,expected.length);assert.deepEqual([...h.api.getDataSelection().map(x=>x.id)].sort(),expected.map(x=>x.id).sort());h.get('export-data').click();let csv=await h.downloads[0].blob.text();assert.equal(csv.trim().split('\r\n').length,expected.length+1);for(let c of expected)assert.ok(csv.includes(String(c.reference)));h.change('data-status','all');h.change('data-pool','O2Sn1');assert.equal(h.api.getDataSelection().length,5);h.change('data-search','wbm-2-33797');assert.equal(h.api.getDataSelection().length,1);assert.equal(h.api.getDataSelection()[0].minimum,true);h.change('data-search','no-such-input');assert.equal(h.api.getDataSelection().length,0);assert.equal(h.get('data-next').disabled,true);assert.equal(h.get('data-prev').disabled,true);});
await check('All displayed partitions and policy families render coherent endpoints',()=>{let h=boot();for(let split of ['all','test','train','calibration','shift_li'])for(let family of ['all','top_k','window','union','retain_all']){h.change('observed-split',split);h.change('observed-family',family);let p=research.observed.frontiers[+h.get('observed-policy').value],s=p.by_split[split];assert.ok(h.get('observed-detail').innerHTML.includes(`${s.full_retention_pools} / ${s.pools}`));assert.ok(h.get('observed-provenance').textContent.includes(split));}});
await check('Synthetic cost decomposition and both zero-query baselines remain visible',()=>{let h=boot();for(let i=0;i<research.synthetic.scenarios.length;i++)for(let b of [0,1,2,4,8]){h.change('synthetic-scenario',i);h.change('synthetic-budget',b);let t=h.get('synthetic-rows').innerHTML;assert.ok(t.includes('Zero-query interval screen'));assert.ok(t.includes('Retain all inputs'));let r=research.synthetic.scenarios[i].rows.find(r=>r.policy==='boundary'&&r.budget===b);assert.ok(t.includes(r.mean_total_queries_if_verify_shortlist.toFixed(3)));assert.ok(Math.abs(r.mean_reference_queries+r.mean_unqueried_retained_candidates-r.mean_total_queries_if_verify_shortlist)<1e-10);}});
await check('Bounded plateau is continuous, confining, and derivative-consistent',()=>{let h=boot(),f=h.api.plateau,m=h.api.analyticMechanism;assert.equal(f(-20).s,-1);assert.equal(f(20).s,1);for(let x of [-1,1]){let r=m(x,0,.65,0);assert.equal(r.forceError,0);assert.equal(r.referenceHxx,r.modelHxx);assert.equal(f(x).second,0);}for(let x of [-.4,-.25,0,.25,.4]){let d=1e-5,p=f(x),fd=(f(x+d).s-f(x-d).s)/(2*d),sd=(f(x+d).first-f(x-d).first)/(2*d);assert.ok(Math.abs(p.first-fd)<1e-6);assert.ok(Math.abs(p.second-sd)<1e-5);}for(let c of [-.6,0,.6])assert.ok(m(100,100,1,c).modelV>1e6);});
await check('Electronic data stay optional; anchors excluded; missing values remain missing',()=>{let h=boot();assert.equal(h.api.setElectronicStudy({records:[],curves:[]}),false);assert.ok(h.get('electronic-study').hidden);const fixture={title:'TEST FIXTURE — not published',metadata:{pyscf_version:'test'},records:[{geometry_id:'anchor',system:'fixture',basis:'test',coordinate_value:0,method:'PBE',energy_hartree:-1,reference_energy_hartree:-1,relative_error_kcal_mol:0,converged:true,wall_seconds:.1},{geometry_id:'next',system:'fixture',basis:'test',coordinate_value:1,method:'PBE',energy_hartree:null,reference_energy_hartree:-.9,relative_error_kcal_mol:null,converged:false,wall_seconds:null}],curves:[{panel_id:'p',system:'fixture',basis:'test',coordinate_name:'r',coordinate_unit:'Å',anchor_geometry_id:'anchor',points:[{geometry_id:'anchor',x:0,reference_relative_kcal_mol:0,methods:{PBE:{relative_kcal_mol:0,relative_error_kcal_mol:0,converged:true}},envelope_low_kcal_mol:0,envelope_high_kcal_mol:0,envelope_contains_reference:true},{geometry_id:'next',x:1,reference_relative_kcal_mol:2,methods:{PBE:{relative_kcal_mol:null,relative_error_kcal_mol:null,converged:false}},envelope_low_kcal_mol:3,envelope_high_kcal_mol:4,envelope_contains_reference:false}]}]};assert.equal(h.api.setElectronicStudy(fixture),true);assert.ok(!h.get('electronic-nav').hidden);assert.ok(!h.get('electronic-downloads').hidden);assert.ok(h.get('electronic-interpretation').innerHTML.includes('1 of 1 non-anchor sampled geometries'));let t=h.get('electronic-table').querySelector('tbody').innerHTML;assert.ok(t.includes('No / unresolved'));assert.ok(t.includes('>—</td>'));});
await check('Actual resolved electronic study: all 16 panel/method views and 39-point denominator',()=>{
 const path=fileURLToPath(new URL('../research/electronic_structure/results_resolved/electronic_structure_results.json',import.meta.url));
 const actual=JSON.parse(fs.readFileSync(path,'utf8')),h=boot({study:actual});
 assert.equal(actual.curves[+h.get('electronic-panel').value].system,'H2O2');
 assert.equal(h.get('electronic-method').value,'PBE0');
 assert.ok(h.get('abstract-electronic').textContent.includes('43 geometry–basis cases (33 unique nuclear geometries)'));
 assert.ok(h.get('abstract-electronic').textContent.includes('33 of 39 non-anchor'));
 assert.ok(h.get('electronic-resolution').textContent.startsWith('13 recorded calculations required numerical retries'));
 assert.ok(h.get('electronic-methods').innerHTML.includes('58 / 172 restricted records'));
 for(let i=0;i<actual.curves.length;i++){
  h.change('electronic-panel',i);let panel=actual.curves[i],summary=actual.envelope_summary.find(x=>x.panel_id===panel.panel_id);
  for(let method of ['RHF','PBE','PBE0','B3LYP']){
   h.change('electronic-method',method);
   assert.ok(h.get('electronic-interpretation').innerHTML.includes(`${summary.uncovered_points} of ${summary.n_nonanchor_complete_points} non-anchor`));
   for(let id of ['electronic-energy-figure','electronic-error-figure']){
    let paths=h.get(id).children.filter(n=>n.tag==='path');
    assert.ok(paths.length>=2,`${id}: ${panel.panel_id}/${method}`);
    for(let n of paths)assert.ok(!/NaN|Infinity|undefined/.test(n.attrs.d),n.attrs.d);
   }
   let table=h.get('electronic-table').querySelector('tbody').innerHTML;
   assert.equal((table.match(/<tr /g)||[]).length,panel.points.length);
   assert.ok(!table.includes('After retry'),'Original approximate methods were not retried');
   let point=panel.points.at(-1),record=actual.records.find(r=>r.geometry_id===point.geometry_id&&r.method===method);
   assert.ok(table.includes(record.energy_hartree.toFixed(9)));
  }
  h.change('electronic-geometry',panel.points.length-1);
  assert.ok(h.get('electronic-interpretation').innerHTML.includes(panel.points.at(-1).reference_relative_kcal_mol.toFixed(5)));
 }
 h.change('electronic-panel',actual.curves.findIndex(p=>p.system==='H2O2'));
 assert.ok(h.get('electronic-interpretation').innerHTML.includes('7.79556'));
 assert.ok(h.get('electronic-interpretation').innerHTML.includes('0.61755'));
 assert.equal((h.get('electronic-table').querySelector('tbody').innerHTML.match(/FCI numerical retry/g)||[]).length,13);
});
const result={kind:'Node DOM/event harness; not browser or visual validation',app_sha256:crypto.createHash('sha256').update(source).digest('hex'),checks,passed:checks.filter(c=>c.passed).length,total:checks.length};fs.writeFileSync(new URL('./review_workbench_results.json',import.meta.url),JSON.stringify(result,null,2));console.log(JSON.stringify(result,null,2));if(result.passed!==result.total)process.exitCode=1;

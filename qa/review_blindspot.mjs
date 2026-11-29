import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
import crypto from 'node:crypto';

// Independent functional review of shipped application code. This is a DOM
// event harness, not a browser or a visual-layout validation.
const root = '/workspace/sites/erkidu-blindspot-lab/dist';
const source = fs.readFileSync(`${root}/app.js`, 'utf8');
const html = fs.readFileSync(`${root}/index.html`, 'utf8');
const dataSource = fs.readFileSync(`${root}/data.js`, 'utf8');
const researchSource = fs.readFileSync(`${root}/research-summary.js`, 'utf8');
const deep = value => JSON.parse(JSON.stringify(value));
const dataContext = {window: {}};
vm.runInNewContext(dataSource, dataContext);
vm.runInNewContext(researchSource, dataContext);
const baseData = deep(dataContext.window.ERKIDU_LAB_DATA);
const research = deep(dataContext.window.ERKIDU_RESEARCH);

function boot(data = baseData) {
  const elements = new Map();
  const downloads = [];
  const blobs = new Map();
  let blobNumber = 0;
  class Element {
    constructor(id = '', tag = '') {
      this.id = id; this.tag = tag; this.value = ''; this.checked = false;
      this.disabled = false; this.hidden = false; this.dataset = {};
      const classes = new Set();
      this.classList = {add:(...items)=>items.forEach(x=>classes.add(x)),remove:(...items)=>items.forEach(x=>classes.delete(x)),contains:x=>classes.has(x),toggle:x=>classes.has(x)?classes.delete(x):classes.add(x)};
      this.listeners = {}; this.children = []; this._html = ''; this.textContent = '';
      this.parentElement = {getBoundingClientRect: () => ({width: 900, height: 500})};
    }
    set innerHTML(value) {
      this._html = String(value);
      if (this.tag === 'select') {
        const options = [...this._html.matchAll(/<option\b([^>]*)>(.*?)<\/option>/g)];
        if (options.length) {
          const chosen = options.find(m => /\bselected\b/.test(m[1])) || options[0];
          this.value = /\bvalue="([^"]*)"/.exec(chosen[1])?.[1] ?? chosen[2];
        }
      }
      this.controls = {};
      for (const key of ['query','retain','nominate']) {
        this.controls[key] = [...this._html.matchAll(new RegExp(`<[^>]+data-${key}="(\\d+)"[^>]*>`, 'g'))].map(m => {
          const control = new Element();
          control.dataset[key] = m[1]; control.checked = /\bchecked\b/.test(m[0]);
          control.disabled = /\bdisabled\b/.test(m[0]);
          return control;
        });
      }
    }
    get innerHTML() { return this._html; }
    querySelectorAll(selector) { return this.controls?.[/\[data-(.*?)\]/.exec(selector)?.[1]] ?? []; }
    addEventListener(type, fn) { (this.listeners[type] ??= []).push(fn); }
    fire(type, extra = {}) { for (const fn of this.listeners[type] ?? []) fn({target: this, currentTarget: this, preventDefault(){}, ...extra}); }
    click() {
      if (this.download) downloads.push({name: this.download, blob: blobs.get(this.href)});
      this.fire('click');
    }
    append(...values) { this.children.push(...values); }
    replaceChildren(...values) { this.children = values; }
    setAttribute(name, value) { this[name] = value; }
    getBoundingClientRect() { return {width:900,height:500}; }
    scrollIntoView() {}
    getContext() { return null; }
    setPointerCapture() {}
    closest() { return this.parentElement; }
  }
  for (const match of html.matchAll(/<([a-z][a-z0-9]*)\b[^>]*\bid="([^"]+)"[^>]*>/g)) {
    const element = new Element(match[2],match[1]);
    element.value = /\bvalue="([^"]*)"/.exec(match[0])?.[1] ?? '';
    element.checked = /\bchecked\b/.test(match[0]);
    if (element.tag === 'select') {
      const text = html.slice(match.index + match[0].length);
      element.innerHTML = text.slice(0, text.indexOf('</select>'));
    }
    elements.set(element.id, element);
  }
  class HarnessURL extends URL {
    static createObjectURL(blob) { const url = `blob:harness-${++blobNumber}`; blobs.set(url,blob); return url; }
    static revokeObjectURL() {}
  }
  const window = {ERKIDU_LAB_DATA: deep(data), ERKIDU_RESEARCH: deep(research), devicePixelRatio:1, matchMedia:()=>({matches:true})};
  const context = vm.createContext({
    window,
    document:{getElementById:id=>{assert.ok(elements.has(id),`missing DOM id ${id}`);return elements.get(id);},createElement:tag=>new Element('',tag),createElementNS:(ns,tag)=>new Element('',tag),addEventListener(){},activeElement:null,fullscreenElement:null},
    location:{href:'https://example.test/'},URL:HarnessURL,Blob,performance:{now:()=>0},
    setTimeout(){},requestAnimationFrame(){},ResizeObserver:class{observe(){}},FormData:class{}
  });
  vm.runInContext(source,context,{filename:'app.js'});
  const get = id => elements.get(id);
  const click = id => get(id).click();
  const control = (type,index) => get('candidate-rows').querySelectorAll(`[data-${type}]`)[index];
  const choose = index => {get('case-select').value=String(index);get('case-select').fire('change');};
  const snapshot = () => deep(window.ErkiduLab.getSessionSnapshot());
  return {window,get,click,control,choose,snapshot,downloads};
}

const results=[];
async function check(name,fn) {
  try { await fn(); results.push({name,pass:true}); }
  catch(error) {results.push({name,pass:false,error:String(error.stack||error)});}
}

await check('Hidden references do not alter initial decisions, rendered rows, or partial exports',async()=>{
  const changed=deep(baseData);
  for(const c of changed.cases) c.candidates.forEach((d,i)=>{if(i!==0)d.reference+=3+i*.125;});
  const a=boot(),b=boot(changed);
  const selected=research.observed.frontiers[Number(a.get('evidence-policy').value)];
  assert.equal(selected.family,'top_k');assert.equal(selected.model,'m3gnet');assert.equal(selected.k,1);
  assert.ok(a.get('evidence-summary').textContent.startsWith('M3GNet top one'));
  assert.equal(a.get('candidate-rows').innerHTML,b.get('candidate-rows').innerHTML);
  for(const h of [a,b]) {
    assert.equal(h.snapshot().evaluation,null);
    assert.ok(h.snapshot().candidateEvidence.every(d=>d.referenceEnergyEVAtom===null));
    h.control('query',0).click();
    const exported=h.snapshot();
    assert.equal(exported.queriedIds.length,1);
    assert.ok(exported.candidateEvidence.slice(1).every(d=>d.referenceEnergyEVAtom===null));
  }
  assert.equal(a.get('candidate-rows').innerHTML,b.get('candidate-rows').innerHTML);
  a.click('export-json');
  const payload=JSON.parse(await a.downloads.at(-1).blob.text());
  assert.ok(payload.current.candidateEvidence.slice(1).every(d=>d.referenceEnergyEVAtom===null));
  assert.equal(payload.current.evaluation,null);
});

await check('Evaluation is invariant to reference energy zero and independent model offsets',()=>{
  const shifted=deep(baseData);
  for(const c of shifted.cases) for(const d of c.candidates) {
    d.reference+=37;
    d.models.MACE+=110;d.models.CHGNet-=45;d.models.M3GNet+=710;
  }
  const a=boot(),b=boot(shifted);
  for(let i=0;i<baseData.cases.length;i++) {
    const kept=baseData.cases[i].candidates.filter((_,j)=>j%2===0).map(d=>d.id),nominee=kept[0];
    const x=deep(a.window.ErkiduLab.scoreCase(i,kept,nominee)),y=deep(b.window.ErkiduLab.scoreCase(i,kept,nominee));
    delete x.referenceMinimum;delete y.referenceMinimum;
    assert.deepEqual(y,x,baseData.cases[i].id);
  }
  assert.equal(a.snapshot().nominee,b.snapshot().nominee);
});

await check('Retain-all is a zero-reference baseline and remains separate from nominee success',()=>{
  const h=boot();
  h.click('retain-all');
  h.click('finish-challenge');
  const s=h.snapshot();
  assert.equal(s.queriedIds.length,0);
  assert.equal(s.evaluation.referenceQueries,0);
  assert.equal(s.evaluation.completeRetention,true);
  assert.equal(s.evaluation.retainedInputs,s.evaluation.totalInputs);
  assert.ok(s.candidateEvidence.every(d=>d.referenceVisibility==='evaluation_reveal'));
  const direct=h.window.ErkiduLab.scoreCase(0,baseData.cases[0].candidates.map(d=>d.id),baseData.cases[0].candidates[0].id);
  assert.equal(direct.completeRetention,true);
  assert.equal(direct.winnerSuccess,false);
});

await check('Repeated querying is idempotent and budget exhaustion blocks a third reference',()=>{
  const h=boot();
  const first=h.control('query',0);
  first.click();first.click();
  assert.equal(h.snapshot().queriedIds.length,1);
  h.control('query',1).click();
  h.control('query',2).click();
  const s=h.snapshot();
  assert.equal(s.queriedIds.length,2);
  assert.equal(s.events.filter(e=>e.type==='reference_queried').length,2);
  assert.equal(s.candidateEvidence[2].referenceEnergyEVAtom,null);
});

await check('Finish freezes the decision; exports label reveal provenance; reset clears observations',async()=>{
  const h=boot();
  h.control('query',0).click();
  const oldNomination=h.control('nominate',0),oldRetention=h.control('retain',0);
  h.click('finish-challenge');
  const before=h.snapshot();
  oldNomination.fire('change');oldRetention.checked=true;oldRetention.fire('change');
  h.click('retain-all');h.click('retain-cheapest');h.control('query',1).click();h.click('finish-challenge');
  assert.deepEqual(h.snapshot(),before);
  h.click('export-csv');
  const csv=await h.downloads.at(-1).blob.text();
  assert.ok(csv.includes('"queried"'));
  assert.ok(csv.includes('"evaluation_reveal"'));
  assert.ok(csv.includes('"reference_energy_eV_atom"'),'CSV column should describe both queried and evaluation-only energy');
  h.click('restart-case');
  assert.equal(h.snapshot().finished,false);
  assert.equal(h.snapshot().queriedIds.length,0);
  assert.equal(h.snapshot().evaluation,null);
  assert.ok(h.snapshot().candidateEvidence.every(d=>d.referenceEnergyEVAtom===null));
});

await check('An evaluated nominee must be retained; analytic force/Hessian match finite differences',()=>{
  const h=boot();
  h.control('nominate',0).fire('change');
  let s=h.snapshot();
  if(!s.retainedIds.includes(s.nominee)) {
    h.click('finish-challenge');
    assert.equal(h.snapshot().finished,false,'inconsistent nomination must block evaluation');
    assert.ok(h.snapshot().candidateEvidence.every(d=>d.referenceEnergyEVAtom===null));
    const keep=h.control('retain',0);keep.checked=true;keep.fire('change');
  }
  const index=baseData.cases[0].candidates.findIndex(d=>d.id===s.nominee);
  const ret=h.control('retain',index);ret.checked=false;ret.fire('change');
  s=h.snapshot();
  if(!s.retainedIds.includes(s.nominee)) {
    h.click('finish-challenge');
    assert.equal(h.snapshot().finished,false,'unretained nominee must not receive evaluated success');
    ret.checked=true;ret.fire('change');
  }
  h.click('finish-challenge');
  assert.equal(h.snapshot().finished,true);
  assert.ok(h.snapshot().retainedIds.includes(h.snapshot().nominee));
  const fn=h.window.ErkiduLab.analyticMechanism;
  for(const b of [-1,0,.65,1])for(const c of [-.6,0,.6])for(const [x,y] of [[-1,0],[1,0],[0,0],[.5,.3],[-.31,.21]]) {
    const eps=1e-4,m=fn(x,y,b,c);
    const exP=fn(x+eps,y,b,c).modelV,exM=fn(x-eps,y,b,c).modelV;
    const eyP=fn(x,y+eps,b,c).modelV,eyM=fn(x,y-eps,b,c).modelV;
    assert.ok(Math.abs(m.modelForce[0]+(exP-exM)/(2*eps))<1e-6);
    assert.ok(Math.abs(m.modelForce[1]+(eyP-eyM)/(2*eps))<1e-6);
    assert.ok(Math.abs(m.modelHxx-(exP-2*m.modelV+exM)/eps**2)<1e-5);
    assert.ok(Math.abs(m.modelHyy-(eyP-2*m.modelV+eyM)/eps**2)<1e-5);
  }
  for(const x of [-1,1]) {
    const m=fn(x,0,.65,0);
    assert.equal(m.forceError,0);
    assert.equal(m.referenceHxx,m.modelHxx);
    assert.equal(m.referenceHyy,m.modelHyy);
  }
  assert.ok(Math.abs((fn(1,0,.65,0).modelV-fn(-1,0,.65,0).modelV)-1.3)<1e-12);
});

const output={scope:'Independent Node VM application-event tests; not browser/render verification',app_sha256:crypto.createHash('sha256').update(source).digest('hex'),cases:baseData.cases.length,passed:results.filter(r=>r.pass).length,total:results.length,results};
fs.writeFileSync('/workspace/scratch/794895689605/qa/review_blindspot_results.json',JSON.stringify(output,null,2)+'\n');
console.log(JSON.stringify(output,null,2));
if(output.passed!==output.total)process.exitCode=1;

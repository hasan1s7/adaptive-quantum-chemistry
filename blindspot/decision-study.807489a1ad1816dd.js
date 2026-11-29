/* Executed-record inspection. This page starts no scientific calculations. */
(function () {
  'use strict';
  const DATA_URL = 'decision-study-data.manifest.ae3959c42a8db6f5.json';
  const EPS = 1e-9; // kcal/mol; the analysis protocol's numerical membership allowance.
  const DFT = ['PBE', 'PBE0', 'B3LYP'];
  const finite = value => typeof value === 'number' && Number.isFinite(value);
  const firstNumber = (...values) => values.find(finite) ?? null;
  const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const number = (value, places = 3) => finite(value) ? value.toLocaleString('en-US', {minimumFractionDigits:places, maximumFractionDigits:places}) : 'Not recorded';
  const energy = value => finite(value) ? value.toFixed(12) : 'Not recorded';
  const anglesText = angles => angles.length ? angles.map(a => `${a}°`).join(', ') : 'none';
  const basisName = value => ({'sto-3g':'STO-3G','cc-pvdz':'cc-pVDZ','cc-pvtz':'cc-pVTZ'}[value] || value || 'Unspecified');
  const basisRank = value => ['sto-3g','cc-pvdz','cc-pvtz'].indexOf(value);
  const boolText = value => value === true ? 'Yes' : value === false ? 'No' : 'Not recorded';
  const stableText = value => value === true ? 'Stable' : value === false ? 'Unstable' : 'Not recorded';
  const modeName = mode => mode === 'paired_incumbent' ? 'Six-determinant paired subspace' : mode === 'rhf_incumbent' ? 'RHF determinant' : mode;
  const verifierName = value => value === 'integer' ? 'Integer congruence · amendment' : 'Rational LDLᵀ · original';
  function safeHref(value) {
    if (typeof value !== 'string' || !value.trim()) return null;
    const url = value.trim();
    if (/^(https?:\/\/|\.\.?\/|#)/i.test(url) || /^[a-zA-Z0-9_-][^:\\]*$/.test(url)) return url;
    return null;
  }
  function link(value, label) {
    const href = safeHref(value);
    return href ? `<a href="${esc(href)}">${esc(label)}</a>` : esc(label);
  }
  function listMarkup(items) {
    return Array.isArray(items) && items.length ? `<ul>${items.map(item => `<li>${esc(typeof item === 'string' ? item : item.text || item.label || '')}</li>`).join('')}</ul>` : '';
  }
  function normalizeRecords(rows = []) {
    return rows.map((row, index) => {
      const diagnostics = row.cc_diagnostics || row.diagnostics || {};
      const stability = row.stability || row.RHF_stability || {};
      return {...row, index, basis:String(row.basis || '').toLowerCase(), method:row.method || 'Unspecified',
        angle:firstNumber(row.angle_deg, row.angle_degree, row.coordinate_value),
        total:firstNumber(row.total_energy_hartree, row.energy_hartree),
        seconds:firstNumber(row.wall_seconds),
        internal:stability.internal ?? row.internal_stable ?? null,
        external:stability.external ?? row.external_stable ?? null,
        t1:firstNumber(diagnostics.T1, diagnostics.t1, row.T1, row.t1),
        d1:firstNumber(diagnostics.D1, diagnostics.d1, row.D1, row.d1),
        warning:diagnostics.warning === true,
        triples:firstNumber(row.triples_correction_hartree, row.triples_hartree),
        converged:row.converged === true,
        provenance:typeof row.provenance === 'object' ? JSON.stringify(row.provenance) : (row.provenance || row.phase || 'Unspecified')};
    });
  }
  const usable = row => row && row.converged && finite(row.total) && finite(row.angle) && !['feasibility','grid5_sensitivity'].includes(row.phase);
  function selectPolicy(kind, method, angles, values, delta) {
    if (kind === 'all' || kind === 'retain_all') return angles.slice();
    if (kind === 'top1' || kind === 'top2') return angles.slice().sort((a,b) => values[method].get(a) - values[method].get(b) || a-b).slice(0, kind === 'top1' ? 1 : 2).sort((a,b) => a-b);
    const lows = Object.fromEntries(DFT.map(m => [m, Math.min(...angles.map(a => values[m].get(a)))]));
    if (kind === 'window') return angles.filter(a => values[method].get(a) <= lows[method] + delta + EPS);
    if (kind === 'union') return angles.filter(a => DFT.some(m => values[m].get(a) <= lows[m] + delta + EPS));
    if (kind === 'unanimous') return angles.filter(a => !angles.some(b => DFT.every(m => values[m].get(a) - values[m].get(b) > delta + EPS)));
    throw new Error(`Unknown screening rule: ${kind}`);
  }
  function deriveComparison(records, selection, conversion = 627.5094740631, anchor = 90) {
    const {basis, method, referenceBasis, referenceMethod, delta, rule} = selection;
    const index = new Map(records.filter(usable).map(r => [`${r.basis}|${r.method}|${r.angle}`, r]));
    const get = (b,m,a) => index.get(`${b}|${m}|${a}`);
    const angles = [...new Set(records.filter(r => usable(r) && r.basis === referenceBasis && r.method === referenceMethod).map(r => r.angle))]
      .filter(a => DFT.every(m => get(basis,m,a))).sort((a,b) => a-b);
    if (!angles.length) return {available:false, reason:'No common converged angle roster exists for these recorded methods.'};
    if (!angles.includes(anchor)) return {available:false, reason:`The common roster does not contain the fixed ${anchor}° anchor. No relative curve is drawn.`};
    const values = Object.fromEntries(DFT.map(m => [m, new Map(angles.map(a => [a, get(basis,m,a).total * conversion]))]));
    const refs = new Map(angles.map(a => [a,get(referenceBasis,referenceMethod,a).total * conversion]));
    const refMin = Math.min(...refs.values());
    const methodMin = Math.min(...values[method].values());
    const retained = selectPolicy(rule, method, angles, values, delta);
    const competitive = angles.filter(a => refs.get(a) <= refMin + delta + EPS);
    const exact = angles.filter(a => refs.get(a) <= refMin + EPS);
    const minima = Object.fromEntries(DFT.map(m => {
      const low = Math.min(...values[m].values());
      return [m, angles.filter(a => values[m].get(a) <= low + EPS)];
    }));
    const points = angles.map(a => {
      const reference = (get(referenceBasis,referenceMethod,a).total - get(referenceBasis,referenceMethod,anchor).total) * conversion;
      const relative = Object.fromEntries(DFT.map(m => [m,(get(basis,m,a).total - get(basis,m,anchor).total) * conversion]));
      const low = Math.min(...Object.values(relative)), high = Math.max(...Object.values(relative));
      return {angle:a, reference, relative, low, high, width:high-low, miss:Math.max(0,low-reference,reference-high),
        outside:reference < low - EPS || reference > high + EPS,
        methodGap:values[method].get(a)-methodMin, referenceGap:refs.get(a)-refMin,
        retained:retained.includes(a), competitive:competitive.includes(a),
        selectedRecord:get(basis,method,a), referenceRecord:get(referenceBasis,referenceMethod,a)};
    });
    return {available:true, angles, points, retained, competitive, exact, minima,
      omitted:competitive.filter(a => !retained.includes(a)),
      referenceMinimumRetained:exact.some(a => retained.includes(a)),
      nonAnchor:points.filter(p => p.angle !== anchor),
      allComplete:competitive.every(a => retained.includes(a)), anchor};
  }
  function normalizeCertificatePolicies(data = {}) {
    const originals = (data.policies || []).map(p => ({...p, verifier:p.verifier || 'rational'}));
    const amendments = (data.integer_amendment?.policies || []).map(p => ({...p, verifier:'integer', amendment:true}));
    return [...originals,...amendments].map((policy, index) => {
      const rows = (policy.fixtures || policy.rows || policy.certificates || []).map(row => ({...row,
        id:row.id || row.geometry_id,
        coordinate:firstNumber(row.coordinate, row.width_angstrom, row.width),
        reference:firstNumber(row.reference_hartree, row.fci_hartree),
        certified:row.exclusion_certified === true || row.certificate_valid === true || row.certified === true,
        reconstructed:row.factorization_reconstruction ?? row.independent_exact_reconstruction_passed ?? null,
        proofSeconds:firstNumber(row.proof_seconds, row.seconds),
        verificationSeconds:firstNumber(row.verification_seconds),
        hash:row.certificate_hash || row.factorization_sha256 || null})).sort((a,b) => (a.coordinate ?? Infinity) - (b.coordinate ?? Infinity));
      const threshold = firstNumber(policy.threshold_hartree, policy.threshold?.approximate, rows[0]?.threshold_hartree);
      const numerator = policy.threshold?.numerator ?? policy.threshold_numerator;
      const denominator = policy.threshold?.denominator ?? policy.threshold_denominator;
      const exact = policy.threshold_exact || (numerator != null && denominator != null ? `${numerator}/${denominator}` : rows[0]?.threshold_exact);
      return {...policy, id:policy.id || `${policy.verifier}-${policy.mode}-${policy.delta_hartree}-${index}`, rows, threshold, exact,
        upper:firstNumber(policy.variational_upper_hartree, policy.upper_hartree, finite(threshold) && finite(policy.delta_hartree) ? threshold-policy.delta_hartree : null)};
    });
  }
  function csvString(rows) {
    const fields = ['basis','angle_deg','method','total_energy_hartree','wall_seconds','wall_scope','reference_workflow_wall_seconds','converged','internal_stable','external_stable','T1','D1','triples_correction_hartree','phase','provenance','case_id','geometry_id'];
    const quote = value => `"${String(value ?? '').replace(/"/g,'""')}"`;
    const formatted = rows.map(r => ({...r,angle_deg:r.angle,total_energy_hartree:r.total,wall_seconds:r.seconds,
      internal_stable:r.internal,external_stable:r.external,T1:r.t1,D1:r.d1,triples_correction_hartree:r.triples}));
    return fields.join(',')+'\r\n'+formatted.map(row => fields.map(f => quote(row[f])).join(',')).join('\r\n')+'\r\n';
  }
  async function digestHex(bytes, subtle = globalThis.crypto?.subtle) {
    if(!subtle)throw new Error('SHA-256 verification is unavailable in this browser context.');
    return [...new Uint8Array(await subtle.digest('SHA-256',bytes))].map(value=>value.toString(16).padStart(2,'0')).join('');
  }
  async function reconstructRecords(manifest, fetcher = globalThis.fetch, signal = undefined) {
    if(manifest?.format !== 'erkidu-scientific-records-chunks')return manifest;
    const validSize=value=>Number.isInteger(value)&&value>0;
    if(!validSize(manifest.bytes)||manifest.bytes>32*1024*1024||!Array.isArray(manifest.parts)||!manifest.parts.length||manifest.parts.length>256||!/^[a-f0-9]{64}$/.test(manifest.sha256||''))throw new Error('Invalid scientific-record manifest.');
    if(manifest.parts.some(part=>!validSize(part.bytes)||part.bytes>131072||!/^decision-study-data\.part-\d{3,}\.[a-f0-9]{16}\.bin$/.test(part.path||'')||!/^[a-f0-9]{64}$/.test(part.sha256||''))||manifest.parts.reduce((sum,part)=>sum+part.bytes,0)!==manifest.bytes)throw new Error('Invalid scientific-record part description.');
    const chunks=await Promise.all(manifest.parts.map(async part=>{
      const response=await fetcher(part.path,{cache:'no-cache',signal});
      if(!response.ok)throw new Error(`Scientific-record part returned HTTP ${response.status}.`);
      const bytes=new Uint8Array(await response.arrayBuffer());
      if(bytes.length!==part.bytes||await digestHex(bytes)!==part.sha256)throw new Error('A scientific-record part failed SHA-256 verification.');
      return bytes;
    }));
    const bytes=new Uint8Array(manifest.bytes);let offset=0;
    for(const chunk of chunks){bytes.set(chunk,offset);offset+=chunk.length;}
    if(await digestHex(bytes)!==manifest.sha256)throw new Error('The reconstructed scientific records failed SHA-256 verification.');
    return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
  }
  const api = {normalizeRecords,selectPolicy,deriveComparison,normalizeCertificatePolicies,csvString,reconstructRecords,EPS};
  globalThis.ErkiduDecisionStudy = api;
  if (typeof document === 'undefined') return;

  const $ = id => document.getElementById(id);
  const state = {data:null,records:[],certificates:[],costs:[],view:'energy',recordPage:0,recordPageSize:18};
  function options(id, items, preferred) {
    const select = $(id), current = preferred ?? select.value;
    select.innerHTML = items.map(item => `<option value="${esc(item.value)}">${esc(item.label)}</option>`).join('');
    if (items.some(item => String(item.value) === String(current))) select.value = current;
    select.disabled = !items.length;
  }
  const basisValues = () => [...new Set(state.records.filter(usable).map(r => r.basis))].sort((a,b) => basisRank(a)-basisRank(b));
  function referenceOptions(sourceBasis) {
    const policies = state.data.basis?.policies || [];
    const declared = [...new Map(policies.filter(p => p.source_basis === sourceBasis).map(p => [`${p.reference_basis}|${p.reference_method}`,{basis:p.reference_basis,method:p.reference_method}])).values()];
    const fallback = [...new Map(state.records.filter(r => usable(r) && ['FCI','CCSD(T)'].includes(r.method) && (r.basis === sourceBasis || r.basis === 'cc-pvtz')).map(r => [`${r.basis}|${r.method}`,{basis:r.basis,method:r.method}])).values()];
    return (declared.length ? declared : fallback).sort((a,b) => basisRank(b.basis)-basisRank(a.basis) || (a.method === 'FCI' ? -1 : 1)).map(r => ({value:`${r.basis}|${r.method}`,label:`${r.method} / ${basisName(r.basis)}`}));
  }
  function updateBasisOptions(initial = false) {
    const source = $('basis-select').value;
    options('method-select', DFT.filter(m => state.records.some(r => usable(r) && r.basis === source && r.method === m)).map(m => ({value:m,label:m})), initial ? 'PBE0' : undefined);
    options('reference-select', referenceOptions(source));
    renderBasis();
  }
  function selection() {
    const [referenceBasis,referenceMethod] = $('reference-select').value.split('|');
    return {basis:$('basis-select').value,method:$('method-select').value,referenceBasis,referenceMethod,
      delta:Number($('delta-select').value),rule:$('screen-select').value};
  }
  function svgAxes(xValues, yValues, xLabel, yLabel, fixedX = null) {
    const width=1000,height=340,left=84,right=24,top=27,bottom=61;
    let yMin=Math.min(...yValues),yMax=Math.max(...yValues);
    if (!finite(yMin) || !finite(yMax)) {yMin=-1;yMax=1;}
    let range=yMax-yMin;
    if (range < 1e-12) range=Math.max(Math.abs(yMax)*.005,.01);
    yMin-=range*.12;yMax+=range*.12;
    const xMin=fixedX ? fixedX[0] : Math.min(...xValues),xMax=fixedX ? fixedX[1] : Math.max(...xValues);
    const x=value=>left+(value-xMin)/(xMax-xMin || 1)*(width-left-right);
    const y=value=>height-bottom-(value-yMin)/(yMax-yMin)*(height-top-bottom);
    const rawStep=(yMax-yMin)/5,power=10**Math.floor(Math.log10(rawStep)),scaled=rawStep/power;
    const step=(scaled<=1?1:scaled<=2?2:scaled<=2.5?2.5:scaled<=5?5:10)*power;
    const yTicks=[];for(let v=Math.ceil(yMin/step)*step;v<=yMax+step*1e-6;v+=step)yTicks.push(Math.abs(v)<step*1e-10?0:v);
    const decimals=step>=1?0:Math.min(8,Math.max(1,-Math.floor(Math.log10(step))+(step/power===2.5?1:0)));
    const xTicks=fixedX ? [0,30,60,90,120,150,180] : xValues;
    let markup=`<title>${esc(yLabel)} versus ${esc(xLabel)}</title>`;
    markup+=yTicks.map(v=>`<line class="grid" x1="${left}" y1="${y(v)}" x2="${width-right}" y2="${y(v)}"/><text x="${left-13}" y="${y(v)+5}" text-anchor="end">${esc(number(v,decimals))}</text>`).join('');
    markup+=xTicks.map(v=>`<line class="axis" x1="${x(v)}" y1="${height-bottom}" x2="${x(v)}" y2="${height-bottom+5}"/><text x="${x(v)}" y="${height-bottom+25}" text-anchor="middle">${esc(fixedX ? v : number(v,1))}</text>`).join('');
    markup+=`<line class="axis" x1="${left}" y1="${height-bottom}" x2="${width-right}" y2="${height-bottom}"/><text class="axis-title" x="${left}" y="16">${esc(yLabel)}</text><text class="axis-title" x="${(width+left-right)/2}" y="${height-9}" text-anchor="middle">${esc(xLabel)}</text>`;
    return {x,y,markup,left,right,width,height,top,bottom,yMin,yMax};
  }
  const pathFor = (points,x,y,value) => points.map((p,i)=>`${i?'L':'M'}${x(p.angle).toFixed(3)},${y(value(p)).toFixed(3)}`).join(' ');
  function renderEnergyPlot(comparison, selected) {
    const errorView=state.view==='error', method=selected.method;
    const offset=p=>errorView?p.reference:0;
    const referenceValue=p=>errorView?0:p.reference;
    const values=comparison.points.flatMap(p=>[p.low-offset(p),p.high-offset(p),referenceValue(p)]);
    const a=svgAxes(comparison.angles,values,'H–O–O–H torsion / degrees',errorView?'Relative-energy error / kcal mol⁻¹':'Energy relative to 90° / kcal mol⁻¹',[0,180]);
    const inspected=Number($('angle-select').value);
    const upper=pathFor(comparison.points,a.x,a.y,p=>p.high-offset(p));
    const lower=comparison.points.slice().reverse().map(p=>`L${a.x(p.angle).toFixed(3)},${a.y(p.low-offset(p)).toFixed(3)}`).join(' ');
    let plot=a.markup+`<path class="envelope" d="${upper} ${lower} Z"/>`;
    if(a.yMin<=0&&a.yMax>=0)plot+=`<line class="zero" x1="${a.left}" y1="${a.y(0)}" x2="${a.width-a.right}" y2="${a.y(0)}"/>`;
    plot+=`<line class="selection-line" x1="${a.x(inspected)}" y1="${a.top}" x2="${a.x(inspected)}" y2="${a.height-a.bottom}"/>`;
    plot+=`<path class="reference-line" d="${pathFor(comparison.points,a.x,a.y,referenceValue)}"/><path class="method-line" d="${pathFor(comparison.points,a.x,a.y,p=>p.relative[method]-offset(p))}"/>`;
    plot+=comparison.points.map(p=>`<circle class="reference-point" cx="${a.x(p.angle)}" cy="${a.y(referenceValue(p))}" r="3"/><circle class="sample-point" cx="${a.x(p.angle)}" cy="${a.y(p.relative[method]-offset(p))}" r="${p.angle===inspected?5.5:4}" data-angle="${p.angle}" tabindex="0" role="button" aria-label="Inspect ${p.angle} degrees: ${esc(method)} ${number(p.relative[method]-offset(p),4)} kcal per mole"><title>${p.angle}° · ${esc(method)} ${number(p.relative[method]-offset(p),4)} kcal/mol</title></circle>`).join('');
    $('energy-plot').setAttribute('viewBox','0 0 1000 340');$('energy-plot').innerHTML=plot;
    $('energy-plot').querySelectorAll('[data-angle]').forEach(point=>{
      const choose=()=>{$('angle-select').value=point.dataset.angle;renderBasis();};
      point.addEventListener('click',choose);point.addEventListener('keydown',event=>{if(['Enter',' '].includes(event.key)){event.preventDefault();choose();}});
    });
    $('energy-legend').innerHTML=`<span class="legend-item"><i class="legend-swatch method"></i>${esc(method)} / ${esc(basisName(selected.basis))}</span><span class="legend-item"><i class="legend-swatch"></i>${esc(selected.referenceMethod)} / ${esc(basisName(selected.referenceBasis))}${errorView?' · zero error':''}</span><span class="legend-item"><i class="legend-swatch envelope"></i>Range of PBE, PBE0, B3LYP</span>`;
    $('energy-caption').textContent=`${comparison.angles.length} common, converged geometries. Each relative energy uses its own ${comparison.anchor}° anchor. Points are calculations; lines only connect those points. ${selected.basis!==selected.referenceBasis?'This is a cross-basis comparison.':'This comparison holds the basis fixed.'}`;
  }
  function policyLabel(rule,method) {
    return ({unanimous:'Unanimous dominance',union:'Union of three tolerance windows',window:`${method} tolerance window`,top1:`${method} top one`,top2:`${method} top two`,all:'Retain all'})[rule];
  }
  function renderBasis() {
    const s=selection();
    if(!s.method||!s.referenceMethod){$('basis-result').innerHTML='<p>No completed molecular comparison is available in this release.</p>';return;}
    const b=state.data.basis||{},c=deriveComparison(state.records,s,b.hartree_to_kcal_mol,b.anchor_deg??b.anchor_angle_deg??90);
    state.comparison=c;
    if(!c.available){$('basis-result').innerHTML=`<p>${esc(c.reason)}</p>`;$('energy-plot').innerHTML='';$('screen-rows').innerHTML='';$('screen-summary').textContent='';return;}
    options('angle-select',c.angles.map(a=>({value:a,label:`${a}°`})), $('angle-select').value || '0');
    renderEnergyPlot(c,s);
    const selected=c.points.find(p=>p.angle===Number($('angle-select').value));
    const missCount=c.nonAnchor.filter(p=>p.outside).length;
    const maxError=Math.max(...c.nonAnchor.map(p=>Math.abs(p.relative[s.method]-p.reference)));
    $('basis-result').innerHTML=`<h3>${selected.angle}° contrast with ${c.anchor}°</h3><div class="measurement-inline"><span>${esc(s.method)}: <strong>${number(selected.relative[s.method],4)} kcal/mol</strong></span><span>${esc(s.referenceMethod)}: <strong>${number(selected.reference,4)} kcal/mol</strong></span><span>Three-functional width: <strong>${number(selected.width,4)} kcal/mol</strong></span></div><p>Comparator ${selected.outside?`falls outside the functional range by <strong>${number(selected.miss,4)} kcal/mol</strong>`:'lies inside the descriptive functional range'} at this angle. Across non-anchor points, <strong>${missCount} of ${c.nonAnchor.length}</strong> comparator values fall outside the range; the selected approximation’s maximum absolute relative-energy error is <strong>${number(maxError,4)} kcal/mol</strong>.</p><p>Sampled minima: ${esc(s.method)} at <strong>${anglesText(c.minima[s.method])}</strong>; ${esc(s.referenceMethod)} / ${esc(basisName(s.referenceBasis))} at <strong>${anglesText(c.exact)}</strong>. These are minima of the displayed candidate roster.</p><p>The inspected geometry’s comparator gap is <strong>${number(selected.referenceGap,4)} kcal/mol</strong>, ${selected.competitive?'within':'outside'} the selected competitive tolerance. Competitive-set retention is tested separately below over the full common roster; an envelope discrepancy at a high-energy geometry is not itself a near-minimum decision failure.</p>`;
    const definitions={unanimous:`Retain a geometry unless some other common geometry is lower by more than δ in every one of PBE, PBE0 and B3LYP. With the full ensemble this is the earlier graph rule’s unanimous-dominance criterion.`,union:'Retain a geometry if at least one of PBE, PBE0 or B3LYP places it within δ of that method’s lowest common geometry.',window:`Retain each geometry within δ of ${s.method}’s lowest common geometry.`,top1:`Retain only ${s.method}’s lowest-energy common geometry; ascending angle breaks an energy tie.`,top2:`Retain ${s.method}’s two lowest-energy common geometries; ascending angle breaks an energy tie.`,all:'Retain every geometry in the common converged roster.'};
    $('screen-definition').textContent=definitions[s.rule];
    $('screen-summary').innerHTML=`<p><strong>${policyLabel(s.rule,s.method)} retains ${c.retained.length} of ${c.angles.length} geometries.</strong> It ${c.allComplete?'preserves':'does not preserve'} the complete ${number(s.delta,1)} kcal/mol competitive set: <strong>${c.competitive.length-c.omitted.length} of ${c.competitive.length}</strong> retained.</p><p>${c.omitted.length?`Omitted competitive angles: <strong>${anglesText(c.omitted)}</strong>.`:'No competitive sampled geometry is omitted.'} At least one sampled comparator minimum is ${c.referenceMinimumRetained?'retained':'omitted'}.</p>`;
    const toleranceOutcomes=[0.1,0.5,1].map(delta=>{
      const outcome=deriveComparison(state.records,{...s,delta},b.hartree_to_kcal_mol,b.anchor_deg??b.anchor_angle_deg??90);
      return `δ = ${number(delta,1)}: <strong>${outcome.competitive.length-outcome.omitted.length}/${outcome.competitive.length}</strong>`;
    });
    $('screen-summary').innerHTML+=`<p class="method-caption">Competitive geometries retained at all three prespecified tolerances (kcal/mol): ${toleranceOutcomes.join(' · ')}. Each result uses the same rule and common roster.</p>`;
    $('screen-rows').innerHTML=c.points.map(p=>`<tr class="${p.angle===selected.angle?'inspected':''}"><td>${p.angle}°</td><td class="number">${number(p.methodGap,4)}</td><td class="number">${number(p.referenceGap,4)}</td><td>${p.competitive?'Within tolerance':'Outside tolerance'}</td><td class="${!p.retained&&p.competitive?'decision-omitted':!p.retained?'decision-excluded':''}">${p.retained?'Retain':p.competitive?'Omit · competitive':'Exclude'}</td></tr>`).join('');
    const quality=[selected.selectedRecord,selected.referenceRecord];
    $('basis-quality').innerHTML=`<p><strong>Selected point’s recorded SCF/reference diagnostics.</strong> ${quality.map(r=>`${esc(r.method)} / ${esc(basisName(r.basis))}: converged ${boolText(r.converged).toLowerCase()}; internal ${stableText(r.internal).toLowerCase()}, external ${stableText(r.external).toLowerCase()}${r.method==='CCSD(T)'?' (underlying RHF orbitals)':''}${finite(r.t1)?`; T₁ ${number(r.t1,5)}, D₁ ${number(r.d1,5)}`:''}${r.warning?'; diagnostic warning recorded':''}.`).join(' ')}</p><p>T₁ and D₁ are reference-quality diagnostics, not certified energy-error bounds. A complete retained set here is a comparison with the selected recorded comparator; it is not an experimental guarantee.</p>`;
    $('basis-notes').innerHTML=listMarkup(b.notes||b.limitations||[]);
  }
  function certificateSource(row, kind = 'source') {
    const explicit = kind === 'matrix' ? row.matrix_href : row.source_href;
    if(safeHref(explicit))return explicit;
    const base=state.data.certificates?.source_base_href;
    const file=kind==='matrix'?row.matrix_file:row.source_file;
    return base&&file ? `${base.replace(/\/$/,'')}/${file.replace(/^\//,'')}` : null;
  }
  function updateCertificateOptions(level = 'all') {
    const policies=state.certificates;
    if(level==='all')options('certificate-verifier',[...new Set(policies.map(p=>p.verifier))].map(value=>({value,label:verifierName(value)})),'rational');
    const verifier=$('certificate-verifier').value;
    if(['all','verifier'].includes(level))options('certificate-mode',[...new Set(policies.filter(p=>p.verifier===verifier).map(p=>p.mode))].map(value=>({value,label:modeName(value)})),$('certificate-mode').value||'paired_incumbent');
    const mode=$('certificate-mode').value;
    if(['all','verifier','mode'].includes(level))options('certificate-delta',policies.filter(p=>p.verifier===verifier&&p.mode===mode).sort((a,b)=>a.delta_hartree-b.delta_hartree).map(p=>({value:p.delta_hartree,label:`${number(p.delta_hartree*1000,0)} mHartree`})),$('certificate-delta').value||'0.001');
    const delta=Number($('certificate-delta').value);
    state.certificate=policies.find(p=>p.verifier===verifier&&p.mode===mode&&p.delta_hartree===delta);
    const rows=state.certificate?.rows||[];
    options('certificate-fixture',rows.map(r=>({value:r.id,label:finite(r.coordinate)?`${number(r.coordinate,1)} Å width`:r.id})),$('certificate-fixture').value||rows.find(r=>r.certified)?.id);
    renderCertificate();
  }
  function renderCertificate() {
    const policy=state.certificate;
    if(!policy||!policy.rows.length){$('certificate-result').innerHTML='<p>No recorded exclusion certificates are available in this release.</p>';return;}
    const row=policy.rows.find(r=>r.id===$('certificate-fixture').value)||policy.rows[0];
    const all=policy.rows,excluded=all.filter(r=>r.certified),refs=all.filter(r=>finite(r.reference)),min=Math.min(...refs.map(r=>r.reference));
    const minima=refs.filter(r=>r.reference<=min+1e-12);
    const competitive=refs.filter(r=>r.reference<=min+policy.delta_hartree+1e-12);
    const omitted=competitive.filter(r=>r.certified);
    const incumbent=all.find(r=>r.id===policy.incumbent_geometry_id);
    const threshold=policy.threshold;
    if(refs.length&&refs.every(r=>finite(r.coordinate))&&finite(threshold)){
      const a=svgAxes(refs.map(r=>r.coordinate),[...refs.map(r=>r.reference),threshold],'H₄ rectangle width / Å','Audited FCI energy / Hartree');
      let plot=a.markup+`<line class="threshold-line" x1="${a.left}" y1="${a.y(threshold)}" x2="${a.width-a.right}" y2="${a.y(threshold)}"/>`;
      plot+=`<path class="reference-line" d="${refs.map((r,i)=>`${i?'L':'M'}${a.x(r.coordinate)},${a.y(r.reference)}`).join(' ')}"/>`;
      plot+=refs.map(r=>`<circle class="${r.certified?'excluded-point':'retained-point'}" cx="${a.x(r.coordinate)}" cy="${a.y(r.reference)}" r="5" data-fixture="${esc(r.id)}" tabindex="0" role="button" aria-label="Inspect ${r.coordinate} angstrom, ${r.certified?'certified exclusion':'retained'}"><title>${r.coordinate} Å · ${r.certified?'Certified exclusion':'Retain: exclusion not certified'} · ${energy(r.reference)} Ha</title></circle>${r.id===row.id?`<circle class="selection-ring" cx="${a.x(r.coordinate)}" cy="${a.y(r.reference)}" r="9"/>`:''}`).join('');
      $('certificate-plot').setAttribute('viewBox','0 0 1000 340');$('certificate-plot').innerHTML=plot;
      $('certificate-plot').querySelectorAll('[data-fixture]').forEach(point=>{
        const choose=()=>{$('certificate-fixture').value=point.dataset.fixture;renderCertificate();};
        point.addEventListener('click',choose);point.addEventListener('keydown',event=>{if(['Enter',' '].includes(event.key)){event.preventDefault();choose();}});
      });
    }else{$('certificate-plot').innerHTML='';}
    const selectedLabel=finite(row.coordinate)?`${number(row.coordinate,1)} Å width`:row.id;
    const thresholdStatement=row.certified?`Its stored matrix is proved to have every eigenvalue <strong>strictly above ${energy(threshold)} Hartree</strong> (rounded display).`:'No exclusion was certified for this candidate. It remains in the retained set.';
    const algorithmStatement=policy.verifier==='integer'?'Post-result engineering amendment: an untrusted numerical witness is checked by exact integer congruence and strict row margins. These are the same exposed matrices.':'Original frozen study: exact rational LDLᵀ factorization and independent reconstruction.';
    $('certificate-result').innerHTML=`<h3>${esc(selectedLabel)}: ${row.certified?'exclude by exact finite-matrix certificate':'retain; exclusion unresolved'}</h3><p>${thresholdStatement}</p><p>This policy certifies <strong>${excluded.length} exclusions among ${all.length} geometries</strong> and retains <strong>${all.length-excluded.length}</strong>. The subsequent FCI audit finds <strong>${competitive.length-omitted.length} of ${competitive.length}</strong> tolerance-competitive geometries retained. ${finite(incumbent?.coordinate)?`The variational incumbent is at ${number(incumbent.coordinate,1)} Å; `:''}the sampled FCI minimum is at ${minima.map(r=>`${number(r.coordinate,1)} Å`).join(', ')}.</p><p>${esc(algorithmStatement)}</p>`;
    $('certificate-caption').innerHTML=`Filled teal points are certified exclusions; open points are retained. The dashed line is U + δ. Reference energies are an after-the-fact audit${policy.amendment?'; this verifier amendment was developed after that audit':'; the original primary certificate decisions preceded reference calculations'}. <strong>The line is a proved strict lower threshold only for the excluded candidates.</strong>`;
    const measures=[['Stored matrix',`${row.dimension||'Unrecorded'} × ${row.dimension||'unrecorded'}`],['Recorded method',String(row.method||'Unspecified').replaceAll('_',' ')],['Exclusion certified',boolText(row.certified)],['Independent reconstruction',row.reconstructed===true?'Passed':row.reconstructed===false?'Failed':'No successful exclusion record'],['Proof construction',`${number(row.proofSeconds,6)} s`],['Independent verification',`${number(row.verificationSeconds,6)} s`],['Audited FCI energy',`${energy(row.reference)} Ha`]];
    if(row.certified&&finite(row.positive_pivots))measures.splice(3,0,['Positive exact pivots',`${row.positive_pivots} of ${row.dimension}`]);
    if(row.certified&&finite(row.positive_congruence_margins))measures.splice(3,0,['Positive strict row margins',`${row.positive_congruence_margins} of ${row.dimension}`]);
    $('certificate-detail').innerHTML=measures.map(([label,value])=>`<dt>${esc(label)}</dt><dd>${esc(value)}</dd>`).join('');
    const source=certificateSource(row),matrix=certificateSource(row,'matrix');
    $('certificate-exact').innerHTML=`<p><strong>Exact threshold U + δ.</strong> This rational value defines the tested shift for every candidate in the selected policy.</p><code class="exact-value">${esc(policy.exact||row.threshold_exact||'Exact value not included; see the source record.')}</code><p><strong>Certificate identity.</strong> ${row.certified?'The recorded hash identifies the exact factorization or integer proof product.':'An unresolved candidate has no successful exclusion-certificate hash.'}</p>${row.hash?`<code class="exact-value">${esc(row.hash)}</code>`:''}${source||matrix?`<p>${[source?link(source,'Full source record'):null,matrix?link(matrix,'Stored Hamiltonian'):null].filter(Boolean).join(' · ')}</p>`:''}`;
    $('certificate-notes').innerHTML=listMarkup(state.data.certificates?.notes||[]);
  }
  function buildCosts() {
    const result=[];
    for(const p of state.certificates){
      const a=p.accounting||{},total=firstNumber(a.composed_pipeline_seconds),baseline=firstNumber(a.composed_full_fci_seconds);
      if(total===null||baseline===null)continue;
      const components=[['Shared RHF and integrals',a.shared_rhf_and_integrals_seconds],['Matrix construction',firstNumber(a.screening_matrix_setup_seconds,a.matrix_setup_seconds)],['Policy and exact verification',firstNumber(a.observed_policy_and_verification_seconds,a.measured_new_policy_seconds)],['Retained references and diagnostics',a.retained_reference_seconds]];
      const excluded=p.rows.filter(r=>r.certified).length;
      result.push({id:`certificate:${p.id}`,group:`certificate:${p.verifier}`,groupLabel:`H₄ exact certificates / ${p.verifier==='integer'?'post-result integer amendment':'original rational LDLᵀ'} / seconds`,label:`${modeName(p.mode)} · δ ${number(p.delta_hartree*1000,0)} mHa`,total,baseline,unit:'seconds',delta:p.delta_hartree,
        outcome:`${p.rows.length-excluded} of ${p.rows.length} retained; ${p.all_reference_competitive_retained===true?'complete competitive set preserved':'see reference audit'}`,
        scope:a.timing_scope||state.data.certificates?.time_interpretation||'',components,kind:'certificate',policy:p,
        note:p.amendment?'The new verifier was timed on stored matrices. Shared setup, matrix and reference components reuse the original measured execution. This is a component-sum comparison on exposed inputs.':'All reference energies were ultimately evaluated for the study’s audit. The comparison charges the proposed screened workflow only for retained reference work, and includes proof verification.'});
    }
    for(const [index,p] of (state.data.basis?.policies||[]).entries()){
      const c=p.cost||{};
      if(c.available!==true||!finite(c.total_component_replay_seconds)||!finite(c.full_reference_baseline_seconds))continue;
      const comparison=`${basisName(p.source_basis)} → ${p.reference_method} / ${basisName(p.reference_basis)}`;
      result.push({id:`molecular:${index}`,group:`molecular:${p.source_basis}:${p.reference_basis}:${p.reference_method}`,groupLabel:`Peroxide ${comparison} / seconds`,label:`${p.policy} · δ ${number(p.delta_kcal_mol,1)} kcal/mol`,total:c.total_component_replay_seconds,baseline:c.full_reference_baseline_seconds,unit:'seconds',delta:p.delta_kcal_mol,
        outcome:`${p.retained_count} of ${p.pool_size} retained; ${p.competitive_retained_count} of ${p.competitive_count} competitive geometries retained`,
        scope:c.scope||'',components:[['Required approximate methods',c.approximation_wall_seconds],['Retained reference workflows',c.retained_reference_workflow_seconds],['Policy overhead',c.policy_overhead_seconds]],kind:'molecular',policy:p,
        note:'Recorded component replay for a fixed screening policy. The reference comparator includes its prerequisite RHF and CCSD steps. Archived STO-3G timings are excluded from these current-run comparisons.'});
    }
    for(const [index,row] of (state.data.costs?.rows||[]).entries()){
      const total=firstNumber(row.total_cost,row.pipeline_seconds,row.workflow_seconds),baseline=firstNumber(row.baseline_cost,row.full_reference_seconds,row.baseline);
      if(total===null||baseline===null)continue;
      const unit=row.unit||'recorded units',group=row.group||row.evidence||row.study||'Earlier adversarial audit';
      result.push({...row,id:`audit:${row.id||index}`,group:`audit:${group}:${unit}`,groupLabel:`${group} / ${unit}`,label:row.label||row.policy||`Recorded policy ${index+1}`,total,baseline,unit,kind:'audit',components:[],scope:row.scope||'',
        outcome:row.outcome||(finite(row.success)&&finite(row.total)?`${row.success} of ${row.total} cases complete`:'See audit source'),note:row.note||''});
    }
    return result;
  }
  function updateCostOptions(preferredId) {
    const group=$('cost-study').value;
    options('cost-row',state.costs.filter(r=>r.group===group).map(r=>({value:r.id,label:r.label})),preferredId);
    renderCost();
  }
  function renderCost() {
    const row=state.costs.find(r=>r.id===$('cost-row').value);
    if(!row){$('cost-inspector').innerHTML='<p>Comparable complete-workflow cost records are not included in this release.</p>';return;}
    const ratio=row.baseline>0?row.total/row.baseline:null,max=Math.max(row.total,row.baseline);
    const unit=row.unit==='seconds'?'s':row.unit;
    const measure=value=>`${number(value,row.unit==='seconds'?4:3)} ${esc(unit)}`;
    const workLabel=row.kind==='molecular'?'Measured component-cost replay':row.kind==='certificate'?'Composed certificate workflow':'Recorded lookup work';
    const baselineLabel=row.kind==='molecular'?'Full reference component baseline':row.kind==='certificate'?'Composed full-FCI baseline':'All-input lookup baseline';
    const ratioText=ratio===null?'A ratio is not defined for this baseline.':ratio>1?`${number(ratio,3)}× the full-reference cost`:`${number(ratio,3)}× the full-reference cost`;
    const comparisonText=ratio===null?'':`${workLabel} has ${ratio>1?'higher':ratio<1?'lower':'equal'} cost than its ${row.kind==='audit'?'all-input lookup':'full-reference component'} baseline. Assess the retention outcome alongside this comparison.`;
    $('cost-inspector').innerHTML=`<h3>${esc(row.label)}</h3><p class="cost-ratio">${esc(ratioText)}</p><p>${esc(comparisonText)} ${esc(row.outcome)}</p><div class="cost-bars"><div class="cost-bar-row"><span class="cost-bar-label">${esc(workLabel)}</span><div class="cost-bar-track"><div class="cost-bar" style="width:${max?row.total/max*100:0}%"></div></div><span class="cost-bar-value">${measure(row.total)}</span></div><div class="cost-bar-row"><span class="cost-bar-label">${esc(baselineLabel)}</span><div class="cost-bar-track"><div class="cost-bar baseline" style="width:${max?row.baseline/max*100:0}%"></div></div><span class="cost-bar-value">${measure(row.baseline)}</span></div></div>${row.components?.some(([,v])=>finite(v))?`<dl class="cost-components">${row.components.filter(([,v])=>finite(v)).map(([label,value])=>`<div><dt>${esc(label)}</dt><dd>${measure(value)}</dd></div>`).join('')}</dl>`:''}<p>${esc(row.scope)}</p>${row.note?`<p class="small-note">${esc(row.note)}</p>`:''}${row.source_href?`<p>${link(row.source_href,'Inspect cost source')}</p>`:''}`;
    if(row.kind==='molecular'){
      const related=state.costs.filter(r=>r.group===row.group&&r.policy?.policy_kind===row.policy.policy_kind&&r.policy?.method===row.policy.method&&r.policy?.k===row.policy.k).sort((a,b)=>a.delta-b.delta);
      $('cost-inspector').innerHTML+=`<p class="method-caption">This screening rule across all recorded tolerances: ${related.map(r=>`δ = ${number(r.delta,1)} kcal/mol retains <strong>${r.policy.competitive_retained_count}/${r.policy.competitive_count}</strong> competitive geometries`).join('; ')}. Lower cost alone does not establish complete retention at a different tolerance.</p>`;
    }
    const rows=state.costs.filter(r=>r.group===row.group&&(row.kind!=='molecular'||r.delta===row.delta));
    $('cost-work-heading').textContent=workLabel;$('cost-baseline-heading').textContent=baselineLabel;
    $('cost-table-caption').textContent=`${row.groupLabel}${row.kind==='molecular'?` · δ ${number(row.delta,1)} kcal/mol`:''}`;
    $('cost-rows').innerHTML=rows.map(r=>`<tr class="${r.id===row.id?'inspected':''}"><td>${esc(r.label)}</td><td class="number">${measure(r.total)}</td><td class="number">${measure(r.baseline)}</td><td>${esc(r.outcome)}</td></tr>`).join('');
    $('cost-notes').innerHTML=listMarkup(state.data.costs?.notes||[]);
  }
  function filteredRecords() {
    const search=$('record-search').value.toLowerCase().trim(),basis=$('record-basis').value,method=$('record-method').value;
    return state.records.filter(r=>(basis==='all'||r.basis===basis)&&(method==='all'||r.method===method)&&(!search||[r.basis,basisName(r.basis),r.method,r.angle,r.geometry_id,r.case_id,r.provenance].join(' ').toLowerCase().includes(search)));
  }
  function renderRecords() {
    const rows=filteredRecords(),pages=Math.max(1,Math.ceil(rows.length/state.recordPageSize));
    state.recordPage=Math.max(0,Math.min(state.recordPage,pages-1));
    const offset=state.recordPage*state.recordPageSize,shown=rows.slice(offset,offset+state.recordPageSize);
    $('record-count').textContent=`${rows.length} of ${state.records.length} recorded method evaluations match the filters. CSV export includes every matching row, not only this page.`;
    $('record-rows').innerHTML=shown.length?shown.map(r=>`<tr><td>${esc(basisName(r.basis))}<span class="cell-secondary">${finite(r.angle)?`${r.angle}°`:esc(r.geometry_id||'Geometry unspecified')}</span></td><td>${esc(r.method)}</td><td class="number">${energy(r.total)}</td><td class="number">${finite(r.seconds)?number(r.seconds,4):'Not recorded'}</td><td>${r.converged?'Converged':'Not converged'}</td><td>${stableText(r.internal)} / ${stableText(r.external)}</td><td>${finite(r.t1)?number(r.t1,5):'—'} / ${finite(r.d1)?number(r.d1,5):'—'}${r.warning?'<span class="cell-secondary">Diagnostic warning</span>':''}</td><td>${esc(r.provenance)}${r.wall_scope?`<span class="cell-secondary">${esc(r.wall_scope)}</span>`:''}</td></tr>`).join(''):'<tr><td colspan="8">No measurements match these filters.</td></tr>';
    $('record-page').textContent=rows.length?`Rows ${offset+1}–${offset+shown.length} of ${rows.length} · page ${state.recordPage+1} of ${pages}`:'No matching rows';
    $('record-prev').disabled=state.recordPage===0;$('record-next').disabled=state.recordPage>=pages-1;$('export-records').disabled=!rows.length;
  }
  function exportRecords() {
    const csv=csvString(filteredRecords()),url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
    const a=document.createElement('a');a.href=url;a.download='erkidu-filtered-energy-records.csv';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),5000);
  }
  function renderOverview() {
    const d=state.data,lead=d.lead||{};
    if(lead.heading)$('findings-heading').textContent=lead.heading;
    if(lead.summary)$('lead-result').textContent=lead.summary;
    if(d.updated){const date=new Date(d.updated);if(!Number.isNaN(date.getTime()))$('study-date').textContent=date.toLocaleDateString('en-GB',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'});}
    $('finding-grid').innerHTML=(lead.findings||[]).map(item=>`<article><h3>${esc(item.title)}</h3><p>${esc(item.text)}</p>${item.source_href?link(item.source_href,item.source_label||'Inspect evidence'):''}</article>`).join('');
    const limitations=d.provenance?.limitations||d.basis?.limitations||[];
    $('study-limitations').innerHTML=limitations.length?`<h3>Limits of the present evidence</h3>${listMarkup(limitations)}`:'';
    const p=d.provenance||{};
    const sources=[['Frozen protocol',p.protocol_href],['Source archive — pending public release',p.records_href],['Source code',p.code_href],['Molecular analysis',d.basis?.source_href],['Certificate records',d.certificates?.source_href],...(p.links||[]).map(item=>[item.label,item.href])];
    $('source-links').innerHTML=sources.filter(([,href])=>safeHref(href)).map(([label,href])=>link(href,label)).join('');
  }
  function initialize(data) {
    if(!data||typeof data!=='object'||!data.basis||!Array.isArray(data.basis.records))throw new Error('The page data does not contain the expected scientific record schema.');
    state.data=data;state.records=normalizeRecords(data.basis.records);state.certificates=normalizeCertificatePolicies(data.certificates||{});
    renderOverview();
    const bases=basisValues().filter(b=>DFT.every(m=>state.records.some(r=>usable(r)&&r.basis===b&&r.method===m)));
    options('basis-select',bases.map(value=>({value,label:basisName(value)})),bases.includes('sto-3g')?'sto-3g':bases[0]);
    updateBasisOptions(true);updateCertificateOptions('all');
    state.costs=buildCosts();
    const costExample=state.costs.find(r=>r.kind==='molecular'&&r.policy.source_basis==='cc-pvdz'&&r.policy.reference_basis==='cc-pvtz'&&r.policy.method==='PBE0'&&r.policy.policy_kind==='top_k'&&r.policy.k===2&&r.delta===0.1);
    options('cost-study',[...new Map(state.costs.map(r=>[r.group,{value:r.group,label:r.groupLabel}])).values()],costExample?.group);updateCostOptions(costExample?.id);
    options('record-basis',[{value:'all',label:'All bases'},...basisValues().map(value=>({value,label:basisName(value)}))],'all');
    options('record-method',[{value:'all',label:'All methods'},...[...new Set(state.records.map(r=>r.method))].sort().map(value=>({value,label:value}))],'all');
    renderRecords();$('load-notice').hidden=true;
    document.documentElement.dataset.researchReady='true';
  }
  async function load() {
    $('load-notice').hidden=false;$('load-message').textContent='Loading the executed research records.';$('retry-load').hidden=true;
    const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),20000);
    try{
      const response=await fetch(DATA_URL,{cache:'no-cache',signal:controller.signal});
      if(!response.ok)throw new Error(`Record request returned HTTP ${response.status}.`);
      const bytes=new Uint8Array(await response.arrayBuffer());
      const hash=DATA_URL.match(/\.([a-f0-9]{16})\.json$/)?.[1];
      if(hash&&!(await digestHex(bytes)).startsWith(hash))throw new Error('The record manifest does not match its immutable release identifier.');
      const descriptor=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
      const data=await reconstructRecords(descriptor,globalThis.fetch,controller.signal);initialize(data);
    }catch(error){
      controller.abort();
      $('load-message').textContent='The research records could not be loaded. The methods paper and reproduction links remain available. Retry to load the interactive analysis.';
      $('retry-load').hidden=false;document.documentElement.dataset.researchReady='error';console.error('Research record loading failed:',error);
    }finally{clearTimeout(timer);}
  }
  $('basis-select').addEventListener('change',()=>updateBasisOptions());
  ['method-select','reference-select','delta-select','angle-select','screen-select'].forEach(id=>$(id).addEventListener('change',()=>state.data&&renderBasis()));
  ['energy','error'].forEach(view=>$(`view-${view}`).addEventListener('click',()=>{state.view=view;$('view-energy').setAttribute('aria-pressed',String(view==='energy'));$('view-error').setAttribute('aria-pressed',String(view==='error'));if(state.data)renderBasis();}));
  $('certificate-verifier').addEventListener('change',()=>updateCertificateOptions('verifier'));
  $('certificate-mode').addEventListener('change',()=>updateCertificateOptions('mode'));
  $('certificate-delta').addEventListener('change',()=>updateCertificateOptions('delta'));
  $('certificate-fixture').addEventListener('change',renderCertificate);
  $('cost-study').addEventListener('change',()=>updateCostOptions());$('cost-row').addEventListener('change',renderCost);
  ['record-search','record-basis','record-method'].forEach(id=>$(id).addEventListener(id==='record-search'?'input':'change',()=>{state.recordPage=0;renderRecords();}));
  $('record-prev').addEventListener('click',()=>{state.recordPage--;renderRecords();});$('record-next').addEventListener('click',()=>{state.recordPage++;renderRecords();});
  $('export-records').addEventListener('click',exportRecords);$('retry-load').addEventListener('click',load);
  load();
})();

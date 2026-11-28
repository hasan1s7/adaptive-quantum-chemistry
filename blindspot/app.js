(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const escapeHTML = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const numeric = (value, digits=1) => Number.isFinite(Number(value)) ? Number(value).toFixed(digits) : '—';
  const percent = (value, digits=1) => `${numeric(Number(value)*100,digits)}%`;
  const safeURL = value => {try {const u=new URL(value,location.href);return ['https:','http:'].includes(u.protocol)?u.href:'#';}catch{return '#';}};
  const download = (name,text,type) => {const blob=new Blob([text],{type});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
  const fallback = {queryBudget:2,cases:[{id:'toy-shared-offset',title:'Shared offset · constructed example',kind:'constructed',description:'A deliberately constructed four-input counterexample. Three identical model rankings omit two competitive inputs.',decisionTolerance:20,modelUnit:'meV/atom',referenceUnit:'eV/atom',candidates:[{id:'A',label:'Candidate A',models:{MACE:0,CHGNet:0,M3GNet:0},reference:-5},{id:'B',label:'Candidate B',models:{MACE:55,CHGNet:55,M3GNet:55},reference:-4.988},{id:'C',label:'Candidate C',models:{MACE:60,CHGNet:60,M3GNet:60},reference:-4.980},{id:'D',label:'Candidate D',models:{MACE:80,CHGNet:80,M3GNet:80},reference:-4.920}]}]};
  const lab=window.ERKIDU_LAB_DATA?.cases?.length ? window.ERKIDU_LAB_DATA : fallback;
  const budget=Number(lab.queryBudget)||2;
  const cases=lab.cases;
  const history=[];
  let session;
  const isObserved = c => c.kind==='observed development';
  function cheapWinner(c) {return [...c.candidates].sort((a,b)=>Number(a.models.M3GNet)-Number(b.models.M3GNet)||String(a.id).localeCompare(String(b.id)))[0].id;}
  function caseTitle(c){if(c.id==='O2Sn1')return 'Tin oxide · SnO₂';if(c.id==='Hf1O4Ti1')return 'Hafnium–titanium oxide';return c.title||c.id;}
  function event(type,details={}) {session.events.push({type,elapsedMilliseconds:Math.round(performance.now()-session.startedPerf),...details});}
  function startCase(index) {
    if(session && !session.finished && session.events.length>1)history.push(snapshot(false));
    const c=cases[index];
    session={index,caseId:c.id,startedAt:new Date().toISOString(),startedPerf:performance.now(),queried:new Set(),retained:new Set([cheapWinner(c)]),nominee:cheapWinner(c),finished:false,events:[],result:null};
    event('case_started',{initialNominee:session.nominee,initialRetained:[...session.retained]});
    $('case-select').value=String(index);
    $('challenge-message').textContent='Choose a nominee and a retained set. The reference answers stay hidden until queried or evaluated.';
    $('challenge-message').setAttribute('role','status');
    $('challenge-message').classList.remove('caution');
    $('challenge-result').hidden=true;
    renderChallenge();
  }
  function computeScore(c,s) {
    const min=Math.min(...c.candidates.map(d=>Number(d.reference)));
    const tolerance=Number(c.decisionTolerance??c.tolerance??20);
    const competitive=c.candidates.filter(d=>(Number(d.reference)-min)*1000<=tolerance+1e-8).map(d=>d.id);
    const missed=competitive.filter(id=>!s.retained.has(id));
    return {toleranceMeVAtom:tolerance,competitiveIds:competitive,retainedCompetitive:competitive.length-missed.length,competitiveCount:competitive.length,missedCompetitiveIds:missed,completeRetention:missed.length===0,winnerSuccess:competitive.includes(s.nominee),nominee:s.nominee,referenceMinimum:min,referenceQueries:s.queried.size,retainedInputs:s.retained.size,totalInputs:c.candidates.length};
  }
  function snapshot(includeEvaluation=true) {
    const c=cases[session.index];
    return {schema:'erkidu.blindspot.session.v1',caseId:c.id,evidenceKind:c.kind,sourceCommit:lab.sourceCommit||null,source:c.source||null,startedAt:session.startedAt,finished:session.finished,queryBudget:budget,queriedIds:[...session.queried],retainedIds:[...session.retained],nominee:session.nominee,events:session.events.map(e=>({...e})),candidateEvidence:c.candidates.map(d=>({id:d.id,modelGapsMeVAtom:{...d.models},referenceEnergyEVAtom:session.queried.has(d.id)||(session.finished&&includeEvaluation)?d.reference:null,referenceVisibility:session.queried.has(d.id)?'queried':session.finished&&includeEvaluation?'evaluation_reveal':'hidden'})),evaluation:session.finished&&includeEvaluation?session.result:null,notice:'Reference reveals are replay observations, not fresh computations. Labels are embedded client-side. Retained count is separate from query count.'};
  }
  function renderChallenge() {
    const c=cases[session.index], observed=isObserved(c);
    $('case-title').textContent=caseTitle(c);
    $('case-description').textContent=c.description||'';
    $('case-kind').textContent=observed?'Observed development':'Constructed example';
    $('case-kind').className=`scope-label ${observed?'observed':'constructed'}`;
    $('case-source').hidden=!c.source?.url;
    if(c.source?.url){$('case-source').href=safeURL(c.source.url);$('case-source').textContent=c.source.label||'Inspect source';}
    $('queries-used').textContent=session.queried.size;
    $('retained-count').textContent=session.retained.size;
    $('candidate-total').textContent=` / ${c.candidates.length}`;
    $('tolerance-value').textContent=c.decisionTolerance??c.tolerance??20;
    $('candidate-rows').innerHTML=c.candidates.map((d,index)=>{
      const queried=session.queried.has(d.id), revealed=queried||session.finished;
      const competitive=session.finished&&session.result.competitiveIds.includes(d.id);
      const missed=competitive&&!session.retained.has(d.id);
      const reference=revealed?`<span class="reference-value ${queried?'':'evaluated'}">${numeric(d.reference,6)}</span><span class="reference-subtitle">${queried?(observed?'Recorded query':'Constructed query'):'Evaluation reveal'}${session.finished?` · gap ${numeric((d.reference-session.result.referenceMinimum)*1000,3)} meV/atom`:''}</span>`:'<span class="masked">Not queried</span>';
      return `<tr class="${competitive?'competitive':''} ${missed?'missed':''}"><td data-label="Candidate"><span class="candidate-id">${escapeHTML(d.label||d.id)}</span>${d.initialPrototype?`<span class="candidate-meta">${escapeHTML(d.initialPrototype)}</span>`:''}${session.finished?`<span class="candidate-meta ${competitive?'positive':''}">${competitive?(missed?'Competitive · omitted':'Competitive'):'Outside target window'}</span>`:''}</td><td class="number" data-label="MACE · meV/atom">${numeric(d.models.MACE)}</td><td class="number" data-label="CHGNet · meV/atom">${numeric(d.models.CHGNet)}</td><td class="number" data-label="M3GNet · meV/atom">${numeric(d.models.M3GNet)}</td><td class="reference-cell" data-label="Reference · eV/atom">${reference}</td><td data-label="Nominate"><label class="choice-label"><input type="radio" name="nominee" data-nominate="${index}" aria-label="Nominate ${escapeHTML(d.id)} as the winner" ${session.nominee===d.id?'checked':''} ${session.finished?'disabled':''}></label></td><td data-label="Retain"><label class="choice-label"><input type="checkbox" data-retain="${index}" aria-label="Retain ${escapeHTML(d.id)}" ${session.retained.has(d.id)?'checked':''} ${session.finished?'disabled':''}></label></td><td data-label="Reference query"><button class="button button-small button-quiet query-button" data-query="${index}" ${queried||session.finished||session.queried.size>=budget?'disabled':''}>${queried?'Queried':session.finished?'Revealed':'Query reference'}</button></td></tr>`;
    }).join('');
    $('candidate-rows').querySelectorAll('[data-query]').forEach(button=>button.addEventListener('click',()=>queryCandidate(Number(button.dataset.query))));
    $('candidate-rows').querySelectorAll('[data-retain]').forEach(input=>input.addEventListener('change',()=>{if(session.finished)return;const id=c.candidates[Number(input.dataset.retain)].id;if(input.checked)session.retained.add(id);else session.retained.delete(id);event('retention_changed',{candidateId:id,retained:input.checked});$('retained-count').textContent=session.retained.size;}));
    $('candidate-rows').querySelectorAll('[data-nominate]').forEach(input=>input.addEventListener('change',()=>{if(session.finished)return;session.nominee=c.candidates[Number(input.dataset.nominate)].id;event('nominee_changed',{candidateId:session.nominee});}));
    $('retain-all').disabled=session.finished;
    $('retain-cheapest').disabled=session.finished;
    $('finish-challenge').disabled=session.finished;
    $('finish-challenge').textContent=session.finished?'Decision evaluated':'Finish and reveal';
  }
  function queryCandidate(index) {
    if(session.finished||session.queried.size>=budget)return;
    const c=cases[session.index],d=c.candidates[index];
    if(!d||session.queried.has(d.id))return;
    session.queried.add(d.id);
    event('reference_queried',{candidateId:d.id,referenceEnergyEVAtom:d.reference,referenceQueryNumber:session.queried.size});
    $('challenge-message').textContent=`${d.id}: ${numeric(d.reference,6)} eV/atom. ${budget-session.queried.size} reference ${budget-session.queried.size===1?'reveal':'reveals'} remaining. This does not reveal the unknown pool minimum.`;
    renderChallenge();
  }
  function finishChallenge() {
    if(session.finished)return;
    const c=cases[session.index];
    if(!session.retained.size||!session.retained.has(session.nominee)){
      $('challenge-message').setAttribute('role','alert');
      $('challenge-message').classList.add('caution');
      $('challenge-message').textContent=!session.retained.size?'Retain at least one input before finishing. Your nominated winner must be inside that shortlist.':'Your nominated winner is outside the shortlist. Retain that input or nominate an input you have retained before finishing.';
      event('finish_blocked',{reason:!session.retained.size?'empty_shortlist':'nominee_outside_shortlist'});
      return;
    }
    $('challenge-message').setAttribute('role','status');
    $('challenge-message').classList.remove('caution');
    event('decision_frozen',{retainedIds:[...session.retained],nominee:session.nominee,queryCount:session.queried.size});
    session.result=computeScore(c,session);session.finished=true;
    event('evaluation_revealed',{competitiveIds:session.result.competitiveIds,completeRetention:session.result.completeRetention,winnerSuccess:session.result.winnerSuccess});
    const r=session.result;
    const headline=r.winnerSuccess&&!r.completeRetention?'A good winner. An incomplete shortlist.':r.completeRetention?'Every competitive input survived.':'The decision omitted competitive evidence.';
    const explanation=r.winnerSuccess&&!r.completeRetention?`Your nominated input clears the ${r.toleranceMeVAtom} meV/atom threshold, but ${r.missedCompetitiveIds.length} other competitive ${r.missedCompetitiveIds.length===1?'input was':'inputs were'} omitted. The winner metric and the retention metric disagree.`:r.completeRetention?`The shortlist contains all ${r.competitiveCount} competitive inputs in this pool. It retains ${r.retainedInputs} of ${r.totalInputs} inputs after ${r.referenceQueries} reference reveals. This single replay does not establish general risk control or compute savings.`:`The shortlist retained ${r.retainedCompetitive} of ${r.competitiveCount} competitive inputs. The omitted IDs are listed below; inspect the model gaps that supported the decision.`;
    $('challenge-result').innerHTML=`<p class="eyebrow">EVALUATION REVEAL · DECISION FROZEN</p><h3>${headline}</h3><dl class="result-grid"><div><dt>Nominee is competitive</dt><dd class="${r.winnerSuccess?'positive':'caution'}">${r.winnerSuccess?'Yes':'No'}</dd></div><div><dt>Complete-set retention</dt><dd class="${r.completeRetention?'positive':'caution'}">${r.completeRetention?'Yes':'No'}</dd></div><div><dt>Competitive inputs kept</dt><dd>${r.retainedCompetitive} / ${r.competitiveCount}</dd></div></dl><p class="result-summary">${explanation}</p>${r.missedCompetitiveIds.length?`<p class="small-note">Omitted competitive inputs: ${r.missedCompetitiveIds.map(escapeHTML).join(', ')}.</p>`:''}<p class="small-note">Reference reveals: ${r.referenceQueries}. Retained inputs: ${r.retainedInputs}. All remaining labels are now visible solely for evaluation.</p>`;
    $('challenge-result').hidden=false;
    $('challenge-message').textContent='The nominee and shortlist are frozen. Evaluation-only labels are shown in amber; they did not spend reference-query budget.';
    renderChallenge();history.push(snapshot());
    $('challenge-result').scrollIntoView({behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'nearest'});
  }
  const observedOptions=[],constructedOptions=[];
  cases.forEach((c,i)=>(isObserved(c)?observedOptions:constructedOptions).push(`<option value="${i}">${escapeHTML(caseTitle(c).replace(/\s*\|\s*\d+\s*inputs?\s*$/i,''))} · ${c.candidates.length} inputs</option>`));
  $('case-select').innerHTML=(observedOptions.length?`<optgroup label="Observed development pools">${observedOptions.join('')}</optgroup>`:'')+(constructedOptions.length?`<optgroup label="Constructed mechanisms">${constructedOptions.join('')}</optgroup>`:'');
  $('case-select').addEventListener('change',()=>startCase(Number($('case-select').value)));
  $('restart-case').addEventListener('click',()=>startCase(session.index));
  $('retain-all').addEventListener('click',()=>{if(session.finished)return;session.retained=new Set(cases[session.index].candidates.map(d=>d.id));event('retain_all',{referenceQueriesAdded:0});$('challenge-message').textContent='All inputs retained. No reference reveal was added. Query budget and downstream workload are separate.';renderChallenge();});
  $('retain-cheapest').addEventListener('click',()=>{if(session.finished)return;const id=cheapWinner(cases[session.index]);session.retained=new Set([id]);session.nominee=id;event('retain_model_top_one',{candidateId:id});$('challenge-message').textContent='M3GNet’s top-ranked input is nominated and retained. No reference label was used for this choice.';renderChallenge();});
  $('finish-challenge').addEventListener('click',finishChallenge);
  $('export-json').addEventListener('click',()=>download(`erkidu-session-${session.caseId}.json`,JSON.stringify({exportedAt:new Date().toISOString(),current:snapshot(),completedOrAbandoned:history},null,2),'application/json'));
  $('export-csv').addEventListener('click',()=>{const s=snapshot();const cell=v=>`"${String(v??'').replace(/"/g,'""')}"`;const rows=[['case','evidence_kind','candidate','MACE_gap_meV_atom','CHGNet_gap_meV_atom','M3GNet_gap_meV_atom','reference_energy_eV_atom','reference_visibility','retained','nominee','evaluation_competitive','queries_used']];for(const d of s.candidateEvidence)rows.push([s.caseId,s.evidenceKind,d.id,d.modelGapsMeVAtom.MACE,d.modelGapsMeVAtom.CHGNet,d.modelGapsMeVAtom.M3GNet,d.referenceEnergyEVAtom,d.referenceVisibility,s.retainedIds.includes(d.id),s.nominee===d.id,s.finished?s.evaluation.competitiveIds.includes(d.id):'',s.queriedIds.length]);download(`erkidu-session-${session.caseId}.csv`,rows.map(r=>r.map(cell).join(',')).join('\r\n'),'text/csv;charset=utf-8');});
  startCase(0);

  // Analytic double-well mechanism. The exact equations are visible in the page.
  const view={yaw:320*Math.PI/180,pitch:52*Math.PI/180,zoom:1,panX:0,panY:0};
  const canvas=$('landscape-canvas');
  const ctx=canvas.getContext('2d');
  const probes={left:{x:-1,y:0},right:{x:1,y:0},barrier:{x:0,y:0},shoulder:{x:.5,y:.3}};
  let drawPending=false;
  const potential=(x,y)=>(x*x-1)**2+.45*y*y;
  const offset=x=>15*x/8-5*x**3/4+3*x**5/8;
  const offsetFirst=x=>15/8-15*x*x/4+15*x**4/8;
  const offsetSecond=x=>-15*x/2+15*x**3/2;
  function mechanism(x,y,b,c){const v=potential(x,y);const fx=-4*x*(x*x-1),fy=-.9*y;const modelFx=(1+c)*fx-b*offsetFirst(x),modelFy=(1+c)*fy;return {referenceV:v,modelV:(1+c)*v+b*offset(x),referenceForce:[fx,fy],modelForce:[modelFx,modelFy],forceError:Math.hypot(modelFx-fx,modelFy-fy),referenceHxx:12*x*x-4,modelHxx:(1+c)*(12*x*x-4)+b*offsetSecond(x),referenceHyy:.9,modelHyy:(1+c)*.9};}
  function updateMechanism(){const b=Number($('energy-bias').value),c=Number($('curvature-bias').value),probe=probes[$('probe-location').value],m=mechanism(probe.x,probe.y,b,c);$('energy-bias-value').textContent=numeric(b,2);$('curvature-bias-value').textContent=`${c>=0?'+':''}${numeric(c*100,0)}%`;
    const items=[['Model disagreement','0.000'],['Reference force',`(${numeric(m.referenceForce[0],3)}, ${numeric(m.referenceForce[1],3)})`],['Model force',`(${numeric(m.modelForce[0],3)}, ${numeric(m.modelForce[1],3)})`],['Force error magnitude',numeric(m.forceError,3)],['Reference / model Hxx',`${numeric(m.referenceHxx,2)} / ${numeric(m.modelHxx,2)}`],['Model right−left basin gap',numeric(2*b,3)]];
    $('probe-metrics').innerHTML=items.map(([label,value])=>`<div><dt>${label}</dt><dd>${value}</dd></div>`).join('');
    const center=$('probe-location').value==='left'||$('probe-location').value==='right';
    $('landscape-finding').textContent=center&&c===0&&b!==0?'Same local forces and curvature. Different basin energies.':m.forceError>1e-8?'The models agree exactly. Their forces can still be wrong.':b===0&&c===0?'All surfaces match in this constructed setting.':'Force agreement at a point does not certify the landscape.';
    $('landscape-detail').textContent=`Probe (${probe.x}, ${probe.y}) · shared bias ${numeric(b,2)} · curvature change ${numeric(c*100,0)}%. All energy and coordinate units are normalized.`;
    requestDraw();
  }
  function requestDraw(){if(drawPending)return;drawPending=true;requestAnimationFrame(()=>{drawPending=false;drawLandscape();});}
  function drawLandscape(){if(!ctx)return;const rect=canvas.parentElement.getBoundingClientRect();const width=rect.width,height=rect.height;const ratio=Math.min(window.devicePixelRatio||1,2);if(canvas.width!==Math.round(width*ratio)||canvas.height!==Math.round(height*ratio)){canvas.width=Math.round(width*ratio);canvas.height=Math.round(height*ratio);}ctx.setTransform(ratio,0,0,ratio,0,0);ctx.clearRect(0,0,width,height);
    const b=Number($('energy-bias').value),c=Number($('curvature-bias').value),scale=Math.min(width/4.4,height/3.5)*view.zoom;
    const project=(x,y,z)=>{const rx=x*Math.cos(view.yaw)-y*Math.sin(view.yaw),ry=x*Math.sin(view.yaw)+y*Math.cos(view.yaw);return {x:width*.5+rx*scale+view.panX,y:height*.58+(ry*Math.sin(view.pitch)-z*.72*Math.cos(view.pitch))*scale+view.panY,depth:ry*Math.cos(view.pitch)+z*.72*Math.sin(view.pitch)};};
    const line=(a,d,color,widthLine=1,dash=[])=>{ctx.beginPath();ctx.strokeStyle=color;ctx.lineWidth=widthLine;ctx.setLineDash(dash);ctx.moveTo(a.x,a.y);ctx.lineTo(d.x,d.y);ctx.stroke();ctx.setLineDash([]);};
    const base=-1.2;
    for(let i=-3;i<=3;i++){const v=i*.5;line(project(-1.5,v,base),project(1.5,v,base),'rgba(115,151,178,.13)');line(project(v,-1.5,base),project(v,1.5,base),'rgba(115,151,178,.13)');}
    const surfaces=[];if($('show-reference').checked)surfaces.push({name:'reference',color:[118,231,228],v:potential});if($('show-model').checked)surfaces.push({name:'model',color:[255,203,120],v:(x,y)=>(1+c)*potential(x,y)+b*offset(x)});
    const polygons=[];const nx=34,ny=26;
    for(const surface of surfaces){for(let i=0;i<nx;i++){for(let j=0;j<ny;j++){const x1=-1.45+i*2.9/nx,x2=-1.45+(i+1)*2.9/nx,y1=-1.1+j*2.2/ny,y2=-1.1+(j+1)*2.2/ny;const points=[[x1,y1],[x2,y1],[x2,y2],[x1,y2]].map(([x,y])=>project(x,y,surface.v(x,y)));polygons.push({points,color:surface.color,depth:points.reduce((s,p)=>s+p.depth,0)/4,name:surface.name});}}}
    polygons.sort((a,d)=>a.depth-d.depth);
    for(const poly of polygons){ctx.beginPath();poly.points.forEach((p,i)=>i?ctx.lineTo(p.x,p.y):ctx.moveTo(p.x,p.y));ctx.closePath();ctx.fillStyle=`rgba(${poly.color.join(',')},${poly.name==='reference'?.035:.055})`;ctx.strokeStyle=`rgba(${poly.color.join(',')},${poly.name==='reference'?.4:.48})`;ctx.lineWidth=.65;ctx.fill();ctx.stroke();}
    const axisOrigin=project(-1.55,-1.2,base);const axes=[{p:project(1.65,-1.2,base),label:'x'},{p:project(-1.55,1.3,base),label:'y'},{p:project(-1.55,-1.2,2.3),label:'V'}];ctx.font='13px ui-monospace, monospace';ctx.fillStyle='#a8b8ca';for(const a of axes){line(axisOrigin,a.p,'rgba(168,184,202,.5)');ctx.fillText(a.label,a.p.x+6,a.p.y+5);}
    const probe=probes[$('probe-location').value];const m=mechanism(probe.x,probe.y,b,c);const pv=project(probe.x,probe.y,m.referenceV),pm=project(probe.x,probe.y,m.modelV);if($('show-reference').checked&&$('show-model').checked)line(pv,pm,'rgba(242,246,252,.65)',1,[3,4]);const dot=(p,color)=>{ctx.beginPath();ctx.arc(p.x,p.y,5,0,2*Math.PI);ctx.fillStyle=color;ctx.fill();ctx.strokeStyle='#081320';ctx.lineWidth=1.5;ctx.stroke();};if($('show-reference').checked)dot(pv,'#76e7e4');if($('show-model').checked)dot(pm,'#ffcb78');
    ctx.font='12px ui-monospace, monospace';for(const x of [-1,1]){const p=project(x,0,potential(x,0));ctx.fillStyle='#c9d5e2';ctx.fillText(x<0?'left well':'right well',p.x-25,p.y+24);}
  }
  ['energy-bias','curvature-bias','probe-location','show-reference','show-model'].forEach(id=>$(id).addEventListener('input',updateMechanism));
  const controls=[['view-yaw','yaw',v=>v*Math.PI/180],['view-pitch','pitch',v=>v*Math.PI/180],['view-zoom','zoom',v=>v],['view-pan-x','panX',v=>v],['view-pan-y','panY',v=>v]];
  controls.forEach(([id,key,map])=>$(id).addEventListener('input',()=>{view[key]=map(Number($(id).value));requestDraw();}));
  function syncView(){ $('view-yaw').value=((view.yaw*180/Math.PI)%360+360)%360;$('view-pitch').value=view.pitch*180/Math.PI;$('view-zoom').value=view.zoom;$('view-pan-x').value=view.panX;$('view-pan-y').value=view.panY;}
  let drag=null;
  canvas.addEventListener('pointerdown',e=>{drag={x:e.clientX,y:e.clientY,pan:e.shiftKey||e.button===2};canvas.setPointerCapture(e.pointerId);});
  canvas.addEventListener('pointermove',e=>{if(!drag)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(drag.pan){view.panX=Math.max(-150,Math.min(150,view.panX+dx));view.panY=Math.max(-100,Math.min(100,view.panY+dy));}else{view.yaw+=dx*.008;view.pitch=Math.max(15*Math.PI/180,Math.min(75*Math.PI/180,view.pitch+dy*.006));}drag.x=e.clientX;drag.y=e.clientY;syncView();requestDraw();});
  ['pointerup','pointercancel','lostpointercapture'].forEach(type=>canvas.addEventListener(type,()=>{drag=null;}));canvas.addEventListener('contextmenu',e=>e.preventDefault());
  canvas.addEventListener('wheel',e=>{if(document.activeElement===canvas||e.ctrlKey||e.metaKey)return;e.preventDefault();view.zoom=Math.max(.6,Math.min(1.8,view.zoom*(e.deltaY>0?.95:1.05)));syncView();requestDraw();},{passive:false});
  $('reset-view').addEventListener('click',()=>{Object.assign(view,{yaw:320*Math.PI/180,pitch:52*Math.PI/180,zoom:1,panX:0,panY:0});syncView();requestDraw();});
  $('landscape-fullscreen').addEventListener('click',async()=>{const stage=canvas.closest('.landscape-stage');try{if(document.fullscreenElement)await document.exitFullscreen();else await stage.requestFullscreen();}catch{$('landscape-fullscreen').textContent='Use browser zoom';}});
  document.addEventListener('fullscreenchange',()=>{$('landscape-fullscreen').textContent=document.fullscreenElement?'Collapse':'Expand';requestDraw();});
  new ResizeObserver(requestDraw).observe(canvas.parentElement);updateMechanism();

  // Observed frontier: labels and workload counts remain distinct from runtime cost.
  const research=window.ERKIDU_RESEARCH||null;
  let observedRows=research?.observed?.frontiers||[];
  const svgNS='http://www.w3.org/2000/svg';
  function sEl(type,attrs={},text=''){const node=document.createElementNS(svgNS,type);for(const [key,val] of Object.entries(attrs))node.setAttribute(key,String(val));if(text!=='')node.textContent=text;return node;}
  function policyName(row){if(row.label)return row.label;if(row.name)return row.name;const models={mace:'MACE',chgnet:'CHGNet',m3gnet:'M3GNet'};const model=models[row.model]||row.model;if(row.family==='retain_all')return 'Retain all inputs';if(row.family==='top_k')return `${model} top ${row.k===1?'one':row.k}`;if(row.window_eV_atom!==null&&row.window_eV_atom!==undefined)return `${model||'Three-model union'} window · ${numeric(row.window_eV_atom*1000,1)} meV/atom`;const p=row.policy||row.id||'';return String(p).replace(/_/g,' ');}
  function splitStats(row){const split=$('evidence-split').value;return row.by_split?.[split]||row.by_split?.[split==='calibration'?'cal':split==='shift_li'?'shift':'missing']||null;}
  function drawFrontier(){const chart=$('frontier-chart');if(!observedRows.length){chart.hidden=true;$('frontier-detail').innerHTML='<h3>Detailed replay evidence pending</h3><p>The interactive challenge remains available. This panel will display executed results only when the verified research bundle is attached.</p>';$('research-availability').innerHTML='<p>No frontier results have been invented or substituted.</p>';return;}chart.hidden=false;
    let selected=Number($('evidence-policy').value)||0;if(selected>=observedRows.length)selected=0;const row=observedRows[selected],stats=splitStats(row);const width=Math.max(220,Math.round(chart.parentElement.getBoundingClientRect().width)),height=350,left=62,right=width-18,top=24,bottom=height-60;chart.setAttribute('viewBox',`0 0 ${width} ${height}`);chart.replaceChildren();const x=v=>left+v*(right-left),y=v=>bottom-v*(bottom-top);
    chart.append(sEl('title',{},'Candidate retention workload versus complete competitive-set retention'));chart.append(sEl('desc',{},'Each point is one deterministic screen. The horizontal axis is retained input fraction. The vertical axis is the proportion of pools preserving all competitive inputs.'));
    for(const tick of [0,.25,.5,.75,1]){chart.append(sEl('line',{x1:left,x2:right,y1:y(tick),y2:y(tick),class:'chart-grid'}));chart.append(sEl('text',{x:left-10,y:y(tick)+4,'text-anchor':'end',class:'chart-axis'},`${Math.round(tick*100)}%`));}
    for(const tick of [0,.5,1])chart.append(sEl('text',{x:x(tick),y:bottom+25,'text-anchor':tick===0?'start':tick===1?'end':'middle',class:'chart-axis'},`${tick*100}%`));
    chart.append(sEl('text',{x:left,y:13,class:'chart-label'},'Complete-set retention'));chart.append(sEl('text',{x:(left+right)/2,y:height-6,'text-anchor':'middle',class:'chart-label'},'Inputs retained · workload proxy'));
    observedRows.forEach((r,i)=>{const st=splitStats(r);if(!st)return;const active=i===selected;const point=sEl('circle',{cx:x(st.retained_fraction),cy:y(st.full_retention_rate),r:active?7:4.5,fill:active?'#ffcb78':r.pareto?'#76e7e4':'#708ba4',opacity:active?1:.7,class:'point-button',tabindex:0,role:'button','aria-label':`${policyName(r)}: ${percent(st.full_retention_rate)} complete retention, ${percent(st.retained_fraction)} inputs retained`});point.append(sEl('title',{},`${policyName(r)} · ${percent(st.full_retention_rate)} complete retention · ${percent(st.retained_fraction)} workload`));point.addEventListener('click',()=>{$('evidence-policy').value=i;drawFrontier();});point.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();$('evidence-policy').value=i;drawFrontier();}});chart.append(point);});
    if(!stats){$('frontier-detail').innerHTML='<h3>No data for this partition</h3><p>Choose another recorded partition.</p>';return;}
    $('frontier-detail').innerHTML=`<p class="research-tag">${row.pareto?'ON THE ALL-POOLS FRONTIER':'DETERMINISTIC SCREEN'}</p><h3>${escapeHTML(policyName(row))}</h3><dl><div><dt>Pools with any ≤20 meV/atom input</dt><dd>${stats.acceptable_candidate_presence_pools??'—'} / ${stats.pools}</dd></div><div><dt>Pools retaining an exact reference minimum</dt><dd>${stats.winner_retention_pools} / ${stats.pools}</dd></div><div><dt>Pools with every competitive input</dt><dd>${stats.full_retention_pools} / ${stats.pools}</dd></div><div><dt>Competitive inputs retained</dt><dd>${stats.retained_competitive_candidates} / ${stats.competitive_candidates}</dd></div><div><dt>Total inputs retained</dt><dd>${stats.retained} / ${stats.candidates}</dd></div></dl><p>${stats.excluded_competitive_candidates} competitive inputs omitted. These recorded inputs are not necessarily distinct relaxed phases.</p>`;
    const cohort=research.observed.cohort||{};const source=research.metadata?.sourceCommit||lab.sourceCommit||'';$('research-availability').innerHTML=`<p>Retrospective deterministic replay · source ${escapeHTML(source.slice(0,12))}${cohort.pools?` · ${cohort.pools} pools`:''}. Historical partitions have been exposed. Model gaps and reference labels come from separate relaxed calculations.</p>`;
  }
  if(observedRows.length){$('evidence-policy').innerHTML=observedRows.map((r,i)=>`<option value="${i}">${escapeHTML(policyName(r))}</option>`).join('');const top1=observedRows.findIndex(r=>/m3gnet/i.test(r.model||policyName(r))&&(r.k===1||/top.?1|top one|top_one/i.test(policyName(r))));if(top1>=0)$('evidence-policy').value=top1;const s=observedRows[top1>=0?top1:0]?.by_split?.all;if(s&&s.acceptable_candidate_presence_pools!==undefined){$('evidence-headline').textContent=`${s.acceptable_candidate_presence_pools} / ${s.pools}`;$('evidence-summary').textContent=`${policyName(observedRows[top1>=0?top1:0])} finds a candidate within 20 meV/atom of the reference minimum in ${s.acceptable_candidate_presence_pools} pools. It preserves every competitive input in ${s.full_retention_pools}. The endpoint changes the interpretation.`;}else{$('evidence-headline').textContent='Two objectives';$('evidence-summary').textContent='Threshold success, exact-minimum retention, and complete-set retention answer different scientific questions.';}}else{$('evidence-headline').textContent='Two objectives';$('evidence-summary').textContent='Winner success and complete-set retention evaluate different decisions. Verified frontier results appear here when the research bundle is present.';}
  $('evidence-policy').addEventListener('change',drawFrontier);$('evidence-split').addEventListener('change',drawFrontier);new ResizeObserver(drawFrontier).observe($('frontier-chart').parentElement);drawFrontier();
  const scenarios=research?.synthetic?.scenarios||[];
  function drawStress(){
    const chart=$('stress-chart');
    if(!scenarios.length){chart.hidden=true;$('stress-scenario').disabled=true;$('stress-scenario').innerHTML='<option>Executed bundle not attached</option>';$('stress-detail').innerHTML='<p>Only executed, documented simulation results will be shown here.</p>';return;}
    const sc=scenarios[Number($('stress-scenario').value)||0];
    $('stress-assumption').textContent=sc.calibration_assumption||'';
    const rows=sc.rows||[],policies=['boundary','widest','cheap_top','random'].filter(p=>rows.some(r=>r.policy===p));
    const budgets=[...new Set(rows.filter(r=>r.policy!=='retain_all').map(r=>r.budget))].sort((a,b)=>a-b);
    const displayBudget=Number($('stress-budget').value),metric=$('stress-metric').value;
    const colors=['#76e7e4','#ffcb78','#b6a4ff','#a8b8ca'];
    const names={boundary:'Interval-boundary score',widest:'Widest interval',cheap_top:'Lowest predicted energy',random:'Seeded random'};
    const metricLabels={mean_total_queries_if_verify_shortlist:'Total verification queries',mean_retained_candidates:'Mean retained inputs',full_retention_rate:'Complete-set retention',coverage_rate:'Simultaneous bound coverage'};
    const isRate=metric.endsWith('_rate');
    const relevant=rows.filter(r=>policies.includes(r.policy)&&Number.isFinite(r[metric]));
    const maximum=isRate?1:Math.max(1,Math.ceil(Math.max(...relevant.map(r=>r[metric]))*1.08));
    const width=Math.max(220,Math.round(chart.getBoundingClientRect().width||chart.parentElement.getBoundingClientRect().width)),height=330,left=60,right=width-20,top=32,bottom=height-58;
    chart.setAttribute('viewBox',`0 0 ${width} ${height}`);chart.replaceChildren();
    const maxBudget=Math.max(...budgets,1),x=b=>left+b/maxBudget*(right-left),y=v=>bottom-v/maximum*(bottom-top);
    chart.append(sEl('title',{},`Executed simulation: ${metricLabels[metric]} by reference-query budget`));
    for(const tick of [0,maximum/2,maximum]){chart.append(sEl('line',{x1:left,x2:right,y1:y(tick),y2:y(tick),class:'chart-grid'}));chart.append(sEl('text',{x:left-8,y:y(tick)+4,'text-anchor':'end',class:'chart-axis'},isRate?`${tick*100}%`:numeric(tick,Number.isInteger(tick)?0:1)));}
    for(const b of budgets)chart.append(sEl('text',{x:x(b),y:bottom+23,'text-anchor':b===0?'start':b===maxBudget?'end':'middle',class:'chart-axis'},b));
    const shortMetricLabels={mean_total_queries_if_verify_shortlist:'Verification queries',mean_retained_candidates:'Mean retained inputs',full_retention_rate:'Complete-set retention',coverage_rate:'Bound coverage'};
    chart.append(sEl('text',{x:left,y:16,class:'chart-label'},width<340?shortMetricLabels[metric]:metricLabels[metric]));
    chart.append(sEl('text',{x:(left+right)/2,y:height-5,'text-anchor':'middle',class:'chart-label'},'Reference-query budget'));
    chart.append(sEl('line',{x1:x(displayBudget),x2:x(displayBudget),y1:top,y2:bottom,stroke:'#8099ad','stroke-width':1,'stroke-dasharray':'3 5'}));
    policies.forEach((policy,i)=>{
      const rs=rows.filter(r=>r.policy===policy).sort((a,b)=>a.budget-b.budget);
      const path=rs.map((r,j)=>`${j?'L':'M'}${x(r.budget)},${y(r[metric])}`).join(' ');
      chart.append(sEl('path',{d:path,fill:'none',stroke:colors[i],'stroke-width':2,'stroke-dasharray':i>1?'5 4':''}));
      rs.forEach(r=>{const p=sEl('circle',{cx:x(r.budget),cy:y(r[metric]),r:r.budget===displayBudget?5.5:3,fill:colors[i]});p.append(sEl('title',{},`${names[policy]}, budget ${r.budget}: ${isRate?percent(r[metric]):numeric(r[metric],3)} ${metricLabels[metric].toLowerCase()}`));chart.append(p);});
    });
    const zero=rows.find(r=>r.policy==='boundary'&&r.budget===0),retainAll=rows.find(r=>r.policy==='retain_all'),boundary=rows.find(r=>r.policy==='boundary'&&r.budget===displayBudget);
    const tableRow=(r,label,color,baseline=false)=>r?`<tr class="${baseline?'baseline-row':''}"><td data-label="Policy">${color?`<span class="policy-line" style="background:${color}"></span>`:''}${escapeHTML(label)}</td><td data-label="Full-set retention">${percent(r.full_retention_rate)}</td><td data-label="Retained inputs">${numeric(r.mean_retained_candidates,3)}</td><td data-label="Queries purchased">${numeric(r.mean_reference_queries,0)}</td><td data-label="Unqueried retained">${numeric(r.mean_unqueried_retained_candidates,3)}</td><td data-label="Total verification">${numeric(r.mean_total_queries_if_verify_shortlist,3)}</td></tr>`:'';
    let finding='';
    if(boundary&&zero){
      const shrinks=boundary.mean_retained_candidates<zero.mean_retained_candidates-1e-9;
      const more=boundary.mean_total_queries_if_verify_shortlist>zero.mean_total_queries_if_verify_shortlist+1e-9;
      finding=displayBudget===0?`The zero-query screen retains ${numeric(zero.mean_retained_candidates,3)} inputs on average. Retaining all keeps every input with no acquisition queries, but leaves all ${numeric(retainAll?.mean_retained_candidates||16,0)} for downstream verification.`:`At budget ${displayBudget}, the boundary score ${shrinks?'shrinks':'returns'} a ${numeric(boundary.mean_retained_candidates,3)}-input mean shortlist versus ${numeric(zero.mean_retained_candidates,3)} at zero queries. Total verification ${more?'rises':'changes'} from ${numeric(zero.mean_total_queries_if_verify_shortlist,3)} to ${numeric(boundary.mean_total_queries_if_verify_shortlist,3)} synthetic queries.`;
      const choices=rows.filter(r=>r.budget===displayBudget&&policies.includes(r.policy));
      const best=[...choices].sort((a,b)=>a.mean_total_queries_if_verify_shortlist-b.mean_total_queries_if_verify_shortlist)[0];
      if(best&&best.policy!=='boundary'&&best.mean_total_queries_if_verify_shortlist<boundary.mean_total_queries_if_verify_shortlist-1e-9)finding+=` ${names[best.policy]} uses ${numeric(best.mean_total_queries_if_verify_shortlist,3)} at this budget; its complete-retention rate is ${percent(best.full_retention_rate)}.`;
      if(sc.name==='misspecified_offset')finding+=` The boundary policy’s complete-retention rate is ${percent(boundary.full_retention_rate)}; invalid bounds can leave undetected omissions.`;
    }
    $('stress-detail').innerHTML=`<div class="stress-finding"><strong>${boundary&&zero&&boundary.mean_total_queries_if_verify_shortlist>zero.mean_total_queries_if_verify_shortlist+1e-9?'A smaller shortlist can cost more.':'Count both acquisition and remaining work.'}</strong><p>${finding}</p></div><h4>Budget ${displayBudget} · executed averages across ${boundary?.pools||256} constructed pools</h4><table class="stress-table"><thead><tr><th>Policy</th><th>Full-set retention</th><th>Retained inputs</th><th>Queries purchased</th><th>Unqueried retained</th><th>Total verification</th></tr></thead><tbody>${policies.map((p,i)=>tableRow(rows.find(r=>r.policy===p&&r.budget===displayBudget),names[p],colors[i])).join('')}${tableRow(zero,'Zero-query interval screen',null,true)}${tableRow(retainAll,'Retain all · zero queries',null,true)}</tbody></table><p class="small-note" style="margin-top:18px">The graph compares the four acquisition policies. The table also includes both zero-query baselines. Shortlists are workload counts; total verification is exact synthetic query accounting, not measured chemical compute expense.</p>`;
  }
  if(scenarios.length)$('stress-scenario').innerHTML=scenarios.map((s,i)=>`<option value="${i}">${escapeHTML(s.title||s.name)}</option>`).join('');
  ['stress-scenario','stress-budget','stress-metric'].forEach(id=>$(id).addEventListener('change',drawStress));new ResizeObserver(drawStress).observe($('stress-chart').parentElement);drawStress();
  const sources=[{label:'Pinned Erkidu source and recorded evidence',url:`https://github.com/hasan1s7/adaptive-quantum-chemistry/tree/${lab.sourceCommit||'main'}`},{label:'Matbench Discovery: decision-level crystal stability evaluation',url:'https://doi.org/10.1038/s42256-025-01055-1'},{label:'Systematic softening in universal machine learning interatomic potentials',url:'https://doi.org/10.1038/s41524-024-01500-6'},{label:'On-the-fly active learning of Bayesian force fields',url:'https://doi.org/10.1038/s41524-020-0283-z'}];$('source-links').innerHTML=sources.map(s=>`<a href="${safeURL(s.url)}" target="_blank" rel="noopener">${escapeHTML(s.label)}</a>`).join('');

  const route=[{id:'evidence',title:'Let the simple baseline challenge the thesis.',description:'Inspect M3GNet top one. Separate “find any competitive input” from “preserve every competitive input.”',time:'0–2 MIN'},{id:'challenge',title:'Commit to a decision before the reveal.',description:'Start the tin-oxide pool. Nominate an input, retain a shortlist, and choose at most two reference reveals.',time:'2–4 MIN'},{id:'challenge',title:'Reveal what the winner metric missed.',description:'Finish and reveal. Inspect omitted competitive inputs. Ask whether the downstream decision values those inputs as distinct outcomes.',time:'4–5 MIN'},{id:'landscape',title:'Expose a common model blind spot.',description:'At a well center, move shared basin bias with curvature bias at zero. Then inspect the shoulder.',time:'5–7 MIN'},{id:'evidence',title:'Test the assumptions, not just the score.',description:'Compare the observed workload frontier and synthetic uncertainty scenarios. An omitted assumption can invalidate a risk claim.',time:'7–8 MIN'},{id:'briefing',title:'Choose the experiment that could prove us wrong.',description:'Record one buyer, one chemical decision, one failure tolerance, one compatible reference protocol, and one owned deliverable.',time:'8–10 MIN'}];let routeIndex=-1;
  function showRoute(i){routeIndex=Math.max(0,Math.min(route.length-1,i));const r=route[routeIndex];$('route-panel').hidden=false;$('route-count').textContent=`${r.time} · STOP ${routeIndex+1} OF ${route.length}`;$('route-title').textContent=r.title;$('route-description').textContent=r.description;$('route-back').disabled=routeIndex===0;$('route-next').textContent=routeIndex===route.length-1?'Finish route':'Next stop';$(r.id).scrollIntoView({behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'});}
  ['start-route','start-route-bottom'].forEach(id=>$(id).addEventListener('click',()=>showRoute(0)));$('route-back').addEventListener('click',()=>showRoute(routeIndex-1));$('route-next').addEventListener('click',()=>{if(routeIndex===route.length-1){$('route-panel').hidden=true;routeIndex=-1;}else showRoute(routeIndex+1);});$('route-close').addEventListener('click',()=>{$('route-panel').hidden=true;routeIndex=-1;});
  $('decision-form').addEventListener('submit',e=>{e.preventDefault();const form=new FormData(e.currentTarget);const notes=Object.fromEntries(form.entries());download('erkidu-research-decisions.json',JSON.stringify({schema:'erkidu.call.decisions.v1',exportedAt:new Date().toISOString(),decisions:notes,status:'Discussion notes; not commitments confirmed by another person'},null,2),'application/json');});
  window.ErkiduLab={getSessionSnapshot:()=>snapshot(),analyticMechanism:mechanism,scoreCase:(index,retainedIds,nominee)=>computeScore(cases[index],{retained:new Set(retainedIds),queried:new Set(),nominee}),caseCount:cases.length};
})();

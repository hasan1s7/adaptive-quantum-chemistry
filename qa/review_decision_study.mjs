#!/usr/bin/env node
/** Internal record/UI consistency checks. No electronic-structure jobs run here. */
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';

const root=fileURLToPath(new URL('../',import.meta.url));
const files={
  frontend:'dist/decision-study.js',
  page_data:'dist/decision-study-data.json',
  molecular_analysis:'research/basis_stress_2026_11_29/analysis.json',
  certificate_bundle:'research/hamiltonian_certificates_2026_11_29/results/dashboard_bundle.json'
};
const missing=Object.values(files).filter(file=>!fs.existsSync(path.join(root,file)));
if(missing.length){
  console.error('Final-record QA is not ready. Required inputs are missing: '+missing.join(', '));
  process.exit(2);
}
const bytes=Object.fromEntries(Object.entries(files).map(([key,file])=>[key,fs.readFileSync(path.join(root,file))]));
const sha=value=>crypto.createHash('sha256').update(value).digest('hex');
const page=JSON.parse(bytes.page_data),analysis=JSON.parse(bytes.molecular_analysis),certificateSource=JSON.parse(bytes.certificate_bundle);
const context=vm.createContext({TextDecoder,Uint8Array,AbortController,crypto:crypto.webcrypto});
vm.runInContext(bytes.frontend.toString('utf8'),context,{filename:files.frontend});
const api=context.ErkiduDecisionStudy;
const plain=value=>JSON.parse(JSON.stringify(value));
const sorted=value=>Array.from(value).sort((a,b)=>typeof a==='number'?a-b:String(a).localeCompare(String(b)));
const close=(actual,expected,tolerance=1e-10)=>assert.ok(Number.isFinite(actual)&&Number.isFinite(expected)&&Math.abs(actual-expected)<=tolerance,`${actual} differs from ${expected}`);
const checks=[];
async function check(category,name,fn){
  try{await fn();checks.push({category,name,passed:true});}
  catch(error){checks.push({category,name,passed:false,error:error.message});}
}
const recordKey=r=>`${r.basis}|${r.method}|${r.angle_deg??r.angle_degree}`;
const policyKey=p=>[p.source_basis,p.reference_basis,p.reference_method,p.delta_kcal_mol,p.policy_kind,p.method??'',p.k??''].join('|');
const publishedRecords=api.normalizeRecords(page.basis?.records||[]);
const publishedPolicies=page.basis?.policies||[];
const sourcePolicies=analysis.policies||[];
const sourcePolicyMap=new Map(sourcePolicies.map(p=>[policyKey(p),p]));
await check('source_identity','Published molecular records preserve source energies, convergence, timings, and diagnostics',()=>{
  const source=new Map(analysis.records.map(r=>[recordKey(r),r]));
  assert.equal(source.size,analysis.records.length,'Source record keys are not unique.');
  assert.equal(publishedRecords.length,analysis.records.length);
  assert.equal(new Set(publishedRecords.map(r=>`${r.basis}|${r.method}|${r.angle}`)).size,publishedRecords.length);
  for(const r of publishedRecords){
    const s=source.get(`${r.basis}|${r.method}|${r.angle}`);assert.ok(s,`Unmatched published record ${r.basis}/${r.method}/${r.angle}`);
    assert.equal(r.total,s.total_energy_hartree??s.energy_hartree??null);
    assert.equal(r.converged,s.converged===true);
    assert.equal(r.seconds,s.wall_seconds??null);
    assert.equal(r.internal,s.stability?.internal??null);
    assert.equal(r.external,s.stability?.external??null);
    assert.equal(r.t1,s.cc_diagnostics?.T1??null);
    assert.equal(r.d1,s.cc_diagnostics?.D1??null);
    assert.equal(r.triples,s.triples_correction_hartree??null);
    assert.equal(r.reference_workflow_wall_seconds??null,s.reference_workflow_wall_seconds??null);
  }
});
await check('source_identity','Every final molecular policy is published once',()=>{
  assert.ok(sourcePolicies.length>0);assert.equal(sourcePolicyMap.size,sourcePolicies.length);
  assert.equal(publishedPolicies.length,sourcePolicies.length);
  assert.deepEqual(sorted(publishedPolicies.map(policyKey)),sorted(sourcePolicies.map(policyKey)));
});
const policyOutcomes=[];
for(const p of publishedPolicies){
  const key=policyKey(p);
  await check('molecular_policy',key,()=>{
    const source=sourcePolicyMap.get(key);assert.ok(source,'Published policy has no source-analysis counterpart.');
    for(const field of ['angles_deg','retained_angles_deg','competitive_angles_deg','omitted_competitive_angles_deg'])assert.deepEqual(p[field],source[field],`Published ${field} differs from analysis.`);
    const rule=p.policy_kind==='top_k'?`top${p.k}`:p.policy_kind==='retain_all'?'all':p.policy_kind;
    const result=api.deriveComparison(publishedRecords,{basis:p.source_basis,method:p.method||'PBE0',referenceBasis:p.reference_basis,referenceMethod:p.reference_method,delta:p.delta_kcal_mol,rule},analysis.hartree_to_kcal_mol,analysis.anchor_angle_deg??90);
    assert.equal(result.available,true,result.reason);
    assert.deepEqual(sorted(result.angles),sorted(source.angles_deg));
    assert.deepEqual(sorted(result.retained),sorted(source.retained_angles_deg));
    assert.deepEqual(sorted(result.competitive),sorted(source.competitive_angles_deg));
    assert.deepEqual(sorted(result.omitted),sorted(source.omitted_competitive_angles_deg));
    assert.equal(result.retained.length,source.retained_count);
    assert.equal(result.angles.length,source.pool_size);
    assert.equal(result.competitive.length,source.competitive_count);
    assert.equal(result.competitive.length-result.omitted.length,source.competitive_retained_count);
    assert.equal(result.allComplete,source.complete_set_retained);
    assert.equal(result.referenceMinimumRetained,source.exact_minimum_retained);
    assert.equal(result.competitive.some(angle=>result.retained.includes(angle)),source.any_acceptable_retained);
    if(source.cost?.available){
      assert.deepEqual(p.cost,source.cost);
      const c=p.cost;
      close(c.total_component_replay_seconds,c.approximation_wall_seconds+c.retained_reference_workflow_seconds+c.policy_overhead_seconds);
      close(c.ratio_to_full_reference,c.total_component_replay_seconds/c.full_reference_baseline_seconds);
    }
    policyOutcomes.push({key,common_geometries:result.angles.length,retained:result.retained.length,competitive:result.competitive.length,omitted:plain(result.omitted)});
  });
}
const certificatePolicies=api.normalizeCertificatePolicies(page.certificates||{});
const sourceCertificatePolicies=[...(certificateSource.policies||[]).map(p=>({...p,verifier:'rational'})),...(certificateSource.integer_amendment?.policies||[]).map(p=>({...p,verifier:'integer'}))];
const certKey=p=>`${p.verifier}|${p.mode}|${p.delta_hartree}`;
const certMap=new Map(sourceCertificatePolicies.map(p=>[certKey(p),p]));
await check('source_identity','All eight recorded certificate policies and all 80 candidate decisions are published',()=>{
  assert.equal(sourceCertificatePolicies.length,8);assert.equal(certificatePolicies.length,8);
  assert.deepEqual(sorted(certificatePolicies.map(certKey)),sorted(sourceCertificatePolicies.map(certKey)));
  assert.equal(certificatePolicies.reduce((n,p)=>n+p.rows.length,0),80);
});
for(const policy of certificatePolicies){
  const key=certKey(policy),source=certMap.get(key);
  await check('certificate_policy',key,()=>{
    assert.ok(source);assert.equal(policy.rows.length,source.rows.length);
    const threshold=source.threshold_hartree??source.threshold?.approximate;
    assert.equal(policy.threshold,threshold);
    const numerator=source.threshold?.numerator??source.threshold_numerator;
    const denominator=source.threshold?.denominator??source.threshold_denominator;
    assert.equal(policy.exact,`${numerator}/${denominator}`);
    assert.equal(policy.incumbent_geometry_id,source.incumbent_geometry_id);
    assert.deepEqual(sorted(policy.rows.filter(r=>!r.certified).map(r=>r.id)),sorted(source.retained_geometry_ids));
    assert.equal(policy.rows.filter(r=>r.certified).length,source.excluded_count);
    assert.deepEqual(plain(policy.accounting),source.accounting);
    const a=policy.accounting;
    close(a.composed_pipeline_seconds,a.shared_rhf_and_integrals_seconds+(a.screening_matrix_setup_seconds??a.matrix_setup_seconds)+(a.observed_policy_and_verification_seconds??a.measured_new_policy_seconds)+a.retained_reference_seconds);
    close(a.pipeline_to_full_fci_ratio,a.composed_pipeline_seconds/a.composed_full_fci_seconds);
    const minimum=Math.min(...policy.rows.map(r=>r.reference));
    const competitive=policy.rows.filter(r=>r.reference<=minimum+policy.delta_hartree+1e-12);
    assert.equal(competitive.every(r=>!r.certified),source.all_reference_competitive_retained);
  });
  const rows=new Map((source?.rows||[]).map(r=>[r.id,r]));
  for(const row of policy.rows)await check('certificate_row',`${key}|${row.id}`,()=>{
    const s=rows.get(row.id);assert.ok(s);
    assert.equal(row.coordinate,s.coordinate);assert.equal(row.reference,s.reference_hartree);
    assert.equal(row.certified,s.exclusion_certified===true||s.certificate_valid===true);
    assert.equal(row.method,s.method);assert.equal(row.reconstructed,s.factorization_reconstruction??null);
    assert.equal(row.proofSeconds,s.proof_seconds);assert.equal(row.verificationSeconds,s.verification_seconds);
    assert.equal(row.hash,s.certificate_hash??null);assert.equal(row.dimension,s.dimension);
    if(row.certified){assert.equal(row.reconstructed,true);assert.match(row.hash,/^[a-f0-9]{64}$/);assert.ok(row.reference>policy.threshold-1e-12);}
    else assert.equal(row.hash,null);
  });
}
await check('export','CSV retains every absolute energy and raw numerical precision',()=>{
  const csv=api.csvString(publishedRecords),rows=[];let row=[],value='',quoted=false;
  for(let i=0;i<csv.length;i++){
    const c=csv[i];
    if(c==='"'){if(quoted&&csv[i+1]==='"'){value+='"';i++;}else quoted=!quoted;}
    else if(c===','&&!quoted){row.push(value);value='';}
    else if(c==='\n'&&!quoted){row.push(value.endsWith('\r')?value.slice(0,-1):value);rows.push(row);row=[];value='';}
    else value+=c;
  }
  assert.equal(quoted,false);assert.equal(rows.length,publishedRecords.length+1);
  const header=rows.shift(),column=header.indexOf('total_energy_hartree');assert.ok(column>=0);
  rows.forEach((r,index)=>{assert.equal(r.length,header.length);assert.equal(r[column],String(publishedRecords[index].total??''));});
});
const releaseFile=path.join(root,'dist/asset-manifest.json');
let releaseCheck='Not performed: no chunked decision-data asset appears in the current asset manifest.';
if(fs.existsSync(releaseFile)){
  const release=JSON.parse(fs.readFileSync(releaseFile)),request=release.archives?.['decision-study-data.json']?.request;
  if(request){
    await check('release','Immutable page-data chunks reconstruct the exact canonical final records',async()=>{
      const descriptor=JSON.parse(fs.readFileSync(path.join(root,'dist',request)));
      const fetcher=async relative=>({ok:true,status:200,arrayBuffer:async()=>{const b=fs.readFileSync(path.join(root,'dist',relative));return b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength);}});
      const reconstructed=await api.reconstructRecords(descriptor,fetcher);
      assert.equal(descriptor.sha256,sha(bytes.page_data));assert.deepEqual(plain(reconstructed),page);
      assert.ok(descriptor.parts.every(p=>p.bytes<=131072));
      const manifestHash=request.match(/\.([a-f0-9]{16})\.json$/)?.[1];assert.equal(sha(fs.readFileSync(path.join(root,'dist',request))).slice(0,16),manifestHash);
      const script=release.assets['decision-study.js'];assert.ok(script);
      assert.ok(fs.readFileSync(path.join(root,'dist',script.file),'utf8').includes(`const DATA_URL = '${request}';`));
      releaseCheck=`Verified ${descriptor.parts.length} immutable parts and the final payload SHA-256.`;
    });
  }
}
const result={
  schema_version:1,
  kind:'Internal software/record consistency QA; not external peer review, independent chemical validation, or browser/visual validation.',
  reproduction_command:'node qa/review_decision_study.mjs',
  harness_sha256:sha(fs.readFileSync(fileURLToPath(import.meta.url))),
  inputs:Object.fromEntries(Object.entries(files).map(([key,file])=>[key,{path:file,bytes:bytes[key].length,sha256:sha(bytes[key])}])),
  counts:{molecular_records:publishedRecords.length,published_molecular_policies:publishedPolicies.length,source_molecular_policies:sourcePolicies.length,cross_basis_policies:publishedPolicies.filter(p=>p.source_basis!==p.reference_basis).length,certificate_policies:certificatePolicies.length,certificate_decisions:certificatePolicies.reduce((n,p)=>n+p.rows.length,0),distinct_certificate_geometries:new Set(certificatePolicies.flatMap(p=>p.rows.map(r=>r.id))).size},
  release_check:releaseCheck,
  numerical_membership_allowances:{molecular_kcal_mol:api.EPS,certificate_reference_audit_hartree:1e-12,meaning:'Software membership/audit allowances only; neither enlarges the exact exclusion proof.'},
  passed:checks.filter(c=>c.passed).length,total:checks.length,status:checks.every(c=>c.passed)?'passed':'failed',checks,policy_outcomes:policyOutcomes
};
const output=path.join(root,'qa/review_decision_study_results.json');fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify({status:result.status,passed:result.passed,total:result.total,counts:result.counts,release_check:releaseCheck,output:path.relative(root,output),failures:checks.filter(c=>!c.passed)},null,2));
if(result.status!=='passed')process.exitCode=1;

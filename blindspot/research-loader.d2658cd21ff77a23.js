(() => {
  'use strict';
  const status = document.getElementById('data-load-status');
  const title = document.getElementById('data-load-title');
  const detail = document.getElementById('data-load-detail');
  const retry = document.getElementById('data-load-retry');
  const main = document.getElementById('top');
  retry.addEventListener('click', () => location.reload());

  function message(heading, description, isError = false) {
    status.hidden = false;
    status.setAttribute('role', isError ? 'alert' : 'status');
    title.textContent = heading;
    detail.textContent = description;
    retry.hidden = !isError;
  }

  async function readArchive(path) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 25000);
    try {
      const response = await fetch(new URL(path, document.baseURI), {
        credentials: 'same-origin',
        cache: 'no-cache',
        signal: controller.signal
      });
      if (!response.ok) throw new Error(`Data request failed (${response.status}).`);
      const bytes = new Uint8Array(await response.arrayBuffer());
      // Fetch may already decode a server's Content-Encoding. Inspect the body
      // rather than decompressing twice; .gz static assets normally retain magic.
      const isGzip = bytes.length >= 2 && bytes[0] === 0x1f && bytes[1] === 0x8b;
      let text;
      if (isGzip) {
        if (typeof DecompressionStream !== 'function') {
          throw new Error('This browser cannot unpack the compressed data archive.');
        }
        const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
        text = await new Response(stream).text();
      } else {
        text = new TextDecoder('utf-8', { fatal: true }).decode(bytes);
      }
      return JSON.parse(text);
    } finally {
      clearTimeout(timeout);
    }
  }

  function validCases(data) {
    return data && Array.isArray(data.cases) && data.cases.length > 0 &&
      data.cases.every(pool => Array.isArray(pool.candidates) && pool.candidates.length > 0 &&
        pool.candidates.every(candidate => candidate.id && Number.isFinite(candidate.reference) &&
          candidate.models && ['MACE', 'CHGNet', 'M3GNet'].every(model => Number.isFinite(candidate.models[model]))));
  }

  function validResearch(data) {
    return data && Array.isArray(data.observed?.frontiers) && data.observed.frontiers.length > 0 &&
      Array.isArray(data.synthetic?.scenarios) && data.synthetic.scenarios.length > 0;
  }

  function validElectronic(data) {
    return data && Array.isArray(data.records) && data.records.length > 0 &&
      Array.isArray(data.curves) && data.curves.length > 0 &&
      data.records.every(record => Number.isFinite(record.energy_hartree) &&
        Number.isFinite(record.reference_energy_hartree));
  }

  function startApplication() {
    return new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = 'app.2bccb9ee18c26048.js';
      script.onload = () => window.ErkiduLab ? resolve() : reject(new Error('The interactive application did not initialize.'));
      script.onerror = () => reject(new Error('The interactive application could not be loaded.'));
      document.body.appendChild(script);
    });
  }

  async function load() {
    message('Loading the research workbench…', 'Preparing the recorded candidate pools and executed electronic-structure results.');
    const results = await Promise.allSettled([
      readArchive('lab-data.json.gz?sha256=73964b1f8ec5d1c39d7777e1c87f6d3f2d5164dbf4edaccf712de16723e066fd'),
      readArchive('research-results.json.gz?sha256=9400c8fde1a3ed290f025b4b9d9aaf8caa0fb016fc4dbee51887ca687f9cf482'),
      readArchive('electronic-study.json.gz?sha256=80d95279dda9d83b5120aac386ef2f4e6e449d6514547010daaf43689e214ad4')
    ]);
    const caseResult = results[0];
    const researchResult = results[1];
    const electronicResult = results[2];
    if (caseResult.status !== 'fulfilled' || !validCases(caseResult.value)) {
      message('The candidate data could not be loaded.', 'The candidate-data workbench is unavailable. Retry loading, or open the readable research report below.', true);
      return { ready: false, cases: false, research: false };
    }

    window.ERKIDU_LAB_DATA = caseResult.value;
    const researchReady = researchResult.status === 'fulfilled' && validResearch(researchResult.value);
    if (researchReady) window.ERKIDU_RESEARCH = researchResult.value;
    else delete window.ERKIDU_RESEARCH;
    const electronicReady = electronicResult.status === 'fulfilled' && validElectronic(electronicResult.value);
    if (electronicReady) window.ERKIDU_ELECTRONIC_STRUCTURE = electronicResult.value;
    else delete window.ERKIDU_ELECTRONIC_STRUCTURE;

    try {
      await startApplication();
      main.inert = false;
      main.removeAttribute('aria-busy');
      if (researchReady && electronicReady) status.hidden = true;
      else message('Some research data could not be loaded.', 'Available datasets remain interactive. Retry for the complete workbench, or read the methods paper and archived report.', true);
      return { ready: true, cases: true, research: researchReady, electronic: electronicReady };
    } catch {
      message('The interactive workbench could not start.', 'Retry loading, or open the readable research report below.', true);
      return { ready: false, cases: true, research: researchReady };
    }
  }

  // A completion promise supports deployment checks. All displayed reference
  // values are recorded research outputs, available for direct inspection.
  window.ERKIDU_DATA_READY = load();
})();

(() => {
  'use strict';
  const status = document.getElementById('data-load-status');
  const title = document.getElementById('data-load-title');
  const detail = document.getElementById('data-load-detail');
  const retry = document.getElementById('data-load-retry');
  const main = document.getElementById('top');
  const startButton = document.getElementById('start-route');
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

  function startApplication() {
    return new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = 'app.js';
      script.onload = () => window.ErkiduLab ? resolve() : reject(new Error('The interactive application did not initialize.'));
      script.onerror = () => reject(new Error('The interactive application could not be loaded.'));
      document.body.appendChild(script);
    });
  }

  async function load() {
    message('Loading the research laboratory…', 'Preparing the recorded candidate pools and executed research results.');
    const results = await Promise.allSettled([
      readArchive('lab-data.json.gz'),
      readArchive('research-results.json.gz')
    ]);
    const caseResult = results[0];
    const researchResult = results[1];
    if (caseResult.status !== 'fulfilled' || !validCases(caseResult.value)) {
      message('The candidate data could not be loaded.', 'The interactive challenge is unavailable. Retry loading, or open the readable research report below.', true);
      return { ready: false, cases: false, research: false };
    }

    window.ERKIDU_LAB_DATA = caseResult.value;
    const researchReady = researchResult.status === 'fulfilled' && validResearch(researchResult.value);
    if (researchReady) window.ERKIDU_RESEARCH = researchResult.value;
    else delete window.ERKIDU_RESEARCH;

    try {
      await startApplication();
      main.inert = false;
      main.removeAttribute('aria-busy');
      startButton.disabled = false;
      if (researchReady) status.hidden = true;
      else message('The challenge is ready; research charts are unavailable.', 'The recorded candidate pools and analytic landscape are available. Retry for the complete evidence board, or read the research report.', true);
      return { ready: true, cases: true, research: researchReady };
    } catch {
      message('The interactive laboratory could not start.', 'Retry loading, or open the readable research report below. Your research data have not been changed.', true);
      return { ready: false, cases: true, research: researchReady };
    }
  }

  // A completion promise supports deployment checks without exposing hidden
  // reference values or changing the challenge's decision logic.
  window.ERKIDU_DATA_READY = load();
})();

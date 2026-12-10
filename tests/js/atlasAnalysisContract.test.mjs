// Atlas <-> /api/carbon/analyze contract (mock evidence: a fixture shaped like router._serialize_job;
// tests/test_dmrv_atlas_contract.py checks the fixture against the real serializer).
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  ANALYSIS_ORIGIN,
  EMPTY_DASHBOARD,
  dashboardFromJob,
  describeAnalysisMethod,
  isExportable,
  parseAnalysisJob,
  parseDashboard,
  runServerAnalysis,
} from '../../src/features/carbon-monitoring/constants/analysisContract.js';
import { buildBrowserEstimate } from '../../src/features/carbon-monitoring/constants/browserEstimate.js';

const fixture = () => JSON.parse(readFileSync(new URL('../fixtures/atlas/analysis_job_completed.json', import.meta.url), 'utf8'));

const response = (status, body) => ({
  ok: status >= 200 && status < 300,
  status,
  json: async () => {
    if (body instanceof Error) throw body;
    return body;
  },
});

/** A fake server: one queued ack, then the given job responses in order. */
function fakeServer({ submit = response(200, { job_id: 'job-fixture-0001', status: 'pending' }), polls = [] } = {}) {
  const calls = [];
  const queue = [...polls];
  const fetchImpl = async (url, init) => {
    calls.push({ url, method: init?.method });
    if (url.endsWith('/api/carbon/analyze')) return typeof submit === 'function' ? submit(init) : submit;
    const next = queue.shift();
    if (!next) throw new Error('no more polls');
    return typeof next === 'function' ? next(init) : next;
  };
  return { fetchImpl, calls };
}

const run = (server, extra = {}) => runServerAnalysis({
  fetchImpl: server.fetchImpl,
  baseUrl: 'http://api.test',
  formData: new FormData(),
  projectName: 'Fixture project',
  pollIntervalMs: 0,
  sleep: async () => {},
  ...extra,
});

test('a completed server job keeps every figure the server reported, including a genuine zero', () => {
  const parsed = parseAnalysisJob(fixture(), { projectName: 'Fixture project' });
  assert.equal(parsed.ok, true);
  const { job } = parsed;
  assert.equal(job.origin, ANALYSIS_ORIGIN.SERVER);
  assert.equal(job.project_name, 'Fixture project');
  assert.equal(job.result.tonnes_co2e, 41234.5);
  assert.equal(job.result.conservative_creditable_tco2e, 0, 'a zero creditable volume stays zero');
  assert.equal(job.baseline.net_creditable_tco2e, 0);
  assert.equal(job.provenance.model_version, '0.0.0-fixture');
  assert.deepEqual(parsed.missingFields, []);
  const dash = dashboardFromJob(job);
  assert.equal(dash.net_creditable_tco2e, 0);
  assert.equal(dash.estimated_co2_storage_tCO2e, 41234.5);
  assert.equal(dash.carbon_total_tc_ha, 94.66 + 46.38 + 120.0);
});

test('null stays null and an absent field is reported as missing, never filled in', () => {
  const raw = fixture();
  raw.result.carbon_soc_tc_ha = null;
  delete raw.baseline.net_creditable_tco2e;
  const parsed = parseAnalysisJob(raw);
  assert.equal(parsed.ok, true);
  assert.equal(parsed.job.result.carbon_soc_tc_ha, null);
  assert.equal(parsed.job.baseline.net_creditable_tco2e, null);
  assert.deepEqual(parsed.missingFields, ['baseline.net_creditable_tco2e']);
  const dash = dashboardFromJob(parsed.job);
  assert.equal(dash.carbon_total_tc_ha, null, 'a total with a missing pool is unknown, not a partial sum');
  assert.equal(dash.net_creditable_tco2e, null);
});

test('malformed responses are rejected rather than coerced', () => {
  const bad = [
    null,
    [],
    'job',
    { ...fixture(), id: '' },
    { ...fixture(), status: 'done' },
    { ...fixture(), result: { ...fixture().result, tonnes_co2e: '41234.5' } },
    { ...fixture(), result: { ...fixture().result, avg_ndvi: Number.NaN } },
    { ...fixture(), baseline: 'none' },
  ];
  for (const raw of bad) assert.equal(parseAnalysisJob(raw).ok, false, JSON.stringify(raw)?.slice(0, 60));
  assert.equal(parseDashboard({ net_creditable_tco2e: '228370' }).ok, false);
  assert.equal(parseDashboard('x').ok, false);
});

test('the dashboard keeps server nulls and zeros apart', () => {
  const parsed = parseDashboard({ jobs_count: 0, estimated_co2_storage_tCO2e: null, active_alerts_count: 0 });
  assert.equal(parsed.ok, true);
  assert.equal(parsed.dashboard.estimated_co2_storage_tCO2e, null);
  assert.equal(parsed.dashboard.active_alerts_count, 0);
  assert.ok(Object.values(EMPTY_DASHBOARD).every((v) => v === null), 'the empty state holds no sample figure');
});

test('submit, poll while pending, then render the completed server job', async () => {
  const pending = { ...fixture(), status: 'running', result: null, baseline: null, provenance: null };
  const server = fakeServer({ polls: [response(200, pending), response(200, fixture())] });
  const outcome = await run(server);
  assert.equal(outcome.state, 'completed');
  assert.equal(outcome.job.result.tonnes_co2e, 41234.5);
  assert.deepEqual(server.calls.map((c) => c.method), ['POST', 'GET', 'GET']);
  assert.ok(server.calls[1].url.endsWith('/api/carbon/jobs/job-fixture-0001'));
});

test('each failure mode is reported, with no figures', async () => {
  const cases = [
    [fakeServer({ submit: response(503, {}) }), 'unavailable'],
    [fakeServer({ submit: response(401, {}) }), 'unauthorized'],
    [fakeServer({ submit: response(422, {}) }), 'failed'],
    [fakeServer({ submit: response(200, { status: 'pending' }) }), 'malformed'],
    [fakeServer({ submit: response(200, new SyntaxError('bad json')) }), 'malformed'],
    [fakeServer({ polls: [response(200, { ...fixture(), status: 'failed', result: null })] }), 'failed'],
    [fakeServer({ polls: [response(200, { ...fixture(), result: null })] }), 'empty'],
    [fakeServer({ polls: [response(200, { ...fixture(), id: 'someone-else' })] }), 'malformed'],
    [fakeServer({ polls: [response(200, { ...fixture(), result: { tonnes_co2e: 'lots' } })] }), 'malformed'],
    [fakeServer({ polls: [response(404, {})] }), 'failed'],
    [fakeServer({ polls: [response(500, {})] }), 'unavailable'],
    [fakeServer({ submit: () => { throw new TypeError('network down'); } }), 'unavailable'],
  ];
  for (const [server, expected] of cases) {
    const outcome = await run(server);
    assert.equal(outcome.state, expected, `${expected}: got ${outcome.state} (${outcome.detail})`);
    assert.equal(outcome.job, undefined);
  }
});

test('a job that never finishes times out', async () => {
  let clock = 0;
  const pending = { ...fixture(), status: 'pending', result: null };
  const server = fakeServer({ polls: Array.from({ length: 10 }, () => response(200, pending)) });
  const outcome = await run(server, { timeoutMs: 5000, now: () => clock, sleep: async () => { clock += 2000; } });
  assert.equal(outcome.state, 'timeout');
  assert.equal(outcome.jobId, 'job-fixture-0001');
});

test('a replaced request is cancelled and never returns its result', async () => {
  const controller = new AbortController();
  const server = fakeServer({
    polls: [() => {
      controller.abort();
      return response(200, fixture());
    }],
  });
  const outcome = await run(server, { signal: controller.signal });
  assert.equal(outcome.state, 'cancelled');
  assert.equal(outcome.job, undefined);
});

test('method labels never claim measurement or assurance a job does not carry', () => {
  const simulated = parseAnalysisJob(fixture()).job;
  assert.equal(simulated.eo_pixel_verified, false);
  assert.equal(describeAnalysisMethod(simulated).measured, false);
  assert.match(describeAnalysisMethod(simulated).label, /pixels not extracted/);

  const pixelsRaw = fixture();
  pixelsRaw.provenance.data_source = 'copernicus_cdse_live';
  pixelsRaw.result.eo_summary = { ...pixelsRaw.result.eo_summary, data_source: 'copernicus_cdse_live', eo_pixel_verified: true };
  const pixels = parseAnalysisJob(pixelsRaw).job;
  assert.equal(pixels.eo_pixel_verified, true);
  assert.match(describeAnalysisMethod(pixels).label, /not independently verified/);

  // A data source name alone does not make a run pixel-derived.
  const claimed = fixture();
  claimed.provenance.data_source = 'gee_live';
  assert.equal(parseAnalysisJob(claimed).job.eo_pixel_verified, false);

  assert.equal(describeAnalysisMethod(null).kind, 'none');
});

test('a browser estimate is labelled, carries no credits or assurance, and cannot be exported', () => {
  const estimate = buildBrowserEstimate({
    ecoZone: { zone: 'Sundarbans Mangrove Reserve', biomassMin: 220, biomassMax: 310 },
    areaHa: 100,
    request: { project_name: 'Fixture', start_date: '2026-01-01', end_date: '2026-05-01' },
    createdAt: 0,
  });
  assert.equal(estimate.origin, ANALYSIS_ORIGIN.BROWSER_ESTIMATE);
  assert.equal(estimate.baseline, null, 'no counterfactual, buffer or creditable volume');
  assert.equal(estimate.provenance, null);
  assert.equal(estimate.eo_pixel_verified, false);
  for (const field of ['confidence', 'avg_ndvi', 'satellite_sources', 'carbon_soc_tc_ha', 'carbon_lower_90', 'conservative_creditable_tco2e']) {
    assert.equal(estimate.result[field], null, field);
  }
  assert.equal(estimate.result.carbon_agb_tc_ha, 125.88); // 265 Mg/ha × 0.475
  assert.equal(estimate.result.carbon_bgb_tc_ha, 61.68); // × 0.49
  assert.match(describeAnalysisMethod(estimate).label, /not a measurement/);
  assert.equal(isExportable(estimate), false);
  assert.throws(() => buildBrowserEstimate({ ecoZone: { zone: 'x', biomassMin: 1, biomassMax: 2 }, areaHa: 0, request: {} }), RangeError);

  assert.equal(isExportable(parseAnalysisJob(fixture()).job), true);
  assert.equal(isExportable(null), false);
  assert.equal(isExportable({ ...parseAnalysisJob(fixture()).job, status: 'running' }), false);
});

test('no Atlas source can still show the retired sample figures', () => {
  const offenders = [];
  const walk = (dir) => {
    for (const name of readdirSync(dir)) {
      const path = join(dir, name);
      if (statSync(path).isDirectory()) walk(path);
      else if (/\.(jsx?|tsx?)$/.test(name)) {
        const text = readFileSync(path, 'utf8');
        if (/228[,_]?370|DEFAULT_DASHBOARD_DATA|DEFAULT_ANALYSIS_HISTORY|res_sundarbans_001|Chain Intact \(17/.test(text)) offenders.push(path);
      }
    }
  };
  walk(fileURLToPath(new URL('../../src/', import.meta.url)));
  assert.deepEqual(offenders, []);
});

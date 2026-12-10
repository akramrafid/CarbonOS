// Contract between the Atlas UI and the carbon analysis API (inference/carbon_monitoring/router.py).
// POST /api/carbon/analyze only queues a job ({ job_id, status: "pending" }); the figures arrive from
// GET /api/carbon/jobs/{job_id} (_serialize_job). A server result is authoritative for the method and
// data source it declares, which is not the same as measured or independently verified.

export const ANALYSIS_ORIGIN = Object.freeze({
  SERVER: 'server',
  BROWSER_ESTIMATE: 'browser_estimate',
});

// Data sources whose pixels the server reports as extracted from imagery (satellite.py).
const PIXEL_SOURCES = new Set(['copernicus_cdse_live', 'gee_live', 'stac_live']);

const JOB_STATUSES = new Set(['pending', 'running', 'completed', 'failed']);

const RESULT_NUMBER_FIELDS = [
  'estimated_biomass', 'estimated_carbon', 'tonnes_co2e', 'avg_ndvi', 'forest_area_ha', 'confidence',
  'biomass_lower_90', 'biomass_upper_90', 'carbon_lower_90', 'carbon_upper_90',
  'carbon_agb_tc_ha', 'carbon_bgb_tc_ha', 'carbon_soc_tc_ha',
  'relative_margin_of_error', 'verra_precision_discount_pct', 'conservative_creditable_tco2e',
];

const BASELINE_NUMBER_FIELDS = [
  'donor_pool_count', 'pre_treatment_rmse', 'counterfactual_carbon_tc_ha', 'gross_additionality_tco2e',
  'leakage_belt_area_ha', 'leakage_deduction_tco2e', 'buffer_deduction_pct', 'buffer_withheld_tco2e',
  'net_creditable_tco2e',
];

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);

class MalformedResponse extends Error {}

/** Copy numeric fields: null stays null, an absent field becomes null and is listed, anything else non-finite is malformed. */
function readNumbers(source, fields, where, missing) {
  const out = {};
  for (const field of fields) {
    if (!(field in source)) {
      out[field] = null;
      missing.push(`${where}.${field}`);
      continue;
    }
    const value = source[field];
    if (value === null) {
      out[field] = null;
    } else if (typeof value === 'number' && Number.isFinite(value)) {
      out[field] = value;
    } else {
      throw new MalformedResponse(`${where}.${field} is not a number`);
    }
  }
  return out;
}

const textOrNull = (v) => (typeof v === 'string' && v.trim() !== '' ? v : null);

/**
 * Parse one job from GET /api/carbon/jobs/{id} or /api/carbon/history items.
 * @param {unknown} raw
 * @param {{ projectName?: string }} [context]
 * @returns {{ ok: true, job: any, missingFields: string[] } | { ok: false, reason: 'malformed', detail: string }}
 */
export function parseAnalysisJob(raw, context = {}) {
  try {
    if (!isObject(raw)) throw new MalformedResponse('job is not an object');
    if (typeof raw.id !== 'string' || raw.id === '') throw new MalformedResponse('job.id is missing');
    if (!JOB_STATUSES.has(raw.status)) throw new MalformedResponse(`unknown job status ${String(raw.status)}`);
    const missingFields = [];

    let result = null;
    if (raw.result !== null && raw.result !== undefined) {
      if (!isObject(raw.result)) throw new MalformedResponse('job.result is not an object');
      result = {
        id: textOrNull(raw.result.id),
        ...readNumbers(raw.result, RESULT_NUMBER_FIELDS, 'result', missingFields),
        satellite_sources: textOrNull(raw.result.satellite_sources),
        interval_method: textOrNull(raw.result.interval_method),
        forest_stratum: textOrNull(raw.result.forest_stratum),
        eo_summary: isObject(raw.result.eo_summary) ? raw.result.eo_summary : null,
      };
    }

    let baseline = null;
    if (raw.baseline !== null && raw.baseline !== undefined) {
      if (!isObject(raw.baseline)) throw new MalformedResponse('job.baseline is not an object');
      baseline = {
        baseline_method: textOrNull(raw.baseline.baseline_method),
        leakage_risk_rating: textOrNull(raw.baseline.leakage_risk_rating),
        ...readNumbers(raw.baseline, BASELINE_NUMBER_FIELDS, 'baseline', missingFields),
      };
    }

    const provenance = isObject(raw.provenance) ? raw.provenance : null;
    const dataSource = textOrNull(provenance?.data_source) ?? textOrNull(result?.eo_summary?.data_source);

    return {
      ok: true,
      missingFields,
      job: {
        id: raw.id,
        status: raw.status,
        origin: ANALYSIS_ORIGIN.SERVER,
        project_name: textOrNull(context.projectName) ?? textOrNull(raw.project_name),
        analysis_type: textOrNull(raw.analysis_type),
        start_date: textOrNull(raw.start_date),
        end_date: textOrNull(raw.end_date),
        created_at: textOrNull(raw.created_at),
        processing_time: typeof raw.processing_time === 'number' ? raw.processing_time : null,
        polygon_geojson: textOrNull(raw.polygon_geojson),
        layers: Array.isArray(raw.layers) ? raw.layers : [],
        grid_cells: Array.isArray(raw.grid_cells) ? raw.grid_cells : [],
        data_source: dataSource,
        // Only the server's own flag counts; nothing here is inferred from the data source name.
        eo_pixel_verified: result?.eo_summary?.eo_pixel_verified === true && PIXEL_SOURCES.has(dataSource),
        result,
        baseline,
        provenance,
      },
    };
  } catch (err) {
    if (err instanceof MalformedResponse) return { ok: false, reason: 'malformed', detail: err.message };
    throw err;
  }
}

// Every figure unknown: what the Atlas shows before the server has reported anything.
export const EMPTY_DASHBOARD = Object.freeze({
  current_carbon_estimate_tC_ha: null,
  estimated_co2_storage_tCO2e: null,
  forest_health_score: null,
  vegetation_index_ndvi: null,
  forest_change_percent: null,
  estimated_biomass_Mg_ha: null,
  confidence_score: null,
  latest_satellite_date: null,
  last_analysis_date: null,
  total_area_size_ha: null,
  active_alerts_count: null,
  forest_stratum: null,
  carbon_agb_tc_ha: null,
  carbon_bgb_tc_ha: null,
  carbon_soc_tc_ha: null,
  carbon_total_tc_ha: null,
  counterfactual_carbon_tc_ha: null,
  gross_additionality_tco2e: null,
  leakage_belt_area_ha: null,
  leakage_risk_rating: null,
  leakage_deduction_tco2e: null,
  buffer_deduction_pct: null,
  buffer_withheld_tco2e: null,
  net_creditable_tco2e: null,
  carbon_lower_90: null,
  carbon_upper_90: null,
  relative_margin_of_error: null,
  verra_precision_discount_pct: null,
  conservative_creditable_tco2e: null,
});

const DASHBOARD_TEXT_FIELDS = new Set(['forest_stratum', 'leakage_risk_rating', 'latest_satellite_date', 'last_analysis_date']);

/**
 * Keep only the dashboard fields the contract knows; a wrong type is malformed, not coerced.
 * @param {unknown} raw GET /api/carbon/dashboard body
 * @returns {{ ok: true, dashboard: any } | { ok: false, reason: 'malformed', detail: string }}
 */
export function parseDashboard(raw) {
  if (!isObject(raw)) return { ok: false, reason: 'malformed', detail: 'dashboard is not an object' };
  const dashboard = { ...EMPTY_DASHBOARD };
  for (const key of Object.keys(EMPTY_DASHBOARD)) {
    const value = raw[key];
    if (value === undefined || value === null) continue;
    const valid = DASHBOARD_TEXT_FIELDS.has(key) ? typeof value === 'string' : typeof value === 'number' && Number.isFinite(value);
    if (!valid) return { ok: false, reason: 'malformed', detail: `${key} has the wrong type` };
    dashboard[key] = value;
  }
  return { ok: true, dashboard };
}

/**
 * The dashboard summary for one server job, carrying only what the server reported.
 * @param {any} job a parsed server job
 */
export function dashboardFromJob(job) {
  const r = job.result || {};
  const b = job.baseline || {};
  const pools = [r.carbon_agb_tc_ha, r.carbon_bgb_tc_ha, r.carbon_soc_tc_ha];
  return {
    ...EMPTY_DASHBOARD,
    current_carbon_estimate_tC_ha: r.estimated_carbon ?? null,
    estimated_biomass_Mg_ha: r.estimated_biomass ?? null,
    estimated_co2_storage_tCO2e: r.tonnes_co2e ?? null,
    vegetation_index_ndvi: r.avg_ndvi ?? null,
    total_area_size_ha: r.forest_area_ha ?? null,
    confidence_score: r.confidence ?? null,
    last_analysis_date: job.created_at ? job.created_at.slice(0, 10) : null,
    forest_stratum: r.forest_stratum ?? null,
    carbon_agb_tc_ha: r.carbon_agb_tc_ha ?? null,
    carbon_bgb_tc_ha: r.carbon_bgb_tc_ha ?? null,
    carbon_soc_tc_ha: r.carbon_soc_tc_ha ?? null,
    carbon_total_tc_ha: pools.every((p) => typeof p === 'number') ? pools.reduce((a, p) => a + p, 0) : null,
    carbon_lower_90: r.carbon_lower_90 ?? null,
    carbon_upper_90: r.carbon_upper_90 ?? null,
    relative_margin_of_error: r.relative_margin_of_error ?? null,
    verra_precision_discount_pct: r.verra_precision_discount_pct ?? null,
    conservative_creditable_tco2e: r.conservative_creditable_tco2e ?? null,
    counterfactual_carbon_tc_ha: b.counterfactual_carbon_tc_ha ?? null,
    gross_additionality_tco2e: b.gross_additionality_tco2e ?? null,
    leakage_belt_area_ha: b.leakage_belt_area_ha ?? null,
    leakage_risk_rating: b.leakage_risk_rating ?? null,
    leakage_deduction_tco2e: b.leakage_deduction_tco2e ?? null,
    buffer_deduction_pct: b.buffer_deduction_pct ?? null,
    buffer_withheld_tco2e: b.buffer_withheld_tco2e ?? null,
    net_creditable_tco2e: b.net_creditable_tco2e ?? null,
  };
}

/**
 * Plain-language method label for any job the Atlas holds. Never claims measurement or assurance
 * the job does not carry.
 * @param {any} job
 */
export function describeAnalysisMethod(job) {
  if (!job) return { kind: 'none', label: 'No analysis selected', measured: false };
  if (job.origin === ANALYSIS_ORIGIN.BROWSER_ESTIMATE) {
    return {
      kind: 'browser_estimate',
      label: 'Browser default-factor estimate: fixed eco-zone biomass ranges, no satellite data, not a measurement',
      measured: false,
    };
  }
  if (job.origin === ANALYSIS_ORIGIN.SERVER) {
    const source = job.data_source || 'not reported';
    const p = job.provenance;
    const model = p?.model_type ? `${p.model_type}${p.model_version ? ` ${p.model_version}` : ''}` : 'model not reported';
    return job.eo_pixel_verified
      ? { kind: 'server_pixels', label: `Server model estimate (${model}) from satellite pixels (${source}); not independently verified`, measured: true }
      : { kind: 'server_unverified', label: `Server estimate (${model}), data source ${source}; pixels not extracted from imagery`, measured: false };
  }
  return { kind: 'unknown', label: 'Origin unknown', measured: false };
}

/** Whether a job may feed a registry export, signature or dossier: only a completed server result. */
export const isExportable = (job) => Boolean(job && job.origin === ANALYSIS_ORIGIN.SERVER && job.status === 'completed' && job.result);

export const ANALYSIS_POLL_INTERVAL_MS = 2000;
export const ANALYSIS_TIMEOUT_MS = 90000;
const REQUEST_TIMEOUT_MS = 15000;

const readJson = async (res) => {
  try {
    return await res.json();
  } catch {
    return undefined;
  }
};

function httpFailure(status, jobId) {
  if (status === 401 || status === 403) return { state: 'unauthorized', detail: `The server refused the request (HTTP ${status}). Sign in again.`, jobId };
  if (status === 404 && jobId) return { state: 'failed', detail: 'The analysis job is not visible to this organisation.', jobId };
  if (status === 429) return { state: 'unavailable', detail: 'Too many analyses submitted; try again shortly.', jobId };
  if (status >= 500 || status === 0) return { state: 'unavailable', detail: `The analysis service is unavailable (HTTP ${status}).`, jobId };
  return { state: 'failed', detail: `The server rejected the analysis (HTTP ${status}).`, jobId };
}

/**
 * Submit an analysis and wait for the server's result.
 * @param {object} args
 * @param {(url: string, init?: any) => Promise<any>} args.fetchImpl authenticated fetch
 * @param {string} args.baseUrl
 * @param {FormData} args.formData
 * @param {string} [args.projectName]
 * @param {AbortSignal} [args.signal] aborted when a newer request or area replaces this one
 * @param {number} [args.pollIntervalMs]
 * @param {number} [args.timeoutMs]
 * @param {(ms: number) => Promise<void>} [args.sleep]
 * @param {() => number} [args.now]
 * @returns {Promise<any>} { state: 'completed', job, missingFields } or { state, detail, jobId? } with state
 *   empty | failed | timeout | malformed | unavailable | unauthorized | cancelled
 */
export async function runServerAnalysis({
  fetchImpl,
  baseUrl,
  formData,
  projectName,
  signal,
  pollIntervalMs = ANALYSIS_POLL_INTERVAL_MS,
  timeoutMs = ANALYSIS_TIMEOUT_MS,
  sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms)),
  now = Date.now,
}) {
  const deadline = now() + timeoutMs;
  const cancelled = () => ({ state: 'cancelled', detail: 'A newer analysis or area replaced this request.' });

  const call = async (url, init) => {
    const timer = new AbortController();
    const onAbort = () => timer.abort();
    signal?.addEventListener('abort', onAbort);
    const t = setTimeout(() => timer.abort(), Math.max(1, Math.min(REQUEST_TIMEOUT_MS, deadline - now())));
    try {
      return await fetchImpl(url, { ...init, signal: timer.signal });
    } finally {
      clearTimeout(t);
      signal?.removeEventListener('abort', onAbort);
    }
  };

  let jobId;
  try {
    const submitted = await call(`${baseUrl}/api/carbon/analyze`, { method: 'POST', body: formData });
    if (signal?.aborted) return cancelled();
    if (!submitted.ok) return httpFailure(submitted.status);
    const ack = await readJson(submitted);
    if (!isObject(ack) || typeof ack.job_id !== 'string' || ack.job_id === '') {
      return { state: 'malformed', detail: 'The server did not return a job id.' };
    }
    jobId = ack.job_id;

    for (;;) {
      if (signal?.aborted) return cancelled();
      if (now() >= deadline) return { state: 'timeout', detail: 'The server did not finish the analysis in time. It may still complete; check the history later.', jobId };
      const res = await call(`${baseUrl}/api/carbon/jobs/${encodeURIComponent(jobId)}`, { method: 'GET' });
      if (signal?.aborted) return cancelled();
      if (!res.ok) return httpFailure(res.status, jobId);
      const parsed = parseAnalysisJob(await readJson(res), { projectName });
      if (!parsed.ok) return { state: 'malformed', detail: `Unreadable analysis response: ${parsed.detail}.`, jobId };
      if (parsed.job.id !== jobId) return { state: 'malformed', detail: 'The server returned a different job.', jobId };
      if (parsed.job.status === 'failed') return { state: 'failed', detail: 'The server could not complete this analysis.', jobId };
      if (parsed.job.status === 'completed') {
        if (!parsed.job.result) return { state: 'empty', detail: 'The analysis finished without a result.', jobId };
        return { state: 'completed', job: parsed.job, missingFields: parsed.missingFields };
      }
      await sleep(pollIntervalMs);
    }
  } catch (err) {
    if (signal?.aborted) return cancelled();
    if (err && err.name === 'AbortError') return { state: 'timeout', detail: 'The analysis service did not respond in time.', jobId };
    return { state: 'unavailable', detail: 'The analysis service could not be reached.', jobId };
  }
}

// Calculation runs as the server produced them. The browser never recalculates emissions: lineage shown in the
// ledger is the engine's own line (quantity × factor × inclusion share = kgCO2e, with the factor id and version).
import { esgGet } from '../../../lib/esgApi.js';

/** Latest calculation run for a period, or null when the period has never been calculated. */
export async function latestRun(periodId, get = esgGet) {
  const list = await get(`/api/esg/periods/${periodId}/calculations?limit=1`);
  const id = list?.items?.[0]?.id;
  return id ? get(`/api/esg/calculations/${id}`) : null;
}

/**
 * What the run says about one activity record.
 * state: 'no-run' (period never calculated) · 'calculated' (has engine lines) · 'excluded' (outside the boundary)
 *        · 'exception' (blocked, e.g. no applicable factor) · 'not-in-run' (e.g. not approved when the run was made)
 */
export function lineageForRecord(run, recordId) {
  if (!run) return { state: 'no-run', lines: [], exceptions: [], excluded: [], run: null };
  const forRecord = (list) => (Array.isArray(list) ? list.filter((item) => item?.activity_id === recordId) : []);
  const lines = forRecord(run.lines);
  const exceptions = forRecord(run.exceptions);
  const excluded = forRecord(run.excluded);
  let state = 'not-in-run';
  if (lines.length) state = 'calculated';
  else if (excluded.length) state = 'excluded';
  else if (exceptions.length) state = 'exception';
  return {
    state,
    lines,
    exceptions,
    excluded,
    run: { id: run.id || null, createdAt: run.created_at || null, methodology: run.methodology_version || null, gwpBasis: run.gwp_basis || null },
  };
}

// Pure derivations for the Command Center. Everything here re-arranges values the API already returned:
// no emissions are calculated in the browser, missing values stay null, and nothing is scored.
import { hasEvidenceMetadata } from '../../../../lib/ledgerEvidence.js';
import { extractRunScopeTotals, normalizeStatus, toFiniteNumber } from '../overviewHelpers.js';
import { sectionHref } from '../../../../config/workspaceSections.js';

const KG_PER_TONNE = 1000;
export const UNATTRIBUTED_FACILITY = '__unattributed__';
export const TREND_PERIOD_LIMIT = 8;

const tonnes = (kg, fallbackTonnes) => {
  const k = toFiniteNumber(kg);
  if (k !== null) return k / KG_PER_TONNE;
  return toFiniteNumber(fallbackTonnes);
};

/**
 * Per-facility Scope 1 and Scope 2 (location-based) from the calculation run.
 * A facility with no calculated lines is reported as null ("no calculated lines"), not zero, and lines without a
 * facility go to an explicit "not attributed" row instead of being credited to any facility.
 */
export function facilityContribution(facilities = [], run = null) {
  const list = Array.isArray(facilities) ? facilities : [];
  const rows = new Map(list.map((f) => [f.id, {
    id: f.id, name: f.name || f.id, gridRegion: f.grid_region || null, scope1: null, scope2: null, total: null,
  }]));
  if (!run) return { hasRun: false, rows: [...rows.values()], attributedTotal: null };

  const add = (facilityId, scope1, scope2) => {
    const id = facilityId || UNATTRIBUTED_FACILITY;
    if (!rows.has(id)) {
      rows.set(id, { id, name: id === UNATTRIBUTED_FACILITY ? null : id, gridRegion: null, scope1: null, scope2: null, total: null });
    }
    const row = rows.get(id);
    if (scope1 !== null) row.scope1 = (row.scope1 ?? 0) + scope1;
    if (scope2 !== null) row.scope2 = (row.scope2 ?? 0) + scope2;
    row.total = row.scope1 === null && row.scope2 === null ? null : (row.scope1 ?? 0) + (row.scope2 ?? 0);
  };

  if (run.by_facility && typeof run.by_facility === 'object' && Object.keys(run.by_facility).length) {
    Object.entries(run.by_facility).forEach(([facilityId, v]) => {
      add(facilityId, tonnes(v?.scope1_kg, v?.scope1_tco2e), tonnes(v?.scope2_location_kg, v?.scope2_tco2e));
    });
  } else if (Array.isArray(run.lines)) {
    run.lines.forEach((line) => {
      const t = tonnes(line.emissions_kg, line.co2e_tonnes);
      if (t === null) return;
      const scope = String(line.scope ?? '');
      if (scope === '1') add(line.facility_id, t, null);
      else if (scope === '2') add(line.facility_id, null, t);
    });
  }

  const sorted = [...rows.values()].sort((a, b) => (b.total ?? -1) - (a.total ?? -1));
  const attributedTotal = sorted.reduce((sum, r) => (r.total === null ? sum : sum + r.total), 0);
  return {
    hasRun: true,
    attributedTotal,
    rows: sorted.map((r) => ({ ...r, share: r.total !== null && attributedTotal > 0 ? r.total / attributedTotal : null })),
  };
}

/** Counts of activity records by workflow status (superseded records are history, not current data). */
export function activityStatusCounts(activities = []) {
  const counts = { APPROVED: 0, SUBMITTED: 0, DRAFT: 0, REJECTED: 0, SUPERSEDED: 0, total: 0 };
  (Array.isArray(activities) ? activities : []).forEach((a) => {
    const s = normalizeStatus(a.status);
    if (s in counts) counts[s] += 1;
    if (s !== 'SUPERSEDED') counts.total += 1;
  });
  return counts;
}

/** How many current activity records carry any reference to their source evidence. */
export function evidenceCoverage(activities = []) {
  const current = (Array.isArray(activities) ? activities : []).filter((a) => normalizeStatus(a.status) !== 'SUPERSEDED');
  const withReference = current.filter(hasEvidenceMetadata).length;
  return {
    total: current.length,
    withReference,
    withoutReference: current.length - withReference,
    share: current.length ? withReference / current.length : null,
  };
}

/**
 * Work that needs a person, each linked to where it is done. `count` is null when it could not be determined.
 * `requires` names the permission needed to act on it.
 */
export function workQueue({ counts, factorDrafts = null, exceptions = [], hasRun = false, facilityId = '' }) {
  const facility = facilityId ? { facility: facilityId } : {};
  const list = Array.isArray(exceptions) ? exceptions : [];
  const missingFactors = list.filter((x) => x.code === 'MISSING_FACTOR').length;
  const otherBlocking = list.filter((x) => x.blocking && x.code !== 'MISSING_FACTOR').length;
  return [
    { id: 'review', count: counts?.SUBMITTED ?? null, requires: 'review', tone: 'action', href: sectionHref('ledger', { status: 'SUBMITTED', ...facility }) },
    { id: 'rejected', count: counts?.REJECTED ?? null, requires: 'write', tone: 'action', href: sectionHref('ledger', { status: 'REJECTED', ...facility }) },
    { id: 'drafts', count: counts?.DRAFT ?? null, requires: 'write', tone: 'neutral', href: sectionHref('ledger', { status: 'DRAFT', ...facility }) },
    { id: 'factorApprovals', count: factorDrafts, requires: 'review', tone: 'action', href: sectionHref('factors') },
    { id: 'missingFactors', count: hasRun ? missingFactors : null, requires: null, tone: 'issue', href: sectionHref('factors') },
    { id: 'blocking', count: hasRun ? otherBlocking : null, requires: null, tone: 'issue', href: sectionHref('periods') },
  ];
}

/**
 * Whether the total may be shown. It adds the calculation run and the Scope 3 records, so it needs both, completely:
 * a sum of only the parts that arrived would look like a lower total.
 */
export function inventoryState({ runState, scope3 }) {
  if (runState === 'failed' || scope3.error) return 'failed';
  if (runState !== 'ready' || !scope3.data) return 'loading';
  return (scope3.data.total ?? 0) > (scope3.data.items?.length ?? 0) ? 'failed' : 'ready';
}

/**
 * Reporting readiness as a checklist. Deliberately no score or percentage: each item is done, to do, blocked or
 * unknown, with where to act. It prepares a report; it does not determine compliance.
 */
export function readinessChecklist({ period, inventory, counts, disclosure, snapshotCount }) {
  const pending = (counts?.SUBMITTED ?? 0) + (counts?.DRAFT ?? 0) + (counts?.REJECTED ?? 0);
  const blocking = inventory?.blockingExceptions?.length ?? 0;
  return [
    {
      id: 'activityApproved',
      state: !counts ? 'unknown' : counts.total === 0 ? 'todo' : pending === 0 ? 'done' : 'todo',
      count: counts ? pending : null,
      href: sectionHref('ledger'),
    },
    { id: 'calculated', state: !inventory ? 'unknown' : inventory.hasRun ? 'done' : 'todo', href: sectionHref('periods') },
    {
      id: 'noBlocking',
      state: !inventory?.hasRun ? 'unknown' : blocking === 0 ? 'done' : 'blocked',
      count: inventory?.hasRun ? blocking : null,
      href: sectionHref('periods'),
    },
    {
      id: 'disclosure',
      state: !disclosure ? 'unknown' : disclosure.gaps === 0 ? 'done' : 'todo',
      count: disclosure ? disclosure.gaps : null,
      detail: disclosure ? { addressed: disclosure.addressed, total: disclosure.total, framework: disclosure.framework } : null,
      href: sectionHref('compliance'),
    },
    { id: 'locked', state: period?.status === 'LOCKED' ? 'done' : 'todo', href: sectionHref('periods') },
    { id: 'snapshot', state: snapshotCount == null ? 'unknown' : snapshotCount > 0 ? 'done' : 'todo', count: snapshotCount ?? null, href: sectionHref('periods') },
  ];
}

/**
 * Scope 1 + Scope 2 (location-based) per period from each period's latest calculation run, oldest first.
 * Periods without a run stay null so the chart shows a gap. No change or "reduction" is derived: comparing periods
 * needs a recalculated base year, which this view does not have.
 */
export function trendSeries(periods = [], runsByPeriod = {}) {
  return [...(Array.isArray(periods) ? periods : [])]
    .sort((a, b) => String(a.start_date || '').localeCompare(String(b.start_date || '')))
    .slice(-TREND_PERIOD_LIMIT)
    .map((p) => {
      const run = runsByPeriod[p.id] || null;
      const totals = run ? extractRunScopeTotals(run, []) : null;
      const parts = totals ? [totals.scope1Tonnes, totals.scope2LocationTonnes].filter((v) => v !== null) : [];
      return {
        periodId: p.id,
        label: p.name || p.id,
        value: parts.length ? parts.reduce((s, v) => s + v, 0) : null,
        runId: run?.id || null,
        status: p.status || null,
      };
    });
}

// Arranges what the service returned for the Command Center. Nothing is calculated here: every figure is the service's
// own kilogram value, a missing value stays null, and nothing is scored. Counts of records are the only additions.
import { hasEvidenceMetadata } from '../../../../lib/ledgerEvidence.js';
import { toFiniteNumber } from '../../../../lib/format.js';
import { normalizeStatus } from '../overviewHelpers.js';
import { sectionHref } from '../../../../config/workspaceSections.js';

/** The service's key for Scope 3 records that belong to no single facility. */
export const ORGANISATION_ROW = 'organization';
export const TREND_PERIOD_LIMIT = 8;

/** One row per period, newest first, from each period's latest calculation. A period without one stays empty. */
export function periodRows(periods = [], runs = {}) {
  return [...(Array.isArray(periods) ? periods : [])]
    .sort((a, b) => String(b.start_date || '').localeCompare(String(a.start_date || '')))
    .slice(0, TREND_PERIOD_LIMIT)
    .map((p) => {
      const run = runs[p.id] || null;
      return {
        id: p.id,
        label: p.name || p.id,
        status: p.status || null,
        values: { scope1: toFiniteNumber(run?.scope1_kg), scope2: toFiniteNumber(run?.scope2_location_kg), scope3: toFiniteNumber(run?.scope3?.total_kg) },
        total: toFiniteNumber(run?.total_location_based_kg),
      };
    });
}

/** One row per facility as the service attributes the emissions, and one for what belongs to no single facility. */
export function facilityRows(facilities = [], run = null) {
  if (!run) return [];
  const names = new Map((Array.isArray(facilities) ? facilities : []).map((f) => [f.id, f.name || f.id]));
  const scope3 = run.scope3?.by_facility_kg || {};
  const ids = new Set([...names.keys(), ...Object.keys(run.by_facility || {}), ...Object.keys(scope3)]);
  return [...ids].map((id) => ({
    id,
    label: id === ORGANISATION_ROW ? null : names.get(id) || id,
    values: {
      scope1: toFiniteNumber(run.by_facility?.[id]?.scope1_kg),
      scope2: toFiniteNumber(run.by_facility?.[id]?.scope2_location_kg),
      scope3: toFiniteNumber(scope3[id]),
    },
  }));
}

/** Each figure with the interval the service states for it, or `unknown` when it states none. */
export function uncertaintyRows(run) {
  if (!run) return [];
  return [
    ['scope1', run.scope1_kg, run.uncertainty?.scope1],
    ['scope2', run.scope2_location_kg, run.uncertainty?.scope2_location],
    ['scope3', run.scope3?.total_kg, run.scope3?.uncertainty],
    ['total', run.total_location_based_kg, run.combined_uncertainty],
  ].map(([id, value, unc]) => {
    const low = toFiniteNumber(unc?.interval?.low_kg);
    const high = toFiniteNumber(unc?.interval?.high_kg);
    return { id, value: toFiniteNumber(value), low, high, unknown: low === null || high === null, uncertainty: unc || null };
  });
}

/** Which factor versions the calculation used. */
export function factorsUsed(run) {
  return new Set((run?.lines || []).map((line) => line.factor_id).filter(Boolean)).size;
}

/** How many current activity records carry any reference to their source evidence. */
export function evidenceCoverage(activities = []) {
  const current = (Array.isArray(activities) ? activities : []).filter((a) => normalizeStatus(a.status) !== 'SUPERSEDED');
  return { total: current.length, withReference: current.filter(hasEvidenceMetadata).length };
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

// Command Center derivations: no zero-filling, no misattribution, no score, no derived reductions.
import test from 'node:test';
import assert from 'node:assert/strict';
import { extractRunScopeTotals } from '../../src/views/platform/esg/overviewHelpers.js';
import {
  ORGANISATION_ROW,
  evidenceCoverage,
  facilityRows,
  readinessChecklist,
  periodRows,
  uncertaintyRows,
  workQueue,
} from '../../src/views/platform/esg/command-center/commandCenterModel.js';

const facilities = [{ id: 'f1', name: 'Plant A' }, { id: 'f2', name: 'Plant B' }];

test('facilities: the figures are the service’s, a facility without one stays empty, Scope 3 of the organisation has its own row', () => {
  const run = {
    by_facility: { f1: { scope1_kg: '2000', scope2_location_kg: '1000' } },
    scope3: { by_facility_kg: { f1: '300', [ORGANISATION_ROW]: '500' } },
  };
  const byId = Object.fromEntries(facilityRows(facilities, run).map((r) => [r.id, r.values]));
  assert.deepEqual(byId.f1, { scope1: 2000, scope2: 1000, scope3: 300 });
  assert.deepEqual(byId.f2, { scope1: null, scope2: null, scope3: null }, 'nothing calculated is not zero emissions');
  assert.deepEqual(byId[ORGANISATION_ROW], { scope1: null, scope2: null, scope3: 500 });
  assert.ok(facilityRows(facilities, run).every((r) => !('total' in r) && !('share' in r)), 'the browser adds nothing up');
  assert.deepEqual(facilityRows(facilities, null), []);
});

test('uncertainty: an interval only where the service states one', () => {
  const rows = uncertaintyRows({
    scope1_kg: '100', scope2_location_kg: '50', total_location_based_kg: '150',
    uncertainty: { scope1: { status: 'KNOWN', interval: { low_kg: '90', high_kg: '110' } }, scope2_location: { status: 'UNKNOWN', interval: null } },
    combined_uncertainty: { status: 'UNKNOWN', interval: null },
  });
  assert.deepEqual(rows.map((r) => [r.id, r.value, r.low, r.high, r.unknown]), [
    ['scope1', 100, 90, 110, false], ['scope2', 50, null, null, true], ['scope3', null, null, null, true], ['total', 150, null, null, true],
  ]);
});

test('evidence coverage ignores superseded history', () => {
  assert.deepEqual(evidenceCoverage([
    { status: 'APPROVED', source_ref: 'INV-1' }, { status: 'SUBMITTED', evidence_snippet: 'kWh 32,500' }, { status: 'DRAFT' }, { status: 'SUPERSEDED', source_ref: 'INV-0' },
  ]), { total: 3, withReference: 2 });
});

test('work queue links each item to where it is done, and is unknown without a calculation', () => {
  const items = workQueue({ counts: { SUBMITTED: 2, REJECTED: 1, DRAFT: 0 }, factorDrafts: 1, exceptions: [], hasRun: false, facilityId: 'f1' });
  const byId = Object.fromEntries(items.map((i) => [i.id, i]));
  assert.equal(byId.review.href, '/platform/esg?section=ledger&status=SUBMITTED&facility=f1');
  assert.equal(byId.missingFactors.count, null);
  const withRun = workQueue({ counts: {}, exceptions: [{ code: 'MISSING_FACTOR', blocking: true }, { code: 'X', blocking: true }], hasRun: true });
  assert.equal(withRun.find((i) => i.id === 'missingFactors').count, 1);
  assert.equal(withRun.find((i) => i.id === 'blocking').count, 1);
});

test('readiness is a checklist of states, never a score', () => {
  const items = readinessChecklist({
    period: { status: 'OPEN' },
    inventory: { hasRun: true, blockingExceptions: [{ code: 'MISSING_FACTOR' }] },
    counts: { total: 4, SUBMITTED: 1, DRAFT: 0, REJECTED: 0 },
    disclosure: { gaps: 3, addressed: 5, total: 8, framework: 'GRI' },
    snapshotCount: 0,
  });
  const states = Object.fromEntries(items.map((i) => [i.id, i.state]));
  assert.deepEqual(states, { activityApproved: 'todo', calculated: 'done', noBlocking: 'blocked', disclosure: 'todo', locked: 'todo', snapshot: 'todo' });
  assert.ok(items.every((i) => !('score' in i) && !('percent' in i)));
  // Before anything has been read, nothing is reported as missing or to do.
  const before = Object.fromEntries(readinessChecklist({ period: { status: 'OPEN' }, snapshotCount: null }).map((i) => [i.id, i.state]));
  assert.deepEqual(before, { activityApproved: 'unknown', calculated: 'unknown', noBlocking: 'unknown', disclosure: 'unknown', locked: 'todo', snapshot: 'unknown' });
});

test('totals are the ones the service calculated: nothing is added up here, and an older run has no overall total', () => {
  const run = { id: 'r', scope1_kg: '1000', scope2_location_kg: '2000', scope2_market_kg: null, scope3: { total_kg: '500', uncertainty: { status: 'UNKNOWN' } },
    total_location_based_kg: '3500', uncertainty: { scope1: { status: 'KNOWN', uncertainty_pct: '5' } } };
  const totals = extractRunScopeTotals(run);
  assert.equal(totals.totalTonnes, 3.5);
  assert.equal(totals.scope3Tonnes, 0.5);
  assert.equal(totals.scope2MarketTonnes, null);
  assert.equal(totals.uncertainty.scope3.status, 'UNKNOWN');
  const older = extractRunScopeTotals({ ...run, scope3: null, total_location_based_kg: null });
  assert.equal(older.totalTonnes, null, 'a sum without Scope 3 is not the total');
  assert.equal(older.scope3Tonnes, null);
  assert.equal(extractRunScopeTotals(null).totalTonnes, null);
});

test('periods: newest first, a period without a calculation stays empty, and no change is derived', () => {
  const periods = [{ id: 'p1', name: 'FY2024', start_date: '2024-01-01' }, { id: 'p2', name: 'FY2025', start_date: '2025-01-01' }];
  const rows = periodRows(periods, { p2: { id: 'r2', scope1_kg: '1000', scope2_location_kg: '2000', scope3: { total_kg: null }, total_location_based_kg: null } });
  assert.deepEqual(rows.map((r) => r.label), ['FY2025', 'FY2024']);
  assert.deepEqual(rows[0].values, { scope1: 1000, scope2: 2000, scope3: null });
  assert.equal(rows[0].total, null, 'the browser does not add up a total the service did not state');
  assert.deepEqual(rows[1].values, { scope1: null, scope2: null, scope3: null });
  assert.ok(rows.every((r) => !('change' in r) && !('reduction' in r)));
});

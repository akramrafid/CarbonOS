// Command Center derivations: no zero-filling, no misattribution, no score, no derived reductions.
import test from 'node:test';
import assert from 'node:assert/strict';
import {
  UNATTRIBUTED_FACILITY,
  activityStatusCounts,
  evidenceCoverage,
  facilityContribution,
  inventoryState,
  readinessChecklist,
  trendSeries,
  workQueue,
} from '../../src/views/platform/esg/command-center/commandCenterModel.js';

const facilities = [{ id: 'f1', name: 'Plant A' }, { id: 'f2', name: 'Plant B' }];

test('facility contribution: facilities without lines stay null and unattributed lines are never credited', () => {
  const run = {
    lines: [
      { scope: '1', facility_id: 'f1', emissions_kg: '2000' },
      { scope: '2', facility_id: 'f1', emissions_kg: '1000' },
      { scope: '2', facility_id: null, emissions_kg: '500' },
    ],
  };
  const { rows, attributedTotal } = facilityContribution(facilities, run);
  const byId = Object.fromEntries(rows.map((r) => [r.id, r]));
  assert.equal(byId.f1.total, 3);
  assert.equal(byId.f2.total, null, 'no calculated lines is not zero emissions');
  assert.equal(byId[UNATTRIBUTED_FACILITY].total, 0.5);
  assert.equal(attributedTotal, 3.5);
  assert.equal(byId.f2.share, null);
});

test('facility contribution without a run reports nothing calculated', () => {
  const result = facilityContribution(facilities, null);
  assert.equal(result.hasRun, false);
  assert.ok(result.rows.every((r) => r.total === null));
});

test('status counts and evidence coverage ignore superseded history', () => {
  const activities = [
    { status: 'APPROVED', source_ref: 'INV-1' },
    { status: 'SUBMITTED', evidence_snippet: 'kWh 32,500' },
    { status: 'DRAFT' },
    { status: 'SUPERSEDED', source_ref: 'INV-0' },
  ];
  const counts = activityStatusCounts(activities);
  assert.equal(counts.total, 3);
  assert.equal(counts.SUBMITTED, 1);
  assert.deepEqual(evidenceCoverage(activities), { total: 3, withReference: 2, withoutReference: 1, share: 2 / 3 });
  assert.equal(evidenceCoverage([]).share, null);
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

test('a total is shown only when the run and every Scope 3 record were read', () => {
  const all = { data: { items: [{}, {}], total: 2 } };
  assert.equal(inventoryState({ runState: 'ready', scope3: all }), 'ready');
  assert.equal(inventoryState({ runState: 'loading', scope3: all }), 'loading');
  assert.equal(inventoryState({ runState: 'ready', scope3: { data: null } }), 'loading');
  assert.equal(inventoryState({ runState: 'failed', scope3: all }), 'failed');
  assert.equal(inventoryState({ runState: 'ready', scope3: { data: null, error: 'HTTP 500' } }), 'failed');
  assert.equal(inventoryState({ runState: 'ready', scope3: { data: { items: [{}], total: 2 } } }), 'failed');
});

test('trend keeps periods without a run as gaps and derives no change between periods', () => {
  const periods = [
    { id: 'p2', name: 'FY2025', start_date: '2025-01-01' },
    { id: 'p1', name: 'FY2024', start_date: '2024-01-01' },
  ];
  const series = trendSeries(periods, { p2: { id: 'r2', scope1_kg: '1000', scope2_location_kg: '2000' } });
  assert.deepEqual(series.map((p) => p.label), ['FY2024', 'FY2025']);
  assert.equal(series[0].value, null);
  assert.equal(series[1].value, 3);
  assert.ok(series.every((p) => !('change' in p) && !('reduction' in p)));
});

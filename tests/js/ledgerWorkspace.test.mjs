// Ledger workspace helpers: page search/sort never mixes units; lineage is the engine's own line, by state.
import test from 'node:test';
import assert from 'node:assert/strict';
import { filterAndSortPage } from '../../src/views/platform/esg/ledger/ledgerPage.js';
import { latestRun, lineageForRecord } from '../../src/views/platform/esg/calculationRuns.js';

const rows = [
  { id: 'a', activity_type: 'electricity', unit: 'kWh', quantity: '900', activity_start: '2025-02-01', status: 'APPROVED', facility_id: 'f1' },
  { id: 'b', activity_type: 'diesel', unit: 'L', quantity: '5000', activity_start: '2025-01-01', status: 'REJECTED', facility_id: 'f2', meter_ref: 'GEN-2' },
  { id: 'c', activity_type: 'electricity', unit: 'kWh', quantity: '1200', activity_start: '2025-03-01', status: 'SUBMITTED', facility_id: 'f1' },
];

test('page search matches activity, facility name and references', () => {
  assert.deepEqual(filterAndSortPage(rows, { query: 'gen-2' }).map((r) => r.id), ['b']);
  assert.deepEqual(filterAndSortPage(rows, { query: 'plant a', facilityName: { f1: 'Plant A' } }).map((r) => r.id), ['a', 'c']);
});

test('quantity sort groups by unit before comparing amounts', () => {
  // kWh records together (largest first), then litres: 5,000 L is never ranked against 1,200 kWh.
  assert.deepEqual(filterAndSortPage(rows, { sort: 'quantity-desc' }).map((r) => r.id), ['c', 'a', 'b']);
});

test('status sort puts records needing attention first', () => {
  assert.deepEqual(filterAndSortPage(rows, { sort: 'status' }).map((r) => r.id), ['b', 'c', 'a']);
});

test('lineage reports each state without inventing a line', () => {
  assert.equal(lineageForRecord(null, 'a').state, 'no-run');
  const run = {
    id: 'run-1',
    methodology_version: 'carbonos-ghg-scope12-1.3',
    lines: [{ activity_id: 'a', formula: '900 kWh × 0.634 kgCO2e/kWh × 1 share = 570.600000 kgCO2e', emissions_kg: '570.600000' }],
    exceptions: [{ activity_id: 'c', code: 'MISSING_FACTOR', blocking: true }],
    excluded: [{ activity_id: 'd', reason: 'outside boundary' }],
  };
  const calculated = lineageForRecord(run, 'a');
  assert.equal(calculated.state, 'calculated');
  assert.equal(calculated.lines[0].formula, run.lines[0].formula, 'the formula is shown exactly as the engine wrote it');
  assert.equal(lineageForRecord(run, 'c').state, 'exception');
  assert.equal(lineageForRecord(run, 'd').state, 'excluded');
  assert.equal(lineageForRecord(run, 'zzz').state, 'not-in-run');
});

test('latestRun returns null for a period never calculated and fetches the newest run otherwise', async () => {
  const calls = [];
  const get = async (path) => {
    calls.push(path);
    if (path.includes('/periods/p0/')) return { items: [] };
    if (path.includes('/periods/p1/')) return { items: [{ id: 'run-9' }] };
    return { id: 'run-9' };
  };
  assert.equal(await latestRun('p0', get), null);
  assert.deepEqual(await latestRun('p1', get), { id: 'run-9' });
  assert.ok(calls.includes('/api/esg/calculations/run-9'));
});

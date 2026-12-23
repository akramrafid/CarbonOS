// Ledger workspace helpers. Search and order are tested with the service (tests/test_esg_demo_mode.py); lineage is the engine's own line, by state.
import test from 'node:test';
import assert from 'node:assert/strict';
import { formatDates, formatMoment, formatMonths } from '../../src/lib/format.js';
import { lineageForRecord } from '../../src/views/platform/esg/calculationRuns.js';

test('dates are written once per range, with Latin digits in both languages', () => {
  assert.match(formatDates('2026-04-01', '2026-04-30', 'en'), /^1\s?–\s?30 Apr 2026$/);
  assert.equal(formatDates('2026-04-01', '2026-04-01', 'en'), '1 Apr 2026');
  assert.doesNotMatch(formatDates('2025-07-01', '2026-06-30', 'bn'), /[০-৯]/);
  assert.equal(formatDates(null, null, 'en'), '—');
  assert.equal(formatMonths('2026-02-01', '2026-02-28', 'en'), 'Feb 2026'); // a whole month
  assert.match(formatMonths('2025-07-01', '2026-06-30', 'en'), /^Jul 2025\s?–\s?Jun 2026$/);
  assert.match(formatMonths('2026-02-01', '2026-02-27', 'en'), /^1\s?–\s?27 Feb 2026$/); // one day short of it
  assert.equal(formatMoment('2026-12-23T09:01:00', 'en', 'day'), formatMoment('2026-12-23T09:01:00Z', 'en', 'day')); // no zone means UTC
  assert.equal(formatMoment(null, 'en'), '—');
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


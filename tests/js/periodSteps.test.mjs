// The steps of a reporting period only repeat what the service reports: unknown stays unknown, and a gap is never hidden.
import test from 'node:test';
import assert from 'node:assert/strict';
import { periodSteps } from '../../src/views/platform/esg/reports/periodSteps.js';

const states = (input) => Object.fromEntries(periodSteps(input).map((s) => [s.id, s.state]));
const coverage = { series: [{ months: [{ status: 'approved' }, { status: 'missing' }, { status: 'not_due' }] }] };
const open = { status: 'OPEN', revision: 1 };

test('an open period points at the first unfinished step', () => {
  assert.deepEqual(states({ period: open, counts: { DRAFT: 0, SUBMITTED: 2, REJECTED: 1 }, coverage, run: { period_revision: 1, exceptions: [] }, snapshots: [] }),
    { review: 'current', evidence: 'attention', approvals: 'todo', validate: 'done', lock: 'todo', report: 'todo' });
});

test('what is not known yet is neither done nor to do', () => {
  assert.deepEqual(states({ period: open, counts: null, coverage: null, run: undefined, snapshots: null }),
    { review: 'unknown', evidence: 'unknown', approvals: 'unknown', validate: 'unknown', lock: 'todo', report: 'unknown' });
});

test('a blocking note stops the check, and a calculation of an earlier revision must be repeated', () => {
  const counts = { DRAFT: 0, SUBMITTED: 0, REJECTED: 0 };
  assert.equal(states({ period: open, counts, coverage, run: { period_revision: 1, exceptions: [{ blocking: true }] }, snapshots: [] }).validate, 'blocked');
  assert.equal(states({ period: { status: 'OPEN', revision: 2 }, counts, coverage, run: { period_revision: 1, exceptions: [] }, snapshots: [] }).validate, 'current');
  assert.equal(states({ period: open, counts, coverage, run: null, snapshots: [] }).validate, 'current');
});

test('a locked period keeps its gaps visible', () => {
  const locked = states({ period: { status: 'LOCKED', revision: 1 }, counts: { DRAFT: 0, SUBMITTED: 0, REJECTED: 0 }, coverage, run: null, snapshots: [{}] });
  assert.deepEqual(locked, { review: 'done', evidence: 'attention', approvals: 'done', validate: 'done', lock: 'done', report: 'done' });
});

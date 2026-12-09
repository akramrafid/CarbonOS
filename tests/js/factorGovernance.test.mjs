// Factor governance display rules: a synthetic or draft factor is never shown as usable, and dual control holds.
import test from 'node:test';
import assert from 'node:assert/strict';
import {
  approvalAction, bangladeshGridStatus, effectivePeriod, filterFactors, isBangladeshGridFactor,
} from '../../src/views/platform/esg/factors/factorGovernance.js';

const grid = (overrides) => ({
  activity_type: 'electricity', factor_kind: 'grid_average', region: 'BD-NATIONAL', status: 'DRAFT',
  provenance_class: 'PUBLISHED', valid_from: '2024-07-01', ...overrides,
});

test('only Bangladesh grid-average electricity factors are considered', () => {
  assert.equal(isBangladeshGridFactor(grid({})), true);
  assert.equal(isBangladeshGridFactor(grid({ region: 'IN-NATIONAL' })), false);
  assert.equal(isBangladeshGridFactor(grid({ factor_kind: 'supplier_specific' })), false);
});

test('no factor at all is reported as missing', () => {
  assert.deepEqual(bangladeshGridStatus([]), { state: 'missing' });
});

test('a synthetic proposal is awaiting approval, never approved — even if its status says APPROVED', () => {
  const status = bangladeshGridStatus([grid({ provenance_class: 'SYNTHETIC', status: 'APPROVED' })]);
  assert.equal(status.state, 'awaiting-approval');
  assert.equal(status.syntheticOnly, true);
});

test('the newest approved published factor wins', () => {
  const status = bangladeshGridStatus([
    grid({ id: 'old', status: 'APPROVED', valid_from: '2023-07-01' }),
    grid({ id: 'new', status: 'APPROVED', valid_from: '2024-07-01' }),
    grid({ id: 'draft' }),
  ]);
  assert.equal(status.state, 'approved');
  assert.equal(status.factor.id, 'new');
});

test('dual control: the author is told a second admin is needed; only another admin can approve', () => {
  const draft = { status: 'DRAFT', created_by: 'alice', provenance_class: 'PUBLISHED' };
  assert.equal(approvalAction(draft, { canAdmin: true, me: 'alice' }), 'own-draft');
  assert.equal(approvalAction(draft, { canAdmin: true, me: 'bob' }), 'approve');
  assert.equal(approvalAction(draft, { canAdmin: false, me: 'bob' }), 'awaiting');
  assert.equal(approvalAction({ ...draft, provenance_class: 'SYNTHETIC' }, { canAdmin: true, me: 'bob' }), 'blocked-synthetic');
  assert.equal(approvalAction({ status: 'APPROVED' }, { canAdmin: true, me: 'bob' }), 'none');
});

test('effective period and filters', () => {
  assert.equal(effectivePeriod({ valid_from: '2024-07-01', valid_to: null }), '2024-07-01 → open');
  assert.equal(effectivePeriod({}), '—');
  const list = [grid({ id: 'a' }), grid({ id: 'b', status: 'APPROVED', activity_type: 'diesel' })];
  assert.deepEqual(filterFactors(list, { status: 'APPROVED' }).map((f) => f.id), ['b']);
  assert.deepEqual(filterFactors(list, { activity: 'electricity' }).map((f) => f.id), ['a']);
});

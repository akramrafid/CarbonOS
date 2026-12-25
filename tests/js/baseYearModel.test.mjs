// The base-year page repeats the service's figures: an applied change keeps the effect stored with its recalculation,
// and a change that nobody measured completely has no figure.
import test from 'node:test';
import assert from 'node:assert/strict';
import { baseYearSteps, changeEffect } from '../../src/views/platform/esg/boundaries/baseYearModel.js';

const applied = { id: 'c1', status: 'APPLIED', restatement_id: 'r1' };
const r1 = { id: 'r1', status: 'APPROVED', from_version: 1, to_version: 2, reviewed_by: 'ben', assessment: { changes: [{ change_id: 'c1', delta_tco2e: '10.000', by_scope: { scope1: '1.000', scope2: '9.000' } }] } };

test('an applied change shows the effect stored with its recalculation', () => {
  const effect = changeEffect(applied, { changes: [] }, [r1]);
  assert.equal(effect.state, 'applied');
  assert.equal(effect.delta, '10.000');
  assert.equal(effect.restatement.to_version, 2);
  assert.equal(changeEffect(applied, { changes: [] }, []).delta, null, 'a recalculation that cannot be read gives no figure');
});

test('an open change uses the current assessment, and a partly unknown one has no figure', () => {
  const c = { id: 'c2', status: 'APPROVED' };
  const row = { change_id: 'c2', delta_tco2e: '4.000', by_scope: { scope1: '4.000', scope2: null } };
  assert.equal(changeEffect(c, { changes: [row], unknown: [] }).delta, '4.000');
  assert.deepEqual([changeEffect(c, { changes: [row], unknown: [{ change_id: 'c2' }] }).state, changeEffect(c, { changes: [row], unknown: [{ change_id: 'c2' }] }).delta], ['unknown', null]);
  assert.equal(changeEffect({ id: 'c3', status: 'PENDING' }, { changes: [row] }).state, 'none');
});

const states = (input) => baseYearSteps(input).map((s) => `${s.id}:${s.state}:${s.text || ''}`);
test('the three decisions follow the service', () => {
  assert.deepEqual(states({ assessment: { status: 'NOT_SET' }, versions: [], changes: [], restatements: [] }), ['policy:current:policyNone', 'changes:todo:changesNone', 'restatement:todo:restateNone']);
  assert.deepEqual(states({ assessment: { status: 'RECALCULATION_REQUIRED' }, versions: [{ version: 1, status: 'APPROVED', reviewed_by: 'ben' }], changes: [{ status: 'APPROVED' }], restatements: [] }),
    ['policy:done:policyDone', 'changes:done:changesDone', 'restatement:current:restateDue']);
  assert.deepEqual(states({ assessment: { status: 'UNKNOWN', ownership_changes_not_assessed: [{}] }, versions: [{ version: 1, status: 'APPROVED' }], changes: [], restatements: [r1] }),
    ['policy:done:policyAlone', 'changes:attention:changesUnmeasured', 'restatement:done:restateDone']);
  assert.deepEqual(states({ assessment: null, versions: null, changes: null, restatements: null }), ['policy:unknown:', 'changes:unknown:', 'restatement:unknown:']);
});

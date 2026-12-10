// Compliance ladder: a prepared report is never verification or compliance, and those two steps are never inferred.
import test from 'node:test';
import assert from 'node:assert/strict';
import { assuranceLadder } from '../../src/views/platform/esg/compliance/complianceModel.js';
import { WORKSPACE_I18N } from '../../src/content/workspace/workspaceI18n.js';

test('compliance text never calls anything "compliant"', () => {
  const text = Object.values(WORKSPACE_I18N.en.workspace.compliance).join(' ');
  assert.doesNotMatch(text, /\bcompliant\b/i);
  assert.doesNotMatch(text, /\bcertified\b/i);
});

const states = (steps) => Object.fromEntries(steps.map((s) => [s.id, s.state]));

test('everything CarbonOS can show is done, and verification and compliance are still outside it', () => {
  const steps = assuranceLadder({
    period: { status: 'LOCKED' },
    report: { all_requirements_addressed: true, requirements: [{ missing: [] }, { missing: [] }] },
    snapshotCount: 1,
  });
  assert.deepEqual(states(steps), {
    prepared: 'done', evidence: 'done', internalReview: 'done',
    independentVerification: 'outside', regulatoryCompliance: 'outside',
  });
});

test('gaps and an open period keep later steps undone', () => {
  const steps = assuranceLadder({
    period: { status: 'OPEN' },
    report: { all_requirements_addressed: false, requirements: [{ missing: ['scope2 value'] }, { missing: [] }] },
    snapshotCount: 0,
  });
  assert.equal(states(steps).prepared, 'todo');
  assert.equal(steps.find((s) => s.id === 'evidence').detail.withEvidence, 1);
  assert.equal(states(steps).internalReview, 'todo');
});

test('without data the first steps are unknown, never assumed', () => {
  assert.deepEqual(states(assuranceLadder()), {
    prepared: 'unknown', evidence: 'unknown', internalReview: 'unknown',
    independentVerification: 'outside', regulatoryCompliance: 'outside',
  });
});

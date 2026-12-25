// The display logic of carbon projects: no green sign, a path, a block of units that is divided without a gap, and answers that stay empty.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { PATH, TONE, asYesNo, bars, divide, fitOf, locked, numberOr, partFor, path, serials, stepsOf, yesNo } from '../../src/views/platform/esg/carbon/carbonModel.js';
import en from '../../src/content/ui/carbon.en.js';
import bn from '../../src/content/ui/carbon.bn.js';

const read = (texts, group) => group.split('.').reduce((at, k) => at[k], texts);

test('no state of a carbon project has the green sign, and every state has a word in both languages', () => {
  for (const [group, tones] of Object.entries(TONE)) for (const [value, tone] of Object.entries(tones)) {
    assert.ok(['info', 'waiting', 'danger', 'neutral'].includes(tone), `${group}.${value}: ${tone}`);
    for (const texts of [en, bn]) assert.equal(typeof read(texts, group)[value], 'string', `${group}.${value}`);
  }
});

test('no file of the section asks for the green sign', () => {
  const folder = new URL('../../src/views/platform/esg/carbon/', import.meta.url);
  for (const name of readdirSync(folder)) {
    const source = readFileSync(new URL(name, folder), 'utf8');
    assert.doesNotMatch(source, /status-success|tone=["']success|tone: ["']success|:\s*'success'|<Notice[^>]*message=/, name);
  }
});

test('the path marks what is passed, and a paused project stands beside it', () => {
  assert.deepEqual(path('IN_PREPARATION').map((s) => s.place), ['passed', 'now', 'later', 'later', 'later', 'later']);
  assert.ok(path('WITHDRAWN').every((s) => s.place === 'later'));
  const steps = [{ to: 'SUSPENDED' }, { to: 'UNDER_INTERNAL_REVIEW' }];
  assert.equal(stepsOf({ stage: 'IN_PREPARATION', steps }).ahead.to, 'UNDER_INTERNAL_REVIEW');
  assert.deepEqual(stepsOf({ stage: 'IN_PREPARATION', steps }).others, [steps[0]]);
  assert.equal(stepsOf({ stage: PATH.at(-1), steps: [{ to: 'CLOSED' }] }).ahead, null);
});

test('a missing thing leads to the part where it is done', () => {
  for (const [code, part] of Object.entries({ METHOD_MISSING: 'method', BASELINE_MISSING: 'case', ADDITIONALITY_NOT_ACCEPTED: 'case', RISK_MISSING: 'risk', PERIOD_MISSING: 'monitoring', INTEGRITY_FINDINGS_OPEN: 'overview', CORRECTIONS_OPEN: 'review', NO_OUTSIDE_VALIDATION: 'outside', SOMETHING_NEW: 'overview' })) assert.equal(partFor(code), part, code);
});

test('assessments are open during preparation only, and only for people who may enter data', () => {
  assert.equal(locked({ stage: 'DRAFT' }, { write: true }), null);
  assert.equal(locked({ stage: 'DRAFT' }, { write: false }), 'readOnly');
  assert.equal(locked({ stage: 'MONITORING' }, { write: true }), 'fixed');
  assert.equal(locked({ stage: 'CLOSED' }, { write: true }), 'over');
  assert.equal(fitOf({ counts: false, why_not: 'SIMULATED' }), 'SIMULATED');
});

test('a block is divided completely: what is not in the answer is said, and a returned entry uses nothing', () => {
  const lot = { prefix: 'SIM-A', suffix: '', first_no: 1, last_no: 100, left: [{ first_no: 41, last_no: 90 }], entries: [
    { kind: 'RETIRED', state: 'ACCEPTED', first_no: 1, last_no: 20 }, { kind: 'CANCELLED', state: 'WAITING', first_no: 21, last_no: 30 },
    { kind: 'RETIRED', state: 'RETURNED', first_no: 50, last_no: 60 }, { kind: 'REVERSED', state: 'ACCEPTED', first_no: 1, last_no: 5 }] };
  const parts = divide(lot);
  assert.deepEqual(parts.map((p) => [p.kind, p.from, p.to]), [['RETIRED', 1, 20], ['WAITING', 21, 30], ['UNLISTED', 31, 40], ['LEFT', 41, 90], ['UNLISTED', 91, 100]]);
  assert.ok(Math.abs(parts.reduce((sum, p) => sum + p.share, 0) - 1) < 1e-12);
  assert.equal(serials(lot), 'SIM-A 1–100');
  assert.equal(serials(lot, 7, 7), 'SIM-A 7');
});

test('an empty answer stays empty and never becomes a no or a zero', () => {
  assert.deepEqual(['yes', 'no', '', undefined].map(yesNo), [true, false, null, null]);
  assert.deepEqual([true, false, null, undefined].map(asYesNo), ['yes', 'no', '', '']);
  assert.deepEqual(['0', '', ' ', null, '2.5'].map(numberOr), [0, null, null, null, 2.5]);
});

test('the bars of the sensitivity share one line, also when more cost means a smaller result', () => {
  const { middle, rows } = bars([{ input: 'price', low: '0', high: '100' }, { input: 'cost', low: '75', high: '25' }], '50');
  assert.equal(middle, 50);
  assert.deepEqual(rows.map((r) => [r.left, r.width]), [[0, 100], [25, 50]]);
  assert.deepEqual(bars([{ input: 'price', low: '5', high: '5' }], '5').rows.map((r) => [r.left, r.width]), [[50, 0]]);
});

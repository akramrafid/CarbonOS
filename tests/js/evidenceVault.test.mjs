// Evidence Vault rules: model confidence is never verification; source regions keep their coordinates.
import test from 'node:test';
import assert from 'node:assert/strict';
import {
  LETTER_PAGE, linkedActivityRecords, modelConfidence, pagesWithBoxes, regionsForPage, summarizeValues, valueReviewState,
} from '../../src/views/platform/esg/evidence/evidenceModel.js';

test('only a person verifies a value: a 99% model confidence is still awaiting review', () => {
  assert.equal(valueReviewState({ status: 'extracted', confidence: 0.99 }).state, 'awaiting');
  for (const status of ['confirmed', 'corrected', 'entered']) assert.equal(valueReviewState({ status }).state, 'verified');
  assert.equal(valueReviewState({ status: 'rejected' }).state, 'rejected');
});

test('model confidence is a percentage when present and absent otherwise', () => {
  assert.equal(modelConfidence({ confidence: '0.874' }), 87);
  assert.equal(modelConfidence({ confidence: null }), null);
  assert.equal(modelConfidence({}), null);
});

test('summary counts review states and unmapped values', () => {
  const s = summarizeValues([
    { status: 'confirmed', parameter_key: 'kwh' },
    { status: 'extracted', parameter_key: null },
    { status: 'rejected', parameter_key: 'kw' },
  ]);
  assert.deepEqual(s, { total: 3, awaiting: 1, verified: 1, rejected: 1, unmapped: 1 });
});

test('regions keep the extractor coordinates and the view grows for larger pages', () => {
  const values = [
    { id: 1, page: 1, bbox: [40, 80, 120, 96], status: 'confirmed', parameter_key: 'kwh' },
    { id: 2, page: 2, bbox: [10, 800, 60, 830], status: 'extracted', parameter_key: 'kw' },
    { id: 3, page: 1, bbox: null, status: 'extracted' },
  ];
  assert.deepEqual(pagesWithBoxes(values), [1, 2]);
  const p1 = regionsForPage(values, 1);
  assert.deepEqual(p1.regions.map((r) => r.bbox), [[40, 80, 120, 96]]);
  assert.equal(p1.width, LETTER_PAGE.width);
  const p2 = regionsForPage(values, 2);
  assert.equal(p2.height, 830, 'an A4-height box is not clipped and not rescaled');
  assert.equal(p2.regions[0].state, 'awaiting');
});

test('linked ledger records are found by the bill reference written when posting', () => {
  const activities = [
    { id: 'a', source_ref: 'bill b-1 value 7 page 1' },
    { id: 'b', source_ref: 'bill b-10 value 2 page 1' },
    { id: 'c', source_ref: 'Invoice 2025-01' },
  ];
  assert.deepEqual(linkedActivityRecords(activities, 'b-1').map((a) => a.id), ['a']);
});

// Atlas cards: a missing value reads "Not available"; a real zero is still zero.
import test from 'node:test';
import assert from 'node:assert/strict';
import { NOT_AVAILABLE, showNumber, showValue } from '../../src/features/carbon-monitoring/constants/displayValue.js';

test('missing values are never zero or a sample figure', () => {
  for (const missing of [null, undefined, '', Number.NaN]) assert.equal(showValue(missing), NOT_AVAILABLE);
  assert.equal(showValue(0), 0, 'a measured zero (for example no leakage) stays zero');
  assert.equal(showNumber(228370), (228370).toLocaleString());
  assert.equal(showNumber(null), NOT_AVAILABLE);
});

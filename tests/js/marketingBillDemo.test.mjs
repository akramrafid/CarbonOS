import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {
  multiplyDecimals,
  quantizeHalfUp,
  calculateFactorLine,
  buildBillDemo,
  BILL_DEMO_STAGES,
} from '../../src/lib/marketing/billToCarbon.js';
import { getInitialDemoState } from '../../src/lib/esgDemoFixtures.js';

const fixture = JSON.parse(fs.readFileSync(path.resolve('tests/fixtures/marketing_bill_demo.json'), 'utf-8'));

test('multiplyDecimals is exact and keeps the combined scale (no binary floating point)', () => {
  assert.equal(multiplyDecimals('32500.0000', '0.634000'), '20605.0000000000');
  assert.equal(multiplyDecimals('0.1', '0.2'), '0.02');
  assert.equal(multiplyDecimals('-1.5', '2'), '-3.0');
});

test('quantizeHalfUp rounds half away from zero like Python ROUND_HALF_UP', () => {
  assert.equal(quantizeHalfUp('20605.0000000000', 6), '20605.000000');
  assert.equal(quantizeHalfUp('20.6050', 3), '20.605');
  assert.equal(quantizeHalfUp('0.0005', 3), '0.001');
  assert.equal(quantizeHalfUp('0.0004', 3), '0.000');
  assert.equal(quantizeHalfUp('-0.0005', 3), '-0.001');
  assert.equal(quantizeHalfUp('12', 2), '12.00');
});

test('calculateFactorLine reproduces the accounting engine line for the demo inputs', () => {
  const { activity, factor, expected } = fixture;
  const line = calculateFactorLine({
    quantity: activity.quantity,
    unit: activity.unit,
    factorValue: factor.kgco2e_per_unit,
    factorUnit: factor.unit,
  });
  assert.equal(line.emissionsKg, expected.lines[0].emissions_kg);
  assert.equal(line.formula, expected.lines[0].formula);
  assert.equal(line.emissionsTonnes, expected.scope2_location_tonnes);
});

test('calculateFactorLine rejects a unit mismatch instead of guessing a conversion', () => {
  assert.throws(
    () => calculateFactorLine({ quantity: '1', unit: 'MWh', factorValue: '0.5', factorUnit: 'kWh' }),
    /unit/i,
  );
  assert.throws(() => calculateFactorLine({ quantity: 'abc', unit: 'kWh', factorValue: '0.5', factorUnit: 'kWh' }));
});

test('buildBillDemo stays in sync with the workspace demo fixture and the engine fixture', () => {
  const demo = buildBillDemo();
  const state = getInitialDemoState();
  const act = state.activities.find((a) => a.id === fixture.activity.id);
  const fac = state.factors.find((f) => f.id === fixture.factor.id);

  assert.equal(demo.activity.quantity, act.quantity);
  assert.equal(demo.activity.quantity, fixture.activity.quantity);
  assert.equal(demo.factor.value, fac.kgco2e_per_unit);
  assert.equal(demo.factor.value, fixture.factor.kgco2e_per_unit);
  assert.match(demo.factor.source, /DEMO PLACEHOLDER/);

  assert.deepEqual(
    demo.lines.map((l) => ({ method: l.method, emissionsKg: l.emissionsKg, formula: l.formula })),
    fixture.expected.lines.map((l) => ({ method: l.method, emissionsKg: l.emissions_kg, formula: l.formula })),
  );
  assert.equal(demo.totals.scope2LocationTonnes, fixture.expected.scope2_location_tonnes);
  assert.equal(demo.totals.scope2MarketTonnes, fixture.expected.scope2_market_tonnes);
  assert.deepEqual(demo.disclosures.map((d) => d.code), fixture.expected.disclosed_exceptions.map((d) => d.code));
});

test('buildBillDemo is labelled as demonstration data and never claims verification', () => {
  const demo = buildBillDemo();
  assert.equal(demo.provenance.origin, 'demo_fixture');
  assert.equal(demo.provenance.verification, 'not_verifiable');
  assert.equal(demo.isDemonstration, true);
  assert.match(demo.invoice.issuer, /fictional/i);
  assert.match(demo.invoice.customer, /fictional/i);
  // The invoice's billed kWh must equal the ledger activity, otherwise the story contradicts itself.
  assert.equal(demo.invoice.unitsKwh, '32500');
});

test('the nine pipeline stages are ordered and uniquely identified', () => {
  const ids = BILL_DEMO_STAGES.map((s) => s.id);
  assert.deepEqual(ids, [
    'ingest', 'preprocess', 'extract', 'evidence', 'review', 'factor', 'calculate', 'ledger', 'report',
  ]);
});

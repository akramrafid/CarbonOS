import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import en from '../../src/content/ui/climate.en.js';
import ui from '../../src/content/ui/en.js';
import { about, alertRows, forecastRows, monthEnd, recorded, timeline, whyValues } from '../../src/views/platform/esg/climate/climateModel.js';
import { getCapability } from '../../src/config/capabilities.js';
import { axis, pieces } from '../../src/components/ui/charts/timeScale.js';

const python = (name) => readFileSync(`inference/esg_rag/${name}.py`, 'utf8');
const codes = (text, pattern) => [...new Set([...text.matchAll(pattern)].map((m) => m[1]))];

test('an estimate is rounded to three digits, a recorded figure is not, and nothing missing becomes a number', () => {
  assert.equal(about(278594.3, 'kg CO2e'), '279');
  assert.equal(about(1234567, 'kWh'), '1,230,000');
  assert.equal(about(2541, 'kg CO2e'), '2.54');
  assert.equal(recorded(278144, 'kg CO2e'), '278.1');
  assert.equal(recorded(127614.25, 'm3'), '127,614.25');
  assert.equal(about(null, 'kWh'), null);
  assert.equal(recorded(undefined, 'kWh'), null);
  assert.equal(monthEnd('2024-02-01'), '2024-02-29');
});

test('a month without a complete record interrupts the line and has no value', () => {
  const rows = forecastRows({ history: [
    { month: '2026-01-01', status: 'usable', value: 5 }, { month: '2026-02-01', status: 'partial', value: 2 }, { month: '2026-03-01', status: 'usable', value: 7 },
  ], points: [{ month: '2026-04-01', value: 8, low: 6, high: 9, baseline: 5 }] });
  assert.equal(rows[1].value, null);
  assert.deepEqual(pieces(rows, 'value'), [[[0, 5]], [[2, 7]]]);
  assert.deepEqual(rows[3], { month: '2026-04-01', status: 'estimate', estimate: 8, low: 6, high: 9, baseline: 5 });
});

test('the axis holds every value, has round steps, and starts at zero unless all values lie far above it', () => {
  for (const values of [[0, 3], [240059, 284615], [5, 5], [0.002, 0.0071], [100, 900], [0, 0]]) {
    const a = axis(values);
    assert.ok(a.min <= Math.min(...values) && a.max >= Math.max(...values) && a.max > a.min, String(values));
    assert.ok(a.ticks.length >= 2 && a.ticks.length <= 7, `${values}: ${a.ticks}`);
  }
  assert.equal(axis([100, 900]).min, 0);
  assert.ok(axis([240059, 284615]).min > 0);
  assert.equal(axis([null, undefined]), null);
});

test('the timeline has every month between the flags and a row for each facility', () => {
  const line = timeline([{ facility_id: 'a', month: '2026-02-01' }, { facility_id: 'b', month: '2026-06-01' }, { facility_id: 'a', month: '2026-06-01' }]);
  assert.equal(line.months.length, 12);
  assert.deepEqual([line.months[0], line.months.at(-1)], ['2025-07-01', '2026-06-01']);
  assert.deepEqual(line.rows.map((r) => [r.id, r.cells.flat().length]), [['a', 2], ['b', 1]]);
});

test('every code the service can send has words', () => {
  const series = python('climate_series');
  const service = python('climate_service');
  const refusals = codes(series + service, /(?:_why\(|"code": |problem\[p\.id\] = |"market" else |return None, |METHOD.*?", |\("\w+_(?:version|basis|method)", )"([A-Z_]+)"/g)
    .concat(codes(series, /"([A-Z_]+)" if method == "market"/g)).filter((c) => !(c in en.limit));
  assert.ok(refusals.length >= 12);
  assert.deepEqual(refusals.filter((c) => !(c in en.reason)), []);
  const registry = JSON.parse(readFileSync('inference/esg_rag/climate_models.json', 'utf8'));
  assert.deepEqual(registry.forecasting.flatMap((m) => m.limitations || []).filter((c) => !(c in en.limit)), []);
  const rules = codes(python('climate_alerts').split('RULES = {')[1].split('\n}')[0], /"([A-Z_]+)": \(/g);
  assert.equal(rules.length, 11);
  for (const group of ['rule', 'why', 'next']) assert.deepEqual(Object.keys(en.alerts[group]).sort(), [...rules].sort(), group);
  assert.deepEqual(Object.keys(registry.classes).sort(), Object.keys(en.drawer.classes).sort());
  assert.deepEqual(Object.keys(registry.anomalies[0].metrics.uci_confirmation.planted_found_pct).map((k) => k.replace('.', '_')).sort(), Object.keys(en.review.fault).sort());
  const refused = codes(python('climate_alerts') + service + python('climate_router'), /CodedError\(\d+, "([A-Z_]+)"/g);
  assert.deepEqual(refused.filter((c) => !(c in ui.workspace.errors)), []);
});

test('the reason for a flag gets its figures, also where some are unknown', () => {
  const base = { unit: 'kWh', expected: 100, expected_low: 80, expected_high: 120 };
  const status = (s) => s;
  assert.equal(whyValues({ ...base, rule: 'UNEXPECTED_HIGH', details: { difference_from_expected: 0.523, limit_share: 0.2 } }, status).difference, '52');
  assert.equal(whyValues({ ...base, rule: 'LEVEL_SHIFT', details: { times: 1.3, difference_from_expected: 0.4 } }, status).difference, '30');
  assert.equal(whyValues({ ...base, rule: 'RATE_JUMP', details: { before_kg_per_unit: 0.62, now_kg_per_unit: 0.71234 } }, status).now, '0.712');
  assert.equal(whyValues({ ...base, rule: 'UNIT_CHANGED', details: { before: ['kWh'], now: ['MWh'] } }, status).before, 'kWh');
  for (const [rule, text] of Object.entries(en.alerts.why)) {
    const values = whyValues({ ...base, rule, details: {} }, () => 'no record');
    for (const [, name] of text.matchAll(/\{\{(\w+)\}\}/g)) assert.ok(name in values, `${rule}: ${name}`);
  }
  assert.equal(alertRows([{ month: '2026-02-01', status: 'missing', value: null }], { month: '2026-02-01', expected: 3, expected_low: 2, expected_high: 4 })[0].flagged, true);
});

test('the page never calls an estimate a report, or a flag a proof', () => {
  assert.match(en.notReport, /not reported emissions/);
  assert.match(getCapability('climate_anomalies').note, /neither an error nor fraud/); // shown above the list
  assert.match(en.alerts.intro, /changes no record/);
  assert.match(en.alert.limitsText, /is not known/);
  const text = JSON.stringify(en);
  assert.doesNotMatch(text, /real[- ]time|AI-powered|\baccura(te|cy)\b|guarantee|certif(?!icates)/i);
});

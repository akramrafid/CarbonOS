import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import en from '../../src/content/ui/studio.en.js';
import bn from '../../src/content/ui/studio.bn.js';
import libraryBn from '../../src/content/ui/studioLibrary.bn.js';
import ui from '../../src/content/ui/en.js';
import { COMMON, ELECTRIC, PLACE, PRICES, STEAM, budgetScale, changes, entersAt, illustrative, influence, money, onlyBudgetDiffers, percent, stepFor, tonnes, yearRows } from '../../src/views/platform/esg/studio/studioModel.js';
import { getCapability } from '../../src/config/capabilities.js';

const python = (name) => readFileSync(`inference/esg_rag/${name}.py`, 'utf8');
const all = ['decarb_plan', 'decarb_service', 'decarb_model', 'decarb_economics', 'decarb_optimizer'].map(python).join('\n');
const library = JSON.parse(readFileSync('inference/esg_rag/decarb_measures.json', 'utf8'));
const codes = (text, pattern) => [...new Set([...text.matchAll(pattern)].map((m) => m[1]))];
const speaks = (group, keys) => { for (const texts of [en, bn]) for (const key of keys) assert.ok(texts[group][key], `${group}.${key}`); };

test('every reason, input, category, unit and error of the service has words in both languages', () => {
  const reasons = [...codes(all, /_why\("([A-Z_]+)"/g), ...codes(all, /"code": "([A-Z_]+)"/g)];
  assert.ok(reasons.length > 15, String(reasons.length));
  const stated = new Set([...Object.keys(en.reason), ...Object.keys(en.limit)]);
  assert.deepEqual(reasons.filter((c) => !stated.has(c)), []);
  speaks('input', [...Object.keys(library.inputs), ...Object.keys(library.facility_inputs), ...PRICES]);
  speaks('category', new Set(library.measures.map((m) => m.category)));
  for (const code of codes(all, /CodedError\(\d+, "([A-Z_]+)"/g)) assert.ok(ui.esg?.errors?.[code] || JSON.stringify(ui).includes(`"${code}":`), code);
});

test('the Bangla library covers every measure, with as many limits as the English one', () => {
  assert.deepEqual(Object.keys(libraryBn).sort(), library.measures.map((m) => m.id).sort());
  for (const m of library.measures) {
    assert.equal(libraryBn[m.id].limits.length, m.limits.length, m.id);
    assert.equal(libraryBn[m.id].mv.length, 4, m.id);
    assert.ok(libraryBn[m.id].name && libraryBn[m.id].how, m.id);
  }
});

test('the site form asks for every facility input and the measure form knows the common ones', () => {
  assert.deepEqual([...ELECTRIC, ...STEAM, ...PLACE].sort(), Object.keys(library.facility_inputs).sort());
  for (const key of COMMON) assert.ok(library.measures.some((m) => m.inputs.includes(key)), key);
});

const steps = [{ capex: 0, measures: [], avoided_kg: 0 }, { capex: 10, measures: ['a'], avoided_kg: 5 }, { capex: 30, measures: ['b'], avoided_kg: 9 }];

test('the budget control only looks up plans the service worked out', () => {
  assert.equal(stepFor(steps, 29), steps[1]);
  assert.equal(stepFor(steps, 30), steps[2]);
  assert.equal(stepFor(steps, null), steps[2]);
  assert.equal(stepFor([], 5), null);
  assert.equal(entersAt(steps, 'b'), 30);
  assert.equal(entersAt(steps, 'c'), null);
  const scale = budgetScale([{ capex: 178.4e6 }]);
  assert.ok(scale.max >= 178.4e6 && Number.isInteger(scale.max / scale.step));
  assert.deepEqual(changes(['a', 'b'], ['b', 'c']), { added: ['c'], removed: ['a'] });
});

test('the curve stands in for the answer only while nothing but the budget moved', () => {
  const measures = [];
  const a = { objective: 'max_reduction', measures, limits: { budget: 1, target_pct: 25 } };
  assert.equal(onlyBudgetDiffers(a, { ...a, limits: { ...a.limits, budget: 2 } }), true);
  assert.equal(onlyBudgetDiffers(a, { ...a, limits: { budget: 2, target_pct: 30 } }), false);
  assert.equal(onlyBudgetDiffers(a, { ...a, measures: [1] }), false);
  assert.equal(onlyBudgetDiffers(a, { ...a, objective: 'min_cost' }), false);
});

test('figures are written as estimates, and an absent one is never zero', () => {
  assert.equal(tonnes(11589123), '11,600');
  assert.equal(tonnes(null), null);
  assert.equal(money(59950000, 'BDT', 'million', true), '59.95 million BDT');
  assert.equal(money(undefined, 'BDT', 'million'), null);
  assert.equal(percent(0), '0 %');
  assert.equal(percent(-0.01), '0 %');
  assert.equal(percent(2.34), '+2.3 %');
  assert.deepEqual(illustrative({ weak: [{ key: 'capex' }] }), { cost: true, engineering: false });
  assert.deepEqual(illustrative({ weak: [] }), { cost: false, engineering: false });
});

test('the target stands in its year only, and the base year is not drawn as a scenario', () => {
  const rows = yearRows({ base_year_kg: 1000, base_year: { period: { end_date: '2025-06-30' } }, target: { year: 2027, pct: 20 },
    portfolio: { path: [{ year: 2026, scenario_kg: 900, reference_kg: 1000 }, { year: 2027, scenario_kg: 800, reference_kg: 1000 }] } });
  assert.deepEqual(rows, [{ month: '2025-01-01', value: 1 }, { month: '2026-01-01', estimate: 0.9, baseline: 1 }, { month: '2027-01-01', estimate: 0.8, baseline: 1, goal: 0.8 }]);
});

test('the strongest assumption comes first and the joint cases stay apart', () => {
  const c = (name, side, npv) => ({ name, side, npv, same_choice: true, still_fits: true });
  const { rows, central } = influence({ cases: [c('central', 'central', 10), c('x', 'low', 9), c('x', 'high', 11), c('y', 'low', 2), c('all_favourable', 'together', 99)] });
  assert.equal(central.npv, 10);
  assert.deepEqual(rows.map((r) => [r.id, r.from, r.to]), [['y', 2, 10], ['x', 9, 11]]);
});

test('the capability is experimental and the page calls nothing a forecast or a verified saving', () => {
  assert.equal(getCapability('decarbonization_plans').status, 'EXPERIMENTAL');
  assert.match(en.planning, /Not a measured saving, not a verified reduction and not a carbon credit/);
  assert.match(en.time.source, /Scenario, not a forecast/);
  assert.equal(en.illustrativeCost, 'ILLUSTRATIVE COST');
  assert.equal(en.illustrativeEngineering, 'ILLUSTRATIVE ENGINEERING ASSUMPTION');
});

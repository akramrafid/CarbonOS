// What the Decarbonization Studio does with the service's answer: look up, round for reading, and change inputs. It never
// works out emissions, money or a choice of measures: every figure on the page is one the service returned.
import { formatQuantity } from '../../../../lib/format.js';

export const API = '/api/esg/decarbonization';
export const CLASSES = ['APPROVED_RECORD', 'MEASURED', 'SUPPLIER_QUOTE', 'ENGINEER', 'PUBLISHED', 'ILLUSTRATIVE'];
export const COMMON = ['capex', 'opex_change', 'life_years', 'lead_months', 'downtime_days'];
export const ELECTRIC = ['lighting_pct', 'motors_pct', 'compressed_air_pct', 'hvac_pct', 'operation'];
export const STEAM = ['boiler_fuel_pct', 'stack_loss_pct', 'other_loss_pct', 'distribution_loss_pct', 'trap_loss_pct', 'condensate_loss_pct', 'hot_water_pct'];
export const PLACE = ['roof_m2', 'pv_limit_kw', 'max_downtime_days'];
export const PRICES = ['price_electricity', 'price_gas', 'price_export'];
const MONEY = ['capex', 'opex_change', 'replacement_cost', 'penalty_avoided', ...PRICES];

const known = (v) => v !== null && v !== undefined;
const three = (n) => Number(Number(n).toPrecision(3));

/** An estimate, to three digits. More digits would claim a precision that nobody has. */
export const about = (v) => (known(v) ? formatQuantity(three(v)) : null);
export const tonnes = (kg) => (known(kg) ? about(kg / 1000) : null);
/** Money: in millions from one million on. `exact` keeps the digits of an amount somebody entered. */
export function money(v, currency, million, exact = false) {
  if (!known(v)) return null;
  const big = Math.abs(v) >= 1e6;
  const n = big ? v / 1e6 : v;
  return `${formatQuantity(exact ? Number(n.toFixed(big ? 3 : 2)) : three(n))}${big ? ` ${million}` : ''} ${currency}`;
}
export function percent(v, digits = 1) {
  if (!known(v)) return null;
  const n = Number(v.toFixed(digits)) || 0; // so that neither "+0" nor "-0" is written
  return `${n > 0 ? '+' : ''}${formatQuantity(n)} %`;
}

/** The step of the budget curve that this budget pays for. The service worked every step out; this only finds it. */
export function stepFor(frontier, budget) {
  if (!frontier?.length) return null;
  return budget === null ? frontier.at(-1) : frontier.findLast((s) => s.capex <= budget + 1e-6) || null;
}

/** The smallest budget at which the largest reduction uses this measure, or null if it never does. */
export const entersAt = (frontier, id) => frontier?.find((s) => s.measures.includes(id))?.capex ?? null;

/** True if two plans differ in nothing but the budget, and the goal is the one the budget curve was made for. */
export function onlyBudgetDiffers(a, b) {
  if (!a || !b || b.objective !== 'max_reduction') return false;
  return Object.keys({ ...a, ...b }).every((k) => (k === 'limits'
    ? Object.keys({ ...a.limits, ...b.limits }).every((l) => l === 'budget' || JSON.stringify(a.limits[l]) === JSON.stringify(b.limits[l]))
    : a[k] === b[k]));
}

/** A round end and step for the budget control: about a hundred steps to just past the last useful amount. */
export function budgetScale(frontier) {
  const last = frontier?.at(-1)?.capex || 0;
  if (!last) return { max: 1e6, step: 1e4 };
  const raw = last / 100;
  const power = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((m) => m * power).find((s) => s >= raw);
  return { max: Math.ceil(last / step) * step, step };
}

/** What came in and what went out between two results. */
export function changes(before, after) {
  if (!before || !after) return { added: [], removed: [] };
  return { added: after.filter((i) => !before.includes(i)), removed: before.filter((i) => !after.includes(i)) };
}

/** Which of the two labels of an illustrative figure apply. */
export function illustrative(evidence) {
  const weak = evidence?.weak || [];
  return { cost: weak.some((w) => MONEY.includes(w.key)), engineering: weak.some((w) => !MONEY.includes(w.key)) };
}

export const updateMeasure = (inputs, id, patch) => ({ ...inputs, measures: inputs.measures.map((m) => (m.id === id ? { ...m, ...patch } : m)) });
export const updateSite = (inputs, id, values) => ({ ...inputs, sites: { ...inputs.sites, [id]: values } });
export const updateLimits = (inputs, patch) => ({ ...inputs, limits: { ...inputs.limits, ...patch } });

/** A new candidate with no value filled in: the engine names what is missing. */
export function addMeasure(inputs, kind, facility) {
  const taken = new Set(inputs.measures.map((m) => m.id));
  let n = 1;
  while (taken.has(`${kind}-${n}`)) n += 1;
  return { id: `${kind}-${n}`, kind, facility_id: facility, order_year: 1, use: 'optional', values: {} };
}

/** The unit of every assumption, as the library states it. */
export const unitsOf = ({ inputs, facility_inputs: site }, economy) => Object.fromEntries([
  ...Object.entries({ ...inputs, ...site }).map(([k, r]) => [k, r.unit]), ...PRICES.map((k) => [k, 'money']), ...Object.keys(economy).map((k) => [k, '%'])]);

/** Text fields of a form to assumptions: an empty value stays empty, and is never sent as zero. */
export function readAssumptions(form, keys) {
  const data = new FormData(form);
  return Object.fromEntries(keys.map((key) => {
    const text = (name) => String(data.get(`${key}.${name}`) ?? '').trim();
    const value = text('value');
    if (value === '') return null;
    const number = Number(value.replace(/,/g, ''));
    return [key, Object.fromEntries(Object.entries({
      value: Number.isNaN(number) ? value : number, class: text('class'), source: text('source'), date: text('date'), currency: text('currency'),
    }).filter(([, v]) => v !== ''))];
  }).filter(Boolean));
}

/** Rows of the yearly chart: the base year, then each year with and without the plan. */
export function yearRows(answer) {
  const { portfolio, base_year_kg: base, base_year: year, target } = answer;
  const start = Number(String(year.period.end_date).slice(0, 4));
  const t = (kg) => kg / 1000;
  return [{ month: `${start}-01-01`, value: t(base) }, ...portfolio.path.map((y) => ({
    month: `${y.year}-01-01`, estimate: t(y.scenario_kg), baseline: t(y.reference_kg),
    ...(target && target.year === y.year ? { goal: t(base * (1 - target.pct / 100)) } : {}),
  }))];
}

/** Assumptions by how far they move the present value, the strongest first. The two joint cases stand apart. */
export function influence(answer) {
  const central = answer.cases.find((c) => c.name === 'central');
  const names = [...new Set(answer.cases.map((c) => c.name))].filter((n) => !['central', 'all_unfavourable', 'all_favourable'].includes(n));
  const rows = names.map((name) => {
    const sides = Object.fromEntries(answer.cases.filter((c) => c.name === name).map((c) => [c.side, c]));
    const values = Object.values(sides).map((c) => c.npv).concat(central.npv);
    return { id: name, ...sides, from: Math.min(...values), to: Math.max(...values), kept: Object.values(sides).every((c) => c.same_choice), fits: Object.values(sides).every((c) => c.still_fits) };
  });
  return { central, rows: rows.sort((a, b) => (b.to - b.from) - (a.to - a.from)) };
}

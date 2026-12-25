// What the service sent, arranged for the page. No emission is calculated here: kilograms are shown as tonnes, and an
// estimate is rounded, because more digits would promise a precision it does not have.
import { formatQuantity, tonnes } from '../../../../lib/format.js';

export const HORIZONS = [1, 3, 6, 12];
export const SCOPE_TARGETS = ['scope2_location', 'scope2_market', 'scope1', 'scope3'];
export const SEVERITY_TONE = { high: 'danger', medium: 'waiting', low: 'info' };
export const STATE_TONE = { DETECTED: 'info', OPEN: 'waiting', INVESTIGATING: 'waiting', RESOLVED: 'success', DISMISSED: 'neutral' };
const isKg = (unit) => unit === 'kg CO2e';
export const shownUnit = (unit) => (isKg(unit) ? 'tCO₂e' : unit === 'm3' ? 'm³' : unit);

/** Three significant digits: 278,594 kg is "279" t. The value itself is not changed. */
export function about(value, unit) {
  if (value === null || value === undefined) return null;
  return formatQuantity(Number(Number(isKg(unit) ? value / 1000 : value).toPrecision(3)));
}

/** A recorded figure keeps its digits. */
export const recorded = (value, unit) => (value === null || value === undefined ? null : isKg(unit) ? tonnes(value, 1) : formatQuantity(value));

export const monthEnd = (month) => new Date(Date.UTC(Number(month.slice(0, 4)), Number(month.slice(5, 7)), 0)).toISOString().slice(0, 10);

/** One row per month for the chart and its table: approved months first, then the estimates. */
export function forecastRows({ history, points }) {
  return [
    ...history.map((h) => ({ month: h.month, status: h.status, value: h.status === 'usable' ? h.value : null })),
    ...points.map((p) => ({ month: p.month, status: 'estimate', estimate: p.value, low: p.low, high: p.high, baseline: p.baseline })),
  ];
}

/** Months around a flag; the month in question carries what was expected there. */
export function alertRows(series, alert) {
  return series.map((s) => ({
    month: s.month, status: s.status, value: s.status === 'usable' ? s.value : null,
    ...(s.month === alert.month ? { flagged: true, expected: alert.expected, low: alert.expected_low, high: alert.expected_high } : {}),
  }));
}

/** The flags of a timeline: every month between the first and the last flag, at least a year, and a row per facility. */
export function timeline(alerts, least = 12) {
  if (!alerts.length) return { months: [], rows: [] };
  const number = (m) => Number(m.slice(0, 4)) * 12 + Number(m.slice(5, 7)) - 1;
  const all = alerts.map((a) => number(a.month));
  const last = Math.max(...all);
  const first = Math.min(...all, last - least + 1);
  const months = Array.from({ length: last - first + 1 }, (_, i) => `${Math.floor((first + i) / 12)}-${String(((first + i) % 12) + 1).padStart(2, '0')}-01`);
  const rows = [...new Set(alerts.map((a) => a.facility_id))].map((id) => ({
    id, cells: months.map((month) => alerts.filter((a) => a.facility_id === id && a.month === month)),
  }));
  return { months, rows };
}

/** The figures a rule's explanation needs, as text. */
export function whyValues(alert, statusText) {
  const d = alert.details || {};
  const pct = (share) => (Number.isFinite(share) ? formatQuantity(Math.round(Math.abs(share) * 100)) : '—');
  const rate = (value) => (Number.isFinite(value) ? formatQuantity(Number(value.toPrecision(3))) : '—');
  const list = (value) => (Array.isArray(value) ? value.join(', ') : value ?? '—');
  return {
    state: statusText(d.status), times: rate(d.times), before: alert.rule === 'RATE_JUMP' ? rate(d.before_kg_per_unit) : list(d.before),
    now: alert.rule === 'RATE_JUMP' ? rate(d.now_kg_per_unit) : list(d.now), records: d.records, share: pct(d.share), meters: list(d.meters),
    kw: formatQuantity(d.rated_kw), most: `${about(alert.expected_high, alert.unit) ?? '—'} ${shownUnit(alert.unit)}`,
    difference: pct(alert.rule === 'LEVEL_SHIFT' ? d.times - 1 : d.difference_from_expected), limit: pct(d.limit_share),
  };
}

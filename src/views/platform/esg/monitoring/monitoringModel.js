// The arithmetic of the monitoring pages: days, places on the screen, words for numbers. Every amount, average and share is the
// service's own; nothing here adds up energy.
import { formatQuantity } from '../../../../lib/format.js';

const DAY = 86_400_000;
const localeOf = (language) => (language === 'bn' ? 'bn-BD-u-nu-latn' : 'en-GB');
const known = new Map();
const formatter = (language, zone, parts) => {
  const key = JSON.stringify([language, zone, parts]);
  if (!known.has(key)) known.set(key, new Intl.DateTimeFormat(localeOf(language), { timeZone: zone, ...parts }));
  return known.get(key);
};
const CLOCK = { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' };
const PARTS = {
  time: CLOCK, day: { weekday: 'short', day: 'numeric', month: 'short' }, short: { day: 'numeric', month: 'short' },
  moment: { weekday: 'short', day: 'numeric', month: 'short', ...CLOCK }, full: { day: 'numeric', month: 'short', year: 'numeric', ...CLOCK },
};
/** An instant in the time of the facility, not of the reader: a night shift is at night there. */
export const at = (iso, zone, language, detail = 'moment') => (iso ? formatter(language, zone, PARTS[detail]).format(new Date(iso)) : '—');

const NUMBERS = { year: 'numeric', month: '2-digit', day: '2-digit', ...CLOCK };
const fields = (instant, zone) => Object.fromEntries(formatter('en', zone, NUMBERS).formatToParts(new Date(instant)).map((p) => [p.type, p.value]));
export const localDay = (instant, zone) => { const f = fields(instant, zone); return `${f.year}-${f.month}-${f.day}`; };
export const localHour = (instant, zone) => Number(fields(instant, zone).hour);

/** "2026-03-01T08:00" on the clocks of the facility as an instant. An hour that a clock change skips becomes the next one. */
export function instantIn(zone, local) {
  const wanted = Date.parse(`${local}Z`);
  let guess = wanted;
  for (let i = 0; i < 2; i += 1) {
    const f = fields(guess, zone);
    guess += wanted - Date.parse(`${f.year}-${f.month}-${f.day}T${f.hour}:${f.minute}Z`);
  }
  return new Date(guess).toISOString();
}

export const addDays = (day, n) => new Date(Date.parse(`${day}T00:00:00Z`) + n * DAY).toISOString().slice(0, 10);
export const daysIn = (range) => Math.round((Date.parse(range.end) - Date.parse(range.start)) / DAY) + 1;
export const MOST_DAYS = 93;
/** The last n local days, today included. */
export const lastDays = (n, now, zone) => { const end = localDay(now, zone); return { start: addDays(end, 1 - n), end }; };
export const stepFor = (range) => (daysIn(range) <= 2 ? 'quarter' : daysIn(range) <= 31 ? 'hour' : 'day');
export const validRange = (range) => /^\d{4}-\d\d-\d\d$/.test(range?.start) && /^\d{4}-\d\d-\d\d$/.test(range?.end) && range.start <= range.end && daysIn(range) <= MOST_DAYS;

/** A figure with as many digits as a reader uses. The exact value stands in the evidence. */
export function figure(value) {
  if (value === null || value === undefined || value === '') return null;
  const n = Number(value);
  if (!Number.isFinite(n)) return null;
  const digits = Math.abs(n) >= 1000 ? 0 : Math.abs(n) >= 100 ? 1 : 2;
  return formatQuantity(Number(n.toFixed(digits)));
}
/** A share is rounded down: 99.96 % measured is not 100 %. */
export const percent = (share) => (share === null || share === undefined ? null : formatQuantity(Math.floor(Number(share) * 1000 + 1e-9) / 10));

/** What a chart of this kind of measurement is drawn in: a counter as its mean rate, everything else as it is. */
export const rateUnit = (nature, unit) => (nature === 'COUNTER' ? ({ kWh: 'kW', kvarh: 'kvar', m3: 'm³/h' }[unit] || `${unit}/h`) : unit);
export const shownUnit = (unit) => (unit === 'm3' ? 'm³' : unit);

/** Points as a list in the order of the tree, each with its depth; beside each other, those with meters behind them come first. A parent outside the list makes a point a root. */
export function tree(points) {
  const ids = new Set(points.map((p) => p.id));
  const front = new Set(points.map((p) => p.parent_id));
  const ordered = [...points].sort((a, b) => front.has(b.id) - front.has(a.id));
  const out = [];
  const add = (parent, depth) => ordered.filter((p) => (ids.has(p.parent_id) ? p.parent_id : null) === parent).forEach((p) => { out.push({ ...p, depth }); if (depth < 20) add(p.id, depth + 1); });
  add(null, 0);
  return out;
}

/** The newest reading of these meters. */
export const newest = (points) => points.map((p) => p.last_at || '').sort().at(-1) || '';

/** The parts of a report as steps for a chart. `value` is null where nothing was measured. */
export const steps = (report) => (report?.parts || []).map((p) => ({
  id: p.start, from: Date.parse(p.start), to: Date.parse(p.end), start: p.start, end: p.end, value: p.average === null ? null : Number(p.average), amount: p.amount, share: p.share, reason: p.reason,
}));
/** Which step holds this instant, or -1. */
export function stepAt(rows, time) {
  if (time === null || !rows.length || time < rows[0].from || time > rows.at(-1).to) return -1;
  const i = rows.findIndex((r) => time < r.to);
  return i < 0 ? rows.length - 1 : i;
}
/** Neighbouring steps without a reading, as stretches. */
export function gaps(rows) {
  const out = [];
  rows.forEach((r) => { if (r.value !== null) return; const last = out.at(-1); if (last && last.to === r.from) last.to = r.to; else out.push({ from: r.from, to: r.to }); });
  return out;
}

/** Where local days begin between two instants, as { iso, left } with `left` in percent. */
export function dayMarks(from, to, zone) {
  const out = [];
  for (let day = localDay(from, zone); day <= localDay(to, zone); day = addDays(day, 1)) {
    const iso = instantIn(zone, `${day}T00:00`);
    const left = ((Date.parse(iso) - from) / (to - from)) * 100;
    if (left >= 0 && left < 100) out.push({ iso, left });
  }
  return out;
}

/** Days down, hours of the day across. An hour can be missing (null) or not exist on this day (undefined). */
export function heat(rows, zone) {
  const days = [];
  rows.forEach((r) => {
    const f = fields(r.from, zone);
    const day = `${f.year}-${f.month}-${f.day}`;
    let line = days.at(-1);
    if (line?.day !== day) { line = { day, hours: Array(24).fill(undefined) }; days.push(line); }
    line.hours[Number(f.hour)] ??= r; // the hour that a clock change repeats keeps its first run
  });
  const values = rows.map((r) => r.value).filter((v) => v !== null);
  return { days, low: Math.min(0, ...values), high: Math.max(0, ...values) };
}

/** Where the bands of a flow stand. Heights are shares of the whole; each target has a slot of its own, so labels never collide. */
export function flow(item) {
  const whole = Number(item.amount);
  const targets = [...item.below.map((b) => ({ id: b.point_id, name: b.name, code: b.code, amount: b.amount, share: b.share })),
    ...(item.rest !== null && Number(item.rest) >= 0 ? [{ id: null, amount: item.rest }] : [])];
  if (!(whole > 0) || !targets.length) return null;
  const parts = targets.map((t) => Math.max(0, Number(t.amount)) / whole);
  const slot = 1 / targets.length;
  const scale = Math.min(1, (slot * 0.8) / Math.max(...parts));
  const top = (1 - scale) / 2;
  let from = top;
  return { whole: { y: top, h: scale }, targets: targets.map((t, i) => {
    const h = parts[i] * scale;
    const out = { ...t, part: parts[i], from, h, y: slot * i + (slot - h) / 2 };
    from += h;
    return out;
  }) };
}

/** Incidents as bars on a common line of time, one row for each point or device. */
export function incidentRows(items, names) {
  if (!items.length) return null;
  const from = Math.min(...items.map((i) => Date.parse(i.first_at)));
  const to = Math.max(...items.map((i) => Date.parse(i.last_at)), from + DAY);
  const rows = new Map();
  items.forEach((i) => {
    if (!rows.has(i.subject_id)) rows.set(i.subject_id, { id: i.subject_id, name: names[i.subject_id] || i.subject_id, items: [] });
    rows.get(i.subject_id).items.push({ ...i, left: ((Date.parse(i.first_at) - from) / (to - from)) * 100, width: ((Date.parse(i.last_at) - Date.parse(i.first_at)) / (to - from)) * 100 });
  });
  return { from: new Date(from).toISOString(), to: new Date(to).toISOString(), rows: [...rows.values()] };
}

/** Local days around an incident, for its curve: one day before and after, at most two weeks up to its end. */
export function around(incident, zone, now) {
  const [first, last, today] = [localDay(incident.first_at, zone), localDay(incident.last_at, zone), localDay(now, zone)];
  const end = [addDays(last, 1), today].sort()[0];
  return { start: [addDays(first, -1), addDays(end, -13)].sort()[1], end };
}

/** What to look at first: open before closed, then by importance, then the latest. */
const RANK = { high: 0, medium: 1, low: 2 };
export const byImportance = (items) => [...items].sort((a, b) => ['RESOLVED', 'DISMISSED'].includes(a.state) - ['RESOLVED', 'DISMISSED'].includes(b.state) || RANK[a.severity] - RANK[b.severity] || Date.parse(b.last_at) - Date.parse(a.last_at));
/** Devices and meters that need a look come first, everything else keeps its order. */
export const troubleFirst = (list) => [...list].sort((a, b) => (RANK[worst(a.incidents)] ?? 3) - (RANK[worst(b.incidents)] ?? 3) || (b.contact === 'SILENT') - (a.contact === 'SILENT'));

/** The most serious open incident decides the sign beside a name. */
export const worst = (incidents) => ['high', 'medium', 'low'].find((s) => incidents?.[s]) || null;
export const openCount = (incidents) => Object.values(incidents || {}).reduce((a, b) => a + b, 0);

export const TONE = {
  contact: { HEARD: 'success', SILENT: 'danger', NEVER_HEARD: 'neutral', NO_SETTING: 'waiting', NO_POINTS: 'neutral', NOT_IN_SERVICE: 'neutral' },
  device: { REGISTERED: 'waiting', IN_SERVICE: 'info', PAUSED: 'neutral', REMOVED: 'neutral' },
  decision: { WAITING: 'waiting', APPROVED: 'success', REJECTED: 'danger' },
  watch: { OFF: 'neutral', WAITING: 'success', RUNNING: 'info', LATE: 'danger', FAILING: 'danger' },
  run: { DONE: 'success', FAILED: 'danger', INTERRUPTED: 'waiting' },
  sent: { WAITING: 'waiting', DELIVERED: 'success', HELD_BACK: 'neutral', FAILED: 'danger' },
  archive: { SAME: 'success', DIFFERS: 'danger', CHANGED: 'danger', MISSING: 'danger' },
  severity: { high: 'danger', medium: 'waiting', low: 'info' },
  incident: { DETECTED: 'waiting', OPEN: 'waiting', INVESTIGATING: 'info', RESOLVED: 'success', DISMISSED: 'neutral' },
  quality: { VALID: 'success', NOT_CALIBRATED: 'neutral', SUSPECT: 'waiting', INVALID: 'danger' },
  verdict: { AGREES: 'success', DIFFERS: 'danger', NO_JUDGEMENT: 'neutral', NOT_COMPARABLE: 'neutral', PARTS_EXCEED_WHOLE: 'danger', REST_NOT_MEASURED_SEPARATELY: 'info' },
};

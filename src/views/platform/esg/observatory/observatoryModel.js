// What the Observatory works out in the browser: places on a line, the divider, and reading what a person typed. No figure
// about land is calculated here.

const time = (date) => Date.parse(`${String(date).slice(0, 10)}T00:00:00Z`);

/** Where each date lies on the line from the first to the last date, in percent. */
export function places(dates) {
  const at = dates.map(time);
  const [first, last] = [Math.min(...at), Math.max(...at)];
  return at.map((v) => (last === first ? 50 : ((v - first) / (last - first)) * 100));
}

/** Days between two dates within the year, whatever the years are. */
export function seasonGap(a, b) {
  const day = (date) => (time(date) - Date.parse(`${String(date).slice(0, 4)}-01-01T00:00:00Z`)) / 864e5;
  const d = Math.abs(day(a) - day(b));
  return Math.round(Math.min(d, 365 - d));
}

const sides = (corners) => [(corners[0][0] + corners[3][0]) / 2, (corners[1][0] + corners[2][0]) / 2];

/** The divider stands at one longitude: `share` of the later image's width, as a share of another image's width. */
export function sameLine(share, later, other) {
  const [left, right] = sides(later);
  const [from, to] = sides(other);
  return Math.min(1, Math.max(0, (left + share * (right - left) - from) / (to - from)));
}

/** Two images for a first comparison: the earliest and the latest clear one of the satellite with the most clear dates. */
export function firstPair(scenes) {
  const by = {};
  scenes.filter((s) => s.state !== 'QUALITY_FAILED' && s.source !== 'worldcover' && !s.outline_changed).forEach((s) => (by[s.source] ??= []).push(s));
  const most = Object.values(by).sort((a, b) => b.length - a.length)[0] || [];
  return most.length > 1 ? [most[0].id, most.at(-1).id] : [null, null];
}

export const boundsOf = (geometry) => {
  const points = geometry.type === 'Polygon' ? geometry.coordinates.flat() : geometry.coordinates.flat(2);
  const [x, y] = [0, 1].map((i) => points.map((p) => p[i]));
  return [[Math.min(...y), Math.min(...x)], [Math.max(...y), Math.max(...x)]];
};

const number = (text) => (/^\s*[-+]?\d+([.,]\d+)?\s*$/.test(text ?? '') ? Number(String(text).trim().replace(',', '.')) : null);
const lines = (text) => String(text).split('\n').map((l) => l.trim()).filter(Boolean);

/** "21.86, 89.80" in each line → [[lat, lon]]; null when a line is not a corner. */
export function cornersFrom(text) {
  const out = lines(text).map((l) => l.split(/[,;\s]+/).map(number));
  return out.length && out.every((c) => c.length === 2 && c.every((v) => v !== null)) ? out : null;
}
export const ring = (corners) => ({ type: 'Polygon', coordinates: [[...corners, corners[0]].map(([lat, lon]) => [lon, lat])] });

/** The one outline of a GeoJSON file, with its projection when it names one. The service checks both. */
export function outlineFrom(json) {
  const features = json?.type === 'FeatureCollection' ? json.features : [json];
  const geometry = features?.length === 1 ? features[0]?.geometry || features[0] : null;
  if (!['Polygon', 'MultiPolygon'].includes(geometry?.type)) return null;
  return { geometry: { type: geometry.type, coordinates: geometry.coordinates }, crs: json.crs?.properties?.name || null };
}

/** "Sundri, 23.5, 12, 910" in each line. A value that was not measured stays unset and is never zero. */
export function treesFrom(text) {
  const out = lines(text).map((l) => {
    const [species, dbh, height, density] = l.split(',').map((v) => v.trim());
    return { species: species || '', dbh_cm: number(dbh), height_m: number(height), wood_density: number(density), bad: [height, density].some((v) => v && number(v) === null) };
  });
  return out.length && out.every((t) => t.dbh_cm > 0 && !t.bad) ? out.map(({ bad: _, ...t }) => t) : null;
}

/** "2026-02-14, -12" in each line. */
export function readingsFrom(text) {
  const out = lines(text).map((l) => { const [date, level] = l.split(/[,;\s]+/); return { date, level_cm: number(level) }; });
  return out.every((r) => /^\d{4}-\d\d-\d\d$/.test(r.date) && r.level_cm !== null) ? out : null;
}

const PLOT = ['role', 'x', 'y', 'jurisdiction', 'ecoregion', 'tenure', 'programme'];
/** The table of plots: { years, project, donors } or { error }. An empty value is missing and stays missing. */
export function plotsFrom(csv) {
  const [head, ...rows] = lines(csv.replace(/^\ufeff/, '')).map((l) => l.split(',').map((v) => v.trim()));
  if (!head || PLOT.some((name) => !head.includes(name))) return { error: PLOT.filter((name) => !head?.includes(name)).join(', ') };
  const years = head.filter((name) => /^\d{4}$/.test(name)).map(Number);
  const out = { years, project: [], donors: [] };
  for (const [i, row] of rows.entries()) {
    const get = (name) => row[head.indexOf(name)] || null;
    const plot = { x: number(get('x')), y: number(get('y')), ...Object.fromEntries(PLOT.slice(3).map((k) => [k, get(k)])), index: years.map((y) => { const v = get(String(y)); return v === null ? null : number(v) ?? NaN; }) };
    const list = { project: out.project, donor: out.donors }[get('role')];
    if (!list || plot.x === null || plot.y === null || plot.index.some(Number.isNaN)) return { error: `${i + 2}` };
    list.push(plot);
  }
  return out;
}

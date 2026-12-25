// The display logic of industrial monitoring: days and hours on the clocks of the facility, gaps that stay gaps, and drawings
// whose parts have the size of the service's figures.
import test from 'node:test';
import assert from 'node:assert/strict';
import { addDays, around, at, byImportance, dayMarks, daysIn, figure, flow, gaps, heat, incidentRows, instantIn, lastDays, localDay, openCount, percent, rateUnit, stepAt, stepFor, steps, tree, validRange, worst } from '../../src/views/platform/esg/monitoring/monitoringModel.js';

const HOUR = 3_600_000;
const part = (start, hours, average, share = average === null ? 0 : 1) => ({ start: new Date(start).toISOString(), end: new Date(start + hours * HOUR).toISOString(), average, amount: average, share, reason: average === null ? 'GAP' : null });

test('a day and an hour are those of the facility, also across a clock change', () => {
  assert.equal(localDay('2026-03-01T19:30:00Z', 'Asia/Dhaka'), '2026-03-02');
  assert.match(at('2026-03-01T19:30:00Z', 'Asia/Dhaka', 'en', 'time'), /^01:30$/);
  assert.equal(instantIn('Asia/Dhaka', '2026-03-02T01:30'), '2026-03-01T19:30:00.000Z');
  assert.equal(instantIn('Europe/Berlin', '2026-03-29T01:30'), '2026-03-29T00:30:00.000Z'); // before the change
  assert.equal(instantIn('Europe/Berlin', '2026-03-29T03:30'), '2026-03-29T01:30:00.000Z'); // after it
  assert.equal(instantIn('Asia/Kathmandu', '2026-01-01T00:00'), '2025-12-31T18:15:00.000Z');
  assert.equal(at(null, 'UTC', 'en'), '—');
  assert.match(at('2026-03-01T19:30:00Z', 'Asia/Dhaka', 'bn'), /2.*01:30/); // Bangla words, Latin digits
});

test('periods: today is included, steps stay readable, a wrong range is refused', () => {
  assert.deepEqual(lastDays(7, '2026-03-01T19:30:00Z', 'Asia/Dhaka'), { start: '2026-02-24', end: '2026-03-02' });
  assert.deepEqual([1, 2, 3, 31, 32, 93].map((n) => stepFor({ start: '2026-01-01', end: addDays('2026-01-01', n - 1) })), ['quarter', 'quarter', 'hour', 'hour', 'day', 'day']);
  assert.equal(daysIn({ start: '2026-01-01', end: '2026-01-01' }), 1);
  assert.ok(validRange({ start: '2026-01-01', end: '2026-04-03' }));
  for (const r of [null, { start: '2026-01-01', end: '2026-04-04' }, { start: '2026-01-02', end: '2026-01-01' }, { start: '', end: '2026-01-01' }, { start: 'x', end: 'y' }]) assert.ok(!validRange(r));
});

test('a figure that is missing has no text, and a share is never rounded up to complete', () => {
  assert.deepEqual([null, undefined, '', 'x'].map(figure), [null, null, null, null]);
  assert.deepEqual(['0', '12.345', '123.456', '12345.678', '-0.5'].map(figure), ['0', '12.35', '123.5', '12,346', '-0.5']);
  assert.deepEqual([0.99999, 1, '0.5', 0, null].map(percent), ['99.9', '100', '50', '0', null]);
  assert.deepEqual([rateUnit('COUNTER', 'kWh'), rateUnit('COUNTER', 'm3'), rateUnit('COUNTER', 'L'), rateUnit('MOMENTARY', '°C')], ['kW', 'm³/h', 'L/h', '°C']);
});

test('missing time stays missing and is never a zero', () => {
  const start = Date.parse('2026-03-01T00:00:00Z');
  const rows = steps({ parts: [part(start, 1, '2'), part(start + HOUR, 1, null), part(start + 2 * HOUR, 1, null), part(start + 3 * HOUR, 1, '0')] });
  assert.deepEqual(rows.map((r) => r.value), [2, null, null, 0]);
  assert.deepEqual(gaps(rows), [{ from: start + HOUR, to: start + 3 * HOUR }]);
  assert.deepEqual([start - 1, start, start + HOUR, start + 4 * HOUR, start + 4 * HOUR + 1, null].map((t) => stepAt(rows, t)), [-1, 0, 1, 3, -1, -1]);
  assert.deepEqual(steps(null), []);
});

test('hours of the day: 23 and 25 hours fit, a missing hour is not an absent one', () => {
  const day = (iso, hours, zone) => heat(steps({ parts: Array.from({ length: hours }, (_, i) => part(Date.parse(iso) + i * HOUR, 1, i === 5 ? null : String(i))) }), zone);
  const short = day('2026-03-28T23:00:00Z', 23, 'Europe/Berlin');
  assert.equal(short.days.length, 1);
  assert.equal(short.days[0].hours[2], undefined); // this hour did not exist
  assert.equal(short.days[0].hours[6].value, null); // this one was not measured
  const long = day('2026-10-24T22:00:00Z', 25, 'Europe/Berlin');
  assert.equal(long.days.length, 1);
  assert.equal(long.days[0].hours.filter(Boolean).length, 24);
  assert.deepEqual([short.low, short.high], [0, 22]);
});

test('meters stand under the one in front; a parent that is not in the list does not hide them', () => {
  const points = [{ id: 'a', parent_id: null }, { id: 'b', parent_id: 'a' }, { id: 'c', parent_id: 'b' }, { id: 'd', parent_id: 'elsewhere' }].reverse();
  assert.deepEqual(tree(points).map((p) => [p.id, p.depth]), [['a', 0], ['b', 1], ['c', 2], ['d', 0]]);
  assert.deepEqual(tree([{ id: 'x', parent_id: 'y' }, { id: 'y', parent_id: 'x' }]), []); // the service refuses a circle; the page does not hang
});

test('the bands of the flow are as wide as the figures of the service and never cross their slot', () => {
  const item = { amount: '100', rest: '10', below: [{ point_id: 'a', name: 'A', code: 'A', amount: '60', share: 1 }, { point_id: 'b', name: 'B', code: 'B', amount: '30', share: 1 }] };
  const f = flow(item);
  assert.deepEqual(f.targets.map((t) => t.id), ['a', 'b', null]);
  f.targets.forEach((t, i) => {
    assert.ok(Math.abs(t.h / f.whole.h - [0.6, 0.3, 0.1][i]) < 1e-9);
    assert.ok(t.y >= i / 3 - 1e-9 && t.y + t.h <= (i + 1) / 3 + 1e-9);
  });
  assert.ok(Math.abs(f.targets.at(-1).from + f.targets.at(-1).h - (f.whole.y + f.whole.h)) < 1e-9);
  assert.equal(flow({ ...item, rest: null }).targets.length, 2); // no rest is stated, so none is drawn
  assert.equal(flow({ ...item, rest: '-5' }).targets.length, 2);
  assert.equal(flow({ ...item, amount: '0' }), null);
});

test('incidents on a common line, and the days around one', () => {
  const i = (id, first, last, subject = 's') => ({ id, first_at: first, last_at: last, subject_id: subject });
  const line = incidentRows([i(1, '2026-03-01T00:00:00Z', '2026-03-02T00:00:00Z'), i(2, '2026-03-03T00:00:00Z', '2026-03-05T00:00:00Z', 't')], { s: 'Main' });
  assert.deepEqual(line.rows.map((r) => [r.name, r.items[0].left, r.items[0].width]), [['Main', 0, 25], ['t', 50, 50]]);
  assert.equal(incidentRows([], {}), null);
  assert.deepEqual(around(i(1, '2026-03-03T10:00:00Z', '2026-03-04T10:00:00Z'), 'UTC', '2026-03-20T00:00:00Z'), { start: '2026-03-02', end: '2026-03-05' });
  assert.deepEqual(around(i(1, '2026-01-01T10:00:00Z', '2026-03-04T10:00:00Z'), 'UTC', '2026-03-04T12:00:00Z'), { start: '2026-02-19', end: '2026-03-04' });
  assert.deepEqual([worst({ low: 1, high: 2 }), worst({}), worst(null), openCount({ low: 1, high: 2 }), openCount(null)], ['high', null, null, 3, 0]);
});

test('days begin where the clocks of the facility say, and what needs a look comes first', () => {
  const from = Date.parse('2026-03-01T18:00:00Z');
  assert.deepEqual(dayMarks(from, from + 48 * HOUR, 'Asia/Dhaka').map((d) => [d.iso, Math.round(d.left)]), [['2026-03-02T18:00:00.000Z', 50]].reduce((a, x) => [...a, x], [['2026-03-01T18:00:00.000Z', 0]]));
  assert.equal(dayMarks(Date.parse('2026-03-28T23:00:00Z'), Date.parse('2026-03-30T22:00:00Z'), 'Europe/Berlin')[1].iso, '2026-03-29T22:00:00.000Z'); // a day of 23 hours
  const i = (id, state, severity, last_at) => ({ id, state, severity, last_at });
  assert.deepEqual(byImportance([i(1, 'RESOLVED', 'high', '2026-03-05T00:00:00Z'), i(2, 'OPEN', 'low', '2026-03-05T00:00:00Z'), i(3, 'DETECTED', 'high', '2026-03-01T00:00:00Z'), i(4, 'OPEN', 'high', '2026-03-02T00:00:00Z')]).map((x) => x.id), [4, 3, 2, 1]);
});

test('the share of time that a comparison needs is the one the service uses', async () => {
  const { readFile } = await import('node:fs/promises');
  const enough = /ENOUGH = D\("0\.(\d\d)"\)/.exec(await readFile(new URL('../../inference/esg_rag/meter_energy.py', import.meta.url), 'utf8'))[1];
  for (const language of ['en', 'bn']) {
    const { default: words } = await import(`../../src/content/ui/monitoring.${language}.js`);
    for (const text of [words.verdictWhy.NOT_ENOUGH_MEASURED, words.verdictNote?.NOT_COMPARABLE ?? words.compare.balanceNote, words.compare.balanceNote]) assert.match(text, new RegExp(`${enough} %`));
  }
});

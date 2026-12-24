// Earth Observatory: what the browser reads from typed text and files. Missing stays missing, and a line that cannot be read
// is refused as a whole instead of being left out.
import test from 'node:test';
import assert from 'node:assert/strict';
import { boundsOf, cornersFrom, firstPair, outlineFrom, places, plotsFrom, readingsFrom, ring, sameLine, seasonGap, treesFrom } from '../../src/views/platform/esg/observatory/observatoryModel.js';

test('dates keep their true distance, and the season gap crosses New Year', () => {
  assert.deepEqual(places(['2020-01-01', '2021-01-01', '2024-01-01']).map(Math.round), [0, 25, 100]);
  assert.deepEqual(places(['2020-01-01']), [50]);
  assert.equal(seasonGap('2018-12-28', '2026-01-03'), 6);
  assert.equal(seasonGap('2018-02-01', '2026-07-31'), 180);
});

test('the divider stands at the same longitude in two pictures of different width', () => {
  const box = (w, e) => [[w, 1], [e, 1], [e, 0], [w, 0]];
  assert.equal(sameLine(0.5, box(10, 20), box(10, 20)), 0.5);
  assert.equal(sameLine(0.5, box(10, 20), box(10, 30)), 0.25);
  assert.equal(sameLine(0, box(10, 20), box(12, 30)), 0);
});

test('the first comparison uses clear dates of one satellite and never a published map', () => {
  const s = (id, source, state = 'QUALITY_PASSED') => ({ id, source, state });
  assert.deepEqual(firstPair([s('l1', 'landsat'), s('a', 'sentinel-2'), s('b', 'sentinel-2'), s('c', 'sentinel-2', 'QUALITY_FAILED'), s('w', 'worldcover')]), ['a', 'b']);
  assert.deepEqual(firstPair([s('l1', 'landsat'), s('a', 'sentinel-2')]), [null, null]);
});

test('corners are typed as latitude, longitude and become a closed outline in map order', () => {
  const c = cornersFrom('21.86, 89.80\n21.86 89.81\n\n21.87;89.81');
  assert.deepEqual(c, [[21.86, 89.8], [21.86, 89.81], [21.87, 89.81]]);
  assert.deepEqual(ring(c).coordinates[0], [[89.8, 21.86], [89.81, 21.86], [89.81, 21.87], [89.8, 21.86]]);
  assert.deepEqual(boundsOf(ring(c)), [[21.86, 89.8], [21.87, 89.81]]);
  for (const bad of ['', '21.86', '21.86, x', '21.86, 89.8, 3']) assert.equal(cornersFrom(bad), null, bad);
});

test('a file gives one outline with its projection, or nothing', () => {
  const g = ring([[1, 2], [1, 3], [2, 3]]);
  assert.deepEqual(outlineFrom({ type: 'FeatureCollection', features: [{ geometry: g }], crs: { properties: { name: 'EPSG:32645' } } }), { geometry: g, crs: 'EPSG:32645' });
  assert.equal(outlineFrom({ type: 'FeatureCollection', features: [{ geometry: g }, { geometry: g }] }), null);
  for (const bad of [null, {}, { type: 'Point', coordinates: [1, 2] }]) assert.equal(outlineFrom(bad), null);
});

test('what was not measured on a tree stays missing, and an unreadable tree refuses the list', () => {
  assert.deepEqual(treesFrom('Sundri, 23.5, 12, 910\nGewa, 11.2'), [
    { species: 'Sundri', dbh_cm: 23.5, height_m: 12, wood_density: 910 }, { species: 'Gewa', dbh_cm: 11.2, height_m: null, wood_density: null }]);
  for (const bad of ['', 'Sundri', 'Sundri, 0', 'Sundri, 23.5, tall', 'Sundri, 23.5\nGewa, ?']) assert.equal(treesFrom(bad), null, bad);
  assert.deepEqual(readingsFrom('2026-02-14, -12'), [{ date: '2026-02-14', level_cm: -12 }]);
  assert.equal(readingsFrom('14.2.2026, -12'), null);
});

test('an empty value in the table of plots is missing and never zero', () => {
  const head = 'role,x,y,jurisdiction,ecoregion,tenure,programme,2010,2015';
  const t = plotsFrom(`${head}\nproject,1,2,BD,hills,state,none,0.5,\ndonor,3,4,BD,hills,,none,0.4,0.6`);
  assert.deepEqual(t.years, [2010, 2015]);
  assert.deepEqual(t.project[0].index, [0.5, null]);
  assert.equal(t.donors[0].tenure, null);
  assert.match(plotsFrom('role,x,y\n').error, /jurisdiction/);
  assert.equal(plotsFrom(`${head}\nproject,1,2,BD,hills,state,none,0.5,abc`).error, '2');
  assert.equal(plotsFrom(`${head}\nneighbour,1,2,BD,hills,state,none,0.5,0.6`).error, '2');
});

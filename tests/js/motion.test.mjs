import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { ROUTE_CHUNK_LOADERS, normalizeRoutePath } from '../../src/lib/routePrefetch.js';

const read = (file) => fs.readFileSync(path.resolve(file), 'utf8');
const walk = (dir) => fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(dir, e.name)) : [path.join(dir, e.name)]));
const SOURCE = walk('src').filter((f) => /\.(jsx?|css)$/.test(f));

test('motion is CSS on transform and opacity, with one rule that switches it off', () => {
  const css = read('src/index.css');
  assert.match(css, /@media \(prefers-reduced-motion: reduce\)/);
  const keyframes = css.match(/@keyframes[^{]+\{(?:[^{}]*\{[^{}]*\})+\s*\}/g);
  assert.ok(keyframes.length > 0);
  for (const block of keyframes) {
    const properties = [...block.matchAll(/([a-z-]+)\s*:/g)].map((m) => m[1]);
    assert.deepEqual(properties.filter((p) => !['opacity', 'transform'].includes(p)), [], block.slice(0, 60));
  }
  const { dependencies } = JSON.parse(read('package.json'));
  assert.ok(!dependencies['framer-motion'], 'a page fade does not need a motion library in every page');
});

test('nothing in the interface moves for ever, and no figure counts up', () => {
  for (const file of SOURCE) {
    const code = fs.readFileSync(file, 'utf8');
    assert.doesNotMatch(code, /animate-(?:pulse|ping|bounce)|\binfinite\b/, file);
    assert.doesNotMatch(code, /startViewTransition/, `${file}: a snapshot over the page swallows clicks (F-06)`);
  }
});

test('a new page takes the focus to its heading and is announced; the bar waits 150 ms', () => {
  const outlet = read('src/components/layout/RouteTransitionOutlet.jsx');
  assert.match(outlet, /heading\.focus\(\{ preventScroll: true \}\)/);
  assert.match(outlet, /aria-live="polite"/);
  assert.doesNotMatch(outlet, /<Suspense/, 'a boundary here makes the server send a placeholder before the page');
  const bar = read('src/components/layout/TopProgressBar.jsx');
  assert.match(bar, /SHOW_AFTER_MS = 150/);
  assert.match(bar, /role="progressbar"/);
});

test('every page route has a chunk loader for prefetching', () => {
  const missing = walk('src/app').filter((f) => f.endsWith('page.jsx'))
    .map((f) => `/${path.dirname(path.relative('src/app', f)).split(path.sep).filter((s) => s !== '.' && !/^\(.+\)$/.test(s)).map((s) => s.replace(/^\[(.+)\]$/, ':$1')).join('/')}`)
    // Dynamic segments here are only the taken-down prototype addresses, which nothing links to.
    .filter((route) => !route.includes(':') && !ROUTE_CHUNK_LOADERS[route]);
  assert.deepEqual(missing, []);
  assert.equal(normalizeRoutePath('/platform/esg?section=ledger#top'), '/platform/esg');
  assert.equal(normalizeRoutePath('https://external.example.com/page'), null);
});

test('guided bill intake reports only state that the service confirmed', () => {
  const wizard = read('src/views/platform/esg/BillIntakeWizard.jsx');
  // Every value needs a person's decision, and the page image is beside the value it was read from.
  assert.match(wizard, /waiting\.length > 0 \|\| missing\.length > 0 \|\| problems\.length > 0/);
  assert.match(wizard, /SourceRegionMap/);
  // No provisional factors, no client-side arithmetic, no timed or simulated progress.
  assert.doesNotMatch(wizard, /allow_provisional|setTimeout|setInterval|animate-/);
  assert.doesNotMatch(wizard, /emissions_kg\s*[*+/-]|quantity\s*\*/);
});

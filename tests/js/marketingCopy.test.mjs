import { test } from 'node:test';
import assert from 'node:assert/strict';
import { en, bn, getMarketingCopy } from '../../src/content/marketing/index.js';
import { CAPABILITIES } from '../../src/config/capabilities.js';

function shape(value, path = '') {
  if (Array.isArray(value)) {
    return [`${path}[${value.length}]`, ...value.flatMap((item, i) => shape(item, `${path}[${i}]`))];
  }
  if (value && typeof value === 'object') {
    return Object.keys(value).sort().flatMap((key) => shape(value[key], path ? `${path}.${key}` : key));
  }
  return [`${path}:${typeof value}`];
}

function strings(value) {
  if (typeof value === 'string') return [value];
  if (Array.isArray(value)) return value.flatMap(strings);
  if (value && typeof value === 'object') return Object.values(value).flatMap(strings);
  return [];
}

test('Bangla copy has exactly the same structure as English copy', () => {
  assert.deepEqual(shape(bn), shape(en));
});

test('routes, ids and statuses are identical across languages (only prose is translated)', () => {
  const keyed = (copy) => JSON.stringify(copy, (key, value) => (
    typeof value === 'string' && !['id', 'route', 'href', 'capability', 'ref'].includes(key) ? '' : value
  ));
  assert.equal(keyed(bn), keyed(en));
});

test('getMarketingCopy selects by i18next language and falls back to English', () => {
  assert.equal(getMarketingCopy('bn'), bn);
  assert.equal(getMarketingCopy('en-GB'), en);
  assert.equal(getMarketingCopy('fr'), en);
  assert.equal(getMarketingCopy(undefined), en);
});

test('copy never invents contact addresses, prices or endorsements', () => {
  for (const [lang, copy] of Object.entries({ en, bn })) {
    const text = strings(copy).join('\n');
    assert.doesNotMatch(text, /[\w.+-]+@[\w-]+\.[\w.]+/, `${lang}: hard-coded email address`);
    assert.doesNotMatch(text, /৳|\bBDT\s?\d|\$\s?\d|USD\s?\d/, `${lang}: price or currency amount`);
    assert.doesNotMatch(text, /(?<!not |never )\b(certified|accredited by|endorsed by|guarantee[sd]?)\b/i, `${lang}: certification claim`);
    assert.doesNotMatch(text, /\b\d+(\.\d+)?\s?[MK]\+|\b\d+%\s/, `${lang}: unsourced headline statistic`);
  }
});

test('every capability line names an entry in the shared capability model', () => {
  const ids = [
    ...en.platform.pillars.flatMap((p) => p.capabilities.map((c) => c.capability)),
    ...en.solutions.sections.flatMap((s) => s.support.map((c) => c.capability)),
  ];
  assert.ok(ids.length > 0);
  for (const id of ids) assert.ok(CAPABILITIES.some((c) => c.id === id), id);
});

test('internal links point at routes that exist in the app', async () => {
  const fs = await import('node:fs');
  const path = await import('node:path');
  const appDir = path.resolve('src/app');
  const routeExists = (href) => {
    const clean = href.split('#')[0].replace(/^\//, '');
    if (clean === '') return true;
    const groups = ['', '(marketing)', '(dashboard)'];
    return groups.some((group) => fs.existsSync(path.join(appDir, group, clean, 'page.jsx')));
  };
  const hrefs = [
    ...en.platform.pillars.map((p) => p.route),
    ...en.solutions.sections.map((s) => s.route),
    ...en.methodology.links.map((l) => l.href),
    ...en.conversion.links.map((l) => l.href),
    ...en.pilot.explore.map((l) => l.href),
  ];
  for (const href of hrefs) assert.ok(routeExists(href), `missing route for ${href}`);
});

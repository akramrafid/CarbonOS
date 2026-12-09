// Product names come from src/config/brand.js only, so logos, metadata and headings cannot drift apart.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { BRAND, BRAND_TITLE, BRAND_TITLE_TEMPLATE } from '../../src/config/brand.js';

const ROOT = path.resolve(import.meta.dirname, '../..');
const read = (rel) => fs.readFileSync(path.join(ROOT, rel), 'utf8');

function sourceFiles(dir) {
  return fs.readdirSync(path.join(ROOT, dir), { withFileTypes: true }).flatMap((entry) => {
    const rel = path.join(dir, entry.name);
    if (entry.isDirectory()) return sourceFiles(rel);
    return /\.(jsx?|tsx?)$/.test(entry.name) ? [rel] : [];
  });
}

test('brand configuration is complete and immutable', () => {
  for (const key of ['productName', 'descriptor', 'promise', 'logoText', 'workspaceName', 'homeLabel']) {
    assert.ok(typeof BRAND[key] === 'string' && BRAND[key].length > 0, `BRAND.${key} must be set`);
  }
  assert.ok(Object.isFrozen(BRAND));
  assert.equal(BRAND_TITLE, `${BRAND.productName} | ${BRAND.descriptor}`);
  assert.equal(BRAND_TITLE_TEMPLATE, `%s | ${BRAND.productName}`);
});

test('site metadata reads names from the brand configuration', () => {
  const layout = read('src/app/layout.jsx');
  assert.match(layout, /from '\.\.\/config\/brand'/);
  assert.match(layout, /applicationName: BRAND\.productName/);
  assert.match(layout, /default: BRAND_TITLE/);
  assert.doesNotMatch(layout, /'CarbonOS \| The Climate Intelligence Operating System'/);
});

test('no component hard-codes the logo alternative text or the home link label', () => {
  const offenders = sourceFiles('src').filter((file) => {
    const text = read(file);
    return /alt="CarbonZero"|"CarbonOS Home"|'CarbonOS \| The Climate Intelligence Operating System'/.test(text);
  });
  assert.deepEqual(offenders, []);
});

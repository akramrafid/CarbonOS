// Every name the service can send has a Bangla name, and no Bangla name belongs to something the service no longer has.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { CATEGORIES_BN, METRICS_BN, REQUIREMENTS_BN, serviceName } from '../../src/content/workspace/serviceNames.js';
import { WORKSPACE_I18N } from '../../src/content/workspace/workspaceI18n.js';

const source = (file) => readFileSync(new URL(`../../inference/esg_rag/${file}`, import.meta.url), 'utf8');
const all = (text, pattern) => [...new Set([...text.matchAll(pattern)].map((m) => m[1]))].sort();

test('requirements, metrics and Scope 3 categories have the same keys as the service', () => {
  assert.deepEqual(Object.keys(REQUIREMENTS_BN).sort(), all(source('disclosures_catalog.py'), /\{"ref": "([^"]+)"/g));
  assert.deepEqual(Object.keys(METRICS_BN).sort(), all(source('metrics_catalog.py'), /^ {4}"(\w+)": \{"pillar"/gm));
  assert.deepEqual(Object.keys(CATEGORIES_BN).sort(), all(source('scope3.py'), /^ {4}"(cat_\w+)": "/gm));
});

test('every breakdown and unit of a metric has a word in both languages', () => {
  const words = [...source('metrics_catalog.py').matchAll(/"dimensions": (\{[\s\S]*?\})[,}]/g)].flatMap((m) => [...m[1].matchAll(/"(\w+)"/g)].map((x) => x[1]));
  const units = all(source('metrics_catalog.py'), /"unit": "([^"]+)"/g);
  for (const lang of ['en', 'bn']) {
    const page = WORKSPACE_I18N[lang].workspace.metricPage;
    for (const word of new Set(words)) assert.ok(page.dimension[word], `${lang} dimension ${word}`);
    for (const unit of units) assert.ok(page.units[unit], `${lang} unit ${unit}`);
  }
});

test('every reason for a gap has a sentence', () => {
  const codes = all(source('esg_metrics.py'), /_miss\([\s\S]*?"([A-Z][A-Z0-9_]+)"/g);
  assert.ok(codes.length >= 5);
  for (const lang of ['en', 'bn']) for (const code of codes) assert.ok(WORKSPACE_I18N[lang].workspace.disclosurePage.gap[code], `${lang} ${code}`);
});

test('a name without a translation falls back to the service', () => {
  assert.equal(serviceName(METRICS_BN, 'water_withdrawal', 'Water withdrawal', 'en'), 'Water withdrawal');
  assert.equal(serviceName(METRICS_BN, 'something_new', 'Something new', 'bn'), 'Something new');
});

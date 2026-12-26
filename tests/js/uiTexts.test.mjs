import test from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import en from '../../src/content/ui/en.js';
import bn from '../../src/content/ui/bn.js';
import climateEn from '../../src/content/ui/climate.en.js';
import climateBn from '../../src/content/ui/climate.bn.js';
import studioEn from '../../src/content/ui/studio.en.js';
import studioBn from '../../src/content/ui/studio.bn.js';
import observatoryEn from '../../src/content/ui/observatory.en.js';
import observatoryBn from '../../src/content/ui/observatory.bn.js';
import monitoringEn from '../../src/content/ui/monitoring.en.js';
import monitoringBn from '../../src/content/ui/monitoring.bn.js';
import carbonEn from '../../src/content/ui/carbon.en.js';
import carbonBn from '../../src/content/ui/carbon.bn.js';
import i18n, { i18nFor } from '../../src/i18n.js';

const leaves = (node, path = []) => Object.entries(node).flatMap(([key, value]) => (typeof value === 'object' ? leaves(value, [...path, key]) : [[[...path, key].join('.'), value]]));

// A page downloads one of the two files and there is no fallback, so a missing key would show its own name.
test('English and Bangla have exactly the same keys, none of them empty, with the same placeholders', () => {
  for (const pair of [[en, bn], [climateEn, climateBn], [studioEn, studioBn], [observatoryEn, observatoryBn], [monitoringEn, monitoringBn], [carbonEn, carbonBn]]) sameTexts(...pair);
});

function sameTexts(...pair) {
  const [english, bangla] = pair.map((texts) => Object.fromEntries(leaves(texts)));
  // Bangla uses one form for every number, so it has the plain key where English has key_one and key_other.
  for (const key of Object.keys(english).filter((k) => k.endsWith('_one') && !(k in bangla))) {
    const base = key.slice(0, -'_one'.length);
    assert.ok(`${base}_other` in english, base);
    bangla[key] = bangla[`${base}_other`] = bangla[base];
    delete bangla[base];
  }
  assert.deepEqual(Object.keys(bangla).sort(), Object.keys(english).sort());
  const names = (text) => [...new Set([...String(text).matchAll(/\{\{(\w+)\}\}/g)].map((m) => m[1]))].sort();
  for (const [key, text] of Object.entries(english)) {
    assert.ok(String(text).trim() && String(bangla[key]).trim(), key);
    assert.deepEqual(names(bangla[key]), names(text), key);
  }
}

test('every text the source asks for by its full key exists', () => {
  const exists = (key) => {
    const path = key.split('.');
    const parent = path.slice(0, -1).reduce((at, part) => at?.[part], en);
    return parent != null && (path.at(-1) in parent || `${path.at(-1)}_other` in parent);
  };
  const missing = readdirSync('src', { recursive: true }).filter((f) => /\.jsx?$/.test(f) && !f.startsWith('content')).flatMap((f) => (
    [...readFileSync(`src/${f}`, 'utf8').matchAll(/['"]((?:nav|a11y|workspace|footer|common)\.[\w.]+)['"]/g)].map((m) => m[1]).filter((key) => !exists(key)).map((key) => `${f}: ${key}`)
  ));
  assert.deepEqual(missing, []); // keys put together at run time are reported as an error in the browser (src/i18n.js)
});

test('a language is loaded before the switch is announced', async () => {
  assert.equal(i18n.hasResourceBundle('bn', 'translation'), false); // nothing is bundled
  await i18n.changeLanguage('bn');
  assert.equal(i18n.t('workspace.common.unit'), bn.workspace.common.unit);
  assert.equal(i18n.language, 'bn');
  await i18n.changeLanguage('en');
  assert.equal(i18n.t('workspace.common.unit'), en.workspace.common.unit);
  assert.match(i18n.t('workspace.factors.usedRuns', { count: 1 }), /^1 calculation$/);
  assert.match(i18n.t('workspace.factors.usedRuns', { count: 3 }), /^3 calculations$/);
  assert.match(i18nFor('bn').t('workspace.factors.usedRuns', { count: 1 }), /টি হিসাব$/);
  assert.equal(i18nFor('bn').t('workspace.common.unit'), bn.workspace.common.unit); // the server's instance for one request
});

test('a broken rule of a form field has one plain message', async () => {
  const { invalidText } = await import('../../src/lib/formMessages.js');
  const field = (rule, more) => ({ validity: { [rule]: true }, ...more });
  assert.deepEqual(invalidText(field('valueMissing', { type: 'text' })), ['required']);
  assert.deepEqual(invalidText(field('valueMissing', { type: 'file' })), ['file']);
  assert.deepEqual(invalidText(field('rangeUnderflow', { type: 'number', min: '0' })), ['min', { limit: '0' }]);
  assert.deepEqual(invalidText(field('rangeOverflow', { type: 'date', max: '2026-06-30' })), ['date']);
  assert.deepEqual(invalidText(field('patternMismatch', { type: 'text' })), ['other']);
});

// WebKit writes 11 where the server writes ১১ for 'bn': the page was then drawn twice (P03). Digits are Latin everywhere.
test('numbers and dates never leave the digits to the browser', () => {
  const files = readdirSync('src', { recursive: true }).map(String).filter((f) => /\.jsx?$/.test(f));
  for (const file of files) {
    const source = readFileSync(`src/${file}`, 'utf8');
    for (const [call, locale] of source.matchAll(/toLocale\w*String\(([^,)]*)/g)) assert.equal(locale, "'en-US'", `${file}: ${call}`);
    assert.doesNotMatch(source, /[০-৯]/, `${file}: a Bangla digit beside figures in Latin digits (GLOSSARY_EN_BN.md)`);
    assert.doesNotMatch(source, /'bn-BD'/, `${file}: name the digits, bn-BD-u-nu-latn`);
  }
});

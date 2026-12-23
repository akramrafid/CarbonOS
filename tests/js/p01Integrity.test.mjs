// P01 integrity rules for the web app: one capability model, retired prototypes, saved language, cautious crop answers.
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { CAPABILITIES, CAPABILITY_STATUSES, getCapability } from '../../src/config/capabilities.js';
import { RETIRED_ROUTES } from '../../src/config/retiredRoutes.js';
import { normalizeLanguage, readLanguageCookie } from '../../src/lib/language.js';
import i18n, { i18nFor } from '../../src/i18n.js';
import { CROPS, suggestion } from '../../src/views/farmers-ai/crops.js';
import { ATLAS_TEXT } from '../../src/features/carbon-monitoring/atlasText.js';

await i18n.loadLanguages(['en', 'bn']); // a page loads one of them; these checks read both

const BANGLA = /[ঀ-৿]/;
const keys = (v, p = '') => (v && typeof v === 'object' ? Object.keys(v).sort().flatMap((k) => keys(v[k], `${p}.${k}`)) : [p]);

test('the capability model has exactly the six agreed statuses and complete bilingual entries', () => {
  assert.deepEqual(Object.keys(CAPABILITY_STATUSES), ['VERIFIED', 'IMPLEMENTED_UNVERIFIED', 'DEMONSTRATION', 'EXPERIMENTAL', 'BLOCKED', 'UNAVAILABLE']);
  assert.equal(new Set(CAPABILITIES.map((c) => c.id)).size, CAPABILITIES.length, 'ids are unique');
  for (const c of CAPABILITIES) {
    assert.ok(CAPABILITY_STATUSES[c.status], `${c.id}: ${c.status}`);
    assert.ok(c.name_en && c.note_en && BANGLA.test(c.name_bn) && BANGLA.test(c.note_bn), `${c.id} needs both languages`);
    if (c.status === 'VERIFIED') assert.ok(existsSync(c.evidence), `${c.id} is VERIFIED, so its evidence file must exist`);
  }
  assert.throws(() => getCapability('no-such-capability'));
});

test('nothing that needs an outside party is marked as working', () => {
  for (const id of ['external_assurance', 'credit_issuance', 'farmer_payments', 'live_sensors', 'government_registry']) {
    assert.equal(getCapability(id).status, 'UNAVAILABLE', id);
  }
  for (const id of ['cbam_export', 'forest_crediting', 'registry_submission']) assert.equal(getCapability(id).status, 'BLOCKED', id);
});

test('every taken-down address names a capability', () => {
  for (const [route, id] of Object.entries(RETIRED_ROUTES)) assert.ok(getCapability(id), route);
});

test('the saved language is one of two, and the server renders with it', () => {
  assert.equal(normalizeLanguage('bn-BD'), 'bn');
  for (const value of [undefined, '', 'fr', '<script>']) assert.equal(normalizeLanguage(value), 'en');
  assert.match(i18nFor('bn').t('nav.groups.accounting'), BANGLA);
  assert.doesNotMatch(i18nFor('en').t('nav.groups.accounting'), BANGLA);
  assert.match(readFileSync('src/app/layout.jsx', 'utf8'), /<html lang=\{/);
});

test('an unclear leaf photo is not identified, and a bad score is never forced into a disease', () => {
  for (const crop of CROPS) {
    const scores = (value) => crop.labels.map((_, i) => (i === 0 ? value : 0));
    assert.equal(suggestion(crop, scores(0)), null, `${crop.id}: even scores`);
    assert.equal(suggestion(crop, scores(Number.NaN)), null, `${crop.id}: unreadable scores`);
    assert.equal(suggestion(crop, [9]), null, `${crop.id}: wrong number of scores`);
    assert.equal(suggestion(crop, scores(9))?.en, crop.labels[0][0], `${crop.id}: a clear score is suggested`);
  }
});

test('Climate Atlas text has the same keys in both languages and no crediting words as results', () => {
  assert.deepEqual(keys(ATLAS_TEXT.bn), keys(ATLAS_TEXT.en));
  assert.doesNotMatch(JSON.stringify(ATLAS_TEXT.en), /creditable|issuance|verified credits|additionality/i);
});

test('the language cookie is read exactly, and no theme change covers the page', () => {
  assert.equal(readLanguageCookie('a=1; carbonos-lang=bn; b=2'), 'bn');
  assert.equal(readLanguageCookie('x-carbonos-lang=bn'), null);
  assert.equal(readLanguageCookie(''), null);
  assert.ok(!readFileSync('src/context/ThemeContext.jsx', 'utf8').includes('startViewTransition'));
});

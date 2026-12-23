import test from 'node:test';
import assert from 'node:assert/strict';
import en from '../../src/content/ui/en.js';
import bn from '../../src/content/ui/bn.js';
import i18n, { i18nFor } from '../../src/i18n.js';

const leaves = (node, path = []) => Object.entries(node).flatMap(([key, value]) => (typeof value === 'object' ? leaves(value, [...path, key]) : [[[...path, key].join('.'), value]]));

// A page downloads one of the two files and there is no fallback, so a missing key would show its own name.
test('English and Bangla have exactly the same keys, none of them empty, with the same placeholders', () => {
  const [english, bangla] = [en, bn].map((texts) => Object.fromEntries(leaves(texts)));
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

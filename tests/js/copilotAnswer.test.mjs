import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import en from '../../src/content/ui/en.js';
import bn from '../../src/content/ui/bn.js';
import i18n, { i18nFor } from '../../src/i18n.js';
import { FACTS, REASONS, REFUSALS, claimText, noticeText, reasonText, when } from '../../src/views/platform/esg/copilot/answerTexts.js';

const python = (file) => readFileSync(`inference/esg_rag/${file}.py`, 'utf8');
await i18n.changeLanguage('bn');
await i18n.changeLanguage('en');
const T = { en: i18nFor('en').t, bn: i18nFor('bn').t };

test('every code the service can send has words in both languages', () => {
  const compare = python('copilot_compare');
  const tools = python('copilot_tools');
  const stated = new Set([...compare.matchAll(/"code": "([A-Z0-9_]+)"/g), ...tools.matchAll(/code="([A-Z_]+)"/g)].map((m) => m[1]));
  tools.match(/code="PERIOD_STATE" if calc else "(\w+)"/).slice(1).forEach((code) => stated.add(code));
  assert.deepEqual([...stated].sort(), [...FACTS].sort());
  const refused = new Set([...compare.matchAll(/NoComparison\("([A-Z0-9_]+)"/g), ...python('context_assembler').matchAll(/code="([A-Z_]+)"/g), ...tools.matchAll(/\{"code": "([A-Z_]+)"\}/g)].map((m) => m[1]));
  assert.deepEqual([...refused].sort(), [...REASONS].sort());
  const reasons = [...python('rag_contracts').match(/RefusalReason = Literal\[([^\]]+)\]/)[1].matchAll(/"(\w+)"/g)].map((m) => m[1]).filter((r) => r !== 'none');
  assert.deepEqual(reasons.sort(), [...REFUSALS].sort());
  const toolNames = [...tools.match(/ALLOWED_COPILOT_TOOLS[^(]+\(([^)]+)\)/)[1].matchAll(/"(\w+)"/g)].map((m) => m[1]);
  for (const texts of [en, bn]) {
    const page = texts.workspace.copilotPage;
    for (const code of FACTS) assert.ok(page.fact[code], code);
    for (const code of REASONS) assert.ok(page.reason[code], code);
    for (const code of REFUSALS) assert.ok(page.refusal[code] && page.refusalTitle[code] && page.refusalNext[code], code);
    assert.deepEqual(Object.keys(page.tool).sort(), toolNames.sort());
  }
  const notices = [...python('context_assembler').matchAll(/conflicts\.append\("([^"]+)"/g)].map((m) => m[1]);
  assert.equal(notices.length, 5);
  for (const text of notices) assert.ok(noticeText(T.bn, text), text);
});

test('a change is told with its sign, its unit and its month, and nothing is added to it', () => {
  const total = { code: 'TOTAL_CHANGE', params: { scopes: ['2'], from: '2026-03', to: '2026-04', from_kg: '357000', to_kg: '341500.5', delta_kg: '-15499.5', delta_pct: '-4.3', complete: true } };
  assert.equal(claimText(T.en, total, 'en'), 'Scope 2 went from 357.000 tCO₂e in Mar 2026 to 341.501 tCO₂e in Apr 2026: −15.500 tCO₂e. That is −4.3 %. Scope 2 is location-based.');
  assert.match(claimText(T.bn, total, 'bn'), /357\.000 tCO₂e.*341\.501 tCO₂e.*−4\.3 %/);
  assert.match(claimText(T.en, { ...total, params: { ...total.params, complete: false } }, 'en'), /not fully comparable/);
  const missing = claimText(T.en, { code: 'RECORD_MISSING', params: { facility: 'Dyeing', activity_type: 'electricity', when: '2026-04' } }, 'en');
  assert.equal(missing, 'Dyeing, Grid electricity: no calculated record for Apr 2026. It is missing, not zero.');
  assert.equal(claimText(T.en, { code: 'SOMETHING_NEW', params: {} }, 'en'), null); // the service's own text is shown
  assert.equal(when('FY2025-26', 'en'), 'FY2025-26');
});

test('a refusal names what is missing', () => {
  assert.equal(reasonText(T.en, { code: 'NAME_NOT_IN_SOURCES', terms: ['CBAM'] }, 'en'), 'None of the sources you may read mentions CBAM.');
  assert.match(reasonText(T.bn, { code: 'MONTH_WITHOUT_RECORD', month: '2031-03', latest: '2026-05' }, 'bn'), /2031.*শূন্য নয়.*2026/);
  assert.equal(reasonText(T.en, {}, 'en'), null);
});

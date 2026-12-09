// Workspace shell: bilingual text parity, navigation keys that resolve in both languages, and honest review counts.
import test from 'node:test';
import assert from 'node:assert/strict';
import i18n from '../../src/i18n.js';
import { WORKSPACE_I18N } from '../../src/content/workspace/workspaceI18n.js';
import { navConfig, NAV_STATUS } from '../../src/config/nav.config.js';
import { WORKSPACE_SECTIONS } from '../../src/config/workspaceSections.js';
import { countSubmitted, loadReviewQueue, reviewQueueTotal } from '../../src/views/platform/esg/reviewQueue.js';

function shape(value, prefix = '') {
  if (value && typeof value === 'object') {
    return Object.keys(value).sort().flatMap((key) => shape(value[key], prefix ? `${prefix}.${key}` : key));
  }
  return [prefix];
}

function leaves(value) {
  return value && typeof value === 'object' ? Object.values(value).flatMap(leaves) : [value];
}

test('English and Bangla workspace text have identical keys and no empty strings', () => {
  assert.deepEqual(shape(WORKSPACE_I18N.bn), shape(WORKSPACE_I18N.en));
  for (const lang of ['en', 'bn']) {
    for (const text of leaves(WORKSPACE_I18N[lang])) {
      assert.ok(typeof text === 'string' && text.trim().length > 0, `${lang}: empty translation`);
    }
  }
  // Interpolation placeholders must survive translation.
  assert.match(WORKSPACE_I18N.bn.nav.reviewQueue.openWithCount, /\{\{count\}\}/);
  assert.match(WORKSPACE_I18N.bn.workspace.denied.body, /\{\{permission\}\}/);
});

test('every navigation label, group, status and section key resolves in English and Bangla', () => {
  const keys = [
    ...navConfig.apps.map((a) => a.labelKey),
    ...navConfig.groups.flatMap((g) => [g.titleKey, ...g.items.map((i) => i.labelKey)]),
    ...Object.values(NAV_STATUS).map((s) => s.labelKey),
    ...WORKSPACE_SECTIONS.flatMap((s) => [s.labelKey, `${s.labelKey}Summary`]),
  ];
  for (const lng of ['en', 'bn']) {
    for (const key of keys) {
      assert.ok(i18n.exists(key, { lng }), `${lng}: missing ${key}`);
    }
  }
  // Bangla labels are actually Bangla, not copies of the English text.
  assert.match(i18n.t('workspace.sections.ledger', { lng: 'bn' }), /[ঀ-৿]/);
  assert.match(i18n.t('nav.groups.accounting', { lng: 'bn' }), /[ঀ-৿]/);
});

test('demonstration routes keep labels that do not claim a working product', () => {
  assert.equal(i18n.t('nav.verification', { lng: 'en' }), 'Verification workflow');
  assert.equal(i18n.t('nav.demoDashboard', { lng: 'en' }), 'Demo dashboard');
});

test('review counts: exact when the page holds everything, unknown when it does not', () => {
  assert.equal(countSubmitted({ total: 3, items: [{ status: 'SUBMITTED' }, { status: 'DRAFT' }, { status: 'SUBMITTED' }] }), 2);
  assert.equal(countSubmitted({ total: 450, items: Array.from({ length: 200 }, () => ({ status: 'SUBMITTED' })) }), null);
  assert.equal(countSubmitted(null), null);
  assert.equal(reviewQueueTotal({ activities: 2, factors: 1, scope3: null, metrics: 0 }), 3);
  assert.equal(reviewQueueTotal(null), 0);
});

test('loadReviewQueue uses server totals and reports failed requests as unknown', async () => {
  const calls = [];
  const get = async (path) => {
    calls.push(path);
    if (path.startsWith('/api/esg/activities')) return { total: 7, items: [{}] };
    if (path.startsWith('/api/esg/factors')) throw new Error('offline');
    if (path.startsWith('/api/esg/scope3-records')) return { total: 2, items: [{ status: 'SUBMITTED' }, { status: 'APPROVED' }] };
    return { total: 900, items: [{ status: 'SUBMITTED' }] };
  };
  const queue = await loadReviewQueue(get);
  assert.deepEqual(queue, { activities: 7, factors: null, scope3: 1, metrics: null });
  assert.ok(calls.includes('/api/esg/activities?status=SUBMITTED&limit=1'));
  assert.ok(calls.includes('/api/esg/factors?status=DRAFT&limit=1'));
});

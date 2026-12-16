// Phase 04A Evidence Vault extraction suggestions unit & wiring tests.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {
  formatSuggestionConfidence,
  isManualEntryEligible,
} from '../../src/views/platform/esg/evidence/evidenceModel.js';
import { WORKSPACE_I18N } from '../../src/content/workspace/workspaceI18n.js';

const ROOT = path.resolve(import.meta.dirname, '..', '..');

test('suggestion confidence formats finite 0..1 values and returns null when unmeasured', () => {
  assert.equal(formatSuggestionConfidence(0.934), 93);
  assert.equal(formatSuggestionConfidence(null), null);
  assert.equal(formatSuggestionConfidence(undefined), null);
  assert.equal(formatSuggestionConfidence(Number.NaN), null);
});

test('manual entry eligibility enforces write permission, unposted status, unverified state, and no overwrite', () => {
  const validProp = {
    parameter_key: 'demand.kw.max',
    state: 'extracted',
    value: '85',
    human_verification_status: 'unverified',
  };
  assert.equal(isManualEntryEligible(validProp, { canWrite: true, billStatus: 'EXTRACTED', liveKeys: new Set() }), true);
  assert.equal(isManualEntryEligible(validProp, { canWrite: false, billStatus: 'EXTRACTED', liveKeys: new Set() }), false);
  assert.equal(isManualEntryEligible(validProp, { canWrite: true, billStatus: 'POSTED', liveKeys: new Set() }), false);
  assert.equal(isManualEntryEligible(validProp, { canWrite: true, billStatus: 'EXTRACTED', liveKeys: new Set(['demand.kw.max']) }), false);
  assert.equal(
    isManualEntryEligible({ ...validProp, state: 'missing', value: null }, { canWrite: true, billStatus: 'EXTRACTED', liveKeys: new Set() }),
    false,
  );
  assert.equal(
    isManualEntryEligible({ ...validProp, human_verification_status: 'verified' }, { canWrite: true, billStatus: 'EXTRACTED', liveKeys: new Set() }),
    false,
  );
});

test('EvidenceVault and DocumentReview lazily load review and suggestion panels to protect initial bundle', () => {
  const vaultSrc = fs.readFileSync(path.join(ROOT, 'src/views/platform/esg/evidence/EvidenceVault.jsx'), 'utf8');
  assert.match(vaultSrc, /dynamic\(\(\)\s*=>\s*import\(['"]\.\/DocumentReview['"]\)/);
  assert.equal(vaultSrc.includes("import DocumentReview from './DocumentReview'"), false);

  const src = fs.readFileSync(path.join(ROOT, 'src/views/platform/esg/evidence/DocumentReview.jsx'), 'utf8');
  assert.match(src, /dynamic\(\(\)\s*=>\s*import\(['"]\.\/ExtractionSuggestionsPanel['"]\)/);
  assert.equal(src.includes("import ExtractionSuggestionsPanel from './ExtractionSuggestionsPanel'"), false);
});

test('Evidence Vault suggestion i18n keys exist in both English and Bangla with non-empty strings', () => {
  const requiredKeys = [
    'suggestionsTitle',
    'suggestionsDescription',
    'unverifiedOnly',
    'suggestionStateExtracted',
    'suggestionStateMissing',
    'suggestionStateInvalid',
    'suggestionStateAmbiguous',
    'suggestionStateAbstained',
    'locatePage',
    'prefillManual',
    'engineReadinessTitle',
    'realWorldNotEvaluable',
  ];
  for (const key of requiredKeys) {
    assert.ok(WORKSPACE_I18N.en.workspace.evidence[key], `Missing EN key workspace.evidence.${key}`);
    assert.ok(WORKSPACE_I18N.bn.workspace.evidence[key], `Missing BN key workspace.evidence.${key}`);
  }
});

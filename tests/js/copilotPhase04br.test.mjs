import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { WORKSPACE_I18N } from '../../src/content/workspace/workspaceI18n.js';

const ROOT = process.cwd();
const STATUSES = ['resolved_cell', 'source_only_unresolved', 'missing_value', 'ambiguous'];
const REASONS = ['out_of_corpus', 'absent_evidence', 'missing_value', 'ambiguous_question', 'unavailable_source'];

test('Phase 04B-R numeric status, source-cell and refusal strings exist in English and Bangla', () => {
  for (const lang of ['en', 'bn']) {
    const c = WORKSPACE_I18N[lang].workspace.copilot;
    for (const s of STATUSES) assert.ok(c.numeric[s], `${lang} numeric.${s}`);
    for (const r of REASONS) assert.ok(c.reasons[r], `${lang} reasons.${r}`);
    for (const k of ['table', 'page', 'row', 'column', 'value', 'unit', 'flagR', 'flagN', 'demo']) assert.ok(c.cell[k], `${lang} cell.${k}`);
  }
  assert.match(WORKSPACE_I18N.bn.workspace.copilot.numeric.source_only_unresolved, /[ঀ-৿]/);
});

test('Evidence answers show verified cell provenance and never claim correctness from citations', () => {
  const src = fs.readFileSync(path.join(ROOT, 'src/views/platform/esg/EvidenceAnswer.jsx'), 'utf8');
  assert.match(src, /cl\.table_cell && <CellProvenance/);
  assert.match(src, /data-numeric-status=\{answer\.numeric_status\}/);
  assert.match(src, /Citation and quote checks do not establish that a claim is correct/);
  assert.equal(src.includes('dangerouslySetInnerHTML'), false);
});

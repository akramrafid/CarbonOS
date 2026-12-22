import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { WORKSPACE_I18N } from '../../src/content/workspace/workspaceI18n.js';

const ROOT = process.cwd();

function flattenKeys(obj, prefix = '') {
  const out = [];
  for (const [k, v] of Object.entries(obj)) {
    const key = prefix ? `${prefix}.${k}` : k;
    if (v && typeof v === 'object' && !Array.isArray(v)) {
      out.push(...flattenKeys(v, key));
    } else {
      out.push(key);
    }
  }
  return out.sort();
}

test('Phase 04B Copilot EN and BN i18n keys have exact parity', () => {
  const enKeys = flattenKeys(WORKSPACE_I18N.en.workspace.copilot);
  const bnKeys = flattenKeys(WORKSPACE_I18N.bn.workspace.copilot);
  assert.deepEqual(enKeys, bnKeys);
  assert.ok(enKeys.includes('readOnlyBadge'));
  assert.ok(enKeys.includes('corpusCoverageTitle'));
  assert.ok(enKeys.includes('claimsHeading'));
  assert.ok(enKeys.includes('toolsUsedHeading'));
  assert.ok(enKeys.includes('cancelSearch'));
});

test('Copilot UI files contain zero dangerouslySetInnerHTML, zero raw hex colors, and remain lazy-loaded', () => {
  const panelSrc = fs.readFileSync(path.join(ROOT, 'src/views/platform/esg/EvidenceAssistantPanel.jsx'), 'utf8');
  const answerSrc = fs.readFileSync(path.join(ROOT, 'src/views/platform/esg/EvidenceAnswer.jsx'), 'utf8');
  const sectionSrc = fs.readFileSync(path.join(ROOT, 'src/views/platform/esg/WorkspaceSection.jsx'), 'utf8');

  for (const [name, src] of [['EvidenceAssistantPanel', panelSrc], ['EvidenceAnswer', answerSrc]]) {
    assert.equal(src.includes('dangerouslySetInnerHTML'), false, `${name} must never render raw HTML`);
    assert.equal(/#[0-9a-fA-F]{3,8}\b/.test(src), false, `${name} must not contain raw hex literals`);
  }
  assert.match(panelSrc, /AbortController/, 'EvidenceAssistantPanel must support cancellable in-flight requests');
  assert.match(sectionSrc, /dynamic\(\(\) => import\('\.\/EvidenceAssistantPanel'\)/, 'EvidenceAssistantPanel must remain lazy-loaded');
});

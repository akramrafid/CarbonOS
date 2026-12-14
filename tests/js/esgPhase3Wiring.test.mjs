import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

const ROOT = process.cwd();
const read = (rel) => fs.readFileSync(path.join(ROOT, rel), 'utf8');

// Phase 03 replaced the in-page tabs with URL-addressable sections: registration moved to
// config/workspaceSections.js and mounting to WorkspaceSection.jsx. The intent is unchanged.
test('Phase P3 ESG sections (Scope 3 Value Chain & Boundaries, CBAM & EUDR) are registered and mounted', () => {
  const sections = read('src/config/workspaceSections.js');
  const mount = read('src/views/platform/esg/WorkspaceSection.jsx');
  const workspace = read('src/views/platform/esg/EsgWorkspace.jsx');

  assert.match(sections, /panel:\s*'scope3'/);
  assert.match(sections, /panel:\s*'compliance'/);
  // Phase 03-R loads each section as its own chunk; the panel module must still be the one mounted.
  assert.match(mount, /const Scope3Panel = dynamic\(\(\) => import\('\.\/Scope3Panel'\)/);
  assert.match(mount, /const ComplianceAndBoundariesPanel = dynamic\(\(\) => import\('\.\/ComplianceAndBoundariesPanel'\)/);
  assert.match(mount, /case 'scope3':/);
  assert.match(mount, /case 'compliance':/);
  assert.match(workspace, /<WorkspaceSection/);
});

test('Phase P3 Scope3Panel wires all 5 Scope 3 endpoints and dual-control reviewer guard', () => {
  const s3 = read('src/views/platform/esg/Scope3Panel.jsx');
  assert.match(s3, /\/api\/esg\/scope3\/categories/);
  assert.match(s3, /\/api\/esg\/scope3-records/);
  assert.match(s3, /\/submit/);
  assert.match(s3, /\/approve/);
  assert.match(s3, /\/reject/);
  assert.match(s3, /created_by === me/);
});

test('Phase P3 ComplianceAndBoundariesPanel & RegulatoryExportsSection wire ownership, base-year, CBAM, and EUDR', () => {
  const cb = read('src/views/platform/esg/ComplianceAndBoundariesPanel.jsx');
  const reg = read('src/views/platform/esg/RegulatoryExportsSection.jsx');
  const api = read('src/lib/esgApi.js');

  assert.match(cb, /\/ownership/);
  assert.match(cb, /\/api\/esg\/base-year-policy/);
  assert.match(cb, /\/api\/esg\/base-year-policy\/evaluate/);
  assert.match(reg, /\/export\/cbam\?format=json/);
  assert.match(reg, /\/export\/cbam\?format=xml/);
  assert.match(reg, /\/eudr-tnfd-check/);
  assert.match(api, /export async function esgPostText/);
});

test('Phase P3 ReportsPanel wires dual-control restatement requests, revision diff, and dynamic Scope 3 status', () => {
  const rp = read('src/views/platform/esg/ReportsPanel.jsx');
  assert.match(rp, /\/restatement-requests/);
  assert.match(rp, /\/revisions\/compare/);
  assert.match(rp, /requested_by === me/);
  assert.doesNotMatch(rp, /Scope 3 not included\./);
});

test('Phase P3 EvidenceAssistantPanel & EvidenceAnswer surface official corpus grounding status', () => {
  const panel = read('src/views/platform/esg/EvidenceAssistantPanel.jsx');
  const ans = read('src/views/platform/esg/EvidenceAnswer.jsx');
  assert.match(panel, /\/api\/esg\/corpus\/status/);
  assert.match(panel, /READY_OFFICIAL_CORPUS/);
  assert.match(ans, /corpus_grounding_status/);
  assert.match(ans, /corpus_warning/);
});

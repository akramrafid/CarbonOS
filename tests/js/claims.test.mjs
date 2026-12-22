import assert from 'node:assert/strict';
import test from 'node:test';
import { checkRepository, EXCEPTIONS, findClaims } from '../../scripts/check_claims.mjs';

// Each sentence was on a public page, in an export or in the README before P01.
const REMOVED = [
  'Bangladesh’s sovereign climate-tech operating system', 'Verified carbon credit marketplace', 'Real-time IoT sensor readings from factory hardware',
  'disburses direct bKash/Nagad cash payouts', '[ELIGIBLE FOR ISSUANCE]', 'Formally certified under automated Verra VM0047 dMRV protocol',
  'collected_by: "Certified UAV Surveyor"', 'Rating AAA', 'prepare audit-ready dossiers', '100% WCAG compliant and 99.9% uptime', 'Approved by the Department of Environment',
];

test('the claims check finds the sentences that P01 removed', () => {
  for (const text of REMOVED) assert.ok(findClaims(text).length, text);
  assert.equal(findClaims('CarbonOS has issued no credits. Not independently verified.').length, 0);
});

test('no tracked file makes an unsupported claim, and every exception has a reason', () => {
  assert.deepEqual(checkRepository(), { hits: [], unused: [] });
  for (const e of EXCEPTIONS) assert.ok(e[2]?.length > 10, e[1]);
});

import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {
  DEMO_10_SCREENS,
  PROJECT_PROFILES,
  PROJECT_TYPE_LIST,
  calculateSocStockTcHa,
  evaluateBiocharPermanenceGate
} from '../../src/features/carbon-monitoring/constants/projectProfiles.js';

const ROOT = process.cwd();

test('Project profiles define unified ARR (VM0047), Mangrove (VM0033), and Biochar (VM0044) switches', () => {
  assert.equal(PROJECT_TYPE_LIST.length, 3);
  assert.match(PROJECT_PROFILES.ARR.methodologyCode, /VM0047/);
  assert.equal(PROJECT_PROFILES.ARR.soilCoreDepthCm, 30);
  assert.equal(PROJECT_PROFILES.ARR.hydrologyRequired, false);

  assert.match(PROJECT_PROFILES.MANGROVE.methodologyCode, /VM0033/);
  assert.equal(PROJECT_PROFILES.MANGROVE.soilCoreDepthCm, 100);
  assert.equal(PROJECT_PROFILES.MANGROVE.hydrologyRequired, true);

  assert.match(PROJECT_PROFILES.BIOCHAR.methodologyCode, /VM0044/);
});

test('10-screen Forest Department demo script has explicit provenance tags and every tabId wired in CarbonMonitoring.jsx', () => {
  assert.equal(DEMO_10_SCREENS.length, 10);
  const validStatuses = new Set(['LIVE', 'SIMULATED', 'MOCK', 'ROADMAP', 'INFO']);
  const cmSrc = fs.readFileSync(path.join(ROOT, 'src/views/platform/CarbonMonitoring.jsx'), 'utf8');

  DEMO_10_SCREENS.forEach((screen, idx) => {
    assert.equal(screen.step, idx + 1);
    assert.ok(validStatuses.has(screen.provenance), `Invalid provenance on step ${screen.step}: ${screen.provenance}`);
    assert.ok(
      cmSrc.includes(`'${screen.tabId}'`),
      `CarbonMonitoring.jsx must wire tabId '${screen.tabId}' for demo screen #${screen.step}`
    );
  });
});

test('calculateSocStockTcHa computes exact SOC = BD * depth * C% and rejects invalid inputs', () => {
  assert.equal(calculateSocStockTcHa(1.0, 15, 2.0), 30.0);
  assert.equal(calculateSocStockTcHa(0.72, 15, 2.35), 25.38);
  assert.equal(calculateSocStockTcHa(0, 15, 2.0), null);
  assert.equal(calculateSocStockTcHa(1.0, -5, 2.0), null);
  assert.equal(calculateSocStockTcHa(1.0, 15, 105), null);
  assert.equal(calculateSocStockTcHa('bad', 15, 2.0), null);
});

test('evaluateBiocharPermanenceGate fails closed above H/C_org 0.70 or on contaminant failure', () => {
  const passRes = evaluateBiocharPermanenceGate({
    hCOrgRatio: 0.42,
    heavyMetalsPass: true,
    pahPass: true
  });
  assert.equal(passRes.eligible, true);
  assert.equal(passRes.status, 'ELIGIBLE_PENDING_VVB');
  assert.ok(passRes.permanenceFactor > 0.5 && passRes.permanenceFactor <= 0.89);

  const highRatio = evaluateBiocharPermanenceGate({
    hCOrgRatio: 0.78,
    heavyMetalsPass: true,
    pahPass: true
  });
  assert.equal(highRatio.eligible, false);
  assert.equal(highRatio.status, 'REJECTED_HC_ORG_THRESHOLD');
  assert.equal(highRatio.permanenceFactor, 0);

  const failedContaminant = evaluateBiocharPermanenceGate({
    hCOrgRatio: 0.40,
    heavyMetalsPass: false,
    pahPass: true
  });
  assert.equal(failedContaminant.eligible, false);
  assert.equal(failedContaminant.status, 'REJECTED_CONTAMINANT_CHECK');

  const missingLab = evaluateBiocharPermanenceGate({
    hCOrgRatio: '',
    heavyMetalsPass: true,
    pahPass: true
  });
  assert.equal(missingLab.eligible, false);
  assert.equal(missingLab.status, 'BLOCKED_MISSING_LAB');
});

test('dMRV UI honesty sweep: zero fabricated hashes, zero hardcoded Live STAC & IoT, zero ALOS PALSAR-2 misclaim', () => {
  const reportsSrc = fs.readFileSync(
    path.join(ROOT, 'src/features/carbon-monitoring/components/ReportsPanel.jsx'),
    'utf8'
  );
  assert.doesNotMatch(reportsSrc, /a4f89d34e2c14092b7c62b48ec42f3609341ef99b2184adbb08764ef1a0c8672/);
  assert.match(reportsSrc, /Draft Net Est\. \(Unverified\)/);
  assert.match(reportsSrc, /IllustrativeDataWatermark/);

  const remoteCardSrc = fs.readFileSync(
    path.join(ROOT, 'src/features/carbon-monitoring/components/verra/RemoteSensingCard.jsx'),
    'utf8'
  );
  assert.doesNotMatch(remoteCardSrc, /ALOS PALSAR-2/);
  assert.match(remoteCardSrc, /formula_estimate_not_gedi_l2b/);

  const mrvDashSrc = fs.readFileSync(
    path.join(ROOT, 'src/views/platform/MRVDashboard.jsx'),
    'utf8'
  );
  assert.doesNotMatch(mrvDashSrc, /Live STAC & IoT/);

  const watermarkSrc = fs.readFileSync(
    path.join(ROOT, 'src/components/ui/DataProvenanceBadge.jsx'),
    'utf8'
  );
  assert.match(watermarkSrc, /Not Verified Credits/);
});

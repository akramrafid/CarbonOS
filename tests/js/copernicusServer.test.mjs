// Contract tests for the standalone Copernicus CDSE pixel inspection (src/lib/copernicusServer.js).
// Every upstream call is mocked: no network, and the process runs in an empty folder so no local
// .env credentials are read.
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { describePixelUnavailable } from '../../src/features/carbon-monitoring/constants/pixelAvailability.js';

const LIB = new URL('../../src/lib/copernicusServer.js', import.meta.url).href;
const ALLOWED_HOSTS = new Set([
  'identity.dataspace.copernicus.eu',
  'catalogue.dataspace.copernicus.eu',
  'sh.dataspace.copernicus.eu',
]);

let originalCwd;
let emptyDir;
let originalFetch;
let importCount = 0;

before(() => {
  originalCwd = process.cwd();
  originalFetch = globalThis.fetch;
  emptyDir = fs.mkdtempSync(path.join(os.tmpdir(), 'cdse-contract-'));
  process.chdir(emptyDir);
});

after(() => {
  process.chdir(originalCwd);
  globalThis.fetch = originalFetch;
  delete process.env.COPERNICUS_USERNAME;
  delete process.env.COPERNICUS_PASSWORD;
  fs.rmSync(emptyDir, { recursive: true, force: true });
});

// A fresh module instance per test, so the cached access token never leaks between cases.
async function freshLibrary() {
  importCount += 1;
  return import(`${LIB}?case=${importCount}`);
}

function jsonResponse(body, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
}

function s2Stats({ ndvi = 0.71, evi = 0.52, sampleCount = 100, noDataCount = 10 } = {}) {
  const band = (mean) => ({ stats: { mean, sampleCount, noDataCount } });
  const bands = { B0: band(ndvi), B2: band(-0.31), B3: band(0.6), B4: band(-0.2) };
  if (evi !== null) bands.B1 = band(evi);
  return { data: [{ outputs: { indices: { bands } } }] };
}

function mockCdse({ s2 = s2Stats(), token = { access_token: 'test-token', expires_in: 600 } } = {}) {
  const calls = [];
  globalThis.fetch = async (url, init = {}) => {
    const target = new URL(String(url));
    calls.push({ host: target.host, url: String(url), init });
    assert.ok(ALLOWED_HOSTS.has(target.host), `unexpected upstream ${target.host}`);
    if (target.host === 'identity.dataspace.copernicus.eu') return jsonResponse(token);
    if (target.host === 'catalogue.dataspace.copernicus.eu') {
      return jsonResponse({ value: [{ Name: 'S2B_MSIL2A_20261130_TEST.SAFE', ContentDate: { Start: '2026-11-30T04:31:09Z' } }] });
    }
    const body = String(init.body || '');
    if (body.includes('sentinel-1-grd')) {
      return jsonResponse({ data: [{ outputs: { sar: { bands: {
        B0: { stats: { mean: -7.5, sampleCount: 50, noDataCount: 0 } },
        B1: { stats: { mean: -14.2, sampleCount: 50, noDataCount: 0 } },
      } } } }] });
    }
    return jsonResponse(s2);
  };
  return calls;
}

test('missing credentials: 503 without contacting Copernicus', async () => {
  delete process.env.COPERNICUS_USERNAME;
  delete process.env.COPERNICUS_PASSWORD;
  const calls = mockCdse();
  const { inspectPixelWithCopernicus } = await freshLibrary();
  const result = await inspectPixelWithCopernicus(22.25, 89.5);
  assert.equal(result.ok, false);
  assert.equal(result.status, 503);
  assert.match(result.error, /credentials missing/);
  assert.equal(calls.length, 0);
});

test('configured credentials: live, verified observation with honest estimate labels', async () => {
  process.env.COPERNICUS_USERNAME = 'contract-user';
  process.env.COPERNICUS_PASSWORD = 'contract-pass';
  const calls = mockCdse();
  const { inspectPixelWithCopernicus } = await freshLibrary();
  const result = await inspectPixelWithCopernicus(22.25, 89.5, { startDate: '2026-09-01', endDate: '2026-11-30' });

  assert.equal(result.ok, true);
  const data = result.data;
  assert.equal(data.data_source, 'copernicus_cdse_live');
  assert.equal(data.eo_pixel_verified, true);
  assert.equal(data.is_verified, false, 'an EO estimate is never a verified carbon value');
  assert.equal(data.ndvi, 0.71);
  assert.equal(data.valid_pixel_count, 90);
  assert.equal(data.valid_pixel_ratio, 0.9);
  assert.equal(data.confidence, null, 'no statistical confidence exists for this heuristic');
  assert.match(data.confidence_label, /Uncalibrated estimate · 90% cloud-free coverage/);
  assert.doesNotMatch(JSON.stringify(data), /Tier-3/i);
  assert.match(data.satellite_sources, /\(1 catalogue scenes\)/);
  assert.equal(data.latest_acquisition_date, '2026-11-30T04:31:09Z');
  assert.equal(data.forest_stratum, 'SUNDARBANS_MANGROVE');
  assert.ok(data.estimated_biomass_mg_ha > 0);

  const tokenCall = calls.find((c) => c.host === 'identity.dataspace.copernicus.eu');
  assert.ok(tokenCall, 'token requested');
  assert.match(String(tokenCall.init.body), /username=contract-user/);
  const statsCall = calls.find((c) => c.host === 'sh.dataspace.copernicus.eu');
  assert.equal(statsCall.init.headers.Authorization, 'Bearer test-token');
});

test('a missing index stays null instead of reading as zero', async () => {
  process.env.COPERNICUS_USERNAME = 'contract-user';
  process.env.COPERNICUS_PASSWORD = 'contract-pass';
  mockCdse({ s2: s2Stats({ evi: null }) });
  const { inspectPixelWithCopernicus } = await freshLibrary();
  const result = await inspectPixelWithCopernicus(22.25, 89.5);
  assert.equal(result.ok, true);
  assert.equal(result.data.evi, null);
  assert.equal(result.data.ndwi, -0.31);
});

test('no cloud-free pixels: 502 and no values', async () => {
  process.env.COPERNICUS_USERNAME = 'contract-user';
  process.env.COPERNICUS_PASSWORD = 'contract-pass';
  mockCdse({ s2: s2Stats({ sampleCount: 40, noDataCount: 40 }) });
  const { inspectPixelWithCopernicus } = await freshLibrary();
  const result = await inspectPixelWithCopernicus(22.25, 89.5);
  assert.equal(result.ok, false);
  assert.equal(result.status, 502);
  assert.equal(result.data, undefined);
});

test('rejected credentials: 503, never a fabricated observation', async () => {
  process.env.COPERNICUS_USERNAME = 'contract-user';
  process.env.COPERNICUS_PASSWORD = 'wrong';
  mockCdse({ token: { error: 'invalid_grant' } });
  const { inspectPixelWithCopernicus } = await freshLibrary();
  const result = await inspectPixelWithCopernicus(22.25, 89.5);
  assert.equal(result.ok, false);
  assert.equal(result.status, 503);
});

test('unavailable reasons describe the actual route outcome', () => {
  assert.match(describePixelUnavailable({ status: 503 }), /not configured/);
  assert.match(describePixelUnavailable({ status: 502 }), /no cloud-free/);
  assert.match(describePixelUnavailable({ status: 400 }), /invalid/);
  assert.match(describePixelUnavailable({ status: 0 }), /could not be reached/);
  assert.match(describePixelUnavailable(null), /could not be reached/);
  assert.match(describePixelUnavailable({ status: 500 }), /HTTP 500/);
});

import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {
  canonicalizeJson,
  sha256Hex,
  createMemoryStoreAdapter,
  createOfflineSyncQueue,
} from '../../src/lib/offlineSyncQueue.js';

const ROOT = process.cwd();
const read = (rel) => fs.readFileSync(path.join(ROOT, rel), 'utf8');

test('offlineSyncQueue: canonical JSON hashing is deterministic regardless of key order', async () => {
  const a = { farmer: 'Aung', district: 'Bandarban', checks: { z: 1, a: 2 } };
  const b = { checks: { a: 2, z: 1 }, district: 'Bandarban', farmer: 'Aung' };
  assert.equal(canonicalizeJson(a), canonicalizeJson(b));
  const h1 = await sha256Hex(a);
  const h2 = await sha256Hex(b);
  assert.equal(h1, h2);
  assert.match(h1, /^[0-9a-f]{64}$/);

  const photoHash = await sha256Hex(new Uint8Array([0xff, 0xd8, 0xff, 0xe0]));
  assert.match(photoHash, /^[0-9a-f]{64}$/);
});

test('offlineSyncQueue: enqueue deduplicates identical pending payloads and preserves attachment hash', async () => {
  const queue = createOfflineSyncQueue({ storeAdapter: createMemoryStoreAdapter() });
  const payload = { plotId: 'PSP-01', dbhCm: 24.5, heightM: 12.1 };
  const photo = new Uint8Array([1, 2, 3, 4]);

  const first = await queue.enqueue({
    domain: 'FORESTRY_PLOT',
    endpoint: '/api/dmrv/v2/forestry/plots',
    payload,
    attachmentBytes: photo,
    gpsLat: 22.1953,
    gpsLng: 92.2184,
  });
  assert.equal(first.deduplicated, false);
  assert.equal(first.record.status, 'PENDING');
  assert.match(first.record.payload_sha256, /^[0-9a-f]{64}$/);
  assert.match(first.record.attachment_sha256, /^[0-9a-f]{64}$/);

  const second = await queue.enqueue({
    domain: 'FORESTRY_PLOT',
    endpoint: '/api/dmrv/v2/forestry/plots',
    payload: { heightM: 12.1, dbhCm: 24.5, plotId: 'PSP-01' },
  });
  assert.equal(second.deduplicated, true);
  assert.equal(second.record.id, first.record.id);

  const stats = await queue.getStats();
  assert.equal(stats.total, 1);
  assert.equal(stats.pending, 1);
});

test('offlineSyncQueue: flush handles 200 SYNCED, 409 CONFLICT, and transient retry -> FAILED cleanly', async () => {
  const queue = createOfflineSyncQueue({ storeAdapter: createMemoryStoreAdapter() });
  const rOk = (await queue.enqueue({ domain: 'BIOCHAR_CHT', endpoint: '/ok', payload: { k: 1 } })).record;
  const rConflict = (await queue.enqueue({ domain: 'BIOCHAR_CHT', endpoint: '/conflict', payload: { k: 2 } })).record;
  const rFlaky = (await queue.enqueue({ domain: 'BIOCHAR_CHT', endpoint: '/flaky', payload: { k: 3 } })).record;

  let capturedHeaders = null;
  const sender = async (rec, headers) => {
    if (rec.id === rOk.id) {
      capturedHeaders = headers;
      return { ok: true, status: 201, data: { id: 'srv-1' } };
    }
    if (rec.id === rConflict.id) {
      return { ok: false, status: 409, error: 'Duplicate CHT parcel overlap' };
    }
    throw new Error('Offline timeout');
  };

  const s1 = await queue.flush(sender, { maxRetries: 2 });
  assert.equal(s1.synced, 1);
  assert.equal(s1.conflicts, 1);
  assert.equal(s1.deferred, 1);
  assert.equal(s1.failed, 0);
  assert.equal(capturedHeaders['Idempotency-Key'], rOk.payload_sha256);
  assert.equal(capturedHeaders['X-Client-SHA256'], rOk.payload_sha256);

  // Second flush hits maxRetries=2 on flaky record -> transitions to FAILED
  const s2 = await queue.flush(sender, { maxRetries: 2 });
  assert.equal(s2.processed, 1);
  assert.equal(s2.failed, 1);

  const items = await queue.list();
  const byId = Object.fromEntries(items.map((x) => [x.id, x]));
  assert.equal(byId[rOk.id].status, 'SYNCED');
  assert.equal(byId[rConflict.id].status, 'CONFLICT');
  assert.equal(byId[rFlaky.id].status, 'FAILED');

  // Resolve conflict via patched payload RETRY -> recomputes SHA-256 and sets PENDING
  const resolved = await queue.resolveConflict(rConflict.id, {
    action: 'RETRY',
    patchedPayload: { k: 2, resolved: true },
  });
  assert.equal(resolved.record.status, 'PENDING');
  assert.notEqual(resolved.record.payload_sha256, rConflict.payload_sha256);

  // Clear synced leaves only unresolved records
  const remaining = await queue.clearSynced();
  assert.equal(remaining, 2);
});

test('offlineSyncQueue: wired into ChtFarmerOnboardingCard and FieldPlotPanel', () => {
  const cht = read('src/features/carbon-monitoring/components/biochar/ChtFarmerOnboardingCard.jsx');
  const fp = read('src/features/carbon-monitoring/components/demo/FieldPlotPanel.jsx');
  assert.match(cht, /fieldCaptureQueue/);
  assert.match(cht, /BIOCHAR_CHT/);
  assert.match(fp, /fieldCaptureQueue/);
  assert.match(fp, /FORESTRY_PLOT/);
});

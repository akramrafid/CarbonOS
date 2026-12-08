import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  PROVENANCE_ORIGINS,
  VERIFICATION_STATES,
  CONNECTIVITY_STATES,
  FRESHNESS_STATES,
  createProvenanceContract,
  canDisplayLiveBadge,
  canDisplayVerifiedBadge,
  resolveProvenanceDisplay,
} from '../../src/lib/provenance.js';

test('live badge only renders for live_observed + connected + fresh data', () => {
  const now = Date.parse('2026-12-08T10:00:00Z');
  const freshLive = createProvenanceContract({
    origin: PROVENANCE_ORIGINS.LIVE_OBSERVED,
    verification: VERIFICATION_STATES.DRAFT_UNVERIFIED,
    connectivity: CONNECTIVITY_STATES.CONNECTED,
    observedAt: '2026-12-08T09:55:00Z',
    maxAgeMs: 15 * 60 * 1000,
    nowMs: now,
  });
  assert.equal(canDisplayLiveBadge(freshLive), true);
  assert.equal(resolveProvenanceDisplay(freshLive).code, 'LIVE_OBSERVED');
  assert.equal(resolveProvenanceDisplay(freshLive).label, 'LIVE · UNVERIFIED');
});

test('stale, offline, synthetic, demo, and modeled data can NEVER display a live badge', () => {
  const now = Date.parse('2026-12-08T10:00:00Z');
  const cases = [
    {
      origin: PROVENANCE_ORIGINS.LIVE_OBSERVED,
      connectivity: CONNECTIVITY_STATES.CONNECTED,
      observedAt: '2026-12-08T09:00:00Z',
      maxAgeMs: 15 * 60 * 1000,
    },
    {
      origin: PROVENANCE_ORIGINS.LIVE_OBSERVED,
      connectivity: CONNECTIVITY_STATES.OFFLINE,
      observedAt: '2026-12-08T09:59:00Z',
    },
    {
      origin: PROVENANCE_ORIGINS.SYNTHETIC,
      connectivity: CONNECTIVITY_STATES.CONNECTED,
      observedAt: '2026-12-08T09:59:00Z',
    },
    {
      origin: PROVENANCE_ORIGINS.DEMO_FIXTURE,
      connectivity: CONNECTIVITY_STATES.CONNECTED,
      observedAt: '2026-12-08T09:59:00Z',
    },
    {
      origin: PROVENANCE_ORIGINS.MODELED,
      connectivity: CONNECTIVITY_STATES.CONNECTED,
      observedAt: '2026-12-08T09:59:00Z',
    },
    {
      origin: PROVENANCE_ORIGINS.UNAVAILABLE,
      connectivity: CONNECTIVITY_STATES.CONNECTED,
      observedAt: '2026-12-08T09:59:00Z',
    },
  ];
  for (const c of cases) {
    const contract = createProvenanceContract({ ...c, nowMs: now });
    assert.equal(canDisplayLiveBadge(contract), false, `Must reject live badge for ${c.origin}/${c.connectivity}`);
  }
});

test('synthetic and demo data cannot claim external verification even if caller passes externally_verified', () => {
  const synthetic = createProvenanceContract({
    origin: PROVENANCE_ORIGINS.SYNTHETIC,
    verification: VERIFICATION_STATES.EXTERNALLY_VERIFIED,
    lineage: { sourceSystem: 'test', evidenceRef: 'VVB-999' },
  });
  assert.equal(synthetic.verification, VERIFICATION_STATES.NOT_VERIFIABLE);
  assert.equal(canDisplayVerifiedBadge(synthetic), false);

  const demo = createProvenanceContract({
    origin: PROVENANCE_ORIGINS.DEMO_FIXTURE,
    verification: VERIFICATION_STATES.EXTERNALLY_VERIFIED,
    lineage: { sourceSystem: 'test', evidenceRef: 'VVB-999' },
  });
  assert.equal(demo.verification, VERIFICATION_STATES.NOT_VERIFIABLE);
  assert.equal(canDisplayVerifiedBadge(demo), false);
});

test('externally_verified requires an explicit evidenceRef', () => {
  const withoutRef = createProvenanceContract({
    origin: PROVENANCE_ORIGINS.LIVE_OBSERVED,
    verification: VERIFICATION_STATES.EXTERNALLY_VERIFIED,
    connectivity: CONNECTIVITY_STATES.CONNECTED,
    observedAt: '2026-12-08T09:59:00Z',
    nowMs: Date.parse('2026-12-08T10:00:00Z'),
  });
  assert.equal(withoutRef.verification, VERIFICATION_STATES.DRAFT_UNVERIFIED);
  assert.equal(canDisplayVerifiedBadge(withoutRef), false);

  const withRef = createProvenanceContract({
    origin: PROVENANCE_ORIGINS.LIVE_OBSERVED,
    verification: VERIFICATION_STATES.EXTERNALLY_VERIFIED,
    connectivity: CONNECTIVITY_STATES.CONNECTED,
    observedAt: '2026-12-08T09:59:00Z',
    nowMs: Date.parse('2026-12-08T10:00:00Z'),
    lineage: { sourceSystem: 'vvb-registry', evidenceRef: 'VVB-ATTEST-2026-01' },
  });
  assert.equal(canDisplayVerifiedBadge(withRef), true);
  assert.equal(resolveProvenanceDisplay(withRef).label, 'LIVE · VERIFIED');
});

test('missing or invalid timestamps yield unknown freshness', () => {
  const missing = createProvenanceContract({ origin: PROVENANCE_ORIGINS.LIVE_OBSERVED });
  assert.equal(missing.freshness.status, FRESHNESS_STATES.UNKNOWN);
  assert.equal(canDisplayLiveBadge(missing), false);
});

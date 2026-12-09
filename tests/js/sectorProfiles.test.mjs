import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  SECTOR_REFERENCE_PROFILES,
  SECTOR_REFERENCE_CATEGORIES,
  computeProfileScopeShares,
} from '../../src/components/marketing/home/sectorProfilesData.js';

// The homepage sector profiles are generic archetypes: never real organisations, logos, websites or named people.
const REAL_NAMES = /revoo|govaly|motorent|east delta|schoolbus|ezygo|polyjute/i;

test('sector profiles carry no organisation identity or named people', () => {
  for (const profile of SECTOR_REFERENCE_PROFILES) {
    for (const field of ['logo', 'logoTheme', 'website', 'assignedAuditor']) {
      assert.equal(profile[field], undefined, `${profile.id} still has ${field}`);
    }
    const text = JSON.stringify(profile);
    assert.doesNotMatch(text, REAL_NAMES, `${profile.id} names a real organisation`);
    assert.doesNotMatch(text, /https?:\/\//, `${profile.id} links to a website`);
    assert.match(profile.reviewerRole, /reviewer$/i, `${profile.id} reviewer must be a role, not a person`);
  }
});

test('category counts match the profiles and the footprint is derived, not floored', () => {
  const all = SECTOR_REFERENCE_CATEGORIES.find((c) => c.id === 'all');
  assert.equal(all.count, SECTOR_REFERENCE_PROFILES.length);
  for (const cat of SECTOR_REFERENCE_CATEGORIES.filter((c) => c.id !== 'all')) {
    assert.equal(cat.count, SECTOR_REFERENCE_PROFILES.filter((p) => p.category === cat.id).length, cat.id);
  }
  const zero = computeProfileScopeShares({ baselineInputs: {} });
  assert.deepEqual([zero.scope1, zero.scope2, zero.scope3, zero.total], [0, 0, 0, 0]);
  const shares = computeProfileScopeShares(SECTOR_REFERENCE_PROFILES[0]);
  assert.equal(shares.total, shares.scope1 + shares.scope2 + shares.scope3);
});

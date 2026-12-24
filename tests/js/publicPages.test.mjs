import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import { PUBLIC_PAGES } from '../../src/content/marketing/publicPages.js';
import { FACT_SOURCES, PILOT_PROPOSAL } from '../../src/content/marketing/pilotProposal.js';
import { getCapability } from '../../src/config/capabilities.js';

const shape = (v) => (Array.isArray(v) ? v.map(shape) : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, shape(x)])) : typeof v);
const hrefs = (v) => (Array.isArray(v) ? v.flatMap(hrefs) : v && typeof v === 'object' ? Object.values(v).flatMap(hrefs) : typeof v === 'string' && v.startsWith('/') ? [v] : []);

test('public pages have the same parts and links in English and Bangla', () => {
  for (const { en, bn } of [PUBLIC_PAGES, PILOT_PROPOSAL]) {
    assert.deepEqual(shape(bn), shape(en));
    assert.deepEqual(hrefs(bn), hrefs(en));
  }
});

test('every internal link on the public pages opens a page that exists', () => {
  for (const href of new Set([...hrefs(PUBLIC_PAGES), ...hrefs(PILOT_PROPOSAL)])) {
    const path = href.split('#')[0];
    assert.ok(['(marketing)', '(dashboard)'].some((g) => fs.existsSync(`src/app/${g}${path}/page.jsx`)), href);
  }
});

test('every sector page states a status, and none is better than experimental', () => {
  const sectors = Object.entries(PUBLIC_PAGES.en).filter(([key]) => key.startsWith('sectors/'));
  assert.equal(sectors.length, fs.readdirSync('src/app/(marketing)/sectors').length);
  for (const [key, page] of sectors) assert.ok(['EXPERIMENTAL', 'UNAVAILABLE', 'BLOCKED'].includes(getCapability(page.capability).status), key);
});

test('the example project waits for a verifier, has no serial number, and every fact has a source', () => {
  const { project, challenge, intro } = PILOT_PROPOSAL.en;
  assert.equal(project.status[1], 'Awaiting independent verifier');
  assert.match(project.serial[1], /^None/);
  assert.match(intro, /No government body has approved/);
  assert.equal(challenge.facts.length, FACT_SOURCES.length);
});

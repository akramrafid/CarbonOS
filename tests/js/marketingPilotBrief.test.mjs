import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  validatePilotBrief,
  normalisePilotBrief,
  buildPilotBriefText,
  buildMailtoHref,
  PILOT_LIMITS,
} from '../../src/lib/marketing/pilotBrief.js';
import { getPilotContactEmail } from '../../src/lib/site.js';
import { en } from '../../src/content/marketing/index.js';

const VALID = {
  name: '  Test Person ',
  email: 'person@example.org',
  organisation: 'Example Mills (test)',
  role: '',
  segment: 'rmg',
  sites: 'One spinning unit',
  period: 'FY2024-25',
  goals: 'Scope 1 and 2 for one site',
};

test('validatePilotBrief requires name, a valid email, organisation and goals', () => {
  assert.deepEqual(validatePilotBrief(VALID), {});
  const errors = validatePilotBrief({ ...VALID, name: ' ', email: 'not-an-email', organisation: '', goals: '' });
  assert.deepEqual(Object.keys(errors).sort(), ['email', 'goals', 'name', 'organisation']);
});

test('validatePilotBrief rejects unknown segments and over-long values instead of truncating silently', () => {
  assert.equal(validatePilotBrief({ ...VALID, segment: 'enterprise-whale' }).segment, 'segment');
  assert.equal(validatePilotBrief({ ...VALID, goals: 'x'.repeat(PILOT_LIMITS.goals + 1) }).goals, 'tooLong');
  assert.equal(validatePilotBrief({ ...VALID, role: 'x'.repeat(PILOT_LIMITS.role + 1) }).role, 'tooLong');
});

test('normalisePilotBrief trims and strips control characters', () => {
  const clean = normalisePilotBrief({ ...VALID, name: 'A\u0000B\u0007 ', goals: 'line1\r\nline2' });
  assert.equal(clean.name, 'AB');
  assert.equal(clean.goals, 'line1\nline2');
});

test('buildPilotBriefText is plain text with labelled answers and an explicit not-sent note', () => {
  const text = buildPilotBriefText(normalisePilotBrief(VALID), en.pilot, '2026-12-09');
  assert.match(text, /^CarbonOS pilot brief/);
  assert.match(text, /Prepared: 2026-12-09/);
  assert.match(text, /Your name: Test Person/);
  assert.match(text, /Organisation type: RMG or textiles/);
  assert.match(text, /Role: —/);
  assert.match(text, /not been sent/i);
});

test('buildMailtoHref encodes the address and body and caps the body length', () => {
  const href = buildMailtoHref('team@example.org', 'Pilot brief', 'a&b?c\n'.repeat(1000));
  assert.ok(href.startsWith('mailto:team%40example.org?subject=Pilot%20brief&body='));
  assert.ok(href.length < 2600, `mailto too long: ${href.length}`);
});

test('buildMailtoHref never splits a surrogate pair and tolerates lone surrogates (Bangla + emoji)', () => {
  const body = `${'পাইলট ব্রিফ 🌱 '.repeat(400)}`;
  let href = '';
  assert.doesNotThrow(() => { href = buildMailtoHref('team@example.org', 'Pilot brief', body); });
  assert.ok(href.length < 2600, `mailto too long: ${href.length}`);
  assert.doesNotThrow(() => buildMailtoHref('team@example.org', 'Pilot brief', 'broken \uD83C tail'));
});

test('every validation error key has a message in both languages', async () => {
  const { bn } = await import('../../src/content/marketing/index.js');
  for (const key of ['name', 'email', 'organisation', 'goals', 'segment', 'tooLong', 'summary']) {
    assert.ok(en.pilot.errors[key], `en missing ${key}`);
    assert.ok(bn.pilot.errors[key], `bn missing ${key}`);
  }
});

test('pilot contact email is only used when configured and valid; nothing is invented', () => {
  assert.equal(getPilotContactEmail(undefined), null);
  assert.equal(getPilotContactEmail(''), null);
  assert.equal(getPilotContactEmail('javascript:alert(1)'), null);
  assert.equal(getPilotContactEmail('pilots@example.org'), 'pilots@example.org');
});

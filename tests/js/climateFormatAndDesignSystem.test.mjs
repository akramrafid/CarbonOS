import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { formatQuantity, formatTonnes, toFiniteNumber, tonnes } from '../../src/lib/format.js';

const ROOT = path.resolve('.');

test('CarbonOS Brand SVGs: all primary mark and wordmark SVGs exist and stay under 2 KB', () => {
  const brandFiles = [
    'public/favicon.svg',
    'public/brand/carbonos-mark-dark.svg',
    'public/brand/carbonos-mark-light.svg',
    'public/brand/carbonos-mark-mono.svg',
    'public/brand/carbonos-wordmark-dark.svg',
    'public/brand/carbonos-wordmark-light.svg',
    'public/brand/carbonos-wordmark-mono.svg',
    'public/brand/carbonos-app-icon.svg',
  ];
  for (const rel of brandFiles) {
    const abs = path.join(ROOT, rel);
    assert.ok(fs.existsSync(abs), `${rel} must exist`);
    const stat = fs.statSync(abs);
    assert.ok(stat.size > 100 && stat.size < 2048, `${rel} must be optimized (< 2 KB), got ${stat.size} B`);
  }
});

test('a missing value is never formatted as zero, and a real zero stays a zero', () => {
  for (const missing of [null, undefined, '', Number.NaN, 'n/a']) {
    assert.equal(toFiniteNumber(missing), null);
    assert.equal(tonnes(missing), null);
    assert.equal(formatTonnes(missing), '—');
  }
  assert.equal(formatQuantity(null), '—');
  assert.equal(formatTonnes(0), '0.000 tCO₂e');
  assert.equal(formatQuantity('0'), '0');
});

test('figures change unit and grouping only', () => {
  assert.equal(formatTonnes('12290199.713878'), '12,290.200 tCO₂e');
  assert.equal(tonnes('12290199.713878', 1), '12,290.2');
  assert.equal(formatQuantity('10000.0000000000'), '10,000');
});

test('Public Navbar is a sticky top header without floating bottom bar', () => {
  const navSrc = fs.readFileSync(path.join(ROOT, 'src/components/Navbar.jsx'), 'utf8');
  assert.ok(navSrc.includes('sticky top-0'), 'Navbar must render as a sticky top header');
  assert.ok(!navSrc.includes('fixed bottom-'), 'Navbar must not use a floating bottom bar');
  assert.ok(!navSrc.includes('text-white/90'), 'Mobile drawer must use semantic tokens instead of dark-only text-white/90');
});

test('Dev-only Design System Showcase is strictly gated out of production', () => {
  const pageSrc = fs.readFileSync(
    path.join(ROOT, 'src/app/dev/design-system/page.jsx'),
    'utf8'
  );
  assert.ok(
    pageSrc.includes("process.env.NODE_ENV === 'production'") && pageSrc.includes('notFound()'),
    '/dev/design-system must call notFound() when NODE_ENV === production'
  );
  assert.ok(
    pageSrc.includes("dynamic = 'force-dynamic'"),
    '/dev/design-system must use force-dynamic so production always executes the 404 gate'
  );
});

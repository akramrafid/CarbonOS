import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {
  MISSING_VALUE_DISPLAY,
  formatEmissions,
  formatEnergy,
  formatWater,
  formatCurrency,
  formatPercent,
  formatUncertaintyRange,
  formatIsoDate,
  SCOPE_SERIES_SPEC,
} from '../../src/lib/climateFormat.js';
import { MOTION_SCALE, MOTION_PRESETS, createMotionPreset } from '../../src/lib/motion.js';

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

test('Climate formatting never coerces missing or invalid observations to zero', () => {
  for (const missing of [null, undefined, '', Number.NaN]) {
    const em = formatEmissions(missing);
    assert.equal(em.missing, true);
    assert.equal(em.text, MISSING_VALUE_DISPLAY);
    assert.equal(formatEnergy(missing).missing, true);
    assert.equal(formatWater(missing).missing, true);
    assert.equal(formatCurrency(missing).missing, true);
    assert.equal(formatPercent(missing), MISSING_VALUE_DISPLAY);
  }
  // Zero itself is a real numeric observation and must format as 0.000
  const zero = formatEmissions(0);
  assert.equal(zero.missing, false);
  assert.equal(zero.text, '0.000 tCO2e');
});

test('Climate formatting computes exact values and never invents uncertainty', () => {
  assert.equal(formatEmissions(1250.5, { unit: 'tCO2e', decimals: 2 }).text, '1,250.50 tCO2e');
  assert.equal(formatEnergy(420, { unit: 'MWh', decimals: 1 }).text, '420.0 MWh');
  assert.equal(formatWater(1200, { unit: 'm³', decimals: 0 }).text, '1,200 m³');
  assert.equal(formatPercent(5.25, { decimals: 2, signed: true }), '+5.25%');
  assert.equal(formatIsoDate('2026-12-08T00:00:00Z'), 'Dec 08, 2026');
  assert.equal(formatIsoDate('not-a-date'), MISSING_VALUE_DISPLAY);

  const unquantified = formatUncertaintyRange(100, null);
  assert.equal(unquantified.quantified, false);
  assert.match(unquantified.text, /not quantified/i);

  const quantified = formatUncertaintyRange(100, 10, { unit: 'tCO2e', decimals: 1 });
  assert.equal(quantified.quantified, true);
  assert.equal(quantified.pctText, '±10.0%');
  assert.equal(quantified.rangeText, '90.0–110.0 tCO2e');

  // Every scope series provides non-color discriminators
  for (const spec of Object.values(SCOPE_SERIES_SPEC)) {
    assert.ok(spec.label && spec.shortLabel && spec.marker && spec.cssVar);
  }
});

test('Phase 01C Motion Scale & Presets honor prefers-reduced-motion', () => {
  assert.equal(MOTION_SCALE.microMs, 120);
  assert.equal(MOTION_SCALE.fastMs, 180);
  assert.equal(MOTION_SCALE.standardMs, 240);
  assert.equal(MOTION_SCALE.deliberateMs, 360);
  assert.ok(MOTION_SCALE.cinematicMs >= 600 && MOTION_SCALE.cinematicMs <= 900);

  for (const key of [
    'buttonInteraction',
    'focusFeedback',
    'menuTransition',
    'dialogEntryExit',
    'sidebarExpansion',
    'tooltipAppearance',
    'tabTransition',
    'accordionExpansion',
    'loadingSkeleton',
    'staggeredEntry',
    'pageTransition',
    'chartUpdate',
    'mapLayerTransition',
  ]) {
    assert.ok(MOTION_PRESETS[key], `Missing motion preset ${key}`);
  }

  const reduced = createMotionPreset('dialogEntryExit', { reducedMotion: true });
  assert.equal(reduced.initial.y, undefined);
  assert.equal(reduced.initial.scale, undefined);
  assert.equal(reduced.animate.opacity, 1);
});

test('Enterprise and climate UI barrel exports all required Phase 01C primitives', () => {
  const indexSrc = fs.readFileSync(path.join(ROOT, 'src/components/ui/index.js'), 'utf8');
  for (const sym of [
    'Textarea',
    'Select',
    'Checkbox',
    'RadioGroup',
    'Switch',
    'Slider',
    'SearchInput',
    'Alert',
    'Accordion',
    'ConfirmDialog',
    'ErrorState',
    'OfflineState',
    'FilterChips',
    'Pagination',
    'AuditTimeline',
    'DataProvenanceBadge',
    'EmissionsMetric',
    'ScopeIndicator',
    'UncertaintyIndicator',
    'EvidenceStatus',
    'ModelReadinessBadge',
    'AssuranceBoundary',
    'ConnectivityStatus',
    'FreshnessIndicator',
    'MethodologyReference',
    'ScopeBreakdownBar',
    'EmissionsTrendChart',
    'MotionSurface',
  ]) {
    assert.ok(indexSrc.includes(sym), `src/components/ui/index.js must export ${sym}`);
  }
});

test('Public Navbar is a sticky top header without floating bottom bar', () => {
  const navSrc = fs.readFileSync(path.join(ROOT, 'src/components/Navbar.jsx'), 'utf8');
  assert.ok(navSrc.includes('sticky top-0'), 'Navbar must render as a sticky top header');
  assert.ok(!navSrc.includes('fixed bottom-'), 'Navbar must not use a floating bottom bar');
  assert.ok(!navSrc.includes('text-white/90'), 'Mobile drawer must use semantic tokens instead of dark-only text-white/90');
});

test('Dev-only Design System Showcase is strictly gated out of production', () => {
  const pageSrc = fs.readFileSync(
    path.join(ROOT, 'src/app/(dashboard)/dev/design-system/page.jsx'),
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

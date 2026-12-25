import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve('.');

// -------------------------------------------------------------
// 3. Touch Target Minimums (WCAG 2.5.5 >= 44px)
// -------------------------------------------------------------
test('Mobile Touch Targets: Key navigation toggles and buttons meet 44px minimum', () => {
  const navPath = path.join(ROOT, 'src/components/Navbar.jsx');
  const navCode = fs.readFileSync(navPath, 'utf-8');

  assert.ok(
    navCode.includes('min-h-[44px]') && navCode.includes('min-w-[44px]'),
    'Navbar buttons (language, theme, mobile menu) must have min-h-[44px] and min-w-[44px]'
  );
});

// -------------------------------------------------------------
// 4. Ultra-Wide Container Constraints (1440px / 1920px bounds)
// -------------------------------------------------------------
test('Ultra-Wide Monitor Bounds: Layouts contain max-w constraints to prevent text stretching', () => {
  const checkLayoutFiles = [
    'src/components/Navbar.jsx',
    'src/views/platform/CarbonMonitoring.jsx'
  ];

  for (const relPath of checkLayoutFiles) {
    const fullPath = path.join(ROOT, relPath);
    const code = fs.readFileSync(fullPath, 'utf-8');
    const hasConstraint = code.includes('max-w-[1780px]') || code.includes('max-w-7xl') || code.includes('max-w-6xl');
    assert.ok(
      hasConstraint,
      `${relPath} must have a container max-width constraint to prevent blowout at 1920px+`
    );
  }
});


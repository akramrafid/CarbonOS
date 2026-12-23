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

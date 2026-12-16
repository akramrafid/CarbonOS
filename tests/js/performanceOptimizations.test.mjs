import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { navConfig } from '../../src/config/nav.config.js';
import { NAV_ICON_NODES } from '../../src/components/ui/phosphorNavPaths.generated.js';

const ROOT = path.resolve('.');

test('Single-weight Phosphor icons: every nav.config.js icon resolves synchronously in NAV_ICON_NODES', () => {
  const missing = [];
  for (const group of navConfig.groups) {
    for (const item of group.items) {
      if (item.icon && !Array.isArray(NAV_ICON_NODES[item.icon])) {
        missing.push(`${item.id}:${item.icon}`);
      }
    }
  }
  assert.deepEqual(missing, [], `Missing precompiled nav icons in NAV_ICON_NODES: ${missing.join(', ')}`);

  const premiumSrc = fs.readFileSync(path.join(ROOT, 'src/components/ui/PremiumIcon.jsx'), 'utf8');
  assert.ok(
    !premiumSrc.includes("from '@phosphor-icons/react'"),
    'PremiumIcon.jsx must use single-weight compiled geometry instead of importing all 6 weights from @phosphor-icons/react'
  );
});

test('Bangla language-toggle font subset stays under 5 KB while full Bangla font loads on :lang(bn)', () => {
  const subsetPath = path.join(ROOT, 'public/fonts/noto-bengali-toggle.woff2');
  assert.ok(fs.existsSync(subsetPath), 'public/fonts/noto-bengali-toggle.woff2 must exist');
  const size = fs.statSync(subsetPath).size;
  assert.ok(size > 500 && size < 5120, `Expected toggle font subset between 500 B and 5 KB, got ${size} B`);

  const tokensCss = fs.readFileSync(path.join(ROOT, 'src/styles/tokens.css'), 'utf8');
  assert.ok(tokensCss.includes("'Noto Sans Bengali Toggle'"), 'tokens.css must register Noto Sans Bengali Toggle @font-face');
  assert.ok(tokensCss.includes('.lang-toggle-bn'), 'tokens.css must define .lang-toggle-bn class');
});

test('ESG offline demo handler and oidc-client-ts stay lazily imported out of the initial workspace chunk', () => {
  const esgApiSrc = fs.readFileSync(path.join(ROOT, 'src/lib/esgApi.js'), 'utf8');
  assert.ok(
    !esgApiSrc.includes("from './esgDemoFixtures'"),
    'esgApi.js must not statically import esgDemoFixtures; load esgOfflineHandler on demand'
  );
  const esgAuthSrc = fs.readFileSync(path.join(ROOT, 'src/lib/esgAuth.js'), 'utf8');
  assert.ok(
    !esgAuthSrc.includes("from 'oidc-client-ts'"),
    'esgAuth.js must dynamically import oidc-client-ts only when SSO is configured'
  );
});

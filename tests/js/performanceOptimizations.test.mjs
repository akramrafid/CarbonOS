import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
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

test('a Bangla page asks for its font early and never swaps it; an English page does not download it', () => {
  const layout = fs.readFileSync(path.join(ROOT, 'src/app/layout.jsx'), 'utf8');
  const [, file, hash] = layout.match(/'(\/fonts\/noto-sans-bengali-([0-9a-f]{8})\.woff2)'/);
  assert.match(layout, /language === 'bn' && <link rel="preload" as="font"[^>]*href=\{BANGLA_FONT\}/);
  const font = fs.readFileSync(path.join(ROOT, 'public', file));
  assert.equal(createHash('sha256').update(font).digest('hex').slice(0, 8), hash, 'the name must follow the content: it is cached for a year');
  const face = fs.readFileSync(path.join(ROOT, 'src/styles/tokens.css'), 'utf8').match(/@font-face \{\s*font-family: 'CarbonOS Bangla';[^}]*\}/)[0];
  assert.ok(face.includes(file));
  assert.match(face, /font-display: optional/);
});

test('oidc-client-ts stays lazily imported out of the initial workspace chunk', () => {
  const esgAuthSrc = fs.readFileSync(path.join(ROOT, 'src/lib/esgAuth.js'), 'utf8');
  assert.ok(
    !esgAuthSrc.includes("from 'oidc-client-ts'"),
    'esgAuth.js must dynamically import oidc-client-ts only when SSO is configured'
  );
});

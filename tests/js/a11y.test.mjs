import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve('.');

// -------------------------------------------------------------
// 1. Modal Focus Trap & Accessible Dialog Pattern (WCAG 2.1 AA)
// -------------------------------------------------------------
test('Dialog: the browser keeps focus inside, Escape closes, the name is its heading', () => {
  const code = fs.readFileSync(path.join(ROOT, 'src/components/ui/Dialog.jsx'), 'utf-8');
  assert.match(code, /showModal\(\)/);
  assert.match(code, /onCancel=/);
  assert.match(code, /aria-labelledby=\{id\}/);
  assert.match(code, /aria-label=\{t\('a11y\.closeDrawer'\)\}/);
});

// -------------------------------------------------------------
// 4. Keyboard Navigation: Visible Focus Rings (WCAG 2.4.7)
// -------------------------------------------------------------
test('Keyboard Focus: global stylesheet defines crisp :focus-visible indicators', () => {
  const cssPath = path.join(ROOT, 'src/index.css');
  const cssCode = fs.readFileSync(cssPath, 'utf-8');

  assert.ok(cssCode.includes(':focus-visible'), 'Stylesheet must define :focus-visible rules');
  assert.ok(cssCode.includes('outline: 2px solid'), 'Must provide at least 2px solid visible outline');
  assert.ok(cssCode.includes('outline-offset: 2px'), 'Must provide outline-offset for visual separation');
});

// -------------------------------------------------------------
// 6. Production Console Hygiene
// -------------------------------------------------------------
test('Console Hygiene: zero un-guarded console.log statements in src/', () => {
  const checkDir = (dir) => {
    const files = fs.readdirSync(dir);
    for (const f of files) {
      const full = path.join(dir, f);
      const stat = fs.statSync(full);
      if (stat.isDirectory()) {
        checkDir(full);
      } else if (f.endsWith('.jsx') || f.endsWith('.js')) {
        const content = fs.readFileSync(full, 'utf-8');
        const lines = content.split('\n');
        for (let i = 0; i < lines.length; i++) {
          const line = lines[i];
          if (line.includes('console.log(')) {
            assert.fail(`Found un-guarded console.log in ${full}:${i + 1}`);
          }
        }
      }
    }
  };

  checkDir(path.join(ROOT, 'src'));
});


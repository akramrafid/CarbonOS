import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve('.');

// -------------------------------------------------------------
// 1. ErrorBoundary Contract
// -------------------------------------------------------------
test('ErrorBoundary: implements error catching, stack masking in prod, and recovery in both languages', () => {
  const filePath = path.join(ROOT, 'src/components/ErrorBoundary.jsx');
  const code = fs.readFileSync(filePath, 'utf-8');

  assert.ok(code.includes('getDerivedStateFromError'), 'Must implement getDerivedStateFromError');
  assert.ok(code.includes('componentDidCatch'), 'Must implement componentDidCatch');
  assert.ok(code.includes('handleReset'), 'Must provide a reset / try again mechanism');
  assert.ok(code.includes('handleCopyDetails') || code.includes('Diagnostics'), 'Must provide diagnostic export/copy');
  assert.ok(code.includes('import.meta.env?.PROD') || code.includes('isProd'), 'Must sanitize error messages in production');
  assert.ok(code.includes('role="alert"'), 'Must have role="alert" for screen readers');
  assert.doesNotMatch(code, /isLight/, 'colours come from tokens, not from a second set of classes');
});

// -------------------------------------------------------------
// 2. 404 & 403 Routing and Component Contracts
// -------------------------------------------------------------
test('Routing: Next.js App Router registers 404 NotFound, 403 Forbidden, 401 Unauthorized, and OfflineBanner', () => {
  const notFoundRoute = fs.readFileSync(path.join(ROOT, 'src/app/not-found.jsx'), 'utf-8');
  const forbiddenRoute = fs.readFileSync(path.join(ROOT, 'src/app/(marketing)/forbidden/page.jsx'), 'utf-8');
  const unauthorizedRoute = fs.readFileSync(path.join(ROOT, 'src/app/(marketing)/unauthorized/page.jsx'), 'utf-8');
  const providersCode = fs.readFileSync(path.join(ROOT, 'src/components/Providers.jsx'), 'utf-8');

  assert.ok(notFoundRoute.includes('NotFound'), 'Must have global Next.js not-found.jsx rendering NotFound');
  assert.ok(forbiddenRoute.includes('Forbidden'), 'Must have /forbidden App Router page');
  assert.ok(unauthorizedRoute.includes('Forbidden'), 'Must have /unauthorized App Router page');
  assert.ok(providersCode.includes('<OfflineBanner />'), 'Must include global OfflineBanner in Providers');
});

// -------------------------------------------------------------
// 4. Offline State Detection
// -------------------------------------------------------------
test('OfflineBanner: monitors navigator.onLine and window online/offline events', () => {
  const bannerPath = path.join(ROOT, 'src/components/OfflineBanner.jsx');
  const code = fs.readFileSync(bannerPath, 'utf-8');

  assert.ok(code.includes("navigator.onLine"), 'Must check navigator.onLine');
  assert.ok(code.includes("window.addEventListener('online'"), 'Must listen for online event');
  assert.ok(code.includes("window.addEventListener('offline'"), 'Must listen for offline event');
  assert.ok(code.includes('role="status"'), 'Must have role="status"');
  assert.doesNotMatch(code, /remain functional|synchroni/i, 'must not promise features it cannot know about');
});

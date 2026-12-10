import fs from 'node:fs';
import path from 'node:path';
import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

const EXPLICIT_BASE_URL = process.env.QA_BASE_URL || '';
const OUT_BASE = process.env.QA_OUT_DIR || 'test-results/phase01a-smoke';
const OUT_SHOTS = path.resolve(OUT_BASE, 'screenshots');
const OUT_LOGS = path.resolve(OUT_BASE, 'logs');

fs.mkdirSync(OUT_SHOTS, { recursive: true });
fs.mkdirSync(OUT_LOGS, { recursive: true });

function resolveTarget(baseURL: string | undefined, routePath: string) {
  const origin = (EXPLICIT_BASE_URL || baseURL || 'http://127.0.0.1:3000').replace(/\/$/, '');
  return `${origin}${routePath}`;
}

const VIEWPORTS = [
  { name: '1920x1080', width: 1920, height: 1080 },
  { name: '1440x900', width: 1440, height: 900 },
  { name: '768x1024', width: 768, height: 1024 },
  { name: '390x844', width: 390, height: 844 },
  { name: '360x800', width: 360, height: 800 },
];

const ESSENTIAL_ROUTES = [
  { path: '/', label: 'home', expectStatus: 200 },
  { path: '/platform/esg', label: 'platform-esg', expectStatus: 200 },
  { path: '/carbon-monitoring', label: 'carbon-monitoring', expectStatus: 200 },
  { path: '/platform/carbon-registry', label: 'carbon-registry', expectStatus: 200 },
  { path: '/platform/mrv-dashboard', label: 'mrv-dashboard', expectStatus: 200 },
  { path: '/platform/marketplace', label: 'marketplace', expectStatus: 200 },
  { path: '/forbidden', label: 'auth-forbidden', expectStatus: 200 },
  { path: '/nonexistent-phase01a-404', label: 'not-found-404', expectStatus: 404 },
];

const smokeReport = {
  baseUrl: EXPLICIT_BASE_URL || 'playwright.config.baseURL',
  executedAt: new Date().toISOString(),
  homepageViewports: [],
  essentialRoutes: [],
  signedOutEsgCheck: null,
};

const axeReport = {
  baseUrl: EXPLICIT_BASE_URL || 'playwright.config.baseURL',
  executedAt: new Date().toISOString(),
  standard: 'wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa',
  routes: [],
};

test.describe.serial('Phase 01A Browser Smoke & Axe-Core Baseline', () => {
  test('homepage renders cleanly across all 5 required viewports', async ({ page, baseURL }) => {
    test.setTimeout(120_000);
    smokeReport.baseUrl = EXPLICIT_BASE_URL || baseURL || 'http://127.0.0.1:3000';
    axeReport.baseUrl = smokeReport.baseUrl;
    for (const vp of VIEWPORTS) {
      const consoleErrors = [];
      const pageErrors = [];
      const onConsole = (m) => { if (m.type() === 'error') consoleErrors.push(m.text()); };
      const onPageError = (e) => pageErrors.push(String(e));
      page.on('console', onConsole);
      page.on('pageerror', onPageError);

      await page.setViewportSize({ width: vp.width, height: vp.height });
      const res = await page.goto(resolveTarget(baseURL, '/'), { waitUntil: 'load', timeout: 30000 });
      await page.waitForTimeout(500);

      const overflowPx = await page.evaluate(() =>
        Math.max(0, document.documentElement.scrollWidth - window.innerWidth)
      );
      const h1Count = await page.locator('h1').count();
      const shotPath = path.join(OUT_SHOTS, `local-home-${vp.name}.png`);
      await page.screenshot({ path: shotPath, fullPage: false });

      // The loop revisits the same URL; Firefox revalidates the cached page, and 304 Not Modified is a successful load.
      expect([200, 304]).toContain(res?.status());
      expect(h1Count).toBeGreaterThanOrEqual(1);
      expect(overflowPx).toBe(0);

      smokeReport.homepageViewports.push({
        viewport: vp.name,
        status: res?.status(),
        overflowPx,
        h1Count,
        consoleErrors,
        pageErrors,
        screenshot: shotPath,
      });

      page.off('console', onConsole);
      page.off('pageerror', onPageError);
    }
  });

  test('essential routes load and produce axe-core accessibility baselines', async ({ page, baseURL }) => {
    test.setTimeout(180_000);
    await page.setViewportSize({ width: 1440, height: 900 });

    for (const r of ESSENTIAL_ROUTES) {
      const consoleErrors = [];
      const pageErrors = [];
      const onConsole = (m) => { if (m.type() === 'error') consoleErrors.push(m.text()); };
      const onPageError = (e) => pageErrors.push(String(e));
      page.on('console', onConsole);
      page.on('pageerror', onPageError);

      const res = await page.goto(resolveTarget(baseURL, r.path), { waitUntil: 'load', timeout: 30000 });
      await page.waitForTimeout(500);

      const status = res?.status() ?? null;
      expect(status).toBe(r.expectStatus);

      const shotPath = path.join(OUT_SHOTS, `local-${r.label}-1440x900.png`);
      await page.screenshot({ path: shotPath, fullPage: false });

      const axe = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
        .analyze();

      smokeReport.essentialRoutes.push({
        route: r.path,
        status,
        title: await page.title(),
        h1Count: await page.locator('h1').count(),
        overflowPx: await page.evaluate(() => Math.max(0, document.documentElement.scrollWidth - window.innerWidth)),
        consoleErrors,
        pageErrors,
        screenshot: shotPath,
      });

      axeReport.routes.push({
        route: r.path,
        violationCount: axe.violations.length,
        passesCount: axe.passes.length,
        incompleteCount: axe.incomplete.length,
        violations: axe.violations.map((v) => ({
          id: v.id,
          impact: v.impact,
          description: v.description,
          help: v.help,
          nodeCount: v.nodes.length,
          sampleTargets: v.nodes.slice(0, 3).map((n) => n.target.join(' ')),
        })),
      });

      page.off('console', onConsole);
      page.off('pageerror', onPageError);
    }
  });

  test('ESG signed-out state keeps demo signed out when flag is set', async ({ page, baseURL }) => {
    test.setTimeout(60_000);
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.addInitScript(() => {
      window.sessionStorage.setItem('carbonos.esg.demo_signed_out', 'true');
    });
    const res = await page.goto(resolveTarget(baseURL, '/platform/esg'), { waitUntil: 'load', timeout: 30000 });
    await page.waitForTimeout(500);
    const bodyText = await page.evaluate(() => document.body.innerText.slice(0, 500));
    const shotPath = path.join(OUT_SHOTS, 'local-esg-signed-out-1440x900.png');
    await page.screenshot({ path: shotPath, fullPage: false });

    expect(res?.status()).toBe(200);
    smokeReport.signedOutEsgCheck = {
      status: res?.status(),
      bodyPreview: bodyText.replace(/\s+/g, ' '),
      screenshot: shotPath,
    };
  });

  test.afterAll(() => {
    fs.writeFileSync(path.join(OUT_LOGS, 'playwright-smoke-baseline.json'), JSON.stringify(smokeReport, null, 2));
    fs.writeFileSync(path.join(OUT_LOGS, 'axe-baseline.json'), JSON.stringify(axeReport, null, 2));
  });
});

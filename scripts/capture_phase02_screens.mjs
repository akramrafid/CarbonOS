#!/usr/bin/env node
/**
 * Phase 02 screenshot capture for the public marketing experience.
 * Captures each route at the seven required viewports in both themes and
 * records horizontal overflow, H1 count and console errors per capture.
 *
 *   QA_BASE_URL=http://127.0.0.1:3105 QA_LABEL=before node scripts/capture_phase02_screens.mjs
 *
 * Optional: QA_ROUTES=/,/pilot   QA_FULLPAGE=1   QA_THEMES=dark,light   QA_VIEWPORTS=1440x900,390x844   QA_LANG=bn
 */
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from '@playwright/test';
import { applyLanguage, waitForRouteContent } from './qa_page_ready.mjs';

const BASE_URL = (process.env.QA_BASE_URL || 'http://127.0.0.1:3105').replace(/\/$/, '');
const LABEL = process.env.QA_LABEL || 'capture';
const OUT_DIR = path.resolve(process.env.QA_OUT_DIR || 'docs/carbonos-v3/phase-02', 'screenshots', LABEL);
const ROUTES = (process.env.QA_ROUTES || '/').split(',').map((r) => r.trim()).filter(Boolean);
const THEMES = (process.env.QA_THEMES || 'dark,light').split(',').map((t) => t.trim()).filter(Boolean);
const FULL_PAGE = process.env.QA_FULLPAGE === '1';
const LANGUAGE = process.env.QA_LANG || 'en';

const ALL_VIEWPORTS = [
  { name: '1920x1080', width: 1920, height: 1080 },
  { name: '1440x900', width: 1440, height: 900 },
  { name: '1280x800', width: 1280, height: 800 },
  { name: '1024x768', width: 1024, height: 768 },
  { name: '768x1024', width: 768, height: 1024 },
  { name: '390x844', width: 390, height: 844, mobile: true },
  { name: '360x800', width: 360, height: 800, mobile: true },
];
const VIEWPORT_FILTER = process.env.QA_VIEWPORTS ? new Set(process.env.QA_VIEWPORTS.split(',')) : null;
const VIEWPORTS = VIEWPORT_FILTER ? ALL_VIEWPORTS.filter((vp) => VIEWPORT_FILTER.has(vp.name)) : ALL_VIEWPORTS;

function slug(route) {
  return route === '/' ? 'home' : route.replace(/^\//, '').replace(/[^a-z0-9]+/gi, '-');
}

async function captureRoute(page, route, vp, theme) {
  const consoleErrors = [];
  const onConsole = (msg) => { if (msg.type() === 'error') consoleErrors.push(msg.text()); };
  page.on('console', onConsole);
  const response = await page.goto(`${BASE_URL}${route}`, { waitUntil: 'load', timeout: 45_000 });
  const ready = await waitForRouteContent(page, route);
  await page.waitForTimeout(1200);
  const language = await applyLanguage(page, LANGUAGE);
  if (language === 'bn') await page.waitForTimeout(400);
  const metrics = await page.evaluate(() => ({
    overflowPx: Math.max(0, document.documentElement.scrollWidth - window.innerWidth),
    h1Count: document.querySelectorAll('h1').length,
    h1Text: document.querySelector('h1')?.textContent?.trim().slice(0, 120) ?? null,
    documentHeight: document.documentElement.scrollHeight,
  }));
  const file = path.join(OUT_DIR, `${slug(route)}-${vp.name}-${theme}${LANGUAGE === 'en' ? '' : `-${LANGUAGE}`}.png`);
  await page.screenshot({ path: file, fullPage: FULL_PAGE });
  page.off('console', onConsole);
  return {
    route,
    viewport: vp.name,
    theme,
    language,
    ready,
    status: response?.status() ?? null,
    ...metrics,
    consoleErrors,
    screenshot: path.relative(process.cwd(), file).replace(/\\/g, '/'),
  };
}

async function capture() {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROMIUM_EXEC_PATH || undefined });
  // Provenance: which commit was built (QA_COMMIT, set by the workflow) and which browser captured it.
  const manifest = {
    baseUrl: BASE_URL, label: LABEL, commit: process.env.QA_COMMIT || null, browser: `chromium ${browser.version()}`,
    language: LANGUAGE, themes: THEMES, viewports: VIEWPORTS.map((vp) => vp.name),
    executedAt: new Date().toISOString(), fullPage: FULL_PAGE, captures: [],
  };
  try {
    for (const theme of THEMES) {
      for (const vp of VIEWPORTS) {
        const context = await browser.newContext({
          viewport: { width: vp.width, height: vp.height },
          deviceScaleFactor: 1,
          isMobile: Boolean(vp.mobile),
          hasTouch: Boolean(vp.mobile),
          colorScheme: theme === 'dark' ? 'dark' : 'light',
        });
        await context.addInitScript((value) => window.localStorage.setItem('carbonos-theme', value), theme);
        const page = await context.newPage();
        for (const route of ROUTES) {
          manifest.captures.push(await captureRoute(page, route, vp, theme));
        }
        await context.close();
      }
    }
  } finally {
    await browser.close();
  }
  fs.writeFileSync(path.join(OUT_DIR, 'manifest.json'), JSON.stringify(manifest, null, 2));
  const overflow = manifest.captures.filter((c) => c.overflowPx > 0);
  console.log(`Saved ${manifest.captures.length} captures to ${OUT_DIR}; overflow captures: ${overflow.length}`);
  for (const c of overflow) console.log(`  overflow ${c.route} ${c.viewport} ${c.theme}: ${c.overflowPx}px`);
}

capture().catch((error) => {
  console.error(error);
  process.exit(1);
});

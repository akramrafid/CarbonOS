#!/usr/bin/env node
/**
 * Captures the homepage product-tour screenshots from a running CarbonOS build (demo mode) and encodes them as
 * AVIF and WebP at 640 and 1280 px wide into public/marketing/tour/. Writes a provenance manifest.
 *
 *   QA_BASE_URL=http://127.0.0.1:3001 node scripts/capture_product_tour.mjs   (E2E stack: next dev + ESG API on :8100)
 *
 * shortcut: uses `sharp`, present only as Next.js's own dependency (not declared in package.json); declare it as a
 * devDependency if this script ever runs in CI.
 */
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { chromium } from '@playwright/test';
import { TOUR_SHOTS, TOUR_IMAGE_WIDTHS } from '../src/content/marketing/tourShots.js';

const require = createRequire(import.meta.url);
const sharp = require('sharp');

const BASE_URL = (process.env.QA_BASE_URL || 'http://127.0.0.1:3001').replace(/\/$/, '');
const OUT_DIR = path.resolve('public/marketing/tour');
const MANIFEST = path.resolve('docs/carbonos-v3/phase-02/logs/tour-capture-manifest.json');
const THEMES = ['light', 'dark'];
const VIEWPORT = { width: 1440, height: 900 };

async function runSteps(page, steps) {
  for (const step of steps) {
    const tab = page.locator('[role="tab"]').filter({ hasText: step.tab }).first();
    if ((await tab.count()) === 0) throw new Error(`Tab matching ${step.tab} not found`);
    await tab.click();
    await page.waitForTimeout(1500);
  }
}

async function encode(png, id, theme) {
  const files = [];
  for (const width of TOUR_IMAGE_WIDTHS) {
    const resized = sharp(png).resize({ width });
    for (const [format, options] of [['avif', { quality: 55, effort: 6 }], ['webp', { quality: 80 }]]) {
      const file = path.join(OUT_DIR, `${id}-${theme}-${width}.${format}`);
      await resized.clone().toFormat(format, options).toFile(file);
      files.push({ path: path.relative(process.cwd(), file).replace(/\\/g, '/'), width, bytes: fs.statSync(file).size });
    }
  }
  return files;
}

async function capture() {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const manifest = {
    capturedAt: new Date().toISOString(),
    commit: execFileSync('git', ['rev-parse', 'HEAD']).toString().trim(),
    // Dashboard routes are not modified in Phase 02; a dirty tree here means only marketing files differ.
    workingTreeDirty: execFileSync('git', ['status', '--porcelain']).toString().trim().length > 0,
    baseUrl: BASE_URL,
    viewport: VIEWPORT,
    note: 'Screenshots of CarbonOS routes in demo mode; values shown are demonstration fixtures, not customer data.',
    shots: [],
  };
  const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROMIUM_EXEC_PATH || undefined });
  try {
    for (const theme of THEMES) {
      const context = await browser.newContext({ viewport: VIEWPORT, deviceScaleFactor: 1, colorScheme: theme, reducedMotion: 'reduce' });
      await context.addInitScript((value) => window.localStorage.setItem('carbonos-theme', value), theme);
      const page = await context.newPage();
      for (const [id, shot] of Object.entries(TOUR_SHOTS)) {
        await page.goto(`${BASE_URL}${shot.route}`, { waitUntil: 'domcontentloaded', timeout: 180_000 });
        await page.waitForTimeout(8000);
        // Dev-server chrome is not product UI: hide the Next.js dev indicator and clear the dev-only heading focus.
        await page.addStyleTag({ content: 'nextjs-portal { display: none !important; }' });
        await runSteps(page, shot.steps);
        await page.evaluate(() => document.activeElement instanceof HTMLElement && document.activeElement.blur());
        await page.mouse.move(0, 0);
        await page.waitForTimeout(400);
        const png = await page.screenshot({ fullPage: false });
        manifest.shots.push({ id, theme, route: shot.route, steps: shot.steps.map((s) => String(s.tab)), files: await encode(png, id, theme) });
        console.log(`captured ${id} (${theme})`);
      }
      await context.close();
    }
  } finally {
    await browser.close();
  }
  fs.mkdirSync(path.dirname(MANIFEST), { recursive: true });
  fs.writeFileSync(MANIFEST, JSON.stringify(manifest, null, 2));
  console.log(`Saved ${manifest.shots.length} shots; manifest ${MANIFEST}`);
}

capture().catch((error) => {
  console.error(error);
  process.exit(1);
});

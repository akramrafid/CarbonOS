#!/usr/bin/env node
/**
 * Takes the product pictures of the homepage from a running CarbonOS (tests/e2e/serve.sh) and saves them as AVIF and WebP
 * in public/marketing/tour/, with a manifest of where each came from.
 *
 *   QA_BASE_URL=http://127.0.0.1:3100 node scripts/capture_product_tour.mjs
 *
 * shortcut: uses `sharp`, which Next.js brings along; declare it as a devDependency if this ever runs in CI.
 */
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { chromium } from '@playwright/test';
import { TOUR_SHOTS, TOUR_SIZE } from '../src/content/marketing/tourShots.js';

const sharp = createRequire(import.meta.url)('sharp');
const BASE_URL = (process.env.QA_BASE_URL || 'http://127.0.0.1:3100').replace(/\/$/, '');
const OUT_DIR = path.resolve('public/marketing/tour');
const MANIFEST = path.resolve('docs/carbonos-v4/p03/evidence/tour-capture-manifest.json');

async function encode(png, name, widths) {
  const files = [];
  for (const width of widths) {
    for (const [format, options] of [['avif', { quality: 55, effort: 6 }], ['webp', { quality: 80 }]]) {
      const file = path.join(OUT_DIR, `${name}-${width}.${format}`);
      await sharp(png).resize({ width }).toFormat(format, options).toFile(file);
      files.push({ path: path.relative(process.cwd(), file).replace(/\\/g, '/'), width, bytes: fs.statSync(file).size });
    }
  }
  return files;
}

fs.rmSync(OUT_DIR, { recursive: true, force: true });
fs.mkdirSync(OUT_DIR, { recursive: true });
const manifest = {
  capturedAt: new Date().toISOString(),
  commit: execFileSync('git', ['rev-parse', 'HEAD']).toString().trim(),
  workingTreeDirty: execFileSync('git', ['status', '--porcelain']).toString().trim().length > 0,
  note: 'Pages of CarbonOS with the fictional company Shapla Textiles; the values are demonstration data, not customer data.',
  shots: [],
};
const browser = await chromium.launch();
try {
  await Promise.all(Object.entries(TOUR_SIZE).flatMap(([view, { width, height, widths }]) => ['light-en', 'dark-en', 'light-bn', 'dark-bn'].map(async (variant) => {
    const [theme, lang] = variant.split('-');
    const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: view === 'phone' ? 2 : 1, colorScheme: theme, reducedMotion: 'reduce' });
    await context.addInitScript((value) => window.localStorage.setItem('carbonos-theme', value), theme);
    await context.addCookies([{ name: 'carbonos-lang', value: lang, url: BASE_URL }]);
    const page = await context.newPage();
    for (const [id, { route, wait }] of Object.entries(TOUR_SHOTS)) {
      await page.goto(`${BASE_URL}${route}`);
      await page.locator(wait).first().waitFor({ timeout: 60_000 });
      await page.waitForTimeout(1500); // map tiles and pictures of the bill
      await page.evaluate(() => document.activeElement?.blur());
      await page.mouse.move(0, 0);
      manifest.shots.push({ id, lang, view, theme, route, files: await encode(await page.screenshot(), `${id}-${lang}-${view}-${theme}`, widths) });
    }
    await context.close();
  })));
} finally {
  await browser.close();
}
fs.mkdirSync(path.dirname(MANIFEST), { recursive: true });
fs.writeFileSync(MANIFEST, `${JSON.stringify(manifest, null, 2)}\n`);
console.log(`${manifest.shots.length} pictures; ${MANIFEST}`);

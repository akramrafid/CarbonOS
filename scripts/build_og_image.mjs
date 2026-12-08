#!/usr/bin/env node
/**
 * Renders the 1200×630 social sharing image (public/og/carbonos-og.png) from the same Natural Earth globe geometry
 * as the homepage hero. Colours are the Obsidian Forest tokens from src/styles/tokens.css.
 *
 *   node scripts/build_og_image.mjs
 *
 * shortcut: `sharp` comes from Next.js's dependencies (not declared in package.json).
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { chromium } from '@playwright/test';
import {
  GLOBE_VIEWBOX,
  GLOBE_LAND_PATH,
  GLOBE_BANGLADESH_PATH,
  GLOBE_GRATICULE_PATH,
  GLOBE_DHAKA_POINT,
} from '../src/components/marketing/geo/geometry.js';

const require = createRequire(import.meta.url);
const sharp = require('sharp');
const OUT = path.resolve('public/og/carbonos-og.png');

const TOKENS = {
  canvas: '#091612',
  muted: '#0C1B16',
  elevated: '#172F27',
  border: '#4F786A',
  fg: '#EAF3EC',
  fgSecondary: '#C0D3C8',
  accent: '#A4E66E',
  delta: '#56C6AD',
};

const [px, py] = GLOBE_DHAKA_POINT;
const html = `<!doctype html><html><head><style>
  * { margin: 0; box-sizing: border-box; }
  body { width: 1200px; height: 630px; overflow: hidden; background: ${TOKENS.canvas};
    background-image: radial-gradient(700px 420px at 82% 30%, rgba(86,198,173,0.14), transparent 60%);
    font-family: 'Segoe UI', Inter, system-ui, sans-serif; color: ${TOKENS.fg}; position: relative; }
  .copy { position: absolute; left: 72px; top: 92px; width: 600px; }
  .eyebrow { font: 600 15px/1 Consolas, 'JetBrains Mono', monospace; letter-spacing: 0.2em; color: ${TOKENS.accent}; text-transform: uppercase; }
  h1 { margin-top: 30px; font-size: 92px; line-height: 0.96; font-weight: 800; letter-spacing: -0.035em; }
  h1 span { display: block; } h1 span:last-child { color: ${TOKENS.accent}; }
  .pos { margin-top: 30px; font-size: 28px; font-weight: 600; color: ${TOKENS.fg}; }
  .note { position: absolute; left: 72px; bottom: 44px; font: 500 14px/1.4 Consolas, monospace; color: ${TOKENS.fgSecondary}; }
  svg { position: absolute; right: -150px; top: -10px; width: 650px; height: 650px; }
</style></head><body>
  <div class="copy"><p class="eyebrow">CarbonOS</p><h1><span>Measure.</span><span>Verify.</span><span>Transform.</span></h1>
  <p class="pos">The Climate Intelligence Operating System</p></div>
  <p class="note">Illustration from Natural Earth outlines (public domain) · not satellite imagery</p>
  <svg viewBox="${GLOBE_VIEWBOX}">
    <defs><clipPath id="c"><circle cx="500" cy="500" r="480"/></clipPath>
      <radialGradient id="s" cx="34%" cy="28%" r="78%"><stop offset="0" stop-color="${TOKENS.fg}" stop-opacity="0.1"/><stop offset="0.62" stop-color="${TOKENS.canvas}" stop-opacity="0"/><stop offset="1" stop-color="${TOKENS.canvas}" stop-opacity="0.72"/></radialGradient></defs>
    <circle cx="500" cy="500" r="480" fill="${TOKENS.muted}"/>
    <g clip-path="url(#c)"><path d="${GLOBE_GRATICULE_PATH}" fill="none" stroke="${TOKENS.border}" stroke-opacity="0.35"/>
      <path d="${GLOBE_LAND_PATH}" fill="${TOKENS.elevated}" stroke="${TOKENS.border}" stroke-width="1.1"/>
      <path d="${GLOBE_BANGLADESH_PATH}" fill="${TOKENS.accent}"/><circle cx="500" cy="500" r="480" fill="url(#s)"/></g>
    <circle cx="500" cy="500" r="480" fill="none" stroke="${TOKENS.delta}" stroke-opacity="0.55" stroke-width="1.5"/>
    <circle cx="${px}" cy="${py}" r="7" fill="${TOKENS.accent}" stroke="${TOKENS.canvas}" stroke-width="3"/>
    <ellipse cx="500" cy="500" rx="540" ry="120" transform="rotate(22 500 500)" fill="none" stroke="${TOKENS.accent}" stroke-opacity="0.45" stroke-width="1.4"/>
  </svg></body></html>`;

async function build() {
  const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROMIUM_EXEC_PATH || undefined });
  try {
    const page = await browser.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 });
    await page.setContent(html);
    const png = await page.screenshot({ type: 'png' });
    fs.mkdirSync(path.dirname(OUT), { recursive: true });
    await sharp(png).png({ compressionLevel: 9, palette: true, quality: 90 }).toFile(OUT);
    console.log(`wrote ${OUT} (${fs.statSync(OUT).size} bytes)`);
  } finally {
    await browser.close();
  }
}

build().catch((error) => {
  console.error(error);
  process.exit(1);
});

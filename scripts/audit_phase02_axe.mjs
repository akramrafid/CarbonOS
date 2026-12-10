#!/usr/bin/env node
/**
 * Phase 02 axe-core audit (WCAG 2.0/2.1/2.2 A + AA tags) for public routes in both themes.
 *
 *   QA_BASE_URL=http://127.0.0.1:3105 QA_ROUTES=/,/pilot QA_OUT_FILE=logs/axe-after.json node scripts/audit_phase02_axe.mjs
 *
 * Exits non-zero when any critical or serious violation is found.
 */
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { applyLanguage, waitForRouteContent } from './qa_page_ready.mjs';

const BASE_URL = (process.env.QA_BASE_URL || 'http://127.0.0.1:3105').replace(/\/$/, '');
const ROUTES = (process.env.QA_ROUTES || '/').split(',').map((r) => r.trim()).filter(Boolean);
const OUT_FILE = path.resolve(process.env.QA_OUT_DIR || 'docs/carbonos-v3/phase-02', process.env.QA_OUT_FILE || 'logs/axe.json');
const THEMES = ['dark', 'light'];
const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const BLOCKING = new Set(['critical', 'serious']);
const LANGUAGE = process.env.QA_LANG || 'en';

async function auditRoute(browser, route, theme) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, colorScheme: theme });
  await context.addInitScript((value) => window.localStorage.setItem('carbonos-theme', value), theme);
  const page = await context.newPage();
  try {
    const response = await page.goto(`${BASE_URL}${route}`, { waitUntil: 'load', timeout: 45_000 });
    const ready = await waitForRouteContent(page, route);
    await page.waitForTimeout(800);
    const language = await applyLanguage(page, LANGUAGE);
    const result = await new AxeBuilder({ page }).withTags(TAGS).analyze();
    return {
      route,
      theme,
      language,
      ready,
      status: response?.status() ?? null,
      violationCount: result.violations.length,
      passes: result.passes.length,
      incomplete: result.incomplete.length,
      violations: result.violations.map((v) => ({
        id: v.id,
        impact: v.impact,
        help: v.help,
        nodeCount: v.nodes.length,
        sampleTargets: v.nodes.slice(0, 5).map((n) => n.target.join(' ')),
      })),
    };
  } finally {
    await context.close();
  }
}

async function run() {
  const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROMIUM_EXEC_PATH || undefined });
  const report = { baseUrl: BASE_URL, standard: TAGS.join(', '), executedAt: new Date().toISOString(), results: [] };
  try {
    for (const route of ROUTES) {
      for (const theme of THEMES) {
        report.results.push(await auditRoute(browser, route, theme));
      }
    }
  } finally {
    await browser.close();
  }
  fs.mkdirSync(path.dirname(OUT_FILE), { recursive: true });
  fs.writeFileSync(OUT_FILE, JSON.stringify(report, null, 2));
  let blocking = 0;
  for (const r of report.results) {
    const serious = r.violations.filter((v) => BLOCKING.has(v.impact));
    blocking += serious.length;
    const summary = r.violations.map((v) => `${v.id}(${v.impact}×${v.nodeCount})`).join(', ') || 'none';
    console.log(`${String(r.status).padEnd(4)} ${r.theme.padEnd(5)} ${r.route.padEnd(28)} violations: ${summary}`);
  }
  console.log(`Saved ${OUT_FILE}; critical/serious rule hits: ${blocking}`);
  if (blocking > 0) process.exitCode = 1;
}

run().catch((error) => {
  console.error(error);
  process.exit(1);
});

// Pictures of what the workspace shows when it has no ordinary result: loading, failure, no connection, no permission,
// nothing recorded; and of its dialogs. States are made by holding back or refusing requests in the browser. Nothing is
// invented: no figure is added to a page. Needs a running demonstration (scripts/demo/offline.sh or tests/e2e/serve.sh).
//   node scripts/capture_states.mjs <outdir> [base]
import fs from 'node:fs';
import { chromium } from '@playwright/test';
import en from '../src/content/ui/en.js';
import bn from '../src/content/ui/bn.js';

const [OUT, BASE = 'http://127.0.0.1:3100'] = process.argv.slice(2);
fs.mkdirSync(OUT, { recursive: true });
const API = /\/api\/esg\//;
const W = '/platform/esg';
const button = (page, name) => page.getByRole('button', { name, exact: true }).first();
const persona = async (page, name) => { await page.getByRole('tab', { name, exact: true }).click(); await page.waitForTimeout(900); };

/** [name, address, prepare(page, T): before the page opens, act(page, T): afterwards] */
const STATES = [
  ['loading-ledger', `${W}?section=ledger`, (page) => page.route(/\/activities/, () => {})],
  ['error-ledger', `${W}?section=ledger`, (page) => page.route(/\/activities/, (r) => r.fulfill({ status: 500, body: 'Internal Server Error' }))],
  ['error-calculation', W, (page) => page.route(/\/calculations|\/runs/, (r) => r.fulfill({ status: 500, body: 'Internal Server Error' }))],
  ['offline', W, null, async (page) => { await page.route(API, (r) => r.abort('connectionrefused')); await page.reload(); await page.waitForTimeout(1500); }],
  ['permission-team', W, null, async (page, T) => { await persona(page, T.demoBanner.contributor); await page.goto(`${BASE}${W}?section=team`); await page.waitForTimeout(1500); }],
  ['empty-filter', `${W}?section=ledger`, null, async (page) => { await page.locator('main input[type=search]').fill('no such meter'); await page.waitForTimeout(1200); }],
  ['dialog-record', `${W}?section=ledger`, null, async (page, T) => { await button(page, T.ledgerPage.addTitle).click(); }],
  ['dialog-factor', `${W}?section=factors`, null, async (page, T) => { await button(page, T.factors.addTitle).click(); }],
  ['drawer-record', `${W}?section=ledger`, null, async (page) => { await page.locator('table a, table button').first().click(); await page.waitForTimeout(900); }],
  ['atlas-signed-out', '/carbon-monitoring', null, async (page) => { await page.locator('[data-place=sundarbans]').click(); await page.waitForTimeout(1500); }],
];

const VIEWS = [[1440, 'en', 'light'], [390, 'bn', 'dark']];
const browser = await chromium.launch();
const failed = [];
await Promise.all(VIEWS.map(async ([width, lang, theme]) => {
  const T = (lang === 'bn' ? bn : en).workspace;
  for (const [name, address, prepare, act] of STATES) {
    const context = await browser.newContext({ viewport: { width, height: width < 700 ? 844 : 900 }, isMobile: width < 700, hasTouch: width < 700, reducedMotion: 'reduce' });
    await context.addCookies([{ name: 'carbonos-lang', value: lang, url: BASE }]);
    await context.addInitScript((value) => localStorage.setItem('carbonos-theme', value), theme);
    const page = await context.newPage();
    try {
      await prepare?.(page, T);
      await page.goto(BASE + address);
      if (address.startsWith(W)) await page.locator('[data-workspace-section]').waitFor({ timeout: 20_000 });
      await page.waitForTimeout(1200);
      await act?.(page, T);
      await page.waitForTimeout(400);
      await page.screenshot({ path: `${OUT}/state-${name}-${width}-${lang}-${theme}.jpg`, type: 'jpeg', quality: 72 });
    } catch (error) { failed.push(`${name} ${width} ${lang}: ${error.message.split('\n')[0]}`); }
    await context.close();
  }
}));
await browser.close();
console.log(failed.length ? failed.join('\n') : `${STATES.length * VIEWS.length} pictures in ${OUT}`);
process.exit(failed.length ? 1 : 0);

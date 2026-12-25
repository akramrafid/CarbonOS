// How fast Industrial Monitoring answers a person: BASE=http://127.0.0.1:3102 node measure_page.mjs > page.json     (about a minute)
// "slow" is a processor slowed down four times; "phone" has slow 4G as well. Each opening is a new page with an empty cache.
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('@playwright/test');
const base = process.env.BASE || 'http://127.0.0.1:3102';
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_EXEC_PATH || undefined });
const middle = (v) => [...v].sort((a, b) => a - b)[Math.floor(v.length / 2)];
const watch = () => {
  Object.assign(window, { shift: 0, lcp: 0 });
  const see = (type, work) => new PerformanceObserver((l) => l.getEntries().forEach(work)).observe({ type, buffered: true });
  see('layout-shift', (e) => { if (!e.hadRecentInput) window.shift += e.value; });
  see('largest-contentful-paint', (e) => { window.lcp = e.startTime; });
};
const first = await browser.newContext({ baseURL: base });
const page = await first.newPage();
await page.goto('/platform/esg?section=monitoring');
await page.locator('[data-nothing-yet]').waitFor({ timeout: 40000 });
await page.getByRole('tab', { name: 'Contributor', exact: true }).click();
await page.locator('[data-load-simulation]').click();
await page.locator('[data-flow]').waitFor({ timeout: 40000 });
const state = await first.storageState();
const session = await page.evaluate(() => ({ ...sessionStorage }));

async function open(options, { rate = 1, slow4g = false }, view) {
  const context = await browser.newContext({ baseURL: base, storageState: state, ...options });
  await context.addInitScript((s) => Object.entries(s).forEach(([k, v]) => sessionStorage.setItem(k, v)), session);
  const p = await context.newPage();
  await p.addInitScript(watch);
  const cdp = await context.newCDPSession(p);
  await cdp.send('Emulation.setCPUThrottlingRate', { rate });
  if (slow4g) { await cdp.send('Network.enable'); await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 200_000, uploadThroughput: 94_000 }); }
  const start = Date.now();
  await p.goto(`/platform/esg?section=monitoring&view=${view}`);
  await p.locator(view === 'site' ? '[data-flow]' : '[data-meter-figures]').waitFor({ timeout: 90000 });
  const useful = Date.now() - start;
  if (view === 'site') await p.waitForFunction(() => document.querySelectorAll('[data-strip-row] [data-curve]').length === 7, null, { timeout: 90000 });
  const all = Date.now() - start;
  await p.waitForTimeout(500);
  const seen = await p.evaluate(() => ({ fcp: performance.getEntriesByName('first-contentful-paint')[0]?.startTime ?? 0, lcp: window.lcp, shift: window.shift }));
  await context.close();
  return { ...seen, useful, all };
}
const desktop = { viewport: { width: 1440, height: 900 } }, phone = { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 };
const out = {};
for (const [name, options, how, runs] of [['desktop', desktop, {}, 5], ['desktop, slow processor', desktop, { rate: 4 }, 3], ['phone, slow processor and slow 4G', phone, { rate: 4, slow4g: true }, 3]]) {
  for (const view of ['site', 'meter']) {
    const seen = [];
    for (let i = 0; i < runs; i += 1) seen.push(await open(options, how, view));
    const m = (k) => middle(seen.map((s) => s[k]));
    out[`${name}: ${view}`] = { runs, first_content_ms: Math.round(m('fcp')), largest_content_ms: Math.round(m('lcp')), figures_shown_ms: m('useful'), all_curves_ms: view === 'site' ? m('all') : undefined, layout_shift_worst: Number(Math.max(...seen.map((s) => s.shift)).toFixed(3)) };
  }
}
await browser.close();
console.log(JSON.stringify(out, null, 1));

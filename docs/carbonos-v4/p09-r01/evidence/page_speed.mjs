// How fast the views of Industrial Monitoring open on a phone: BASE=http://127.0.0.1:3102 RUNS=9 node page_speed.mjs [view …] > out.json
// The conditions are those of P09 (measure_page.mjs): 390 x 844, processor slowed down four times, 150 ms delay, 200 kB/s down, 94 kB/s up, a new
// context with an empty cache for each opening. One opening after another, because two at once would share the processor.
// Reported are the middle, the 75th percentile and the worst of all openings; none is left out.
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('@playwright/test');
const base = process.env.BASE || 'http://127.0.0.1:3102', RUNS = Number(process.env.RUNS || 9);
const READY = { site: '[data-flow]', meter: '[data-meter-figures]', devices: '[data-monitoring-view="devices"] table', incidents: '[data-monitoring-view="incidents"] [data-incident]', compare: '[data-monitoring-view="compare"] table' };
const views = process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(READY);
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_EXEC_PATH || undefined });
const watch = () => {
  Object.assign(window, { shift: 0, lcp: 0, element: '', blocked: 0 });
  const see = (type, work) => new PerformanceObserver((l) => l.getEntries().forEach(work)).observe({ type, buffered: true });
  see('layout-shift', (e) => { if (!e.hadRecentInput) window.shift += e.value; });
  see('longtask', (e) => { window.blocked += Math.max(0, e.duration - 50); });
  see('largest-contentful-paint', (e) => { window.lcp = e.startTime; window.element = `${e.element?.tagName}: ${(e.element?.textContent || '').trim().slice(0, 60)}`; });
};
const first = await browser.newContext({ baseURL: base });
const page = await first.newPage();
await page.goto('/platform/esg?section=monitoring');
await page.locator('[data-nothing-yet], [data-flow]').first().waitFor({ timeout: 40000 });
await page.getByRole('tab', { name: 'Contributor', exact: true }).click();
await page.locator('[data-load-simulation]').click();
await page.locator('[data-flow]').waitFor({ timeout: 40000 });
await page.goto('/platform/esg?section=monitoring&view=incidents');
await page.locator('[data-check]').click();
await page.locator('[data-incident]').first().waitFor({ timeout: 40000 });
const state = await first.storageState();
const session = await page.evaluate(() => ({ ...sessionStorage }));

async function open(view) {
  const context = await browser.newContext({ baseURL: base, storageState: state, viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 });
  await context.addInitScript((s) => Object.entries(s).forEach(([k, v]) => sessionStorage.setItem(k, v)), session);
  const p = await context.newPage();
  await p.addInitScript(watch);
  const cdp = await context.newCDPSession(p);
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
  await cdp.send('Network.enable');
  await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 200_000, uploadThroughput: 94_000 });
  let bytes = 0;
  cdp.on('Network.loadingFinished', (e) => { bytes += e.encodedDataLength; });
  const start = Date.now();
  await p.goto(`/platform/esg?section=monitoring${view === 'site' ? '' : `&view=${view}`}`);
  await p.locator(READY[view]).first().waitFor({ timeout: 90000 });
  const useful = Date.now() - start;
  await p.waitForTimeout(1500);
  const seen = await p.evaluate(() => ({ fcp: performance.getEntriesByName('first-contentful-paint')[0]?.startTime ?? 0, lcp: window.lcp, element: window.element, shift: window.shift, blocked: window.blocked,
    calls: performance.getEntriesByType('resource').filter((r) => r.initiatorType !== 'link' || r.name.endsWith('.js')).map((r) => [r.name.replace(/^https?:\/\/[^/]+/, '').slice(0, 90), Math.round(r.startTime), Math.round(r.responseEnd), r.encodedBodySize]) }));
  await context.close();
  return { ...seen, useful, bytes };
}
const at = (v, share) => [...v].sort((a, b) => a - b)[Math.min(v.length - 1, Math.ceil(v.length * share) - 1)];
const out = { when: new Date().toISOString(), conditions: '390x844, CPU 4x slower, 150 ms, 200 kB/s down, 94 kB/s up, empty cache', runs_each: RUNS, views: {} };
for (const view of views) {
  const seen = [];
  for (let i = 0; i < RUNS; i += 1) seen.push(await open(view));
  const three = (k) => { const v = seen.map((s) => s[k]); return { median: Math.round(at(v, 0.5)), p75: Math.round(at(v, 0.75)), worst: Math.round(Math.max(...v)) }; };
  out.views[view] = { largest_content_ms: three('lcp'), first_content_ms: three('fcp'), figures_shown_ms: three('useful'), blocked_ms: three('blocked'), transferred_kB: Math.round(at(seen.map((s) => s.bytes), 0.5) / 1000),
    layout_shift_worst: Number(Math.max(...seen.map((s) => s.shift)).toFixed(3)), largest_element: [...new Set(seen.map((s) => s.element))], all_lcp: seen.map((s) => Math.round(s.lcp)) };
  if (process.env.CALLS) out.views[view].calls = seen[0].calls;
}
await browser.close();
console.log(JSON.stringify(out, null, 1));

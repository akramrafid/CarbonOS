// How fast the Compliance Command Center answers a person: BASE=http://127.0.0.1:3100 node measure_page.mjs > page.json
// "slow" is a processor slowed down four times. The phone has slow 4G as well and nothing stored.
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('@playwright/test');
const base = process.env.BASE || 'http://127.0.0.1:3100';
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_EXEC_PATH || undefined });
const median = (v) => [...v].sort((a, b) => a - b)[Math.floor(v.length / 2)];
const show = (v) => ({ n: v.length, median_ms: Math.round(median(v)), max_ms: Math.round(Math.max(...v)) });
const out = {};
const steps = [['Readiness', 'Requirements', 'requirements', '[data-requirement]'], ['Readiness', 'Missing information', 'worklist', '[data-requirement]'], ['Suppliers', 'Supplier network', 'network', '[data-link]'],
  ['Products', 'CBAM data', 'cbam', '[data-cbam]'], ['Packages and sources', 'Sources', 'sources', '[data-source]'], ['Readiness', 'Overview', 'overview', '[data-framework]']];
for (const [name, rate] of [['laptop', 1], ['slow', 4]]) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, baseURL: base });
  const page = await context.newPage();
  const cdp = await context.newCDPSession(page);
  await cdp.send('Emulation.setCPUThrottlingRate', { rate });
  await page.goto('/platform/esg?section=compliance');
  await page.locator('[data-framework]').first().waitFor({ timeout: 60000 });
  const hub = page.locator('[data-workspace-section="compliance"]');
  const first = [], again = [];
  for (const times of [first, again, again]) for (const [group, view, id, ready] of steps) {
    const tab = hub.getByRole('tab', { name: group, exact: true });
    if (await tab.getAttribute('aria-selected') !== 'true') await tab.click();
    const start = Date.now();
    await hub.getByRole('tab', { name: view, exact: true }).click();
    await page.locator(`[data-compliance-view="${id}"] ${ready}`).first().waitFor();
    times.push(Date.now() - start);
  }
  await cdp.send('HeapProfiler.collectGarbage');
  out[name] = { view_the_first_time: show(first), view_again: show(again), memory_of_the_page_mb: Math.round((await page.evaluate(() => performance.memory?.usedJSHeapSize ?? 0)) / 1e6) };
  await context.close();
}
for (const [name, section, ready] of [['compliance', 'compliance', '[data-framework]'], ['ledger', 'ledger', '[data-workspace-section] table tbody tr']]) {
  const times = [], shift = [], largest = [];
  for (let i = 0; i < 5; i += 1) {
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, baseURL: base });
    const page = await context.newPage();
    await page.addInitScript(() => {
      window.shift = 0; window.lcp = 0;
      new PerformanceObserver((l) => l.getEntries().forEach((e) => { if (!e.hadRecentInput) window.shift += e.value; })).observe({ type: 'layout-shift', buffered: true });
      new PerformanceObserver((l) => l.getEntries().forEach((e) => { window.lcp = e.startTime; })).observe({ type: 'largest-contentful-paint', buffered: true });
    });
    const cdp = await context.newCDPSession(page);
    await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
    await cdp.send('Network.enable');
    await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 1638.4 * 125, uploadThroughput: 750 * 125 });
    const start = Date.now();
    await page.goto(`/platform/esg?section=${section}`, { waitUntil: 'commit' });
    await page.locator(ready).first().waitFor({ state: 'attached', timeout: 60000 });
    times.push(Date.now() - start);
    await page.waitForTimeout(500);
    shift.push(await page.evaluate(() => window.shift)); largest.push(await page.evaluate(() => window.lcp));
    await context.close();
  }
  out[`slow_phone_${name}`] = { until_the_data_are_shown: show(times), largest_contentful_paint: show(largest), largest_layout_shift: Number(Math.max(...shift).toFixed(4)) };
}
await browser.close();
console.log(JSON.stringify(out, null, 1));

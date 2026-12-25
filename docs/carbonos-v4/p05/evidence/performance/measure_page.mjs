// How fast the page answers a person: BASE=http://127.0.0.1:3100 node measure_page.mjs > page.json
// Times are taken in the page, from the event to the frame after the change. "slow" is a processor slowed down four times.
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('@playwright/test');
const base = process.env.BASE || 'http://127.0.0.1:3100';
const browser = await chromium.launch();
const median = (v) => [...v].sort((a, b) => a - b)[Math.floor(v.length / 2)];
const show = (v) => ({ n: v.length, median_ms: Math.round(median(v)), max_ms: Math.round(Math.max(...v)) });
const out = {};
for (const [name, rate] of [['laptop', 1], ['slow', 4]]) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, baseURL: base });
  const page = await context.newPage();
  await (await context.newCDPSession(page)).send('Emulation.setCPUThrottlingRate', { rate });
  await page.goto('/platform/esg?section=climate');
  await page.locator('[data-forecast="FORECAST"]').waitFor({ timeout: 60000 });
  const chart = page.locator('[data-time-chart] [role=slider]').first();
  await chart.focus();
  const keys = await chart.evaluate(async (el) => {
    const times = [];
    for (let i = 0; i < 20; i += 1) {
      const start = performance.now();
      el.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowLeft', bubbles: true, cancelable: true }));
      await new Promise((done) => requestAnimationFrame(() => setTimeout(done)));
      times.push(performance.now() - start);
    }
    return times;
  });
  const horizon = page.locator('[data-workspace-section] select').nth(2);
  const change = [];
  for (const months of ['3', '1', '6', '3', '1', '6']) {
    const start = Date.now();
    await horizon.selectOption(months);
    await page.waitForFunction((n) => {
      const shown = document.querySelector('[data-forecast="FORECAST"][aria-busy="false"]');
      return shown && (new URL(location.href).searchParams.get('months') ?? '6') === n;
    }, months, { polling: 'raf' });
    change.push(Date.now() - start);
  }
  out[name] = { arrow_key_in_chart: show(keys), other_horizon_until_shown: show(change) };
  await context.close();
}
// From the address to the figure, on a phone with slow 4G and a slow processor, nothing stored. The ledger for comparison.
for (const [name, section, ready] of [['forecast', 'climate', '[data-forecast="FORECAST"]'], ['ledger', 'ledger', '[data-workspace-section] table tbody tr']]) {
  const times = [];
  for (let i = 0; i < 3; i += 1) {
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, baseURL: base });
    const page = await context.newPage();
    const cdp = await context.newCDPSession(page);
    await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
    await cdp.send('Network.enable');
    await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 1638.4 * 125, uploadThroughput: 750 * 125 });
    const start = Date.now();
    await page.goto(`/platform/esg?section=${section}`, { waitUntil: 'commit' });
    await page.locator(ready).first().waitFor({ timeout: 60000 });
    times.push(Date.now() - start);
    await context.close();
  }
  out[`slow_phone_until_${name}_is_shown`] = show(times);
}
await browser.close();
console.log(JSON.stringify(out, null, 1));

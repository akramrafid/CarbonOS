// How fast the Studio answers a person: BASE=http://127.0.0.1:3100 node measure_page.mjs > page.json
// Times are taken in the page. "slow" is a processor slowed down four times. The phone has slow 4G as well and nothing stored.
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('@playwright/test');
const base = process.env.BASE || 'http://127.0.0.1:3100';
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_EXEC_PATH || undefined });
const median = (v) => [...v].sort((a, b) => a - b)[Math.floor(v.length / 2)];
const show = (v) => ({ n: v.length, median_ms: Math.round(median(v)), max_ms: Math.round(Math.max(...v)) });
const out = {};
const fresh = '[data-plan-fresh="true"]';
for (const [name, rate] of [['laptop', 1], ['slow', 4]]) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, baseURL: base });
  const page = await context.newPage();
  await (await context.newCDPSession(page)).send('Emulation.setCPUThrottlingRate', { rate });
  await page.goto('/platform/esg?section=decarbonization');
  await page.locator(fresh).waitFor({ timeout: 60000 });
  const slider = page.locator('[data-budget-slider]');
  await slider.focus();
  const steps = await slider.evaluate(async (el) => {
    const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
    const times = [];
    for (let i = 0; i < 20; i += 1) {
      const start = performance.now();
      set.call(el, String(Number(el.value) + Number(el.step)));
      el.dispatchEvent(new Event('input', { bubbles: true }));
      await new Promise((done) => requestAnimationFrame(() => setTimeout(done)));
      times.push(performance.now() - start);
    }
    return times;
  });
  const answers = [];
  for (let i = 0; i < 8; i += 1) {
    await page.locator(fresh).waitFor();
    const start = Date.now();
    await slider.press(i % 2 ? 'ArrowLeft' : 'ArrowRight');
    await page.locator('[data-plan-fresh="false"]').waitFor({ timeout: 3000 }).catch(() => {});
    await page.locator(fresh).waitFor();
    answers.push(Date.now() - start);
  }
  const views = [];
  const names = { portfolio: 'Measures', curve: 'Cost curve', years: 'Year by year' };
  for (const view of ['curve', 'years', 'portfolio', 'curve', 'years', 'portfolio']) {
    const start = Date.now();
    await page.getByRole('tab', { name: names[view], exact: true }).click();
    await page.locator(`[data-studio-view="${view}"]`).waitFor();
    views.push(Date.now() - start);
  }
  out[name] = { slider_step_until_painted: show(steps), slider_step_until_full_answer: show(answers), other_view: show(views) };
  await context.close();
}
for (const [name, section, ready] of [['plan', 'decarbonization', fresh], ['ledger', 'ledger', '[data-workspace-section] table tbody tr']]) {
  const times = [], shift = [];
  for (let i = 0; i < 3; i += 1) {
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, baseURL: base });
    const page = await context.newPage();
    await page.addInitScript(() => { window.shift = 0; new PerformanceObserver((l) => l.getEntries().forEach((e) => { if (!e.hadRecentInput) window.shift += e.value; })).observe({ type: 'layout-shift', buffered: true }); });
    const cdp = await context.newCDPSession(page);
    await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
    await cdp.send('Network.enable');
    await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 1638.4 * 125, uploadThroughput: 750 * 125 });
    const start = Date.now();
    await page.goto(`/platform/esg?section=${section}`, { waitUntil: 'commit' });
    await page.locator(ready).first().waitFor({ state: 'attached', timeout: 60000 });
    times.push(Date.now() - start);
    shift.push(await page.evaluate(() => window.shift));
    await context.close();
  }
  out[`slow_phone_until_${name}_is_shown`] = { ...show(times), largest_layout_shift: Number(Math.max(...shift).toFixed(4)) };
}
await browser.close();
console.log(JSON.stringify(out, null, 1));

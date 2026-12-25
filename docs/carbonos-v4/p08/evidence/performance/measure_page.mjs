// How fast the Observatory answers a person: BASE=http://127.0.0.1:3102 node measure_page.mjs > page.json     (about a minute)
// "slow" is a processor slowed down four times. The phone has slow 4G as well and nothing stored. WebGL runs in software here
// (no graphics card in a headless browser), so drawing the map is slower than on a real device.
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('@playwright/test');
const base = process.env.BASE || 'http://127.0.0.1:3102';
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_EXEC_PATH || undefined, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const show = (v) => { const s = [...v].sort((a, b) => a - b); return { n: s.length, median_ms: Math.round(s[Math.floor(s.length / 2)]), max_ms: Math.round(s.at(-1)) }; };
const watch = () => {
  Object.assign(window, { shift: 0, lcp: 0, long: [], slow: [] });
  const see = (type, work, more) => { try { new PerformanceObserver((l) => l.getEntries().forEach(work)).observe({ type, buffered: true, ...more }); } catch { /* not in this browser */ } };
  see('layout-shift', (e) => { if (!e.hadRecentInput) window.shift += e.value; });
  see('largest-contentful-paint', (e) => { window.lcp = e.startTime; });
  see('longtask', (e) => window.long.push(e.duration));
  see('event', (e) => { if (e.interactionId) window.slow.push(e.duration); }, { durationThreshold: 16 });
};
const URL_ = '/platform/esg?section=observatory';
const shown = (page, start) => page.locator(`[data-layer-shown^="${start}"]`).waitFor({ timeout: 90000 });
const memory = async (cdp, page) => { await cdp.send('HeapProfiler.collectGarbage'); return Math.round((await page.evaluate(() => performance.memory?.usedJSHeapSize ?? 0)) / 1e6); };

async function use(name, options, rate) {
  const context = await browser.newContext({ baseURL: base, ...options });
  const page = await context.newPage();
  await page.addInitScript(watch);
  const cdp = await context.newCDPSession(page);
  await cdp.send('Emulation.setCPUThrottlingRate', { rate });
  await page.goto(URL_);
  await shown(page, 'picture');
  await page.waitForTimeout(2500); // the background and the series below
  const opening = await page.evaluate(() => ({ long: window.long.length, longest: Math.round(Math.max(0, ...window.long)) }));
  const result = { memory_after_opening_mb: await memory(cdp, page), long_tasks_while_opening: opening };
  await page.evaluate(() => { window.long.length = 0; window.slow.length = 0; });
  const layer = page.getByLabel('Layer', { exact: true });
  const first = [], again = [];
  for (const times of [first, again, again]) for (const id of ['false_colour', 'ndvi', 'mndwi', 'quality', 'true_colour']) {
    const start = Date.now();
    await layer.selectOption(id);
    await page.locator(`[data-layer-shown*="name=${id}"]`).waitFor();
    times.push(Date.now() - start);
  }
  result.layer_the_first_time = show(first); result.layer_again = show(again);
  const step = page.getByRole('slider', { name: 'Date of the image' });
  const days = [];
  await step.focus();
  for (const key of ['ArrowLeft', 'ArrowLeft', 'ArrowLeft', 'ArrowRight', 'ArrowRight', 'ArrowRight']) {
    const before = await page.locator('[data-layer-shown]').getAttribute('data-layer-shown');
    const start = Date.now();
    await page.keyboard.press(key);
    await page.waitForFunction((b) => document.querySelector('[data-layer-shown]')?.getAttribute('data-layer-shown') !== b, before);
    days.push(Date.now() - start);
  }
  result.another_date = show(days);
  for (const [tab, kind] of [['Two dates', 'compare'], ['What changed', 'change']]) {
    const start = Date.now();
    await page.getByRole('tab', { name: tab, exact: true }).click();
    await shown(page, kind);
    result[`open_${kind}`] = Date.now() - start;
  }
  await page.waitForTimeout(500);
  Object.assign(result, await page.evaluate(() => ({ long_tasks_in_use: { n: window.long.length, longest_ms: Math.round(Math.max(0, ...window.long)) }, slowest_interaction_ms: Math.max(0, ...window.slow), interactions_over_16_ms: window.slow.length })));
  result.memory_at_the_end_mb = await memory(cdp, page);
  await context.close();
  return [name, result];
}

async function phone(name, prepare) {
  const times = [], shift = [], largest = [], bytes = [];
  for (let i = 0; i < 3; i += 1) {
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, baseURL: base });
    const page = await context.newPage();
    await page.addInitScript(watch);
    if (prepare) await page.addInitScript(prepare);
    const cdp = await context.newCDPSession(page);
    await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
    await cdp.send('Network.enable');
    let sum = 0;
    cdp.on('Network.loadingFinished', (e) => { sum += e.encodedDataLength; });
    await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 1638.4 * 125, uploadThroughput: 750 * 125 });
    const start = Date.now();
    await page.goto(URL_, { waitUntil: 'commit' });
    await shown(page, 'picture');
    times.push(Date.now() - start);
    await page.waitForTimeout(500);
    shift.push(await page.evaluate(() => window.shift)); largest.push(await page.evaluate(() => window.lcp)); bytes.push(sum);
    await context.close();
  }
  return [name, { until_the_image_is_shown: show(times), largest_contentful_paint: show(largest), largest_layout_shift: Number(Math.max(...shift).toFixed(4)), downloaded_kb: Math.round(Math.max(...bytes) / 1024) }];
}
const mobile = { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true };
const out = {};
// The first page of a new browser also compiles the drawing programs of the software renderer; it is reported by itself.
for (const work of [() => use('laptop_first_page_of_a_new_browser', { viewport: { width: 1440, height: 1000 } }, 1), () => use('laptop', { viewport: { width: 1440, height: 1000 } }, 1), () => use('slow_laptop', { viewport: { width: 1440, height: 1000 } }, 4), () => use('phone_slow_processor', mobile, 4),
  () => phone('phone_slow_4g'), () => phone('phone_slow_4g_saving_data', () => Object.defineProperty(navigator, 'connection', { value: { saveData: true } }))]) { const [k, v] = await work(); out[k] = v; }
await browser.close();
console.log(JSON.stringify(out, null, 1));

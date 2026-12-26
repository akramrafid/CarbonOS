// Did P10 make the older pages slower (limit P7: 10 %)?  OLD=http://127.0.0.1:3103 NEW=http://127.0.0.1:3102 RUNS=7 node older_pages.mjs > out.json
// Two running builds, main and P10, each with its own demonstration. The builds take turns, so that a busy moment of the machine meets both.
// Same slow phone as in page_speed.mjs. "settled" is the moment of the last change of text on the page, seen after 2 seconds without another.
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('@playwright/test');
const bases = { old: process.env.OLD || 'http://127.0.0.1:3103', new: process.env.NEW || 'http://127.0.0.1:3102' }, RUNS = Number(process.env.RUNS || 7);
const PAGES = process.argv.slice(2).length ? process.argv.slice(2) : ['overview', 'ledger', 'evidence', 'compliance', 'climate', 'decarbonization', 'observatory', 'monitoring'];
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_EXEC_PATH || undefined });
const kept = {};
for (const [which, base] of Object.entries(bases)) {
  const c = await browser.newContext({ baseURL: base });
  const p = await c.newPage();
  await p.goto('/platform/esg?section=ledger');
  await p.getByRole('tab', { name: 'Contributor', exact: true }).click({ timeout: 60000 });
  await p.waitForLoadState('networkidle');
  kept[which] = { state: await c.storageState(), session: await p.evaluate(() => ({ ...sessionStorage })) };
}
async function open(which, section) {
  const c = await browser.newContext({ baseURL: bases[which], storageState: kept[which].state, viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 });
  await c.addInitScript((s) => {
    Object.entries(s).forEach(([k, v]) => sessionStorage.setItem(k, v));
    Object.assign(window, { lcp: 0, last: 0, words: '' });
    new PerformanceObserver((l) => l.getEntries().forEach((e) => { window.lcp = e.startTime; })).observe({ type: 'largest-contentful-paint', buffered: true });
    new MutationObserver(() => { const t = document.body?.innerText || ''; if (t !== window.words) { window.words = t; window.last = performance.now(); } }).observe(document, { subtree: true, childList: true, characterData: true });
  }, kept[which].session);
  const p = await c.newPage();
  const cdp = await c.newCDPSession(p);
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
  await cdp.send('Network.enable');
  await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 200_000, uploadThroughput: 94_000 });
  let bytes = 0;
  cdp.on('Network.loadingFinished', (e) => { bytes += e.encodedDataLength; });
  await p.goto(`/platform/esg?section=${section}`);
  await p.waitForLoadState('networkidle', { timeout: 60000 }).catch(() => {});
  await p.waitForFunction(() => performance.now() - window.last > 2000, null, { timeout: 60000, polling: 200 });
  const seen = await p.evaluate(() => ({ lcp: window.lcp, settled: window.last }));
  await c.close();
  return { ...seen, kB: bytes / 1000 };
}
const middle = (v) => [...v].sort((a, b) => a - b)[Math.floor(v.length / 2)];
const out = { when: new Date().toISOString(), runs_each: RUNS, pages: {} };
for (const section of PAGES) {
  const seen = { old: [], new: [] };
  for (let i = 0; i < RUNS; i += 1) for (const which of i % 2 ? ['new', 'old'] : ['old', 'new']) seen[which].push(await open(which, section));
  out.pages[section] = Object.fromEntries(['lcp', 'settled', 'kB'].map((k) => {
    const [a, b] = ['old', 'new'].map((w) => middle(seen[w].map((s) => s[k])));
    return [k, { main: Math.round(a), p10: Math.round(b), change_pct: Number(((b / a - 1) * 100).toFixed(1)), all_main: seen.old.map((s) => Math.round(s[k])), all_p10: seen.new.map((s) => Math.round(s[k])) }];
  }));
}
await browser.close();
console.log(JSON.stringify(out, null, 1));

// Pictures of the views of Carbon Projects from a running build: BASE=http://127.0.0.1:3102 OUT=screens node screens.mjs
// The two invented projects are loaded once; every picture is of the whole page and nothing in it is retouched.
import { createRequire } from 'node:module';
import { mkdirSync } from 'node:fs';
const { chromium } = createRequire(import.meta.url)('@playwright/test');
const base = process.env.BASE || 'http://127.0.0.1:3102', out = process.env.OUT || 'screens';
const VIEWS = ['projects', 'units', 'checks', 'prices', 'reviews', 'methods'];
const PARTS = ['overview', 'place', 'method', 'case', 'risk', 'evidence', 'monitoring', 'review', 'outside', 'units', 'whatif', 'history'];
const LOOKS = [['en', 'light', 1440], ['bn', 'dark', 1440], ['en', 'dark', 820], ['en', 'dark', 390], ['bn', 'light', 390]];
const TRY = { price: '10', quantity_t: '1000', delivered_pct: '90', cost_each: '2', cost_yearly: '1000', fee_pct: '5', first_cost: '5000', discount_pct: '8', years: '5' };
mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_EXEC_PATH || undefined });
const context = await browser.newContext({ baseURL: base });
const page = await context.newPage();
await page.goto('/platform/esg?section=carbon-projects');
await page.locator('[data-carbon-view="projects"]').waitFor({ timeout: 60000 });
await page.getByRole('tab', { name: 'Contributor', exact: true }).click();
await page.locator('[data-load-example]').click();
await page.locator('[data-project]').first().waitFor({ timeout: 60000 });
const project = await page.locator('[data-project]').last().getAttribute('data-project');
const state = await context.storageState();
const session = await page.evaluate(() => ({ ...sessionStorage }));
await Promise.all(LOOKS.map(async ([language, theme, width]) => {
  const c = await browser.newContext({ baseURL: base, storageState: state, viewport: { width, height: width < 500 ? 844 : 900 }, colorScheme: theme });
  await c.addCookies([{ name: 'carbonos-lang', value: language, url: base }]);
  await c.addInitScript(([s, t]) => { Object.entries(s).forEach(([k, v]) => sessionStorage.setItem(k, v)); localStorage.setItem('carbonos-theme', t); }, [session, theme]);
  const p = await c.newPage();
  const shot = async (name) => {
    await p.waitForLoadState('networkidle').catch(() => {});
    await p.waitForTimeout(500);
    const over = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    if (over > 0) console.log('sideways', name, language, theme, width, over);
    await p.screenshot({ path: `${out}/${name}-${language}-${theme}-${width}.jpg`, type: 'jpeg', quality: 72, fullPage: true });
  };
  for (const view of VIEWS) {
    await p.goto(`/platform/esg?section=carbon-projects${view === 'projects' ? '' : `&view=${view}`}`);
    await p.locator(`[data-carbon-view="${view}"]`).waitFor({ timeout: 60000 });
    await shot(`view-${view}`);
  }
  await p.goto(`/platform/esg?section=carbon-projects&project=${project}`);
  await p.locator('[data-project-open]').waitFor({ timeout: 60000 });
  for (const part of PARTS) {
    if (width >= 1024) await p.locator(`[data-part="${part}"]`).click();
    else await p.locator('[data-carbon] nav select').selectOption(part);
    if (part === 'whatif') {
      for (const [k, v] of Object.entries(TRY)) await p.locator(`[data-form="whatif"] [name="${k}"]`).fill(v);
      await p.locator('[data-form="whatif"] button[type=submit]').click();
      await p.locator('[data-result]').waitFor();
    }
    if (part === 'place') await p.waitForTimeout(2500);
    await shot(`part-${part}`);
  }
}));
await browser.close();
console.log('done');

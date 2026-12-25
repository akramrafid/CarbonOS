// Pictures of the views of Industrial Monitoring from a running build: BASE=http://127.0.0.1:3102 OUT=screens/after node screens.mjs
// The invented factory is loaded and checked once; every picture is of the whole page and nothing in it is retouched.
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('@playwright/test');
const base = process.env.BASE || 'http://127.0.0.1:3102', out = process.env.OUT;
const VIEWS = { site: '[data-flow]', meter: '[data-meter-figures]', devices: '[data-monitoring-view="devices"] table', incidents: '[data-incident]', compare: '[data-monitoring-view="compare"] table' };
const LOOKS = [['en', 'light', 1440], ['en', 'light', 390], ['en', 'dark', 1440], ['bn', 'light', 1440], ['bn', 'light', 390]];
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_EXEC_PATH || undefined });
const context = await browser.newContext({ baseURL: base });
const page = await context.newPage();
await page.goto('/platform/esg?section=monitoring');
await page.locator('[data-nothing-yet], [data-flow]').first().waitFor({ timeout: 40000 });
await page.getByRole('tab', { name: 'Contributor', exact: true }).click();
if (await page.locator('[data-load-simulation]').count()) await page.locator('[data-load-simulation]').click();
await page.locator('[data-flow]').waitFor({ timeout: 40000 });
await page.goto('/platform/esg?section=monitoring&view=incidents');
await page.locator('[data-check]').click();
await page.locator('[data-incident]').first().waitFor({ timeout: 40000 });
const state = await context.storageState();
const session = await page.evaluate(() => ({ ...sessionStorage }));
await Promise.all(LOOKS.map(async ([language, theme, width]) => {
  const c = await browser.newContext({ baseURL: base, storageState: state, viewport: { width, height: width < 500 ? 844 : 900 }, colorScheme: theme });
  await c.addCookies([{ name: 'carbonos-lang', value: language, url: base }]);
  await c.addInitScript(([s, t]) => { Object.entries(s).forEach(([k, v]) => sessionStorage.setItem(k, v)); localStorage.setItem('carbonos-theme', t); }, [session, theme]);
  const p = await c.newPage();
  for (const [view, ready] of Object.entries(VIEWS)) {
    await p.goto(`/platform/esg?section=monitoring${view === 'site' ? '' : `&view=${view}`}`);
    await p.locator(ready).first().waitFor({ timeout: 40000 });
    await p.waitForLoadState('networkidle').catch(() => {});
    await p.screenshot({ path: `${out}/${view}-${language}-${theme}-${width}.png`, fullPage: true });
    if (view === 'incidents' && language === 'en' && theme === 'light') {
      await p.locator('[data-incident] button').first().click();
      await p.locator('[data-incident-why]').waitFor();
      await p.locator('[data-around] [data-curve]').waitFor({ timeout: 20000 }).catch(() => {});
      await p.screenshot({ path: `${out}/incident-${language}-${theme}-${width}.png` });
    }
  }
  await c.close();
}));
await browser.close();

import { test, expect, type Page } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { CAPABILITIES } from '../../src/config/capabilities.js';

// Phase 02 flagship marketing experience: functional, honesty, accessibility and responsive checks.

const FORMULA = '32500.0000 kWh × 0.634000 kgCO2e/kWh × 1 share = 20605.000000 kgCO2e';
const VIEWPORTS = [
  { width: 1920, height: 1080 },
  { width: 1440, height: 900 },
  { width: 1280, height: 800 },
  { width: 1024, height: 768 },
  { width: 768, height: 1024 },
  { width: 390, height: 844 },
  { width: 360, height: 800 },
];
const PUBLIC_PAGES = ['/', '/solutions', '/pilot'];

// The pages are server-rendered; wait until React has hydrated the heading's client component (it attaches
// __reactFiber keys to DOM nodes) so clicks reach their handlers instead of the static HTML.
async function open(page: Page, path: string) {
  const response = await page.goto(path, { waitUntil: 'domcontentloaded', timeout: 60_000 });
  await expect(page.locator('h1').first()).toBeVisible({ timeout: 60_000 });
  await page.waitForFunction(
    () => {
      const h1 = document.querySelector('h1');
      return Boolean(h1 && Object.keys(h1).some((key) => key.startsWith('__reactFiber')));
    },
    undefined,
    { timeout: 60_000 },
  );
  return response;
}

function desktopOnly(testInfo: import('@playwright/test').TestInfo) {
  test.skip(testInfo.project.name !== 'desktop-chromium', 'viewport loops and audits run once, on desktop-chromium');
}

test.describe('Phase 02 homepage', () => {
  test('hero renders the positioning, a single H1 and two working CTAs', async ({ page }) => {
    const response = await open(page, '/');
    expect(response?.status()).toBe(200);
    const h1 = page.locator('h1');
    await expect(h1).toHaveCount(1);
    await expect(h1).toContainText('Measure.');
    await expect(h1).toContainText('Transform.');
    await expect(page.getByText('The Climate Intelligence Operating System').first()).toBeVisible();

    await page.locator('[data-cta="hero-primary"]').click();
    await expect(page).toHaveURL(/#demo$/);
    await expect(page.locator('#demo-title')).toBeInViewport();

    await page.locator('[data-cta="hero-secondary"]').click();
    await expect(page).toHaveURL(/\/pilot$/, { timeout: 60_000 });
    await expect(page.locator('h1')).toContainText('pilot');
  });

  test('bill-to-carbon demo computes the engine line and is keyboard operable', async ({ page }) => {
    await open(page, '/#demo');
    const tabs = page.locator('#demo [role="tab"]');
    await expect(tabs).toHaveCount(9);
    await expect(page.locator('#demo [data-provenance-status]')).toHaveAttribute('data-provenance-status', 'DEMO_FIXTURE');

    await expect(page.locator('[data-demo-digest="ready"]')).toHaveText(/^[0-9a-f]{64}$/);

    await page.locator('#demo-tab-factor').click();
    await expect(page.locator('#demo-panel')).toContainText('DEMO PLACEHOLDER (not a published factor)');
    await expect(page.locator('#demo-panel')).toContainText('placeholder grid factor');

    await page.locator('#demo-tab-calculate').click();
    await expect(page.locator('#demo-panel')).toContainText(FORMULA);
    await expect(page.locator('#demo-panel')).toContainText('20.605');

    await page.locator('#demo-tab-ledger').click();
    await expect(page.locator('#demo-panel tbody tr')).toHaveCount(2);
    await expect(page.locator('#demo-panel')).toContainText('MARKET_FALLBACK_GRID_AVERAGE');

    await page.locator('#demo-tab-ingest').focus();
    await page.keyboard.press('End');
    await expect(page.locator('#demo-tab-report')).toHaveAttribute('aria-selected', 'true');
    await expect(page.locator('#demo-tab-report')).toBeFocused();
    await page.keyboard.press('ArrowRight');
    await expect(page.locator('#demo-tab-ingest')).toHaveAttribute('aria-selected', 'true');

    await page.locator('#demo-tab-evidence').click();
    await expect(page.locator('[data-evidence-box="units"]')).toBeVisible();
    await expect(page.locator('#demo')).toContainText('Nothing in this pipeline is independent verification');
  });

  test('the four applications lead to their workflow, and the map claims no live data', async ({ page }) => {
    await open(page, '/#applications');
    await expect(page.getByRole('img', { name: /Map of Bangladesh/ })).toBeVisible();
    await expect(page.locator('#applications')).toContainText('not customers or measurements');
    await expect(page.locator('[data-application]')).toHaveCount(4);
    await page.locator('[data-application="rmg"]').click();
    await expect(page).toHaveURL(/\/solutions#rmg$/, { timeout: 60_000 });
    await expect(page.locator('#solution-rmg')).toBeInViewport();
  });

  test('product pictures load for each area, in the size for the screen', async ({ page }) => {
    await open(page, '/#product');
    const tabs = page.locator('#product [role="tab"]');
    const count = await tabs.count();
    for (let i = 0; i < count; i += 1) {
      await tabs.nth(i).click();
      const image = page.locator('#tour-panel picture:visible img');
      await expect(image).toHaveCount(1);
      await image.scrollIntoViewIfNeeded();
      await expect.poll(() => image.evaluate((img: HTMLImageElement) => img.complete && img.naturalWidth)).toBeGreaterThan(0);
      const phone = (page.viewportSize()?.width ?? 0) < 640;
      expect(await image.evaluate((img: HTMLImageElement) => img.currentSrc)).toContain(phone ? '-phone-' : '-desktop-');
    }
  });

  test('the capability list is complete and states what is missing', async ({ page }) => {
    await open(page, '/');
    await expect(page.locator('[data-status-group]')).toHaveCount(3);
    await expect(page.locator('[data-status-group] li')).toHaveCount(CAPABILITIES.length);
    await expect(page.locator('[data-status-group="absent"]')).toContainText('Independent assurance');
  });

  test('every internal link on the public pages resolves (no dead CTAs)', async ({ page, request }, testInfo) => {
    desktopOnly(testInfo);
    test.setTimeout(180_000);
    const hrefs = new Set<string>();
    for (const path of PUBLIC_PAGES) {
      await open(page, path);
      const found = await page.locator('a[href^="/"]').evaluateAll((links) => links.map((a) => a.getAttribute('href') || ''));
      found.forEach((href) => hrefs.add(href.split('#')[0] || '/'));
    }
    const failures: string[] = [];
    for (const href of hrefs) {
      const res = await request.get(href, { timeout: 60_000 });
      if (res.status() !== 200) failures.push(`${href} → ${res.status()}`);
    }
    expect(failures, failures.join('\n')).toEqual([]);
  });
});

test.describe('Phase 02 pilot request', () => {
  test('validates, builds a local brief and never claims it was sent', async ({ page }) => {
    await open(page, '/pilot');
    await expect(page.locator('[data-pilot-contact]')).toHaveAttribute('data-pilot-contact', 'unconfigured');

    await page.getByRole('button', { name: 'Prepare pilot brief' }).click();
    await expect(page.locator('form [role="alert"]')).toContainText('Please fix the highlighted fields.');
    await expect(page.locator('#pilot-name')).toHaveAttribute('aria-invalid', 'true');
    await expect(page.locator('#pilot-email')).toHaveAttribute('aria-describedby', 'pilot-email-error');

    const outgoing: string[] = [];
    page.on('request', (req) => {
      if (req.method() !== 'GET') outgoing.push(`${req.method()} ${req.url()}`);
    });
    await page.locator('#pilot-name').fill('E2E Test Person');
    await page.locator('#pilot-email').fill('e2e@example.org');
    await page.locator('#pilot-organisation').fill('E2E Test Mills (fictional)');
    await page.locator('#pilot-goals').fill('Scope 1 and 2 for one site');
    await page.getByRole('button', { name: 'Prepare pilot brief' }).click();

    await expect(page.locator('[data-pilot-result] h2')).toBeFocused();
    await expect(page.locator('#pilot-brief-text')).toHaveValue(/E2E Test Mills \(fictional\)/);
    await expect(page.locator('#pilot-brief-text')).toHaveValue(/has not been sent/);
    await expect(page.locator('[data-pilot-result]')).toContainText('Nothing has been sent');
    await expect(page.locator('[data-pilot-result] a[href^="mailto:"]')).toHaveCount(0);
    expect(outgoing, 'the pilot page must not transmit the form').toEqual([]);

    await page.getByRole('button', { name: 'Edit answers' }).click();
    await expect(page.locator('#pilot-form-title')).toBeFocused();
    await expect(page.locator('#pilot-organisation')).toHaveValue('E2E Test Mills (fictional)');
  });
});

test.describe('Phase 02 accessibility, motion, language and layout', () => {
  test('axe-core: no critical or serious violations on public pages in both themes', async ({ browser }, testInfo) => {
    desktopOnly(testInfo);
    test.setTimeout(240_000);
    const blocking: string[] = [];
    for (const theme of ['dark', 'light'] as const) {
      const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, colorScheme: theme });
      await context.addInitScript((value) => window.localStorage.setItem('carbonos-theme', value), theme);
      const page = await context.newPage();
      for (const path of PUBLIC_PAGES) {
        await open(page, path);
        await page.waitForTimeout(600);
        const result = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze();
        for (const v of result.violations) {
          if (v.impact === 'critical' || v.impact === 'serious') blocking.push(`${theme} ${path}: ${v.id} (${v.nodes.length})`);
        }
      }
      await context.close();
    }
    expect(blocking, blocking.join('\n')).toEqual([]);
  });

  test('reduced motion disables decorative animation', async ({ browser }, testInfo) => {
    desktopOnly(testInfo);
    for (const reducedMotion of ['reduce', 'no-preference'] as const) {
      const context = await browser.newContext({ reducedMotion });
      const page = await context.newPage();
      await open(page, '/');
      const orbit = await page.locator('.cos-orbit-b').evaluate((el) => getComputedStyle(el).animationName);
      if (reducedMotion === 'reduce') expect(orbit).toBe('none');
      else expect(orbit).toBe('cos-draw');
      await context.close();
    }
  });

  test('Bangla switch updates html lang and translated copy without overflow', async ({ page }) => {
    await open(page, '/');
    await page.getByRole('button', { name: 'বাংলায় দেখুন' }).first().click();
    await expect(page.locator('html')).toHaveAttribute('lang', 'bn');
    await expect(page.locator('h1')).toContainText('পরিমাপ করুন');
    await expect(page.locator('#demo-title')).toContainText('বিদ্যুৎ বিল');
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow).toBeLessThanOrEqual(0);
  });

  test('no horizontal overflow on public pages at the seven required viewports', async ({ page }, testInfo) => {
    desktopOnly(testInfo);
    test.setTimeout(240_000);
    const problems: string[] = [];
    for (const vp of VIEWPORTS) {
      await page.setViewportSize(vp);
      for (const path of PUBLIC_PAGES) {
        await open(page, path);
        const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
        if (overflow > 0) problems.push(`${path} @ ${vp.width}x${vp.height}: ${overflow}px`);
      }
    }
    expect(problems, problems.join('\n')).toEqual([]);
  });

  test('robots and sitemap describe only public routes', async ({ request }, testInfo) => {
    desktopOnly(testInfo);
    const robots = await (await request.get('/robots.txt')).text();
    expect(robots).toContain('Disallow: /dev/');
    expect(robots).toContain('Disallow: /platform/');
    const sitemap = await (await request.get('/sitemap.xml')).text();
    expect(sitemap).toContain('/solutions</loc>');
    expect(sitemap).toContain('/pilot</loc>');
    expect(sitemap).not.toContain('/platform/');
    expect(sitemap).not.toContain('/dev/');
  });
});

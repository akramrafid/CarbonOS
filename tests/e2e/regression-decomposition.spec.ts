import { test, expect } from '@playwright/test';

const EMPTY_PNG = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAAC0lEQVQI12NgAAIAAAUAAeImBZsAAAAASUVORK5CYII=',
  'base64'
);

async function stubExternalMapTiles(page: import('@playwright/test').Page) {
  await page.route('https://server.arcgisonline.com/**', (route) =>
    route.fulfill({ status: 200, contentType: 'image/png', body: EMPTY_PNG })
  );
  await page.route('https://*.basemaps.cartocdn.com/**', (route) =>
    route.fulfill({ status: 200, contentType: 'image/png', body: EMPTY_PNG })
  );
  await page.route('https://*.tile.openstreetmap.org/**', (route) =>
    route.fulfill({ status: 200, contentType: 'image/png', body: EMPTY_PNG })
  );
}

function isIgnorableConsoleError(text: string): boolean {
  return (
    text.includes('tile') ||
    text.includes('cartocdn.com') ||
    text.includes('favicon') ||
    text.includes('404') ||
    text.includes('ERR_CONNECTION_REFUSED') ||
    text.includes('ERR_NAME_NOT_RESOLVED')
  );
}

// This click-through visits every place on a `next dev` server that compiles routes on demand.
// Under parallel load a cold route took 25 s to reach domcontentloaded, which exhausted the default 30 s
// test budget mid-flow (Phase 02 flakiness investigation). Give the flow its own budget and wait on UI state.
const CLICK_THROUGH_BUDGET_MS = 120_000;
const COLD_ROUTE_TIMEOUT_MS = 60_000;

async function openRoute(page: import('@playwright/test').Page, routePath: string) {
  await page.goto(routePath, { waitUntil: 'domcontentloaded', timeout: COLD_ROUTE_TIMEOUT_MS });
  await expect(page.locator('[data-place]').first()).toBeVisible({ timeout: COLD_ROUTE_TIMEOUT_MS });
}

// /api/carbon/pixel-inspect (added in 3545b3b) answers 503 when neither the FastAPI pipeline nor Copernicus credentials
// are configured, as in CI. Chrome logs that as "Failed to load resource"; it is the route's honest "not configured"
// response, not a page defect. Only that URL and status are excused; every other console error still fails.
function isUnconfiguredPixelInspect(msg: import('@playwright/test').ConsoleMessage): boolean {
  return msg.text().includes('status of 503') && (msg.location().url || '').includes('/api/carbon/pixel-inspect');
}

test.describe('Regression Proof: Decomposition Click-Through', () => {
  test('CarbonMonitoring: every place opens without an error', async ({ page }) => {
    test.setTimeout(CLICK_THROUGH_BUDGET_MS);
    const consoleErrors: string[] = [];
    const pageErrors: Error[] = [];
    const failedRequests: string[] = [];

    await stubExternalMapTiles(page);

    page.on('console', (msg) => {
      if (msg.type() === 'error') {
        const text = msg.text();
        if (!isIgnorableConsoleError(text) && !isUnconfiguredPixelInspect(msg)) {
          consoleErrors.push(text);
        }
      }
    });

    page.on('pageerror', (err) => {
      pageErrors.push(err);
    });

    page.on('requestfailed', (req) => {
      const url = req.url();
      // Allow known satellite/map tile providers or analytics
      if (!url.includes('tile.openstreetmap.org') && !url.includes('cartocdn.com') && !url.includes('favicon')) {
        failedRequests.push(url);
      }
    });

    await openRoute(page, '/carbon-monitoring');

    // Verify error boundary did not trigger
    expect(await page.locator('text="Something went wrong"').count()).toBe(0);

    const places = page.locator('[data-place]');
    expect(await places.count()).toBe(3);
    for (const place of await places.all()) {
      await place.click();
      await expect(place).toHaveAttribute('aria-pressed', 'true');
      await expect(page.locator('[data-place-details]')).toBeVisible();
      expect(await page.locator('text="Something went wrong"').count()).toBe(0);
    }

    // Verify zero fatal console errors and zero page exceptions
    expect(pageErrors, `Uncaught page errors: ${pageErrors.map(e => e.message).join('; ')}`).toHaveLength(0);
    expect(consoleErrors, `Unexpected console errors: ${consoleErrors.join('; ')}`).toHaveLength(0);
  });
});

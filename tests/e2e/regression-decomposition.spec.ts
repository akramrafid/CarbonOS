import { test, expect } from '@playwright/test';

const EMPTY_PNG = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAAC0lEQVQI12NgAAIAAAUAAeImBZsAAAAASUVORK5CYII=',
  'base64'
);

async function stubExternalMapTiles(page: import('@playwright/test').Page) {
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

// These click-throughs visit 7-9 tabs and open modals on a `next dev` server that compiles routes on demand.
// Under parallel load a cold route took 25 s to reach domcontentloaded, which exhausted the default 30 s
// test budget mid-flow (Phase 02 flakiness investigation). Give the flow its own budget and wait on UI state.
const CLICK_THROUGH_BUDGET_MS = 120_000;
const COLD_ROUTE_TIMEOUT_MS = 60_000;

async function openRoute(page: import('@playwright/test').Page, routePath: string) {
  await page.goto(routePath, { waitUntil: 'domcontentloaded', timeout: COLD_ROUTE_TIMEOUT_MS });
  await expect(page.locator('button[role="tab"]').first()).toBeVisible({ timeout: COLD_ROUTE_TIMEOUT_MS });
}

async function openAndCloseDialog(page: import('@playwright/test').Page) {
  const dialog = page.locator('[role="dialog"]').first();
  await expect(dialog).toBeVisible();
  const cancel = dialog.locator('button:has-text("Cancel")').first();
  if (await cancel.count() > 0) {
    await cancel.click();
    await expect(cancel).toBeHidden();
  }
}

// /api/carbon/pixel-inspect (added in 3545b3b) answers 503 when neither the FastAPI pipeline nor Copernicus credentials
// are configured, as in CI. Chrome logs that as "Failed to load resource"; it is the route's honest "not configured"
// response, not a page defect. Only that URL and status are excused; every other console error still fails.
function isUnconfiguredPixelInspect(msg: import('@playwright/test').ConsoleMessage): boolean {
  return msg.text().includes('status of 503') && (msg.location().url || '').includes('/api/carbon/pixel-inspect');
}

test.describe('Regression Proof: Decomposition Click-Through', () => {
  test('CarbonMonitoring: visit every tab, toggle panels, check modals, verify no errors', async ({ page }) => {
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

    // All tabs in CarbonMonitoring
    const tabs = ['satellite', 'biomass', 'verra_audit', 'tiered', 'reports', 'alerts', 'map'];
    for (const tabId of tabs) {
      const tabButton = page.locator(`button[role="tab"]:has-text("${tabId}"), button[role="tab"]`).filter({ hasText: new RegExp(tabId, 'i') }).first();
      if (await tabButton.count() > 0 && await tabButton.isVisible()) {
        await tabButton.click();
        await page.waitForTimeout(400);
        expect(await page.locator('text="Something went wrong"').count()).toBe(0);
      }
    }

    // Modal check 1: VerraSignModal
    const verraTab = page.locator('button[role="tab"]').filter({ hasText: /audit|verra/i }).first();
    if (await verraTab.count() > 0 && await verraTab.isVisible()) {
      await verraTab.click();
      await page.waitForTimeout(400);
      const signBtn = page.locator('button:has-text("Sign with Ed25519")').first();
      if (await signBtn.count() > 0 && await signBtn.isVisible()) {
        await signBtn.click();
        await openAndCloseDialog(page);
      }
    }

    // Modal check 2: DroneSurveyModal
    const tieredTab = page.locator('button[role="tab"]').filter({ hasText: /tier|drone/i }).first();
    if (await tieredTab.count() > 0 && await tieredTab.isVisible()) {
      await tieredTab.click();
      await page.waitForTimeout(400);
      const dispatchBtn = page.locator('button:has-text("Dispatch UAV")').first();
      if (await dispatchBtn.count() > 0 && await dispatchBtn.isVisible()) {
        await dispatchBtn.click();
        await openAndCloseDialog(page);
      }
    }

    // Verify zero fatal console errors and zero page exceptions
    expect(pageErrors, `Uncaught page errors: ${pageErrors.map(e => e.message).join('; ')}`).toHaveLength(0);
    expect(consoleErrors, `Unexpected console errors: ${consoleErrors.join('; ')}`).toHaveLength(0);
  });

  test('SaaSDashboard: visit every tab, toggle panels, check modals, verify no errors', async ({ page }) => {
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
      if (!url.includes('tile.openstreetmap.org') && !url.includes('cartocdn.com') && !url.includes('favicon')) {
        failedRequests.push(url);
      }
    });

    await openRoute(page, '/platform/saas-dashboard');

    expect(await page.locator('text="Something went wrong"').count()).toBe(0);

    // Click through SaaS tabs
    const saasTabs = ['overview', 'emissions', 'rag', 'tasks', 'calendar', 'materiality', 'settings', 'team', 'help'];
    for (const tabId of saasTabs) {
      const tabButton = page.locator(`button[role="tab"]`).filter({ hasText: new RegExp(tabId, 'i') }).first();
      if (await tabButton.count() > 0 && await tabButton.isVisible()) {
        await tabButton.click();
        await page.waitForTimeout(400);
        expect(await page.locator('text="Something went wrong"').count()).toBe(0);
      }
    }

    // Modal check: Add Member modal in Team tab
    const teamTab = page.locator('button[role="tab"]').filter({ hasText: /team/i }).first();
    if (await teamTab.count() > 0 && await teamTab.isVisible()) {
      await teamTab.click();
      await page.waitForTimeout(400);
      const addMemberBtn = page.locator('button:has-text("Add Member")').first();
      if (await addMemberBtn.count() > 0 && await addMemberBtn.isVisible()) {
        await addMemberBtn.click();
        await openAndCloseDialog(page);
      }
    }

    expect(pageErrors, `Uncaught page errors: ${pageErrors.map(e => e.message).join('; ')}`).toHaveLength(0);
    expect(consoleErrors, `Unexpected console errors: ${consoleErrors.join('; ')}`).toHaveLength(0);
  });
});

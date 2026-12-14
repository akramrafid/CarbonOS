/**
 * Shared page-readiness helpers for the QA capture and axe scripts.
 * Workspace routes render after the isolated demo session bootstraps, and the UI language is not persisted,
 * so Bangla is applied by pressing the visible language toggle (navbar or workspace top bar).
 */

const WORKSPACE_READY_TIMEOUT_MS = 30_000;

/** Wait for a workspace section to render. Returns false when it never appears (the capture records that). */
export async function waitForRouteContent(page, route) {
  if (!route.startsWith('/platform/esg')) return true;
  try {
    // Phase 03 marks the rendered section; the Phase 02 baseline (87de42d) has no such marker but renders its in-page
    // section nav at the same point. Without it every baseline workspace capture waited out the full timeout
    // (98 captures x 30 s, about 49 of the QA job's minutes).
    const ready = page.locator('[data-workspace-section], nav[aria-label="ESG workspace sections"]').first();
    await ready.waitFor({ state: 'visible', timeout: WORKSPACE_READY_TIMEOUT_MS });
    return true;
  } catch {
    return false;
  }
}

/** Switch the UI to Bangla when asked. Returns the language actually shown, read from <html lang>. */
export async function applyLanguage(page, language) {
  if (language === 'bn') {
    const toggle = page.locator('button[title*="language" i]').filter({ visible: true }).first();
    if (await toggle.count()) {
      await toggle.click();
      await page.waitForFunction(() => document.documentElement.lang === 'bn', null, { timeout: 5_000 }).catch(() => {});
    }
  }
  return page.evaluate(() => document.documentElement.lang || null);
}

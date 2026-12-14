// Phase 03 Atlas: the UI renders the server's analysis job, keeps missing apart from zero, drops stale answers,
// and keeps the browser estimate labelled and out of exports. The /api/carbon/* responses are intercepted
// (mock contract evidence); tests/test_dmrv_atlas_contract.py checks the same fixture against the real API.
import { test, expect, type Page, type Route } from "@playwright/test";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const FIXTURE = JSON.parse(readFileSync(fileURLToPath(new URL("../fixtures/atlas/analysis_job_completed.json", import.meta.url)), "utf8"));
const JOB_ID = FIXTURE.id as string;

type JobHandler = (route: Route) => Promise<void>;

const EMPTY_DASHBOARD = {
  jobs_count: 0,
  current_carbon_estimate_tC_ha: null,
  estimated_co2_storage_tCO2e: null,
  net_creditable_tco2e: null,
  conservative_creditable_tco2e: null,
  active_alerts_count: 0,
};

async function mockCarbonApi(page: Page, opts: { analyze?: JobHandler; job?: JobHandler } = {}) {
  // No demo session: the Atlas would otherwise open one on load, and a result is shown only to the session that
  // submitted it, so a session arriving mid-test would (correctly) discard the answer. Keep the session constant.
  await page.route("**/api/esg/demo/session", (route) => route.fulfill({ status: 503, json: { detail: "not in this test" } }));
  await page.route("**/api/carbon/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === "/api/carbon/analyze") {
      return opts.analyze ? opts.analyze(route) : route.fulfill({ json: { job_id: JOB_ID, status: "pending" } });
    }
    if (path.startsWith("/api/carbon/jobs/")) {
      return opts.job ? opts.job(route) : route.fulfill({ json: FIXTURE });
    }
    if (path === "/api/carbon/dashboard") return route.fulfill({ json: EMPTY_DASHBOARD });
    if (path === "/api/carbon/history") return route.fulfill({ json: { total: 0, items: [] } });
    if (path === "/api/carbon/alerts") return route.fulfill({ json: [] });
    return route.fulfill({ status: 404, json: { detail: "not part of this fixture" } });
  });
}

// The dev server compiles the route on first visit; the same cold-route allowance as regression-decomposition.
async function gotoAtlas(page: Page) {
  await page.goto("/carbon-monitoring", { waitUntil: "domcontentloaded", timeout: 120_000 });
}

async function openSatelliteEngine(page: Page) {
  await gotoAtlas(page);
  await expect(page.getByRole("heading", { level: 1, name: "GIS Remote Sensing & Digital MRV" })).toBeVisible({ timeout: 30_000 });
  await page.getByRole("tab", { name: /Satellite Engine/ }).click();
  await expect(page.getByRole("button", { name: "Submit to analysis server" })).toBeVisible();
}

async function openAudit(page: Page) {
  await page.getByRole("tab", { name: /Verification & Compliance/ }).click();
  await expect(page.getByTestId("pool-method")).toBeVisible();
}

const netCreditableRow = (page: Page) =>
  page.getByText("Net Creditable Carbon Volume").locator("xpath=..");

// Runs on every Chromium project: Phase 03-R found the contract passes at tablet and phone widths too, so the earlier
// desktop-only skip (22 skipped runs) hid coverage of the mobile Atlas flow.
test.describe("Phase 03 Atlas analysis integration", () => {

  test("before any analysis nothing shows a sample figure", async ({ page }) => {
    await mockCarbonApi(page);
    await gotoAtlas(page);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible({ timeout: 30_000 });
    await expect(page.getByText("Not available").first()).toBeVisible();
    const text = await page.locator("main").innerText();
    for (const sample of ["228,370", "228370", "450,000", "278,500", "3,800.5"]) expect(text).not.toContain(sample);
    await openAudit(page);
    await expect(page.getByTestId("pool-method")).toHaveText("No analysis selected");
    await expect(page.getByRole("button", { name: "Export VM0047 Bundle" })).toBeDisabled();
  });

  test("a completed server job is rendered with its declared method, and a genuine zero stays zero", async ({ page }) => {
    let polls = 0;
    await mockCarbonApi(page, {
      job: async (route) => {
        polls += 1;
        // First poll: still running; the UI must keep waiting rather than show anything.
        if (polls === 1) return route.fulfill({ json: { ...FIXTURE, status: "running", result: null, baseline: null, provenance: null } });
        return route.fulfill({ json: FIXTURE });
      },
    });
    await openSatelliteEngine(page);
    await page.getByRole("button", { name: "Submit to analysis server" }).click();
    await expect(page.getByRole("status").filter({ hasText: /Server estimate \(random_forest 0\.0\.0-fixture\)/ })).toBeVisible({ timeout: 15_000 });
    expect(polls).toBeGreaterThanOrEqual(2);

    await openAudit(page);
    await expect(page.getByTestId("pool-method")).toContainText("data source simulated; pixels not extracted from imagery");
    await expect(netCreditableRow(page)).toContainText("0");
    await expect(netCreditableRow(page)).not.toContainText("Not available");
    // A completed server job may be exported through the server.
    await expect(page.getByRole("button", { name: "Export VM0047 Bundle" })).toBeEnabled();
  });

  test("a figure the server did not report is shown as not available", async ({ page }) => {
    const job = structuredClone(FIXTURE);
    job.baseline.net_creditable_tco2e = null;
    await mockCarbonApi(page, { job: (route) => route.fulfill({ json: job }) });
    await openSatelliteEngine(page);
    await page.getByRole("button", { name: "Submit to analysis server" }).click();
    await expect(page.getByRole("status").filter({ hasText: /Server estimate/ })).toBeVisible({ timeout: 15_000 });
    await openAudit(page);
    await expect(netCreditableRow(page)).toContainText("Not available");
  });

  const failures: Array<[string, { analyze?: JobHandler; job?: JobHandler }, RegExp]> = [
    ["server failure", { analyze: (r) => r.fulfill({ status: 503, json: {} }) }, /unavailable \(HTTP 503\)/],
    ["refused session", { analyze: (r) => r.fulfill({ status: 401, json: {} }) }, /refused the request \(HTTP 401\)/],
    ["malformed result", { job: (r) => r.fulfill({ json: { ...FIXTURE, result: { tonnes_co2e: "lots" } } }) }, /Unreadable analysis response/],
    ["failed job", { job: (r) => r.fulfill({ json: { ...FIXTURE, status: "failed", result: null } }) }, /could not complete this analysis/],
    ["empty result", { job: (r) => r.fulfill({ json: { ...FIXTURE, result: null } }) }, /finished without a result/],
  ];
  for (const [name, handlers, message] of failures) {
    test(`${name}: an honest message and no figures`, async ({ page }) => {
      await mockCarbonApi(page, handlers);
      await openSatelliteEngine(page);
      await page.getByRole("button", { name: "Submit to analysis server" }).click();
      await expect(page.getByTestId("analysis-status")).toContainText(message, { timeout: 15_000 });
      await expect(page.getByTestId("analysis-status")).toContainText("No figures were produced.");
      await openAudit(page);
      await expect(page.getByTestId("pool-method")).toHaveText("No analysis selected");
    });
  }

  test("switching to another area cancels the pending answer so it cannot overwrite the new area", async ({ page }) => {
    let release: () => void = () => {};
    const held = new Promise<void>((resolve) => { release = resolve; });
    await mockCarbonApi(page, {
      job: async (route) => {
        await held;
        await route.fulfill({ json: FIXTURE }).catch(() => {}); // the browser has usually aborted it by now
      },
    });
    await openSatelliteEngine(page);
    await page.getByRole("button", { name: "Submit to analysis server" }).click();
    await expect(page.getByRole("button", { name: "Waiting for server…" })).toBeVisible();
    await page.getByRole("button", { name: /CHT Reserve/ }).click();
    release();
    await expect(page.getByTestId("analysis-status")).toContainText("cancelled", { timeout: 15_000 });
    await openAudit(page);
    await expect(page.getByTestId("pool-method")).toHaveText("No analysis selected");
  });

  test("sensor and canopy-height claims follow the run's recorded lineage", async ({ page }) => {
    // Simulated run, formula canopy height: no sensor is LIVE and GEDI is not claimed.
    await mockCarbonApi(page);
    await openSatelliteEngine(page);
    await page.getByRole("button", { name: "Submit to analysis server" }).click();
    await expect(page.getByRole("status").filter({ hasText: /Server estimate/ })).toBeVisible({ timeout: 15_000 });
    await openAudit(page);
    await expect(page.getByText("Formula proxy from optical and radar indices (formula_estimate_not_gedi_l2b); not a LiDAR reading")).toBeVisible();
    await expect(page.getByText(/GEDI LiDAR spaceborne|IPCC Tier-3|Chain Intact \(17/)).toHaveCount(0);
    await expect(page.getByText("NOT USED")).toHaveCount(2);

    // A run whose provenance records GEDI heights and extracted pixels may say so, and still not "verified".
    const gedi = structuredClone(FIXTURE);
    gedi.provenance.data_source = "gee_live";
    gedi.provenance.gedi_tree_height_source = "gedi_l2a_rh100_gee";
    gedi.result.eo_summary = { ...gedi.result.eo_summary, data_source: "gee_live", eo_pixel_verified: true, gedi_tree_height_source: "gedi_l2a_rh100_gee" };
    await page.unroute("**/api/carbon/**");
    await mockCarbonApi(page, { job: (route) => route.fulfill({ json: gedi }) });
    await page.getByRole("tab", { name: /Monitoring & Spatial/ }).click();
    await page.getByRole("tab", { name: /Satellite Engine/ }).click();
    await page.getByRole("button", { name: "Submit to analysis server" }).click();
    await expect(page.getByRole("status").filter({ hasText: /from satellite pixels \(gee_live\); not independently verified/ })).toBeVisible({ timeout: 15_000 });
    await openAudit(page);
    await expect(page.getByText("GEDI L2A rh100 canopy height via Earth Engine, as recorded by the server")).toBeVisible();
  });

  test("the browser estimate is chosen explicitly, labelled, and never exportable", async ({ page }) => {
    await mockCarbonApi(page);
    await openSatelliteEngine(page);
    await page.getByRole("button", { name: "Run browser estimate" }).click();
    await expect(page.getByRole("status").filter({ hasText: "Browser default-factor estimate (not a measurement)" })).toBeVisible();
    await openAudit(page);
    await expect(page.getByTestId("pool-method")).toContainText("not a measurement");
    await expect(netCreditableRow(page)).toContainText("Not available");
    await expect(page.getByRole("button", { name: "Export VM0047 Bundle" })).toBeDisabled();
    await expect(page.getByRole("button", { name: /Download Draft VVB Dossier/ })).toBeDisabled();
    await expect(page.getByText(/Consensus Validated|Chain intact/)).toHaveCount(0);
  });
});

// Climate Atlas: the page renders the server's analysis job, keeps missing apart from zero, drops stale answers and
// shows no crediting figure. The /api/carbon/* responses are intercepted (mock contract evidence);
// tests/test_dmrv_atlas_contract.py checks the same fixture against the real API.
import { test, expect, type Page, type Route } from "@playwright/test";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { ATLAS_TEXT } from "../../src/features/carbon-monitoring/atlasText.js";

const FIXTURE = JSON.parse(readFileSync(fileURLToPath(new URL("../fixtures/atlas/analysis_job_completed.json", import.meta.url)), "utf8"));
const JOB_ID = FIXTURE.id as string;
const T = ATLAS_TEXT.en;

type JobHandler = (route: Route) => Promise<void>;

async function openAtlas(page: Page, opts: { analyze?: JobHandler; job?: JobHandler; signedIn?: boolean } = {}) {
  if (opts.signedIn !== false) {
    await page.addInitScript(() => sessionStorage.setItem("carbonos.esg.demo_session", JSON.stringify({
      access_token: "atlas.test.token", expires_at: Math.floor(Date.now() / 1000) + 3600,
    })));
  }
  await page.route("**/healthz", (route) => route.fulfill({ json: { status: "ok" } }));
  await page.route("**/api/carbon/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === "/api/carbon/analyze") return opts.analyze ? opts.analyze(route) : route.fulfill({ json: { job_id: JOB_ID, status: "pending" } });
    if (path.startsWith("/api/carbon/jobs/")) return opts.job ? opts.job(route) : route.fulfill({ json: FIXTURE });
    if (path === "/api/carbon/history") return route.fulfill({ json: { total: 0, items: [] } });
    if (path === "/api/carbon/alerts") return route.fulfill({ json: [] });
    return route.fulfill({ status: 404, json: { detail: "not part of this fixture" } });
  });
  await page.goto("/carbon-monitoring", { waitUntil: "domcontentloaded" });
  await expect(page.getByRole("heading", { level: 1, name: T.title })).toBeVisible({ timeout: 30_000 });
}

async function requestAnalysis(page: Page) {
  await expect(page.locator('[data-atlas-connection="connected"]')).toBeVisible();
  await page.getByRole("button", { name: T.trySundarbans }).click();
  await page.getByRole("button", { name: T.run }).click();
}

const result = (page: Page) => page.locator("[data-atlas-result]");
const row = (page: Page, key: keyof typeof T.figures) => result(page).getByRole("row").filter({ hasText: T.figures[key][0] });

test.describe("Climate Atlas", () => {
  test("before any analysis the page holds no figures", async ({ page }) => {
    await openAtlas(page);
    await page.getByRole("tab", { name: T.tabs.result }).click();
    await expect(page.getByText(T.noHistory)).toBeVisible();
    await expect(page.locator("main").getByRole("table")).toHaveCount(0);
    expect(await page.locator("main").innerText()).not.toMatch(/tCO₂e|tC\/ha/);
  });

  test("without a session it says so and cannot ask for an analysis", async ({ page }) => {
    await openAtlas(page, { signedIn: false });
    await expect(page.locator('[data-atlas-connection="signIn"]')).toHaveText(T.connection.signIn);
    await page.getByRole("button", { name: T.trySundarbans }).click();
    await expect(page.getByRole("button", { name: T.run })).toBeDisabled();
  });

  test("a finished job shows its own figures, ranges and origin, and no credit volume", async ({ page }) => {
    let polls = 0;
    await openAtlas(page, {
      job: async (route) => {
        polls += 1;
        // First answer: still running. The page must keep waiting instead of showing anything.
        return route.fulfill({ json: polls === 1 ? { ...FIXTURE, status: "running", result: null, baseline: null, provenance: null } : FIXTURE });
      },
    });
    await requestAnalysis(page);
    await expect(result(page)).toBeVisible({ timeout: 15_000 });
    expect(polls).toBeGreaterThanOrEqual(2);
    await expect(row(page, "carbon")).toContainText("94.7 tC/ha");
    await expect(row(page, "carbon")).toContainText("84.6 – 104.8 tC/ha");
    await expect(row(page, "co2")).toContainText(T.figures.co2[1]);
    await expect(result(page).getByRole("note")).toHaveText(T.pixelsNotUsed); // the fixture is simulated
    await expect(result(page)).toContainText("synthetic-v1");
    expect(await result(page).innerText()).not.toMatch(/creditable|issuance|VERIFIED/i);
  });

  test("a zero stays zero and a figure the server left out is not reported", async ({ page }) => {
    const job = structuredClone(FIXTURE);
    job.result.tonnes_co2e = 0;
    job.result.estimated_biomass = null;
    await openAtlas(page, { job: (route) => route.fulfill({ json: job }) });
    await requestAnalysis(page);
    await expect(result(page)).toBeVisible({ timeout: 15_000 });
    await expect(row(page, "co2").getByRole("cell").first()).toHaveText("0 tCO₂e");
    await expect(row(page, "biomass").getByRole("cell").first()).toHaveText(T.notReported);
  });

  const failures: Array<[string, { analyze?: JobHandler; job?: JobHandler }, string]> = [
    ["server failure", { analyze: (r) => r.fulfill({ status: 500, json: {} }) }, T.states.unavailable],
    ["refused session", { analyze: (r) => r.fulfill({ status: 401, json: {} }) }, T.states.unauthorized],
    ["malformed result", { job: (r) => r.fulfill({ json: { ...FIXTURE, result: { tonnes_co2e: "lots" } } }) }, T.states.malformed],
    ["failed job", { job: (r) => r.fulfill({ json: { ...FIXTURE, status: "failed", result: null } }) }, T.states.failed],
    ["empty result", { job: (r) => r.fulfill({ json: { ...FIXTURE, result: null } }) }, T.states.empty],
  ];
  for (const [name, handlers, message] of failures) {
    test(`${name}: a plain message and no figures`, async ({ page }) => {
      await openAtlas(page, handlers);
      await requestAnalysis(page);
      await expect(page.getByTestId("analysis-status")).toHaveText(`${message} ${T.failed}`, { timeout: 15_000 });
      await page.getByRole("tab", { name: T.tabs.result }).click();
      await expect(result(page)).toHaveCount(0);
      await expect(page.getByText(T.noHistory)).toBeVisible();
    });
  }

  test("an answer for another signed-in person is dropped", async ({ page }) => {
    let release: () => void = () => {};
    const held = new Promise<void>((resolve) => { release = resolve; });
    await openAtlas(page, { job: async (route) => { await held; await route.fulfill({ json: FIXTURE }); } });
    await requestAnalysis(page);
    await expect(page.getByRole("button", { name: T.running })).toBeDisabled();
    await page.evaluate(() => sessionStorage.setItem("carbonos.esg.demo_session", JSON.stringify({ access_token: "someone.else.token" })));
    release();
    await expect(page.getByTestId("analysis-status")).toContainText(T.states.cancelled, { timeout: 15_000 });
    await page.getByRole("tab", { name: T.tabs.result }).click();
    await expect(result(page)).toHaveCount(0);
  });

  test("the origin sentence follows the run's own record", async ({ page }) => {
    const live = structuredClone(FIXTURE);
    live.provenance.data_source = "gee_live";
    live.result.eo_summary = { ...live.result.eo_summary, data_source: "gee_live", eo_pixel_verified: true };
    await openAtlas(page, { job: (route) => route.fulfill({ json: live }) });
    await requestAnalysis(page);
    await expect(result(page).getByRole("note")).toHaveText(T.pixelsUsed, { timeout: 15_000 });
    await expect(result(page)).toContainText("gee_live");
  });
});

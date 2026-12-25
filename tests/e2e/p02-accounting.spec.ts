// P02 through the real UI and API, with a fictional company: an uncertainty that records share, an uncertainty nobody
// knows, the 100 + 50 - 10 = 140 MWh energy balance, Scope 3 categories without a record, an ownership change that needs
// a recalculated base year, and a factor that two people retire. Factor values are TEST fixtures.
import { test, expect, type APIRequestContext, type Browser, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { createHmac, randomUUID } from "node:crypto";
import { E2E_JWT_SECRET } from "../../playwright.config";

const API = process.env.E2E_API_URL ?? "http://127.0.0.1:8100";
const SHOTS = process.env.P02_SCREENSHOTS; // a folder: keep pictures for the report
const b64 = (o: object) => Buffer.from(JSON.stringify(o)).toString("base64url");
const token = (sub: string) => {
  const body = `${b64({ alg: "HS256", typ: "JWT" })}.${b64({ sub, email: `${sub}@example.test`, email_verified: true, exp: Math.floor(Date.now() / 1000) + 3600 })}`;
  return `${body}.${createHmac("sha256", E2E_JWT_SECRET).update(body).digest("base64url")}`;
};

async function company(request: APIRequestContext, evidence = true) {
  const run = randomUUID().slice(0, 8);
  let org = "";
  const call = (sub: string) => async (method: string, path: string, data?: object) => {
    const res = await request.fetch(`${API}/api/esg${path}`, { method, data, headers: { Authorization: `Bearer ${token(sub)}`, ...(org ? { "X-Organization-Id": org } : {}) } });
    expect(res.ok(), `${method} ${path}: ${res.status()} ${await res.text()}`).toBeTruthy();
    return res.json();
  };
  const people = { owner: `owner-${run}`, ann: `ann-${run}`, ben: `ben-${run}` };
  const owner = call(people.owner), ann = call(people.ann), ben = call(people.ben);
  org = (await owner("POST", "/organizations", { name: `Fictional Knit ${run}` })).id;
  for (const [who, sub] of [[ann, people.ann], [ben, people.ben]] as const) {
    const invited = await owner("POST", "/invitations", { email: `${sub}@example.test`, role: "esg_admin" });
    await who("POST", "/invitations/accept", { token: invited.token });
  }
  const entity = (await owner("POST", "/legal-entities", { name: "Fictional Knit Ltd", country: "BD" })).id;
  const plant = async (name: string) => (await owner("POST", "/facilities", { legal_entity_id: entity, name, country: "BD", grid_region: "TEST-GRID" })).id;
  const main = await plant("Main plant"), dyeing = await plant("Dyeing unit");
  const period = async (year: number) => (await owner("POST", "/periods", { name: `FY${year}`, start_date: `${year}-01-01`, end_date: `${year}-12-31`, boundary_method: "operational_control" })).id;
  const base = await period(2024), now = await period(2025);
  const factor = async (family: string, data: object) => {
    const f = await ann("POST", "/factors", { family, region: "TEST-GRID", valid_from: "2024-01-01", source_publisher: "TEST FIXTURE", source_document: "Not a real factor", source_year: 2024, ...data });
    return ben("POST", `/factors/${f.id}/approve`, {});
  };
  const grid = await factor("grid", { activity_type: "electricity", unit: "kWh", kgco2e_per_unit: "0.5", method: "location", factor_kind: "grid_average", uncertainty_pct: "10", uncertainty_source: "TEST FIXTURE",
    ...(evidence ? { source_url: "https://example.test/not-a-real-factor.pdf", source_page_number: 1, source_file_sha256: "0".repeat(64) } : {}) });
  await factor("diesel", { activity_type: "diesel", unit: "L", kgco2e_per_unit: "2.7", method: "direct" }); // no uncertainty stated
  await owner("POST", "/equipment", { facility_id: main, equipment_ref: "G1", kind: "generator", fuel: "diesel" });
  const record = async (period_id: string, activity_type: string, quantity: string, unit: string, from: string, to: string, more: object = {}) => {
    const r = await ann("POST", "/activities", { facility_id: main, period_id, activity_type, quantity, unit, activity_start: from, activity_end: to, data_quality: "metered", uncertainty_pct: "0", source_ref: "TEST", ...more });
    await ann("POST", `/activities/${r.id}/submit`);
    await ben("POST", `/activities/${r.id}/approve`, {});
  };
  await record(base, "electricity", "100", "MWh", "2024-01-01", "2024-12-31", { meter_ref: "GRID-1" });
  const calculated = await ann("POST", `/periods/${base}/calculate`);
  expect(calculated.exceptions.filter((x: { blocking: boolean }) => x.blocking).map((x: { code: string }) => x.code)).toEqual(evidence ? [] : ["FACTOR_EVIDENCE_MISSING"]);
  if (evidence) await ben("POST", `/periods/${base}/lock`, { calculation_run_id: calculated.id });
  for (let m = 1; m <= 12; m++) {
    const mm = String(m).padStart(2, "0"), end = new Date(Date.UTC(2025, m, 0)).getUTCDate();
    await record(now, "electricity", m === 12 ? "12" : "8", "MWh", `2025-${mm}-01`, `2025-${mm}-${end}`, { meter_ref: "GRID-1" }); // 100 MWh
  }
  await record(now, "captive_generation_output", "50", "MWh", "2025-01-01", "2025-12-31", { meter_ref: "GEN-1", generator_ref: "G1" });
  await record(now, "diesel", "14000", "L", "2025-01-01", "2025-12-31", { generator_ref: "G1" });
  await record(now, "electricity_export", "10", "MWh", "2025-01-01", "2025-12-31", { meter_ref: "EXP-1" });
  await ann("POST", `/periods/${now}/calculate`);
  return { ...people, ids: { main, dyeing, base, now, grid: grid.id }, call: { owner, ann, ben } };
}

async function open(browser: Browser, sub: string, section: string, language: "en" | "bn" = "en", width = 1440): Promise<Page> {
  const context = await browser.newContext({ viewport: { width, height: 900 } });
  await context.addInitScript((t) => { (window as any).__ESG_E2E_TOKEN__ = t; }, token(sub));
  const page = await context.newPage();
  await page.goto(`/platform/esg?section=${section}`);
  await expect(page.locator(`[data-workspace-section="${section.split("&")[0]}"]`)).toBeVisible({ timeout: 30_000 });
  if (language === "bn") {
    await page.getByRole("button", { name: "বাংলায় দেখুন" }).click();
    await expect(page.locator("html")).toHaveAttribute("lang", "bn");
  }
  return page;
}

async function check(page: Page, name: string) {
  await page.evaluate(() => Promise.all(document.getAnimations().map((a) => a.finished.catch(() => undefined))));
  const { violations } = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
  expect(violations.map((v) => `${v.id}: ${v.nodes.slice(0, 3).map((n) => n.target).join(" | ")}`), name).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth), `${name}: page is wider than the screen`).toBeLessThanOrEqual(0);
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage: true });
}

test.describe("P02 accounting", () => {
  test.beforeEach(({}, info) => { test.skip(!info.project.name.startsWith("desktop-"), "Sets its own screen sizes"); });

  test("a calculation shows shared, unknown and energy figures as the service calculated them", async ({ browser, request }) => {
    test.setTimeout(150_000);
    const c = await company(request);
    const page = await open(browser, c.ben, "periods");
    const scope2 = page.locator("[data-run-total=scope2-location]");
    await expect(scope2).toContainText("50.000 tCO₂e", { timeout: 30_000 });
    await expect(scope2).toContainText("±10% (95%)"); // twelve records share one factor: not 2.9 %
    await expect(page.locator("[data-run-total=scope1]")).toContainText("Not known");
    await expect(page.locator("[data-run-total=scope3]")).toContainText("Not reported");
    await expect(page.locator("[data-energy=purchased_kwh]")).toHaveText("100");
    await expect(page.locator("[data-energy=captive_output_kwh]")).toHaveText("50");
    await expect(page.locator("[data-energy=export_kwh]")).toHaveText("10");
    await expect(page.locator("[data-energy=used_kwh]")).toHaveText("140");
    await expect(page.locator("[data-energy=onsite_renewable_kwh]")).toHaveText("no record"); // not a zero
    await expect(page.locator("[data-scope3-status=NOT_INCLUDED] [data-scope3-empty]")).toHaveAttribute("data-scope3-empty", "15");
    await expect(page.locator("[data-base-year=NOT_SET]")).toBeVisible();
    await check(page, "calculation-en");

    await page.getByRole("button", { name: "Read the report" }).first().click();
    await expect(page.locator("[data-report-document=open]")).toContainText("Not known");
    await check(page, "report-en");

    const bangla = await open(browser, c.ben, "periods", "bn", 390);
    await expect(bangla.locator("[data-energy=used_kwh]")).toHaveText("140", { timeout: 30_000 });
    await expect(bangla.locator("[data-run-total=scope1]")).toContainText("জানা নেই");
    await check(bangla, "calculation-bn-phone");

    const centre = await open(browser, c.ben, "overview&period=" + c.ids.now);
    await expect(centre.locator("[data-cc-total=ready]")).toContainText("87.8", { timeout: 30_000 }); // 50 + 14,000 L x 2.7
    await expect(centre.getByRole("region", { name: "Uncertainty" }).first()).toContainText("Not known"); // no range where a source states none
    await check(centre, "command-center-en");
  });

  test("a second meter for the same days is added only after a person says how it is wired", async ({ browser, request }) => {
    test.setTimeout(150_000);
    const c = await company(request);
    for (const [language, width, texts] of [
      ["en", 1440, { add: "Add a record", title: "Another meter is recorded for these days", box: /this meter has its own connection/ }],
      ["bn", 390, { add: "রেকর্ড যোগ করুন", title: "এই দিনগুলোর জন্য আরেকটি মিটার আছে", box: /নিজের সংযোগ আছে/ }],
    ] as const) {
      const page = await open(browser, c.ann, "ledger", language, width);
      await page.getByRole("button", { name: texts.add }).first().click({ timeout: 30_000 });
      const form = page.locator("form:has([name=meter_ref])");
      await form.locator("[name=facility_id]").selectOption({ label: "Main plant" });
      await form.locator("[name=activity_type]").selectOption("electricity");
      await form.locator("[name=quantity]").fill("5000");
      await form.locator("[name=activity_start]").fill("2025-03-10");
      await form.locator("[name=activity_end]").fill("2025-03-20");
      await form.locator("[name=meter_ref]").fill(`HALL-${language}`);
      await form.locator("[name=data_quality]").selectOption("metered");
      const save = form.locator("button[type=submit]");
      await save.click();
      const question = form.getByRole("alert");
      await expect(question).toContainText(texts.title);
      await expect(save).toBeDisabled();
      await check(page, `second-meter-${language}`);
      await question.getByRole("checkbox", { name: texts.box }).check();
      const [sent] = await Promise.all([page.waitForRequest((r) => r.method() === "POST" && r.url().endsWith("/activities")), save.click()]);
      expect(sent.postDataJSON()).toMatchObject({ meter_ref: `HALL-${language}`, separate_supply: true });
      await expect(form).toHaveCount(0);
    }
  });

  test("a Bangladesh grid factor without its document cannot reach a locked report", async ({ browser, request }) => {
    test.setTimeout(150_000);
    const c = await company(request, false);
    const page = await open(browser, c.ben, "periods");
    await expect(page.locator("[data-exception=FACTOR_EVIDENCE_MISSING]")).toContainText("Must be fixed before locking", { timeout: 30_000 });
    await expect(page.getByRole("button", { name: "Approve and lock the period" })).toBeDisabled();
  });

  test("a base year is proposed by one person, approved by another, and an unmeasured purchase makes it unknown", async ({ browser, request }) => {
    test.setTimeout(150_000);
    const c = await company(request);
    const ann = await open(browser, c.ann, "compliance&view=base-year");
    await ann.getByRole("button", { name: "Propose a base year" }).click({ timeout: 30_000 });
    const propose = ann.getByRole("form", { name: "Propose a base year" });
    await propose.getByLabel("Base year", { exact: true }).selectOption({ label: "FY2024 (Locked)" });
    await propose.getByRole("button", { name: "Send for approval" }).click();
    await expect(ann.getByText("Proposal sent. Another administrator must approve it.")).toBeVisible();
    await expect(ann.getByRole("table", { name: "Versions of the base year" }).getByRole("button", { name: "Approve" })).toHaveCount(0); // not her own

    const ben = await open(browser, c.ben, "compliance&view=base-year");
    await ben.getByRole("table", { name: "Versions of the base year" }).getByRole("button", { name: "Approve" }).click();
    await expect(ben.locator("[data-base-year=NO_CHANGES]")).toBeVisible();
    await expect(ben.locator("[data-base-figure=scope2]")).toHaveText("50");
    await expect(ben.locator("[data-base-figure=scope3]")).toHaveText("Not part of the base year");

    // The dyeing unit was outside the boundary in 2024 and is bought on 1 March 2025.
    await c.call.owner("POST", `/facilities/${c.ids.dyeing}/ownership`, { effective_from: "2024-01-01", effective_to: "2025-02-28", operational_control: false, financial_control: false, equity_share_pct: "0" });
    await c.call.owner("POST", `/facilities/${c.ids.dyeing}/ownership`, { effective_from: "2025-03-01", equity_share_pct: "100", change_reason: "Bought" });
    await ann.reload();
    await expect(ann.locator("[data-base-year=UNKNOWN]")).toBeVisible({ timeout: 30_000 });
    await ann.getByRole("button", { name: "Measure this change" }).click();
    const change = ann.getByRole("form", { name: "Record a change" });
    await expect(change.getByLabel("Kind of change")).toHaveValue("acquisition");
    await change.getByLabel("Scope 1 (tCO₂e)").fill("1");
    await change.getByLabel("Scope 2 (tCO₂e)").fill("9");
    await change.getByLabel("Reason").fill("Dyeing unit bought");
    await change.getByLabel("Evidence").fill("TEST: purchase agreement");
    await change.getByRole("button", { name: "Record a change" }).click();
    await expect(ann.getByText("Change recorded. Another person must approve it.")).toBeVisible();

    await ben.reload();
    await ben.getByRole("table", { name: "Changes since the base year" }).getByRole("button", { name: "Approve" }).click();
    await expect(ben.locator("[data-base-year=RECALCULATION_REQUIRED]")).toContainText("20% of the base year"); // 10 of 50
    await check(ben, "base-year-en");
    await ann.reload();
    await ann.getByRole("button", { name: "Ask to recalculate the base year" }).click({ timeout: 30_000 });
    const ask = ann.getByRole("form", { name: "Ask to recalculate the base year" });
    await ask.getByLabel("Reason").fill("Purchase above the threshold");
    await ask.getByRole("button", { name: "Ask to recalculate the base year" }).click();
    await expect(ann.getByText("Request sent. Another administrator must approve it.")).toBeVisible();
    await ben.reload();
    await ben.getByRole("table", { name: "Recalculations of the base year" }).getByRole("button", { name: "Approve" }).click();
    await expect(ben.locator("[data-base-year=NO_CHANGES]")).toContainText("60 tCO₂e (Version 2)");
    const bangla = await open(browser, c.ben, "compliance&view=base-year", "bn", 390);
    await expect(bangla.locator("[data-base-year=NO_CHANGES]")).toBeVisible({ timeout: 30_000 });
    await check(bangla, "base-year-bn-phone");
  });

  test("a factor shows where it is used and what retirement changes, and two people retire it", async ({ browser, request }) => {
    test.setTimeout(150_000);
    const c = await company(request);
    const ann = await open(browser, c.ann, "factors");
    const details = ann.getByRole("button", { name: "grid v1: details" });
    await details.click();
    await expect(ann.locator("[data-factor-used]")).toContainText("FY2024 (1)");
    await ann.getByRole("button", { name: "Show the effect" }).click();
    await expect(ann.locator("[data-factor-impact=retire]")).toContainText(/\d+ new blocking notes?/);
    await check(ann, "factor-details-en");
    await ann.getByLabel("Why it should no longer be used").fill("A newer publication exists");
    await ann.getByRole("button", { name: "Ask to retire" }).click();
    await expect(ann.getByText("Request sent. Another administrator must approve the retirement.")).toBeVisible();

    const ben = await open(browser, c.ben, "factors");
    await ben.getByRole("button", { name: "grid v1: details" }).click();
    await ben.getByRole("button", { name: "Approve retirement" }).click();
    await expect(ben.getByText("Factor retired. Locked reports keep it.")).toBeVisible();
    await expect(ben.getByRole("row").filter({ hasText: "grid v1" }).locator("[data-status=RETIRED]")).toBeVisible();
    const locked = await c.call.ben("GET", `/audit-events/verify`);
    expect(locked.locked_reports.every((r: { figures_reproduced: boolean }) => r.figures_reproduced)).toBe(true);
    const bangla = await open(browser, c.ben, "factors", "bn", 390);
    await expect(bangla.locator("[data-status=RETIRED]").first()).toBeVisible({ timeout: 30_000 });
    await check(bangla, "factors-bn-phone");
  });

  test("a Scope 3 record counts after another person approves it, and categories without one are not zero", async ({ browser, request }) => {
    test.setTimeout(150_000);
    const c = await company(request);
    const ann = await open(browser, c.ann, "supply-chain");
    await ann.getByRole("button", { name: "Add a Scope 3 record" }).click();
    const form = ann.getByRole("form", { name: "Add a Scope 3 record" });
    await form.getByLabel("Category").selectOption("cat_4_upstream_transport");
    await form.getByLabel("What was bought, moved or used").fill("Yarn by lorry");
    await form.getByLabel("Document").fill("CN-1");
    await form.getByLabel("Quantity").fill("1000");
    await form.getByLabel("Unit", { exact: true }).fill("tkm");
    await form.getByLabel("Factor (kg CO₂e per unit)").fill("0.1");
    await form.getByLabel("Source of the factor").fill("TEST FIXTURE");
    await form.getByRole("button", { name: "Save draft" }).click();
    await expect(ann.getByText("Saved as a draft. Submit it when it is ready.")).toBeVisible();
    await ann.getByRole("button", { name: /^Submit\b/ }).click();
    await expect(ann.getByText("Another person must review this")).toBeVisible();
    const ben = await open(browser, c.ben, "supply-chain");
    await ben.getByRole("button", { name: /^Approve\b/ }).click();
    await expect(ben.getByText("Approved. Calculate the period again to update the total.")).toBeVisible();
    await c.call.ann("POST", `/periods/${c.ids.now}/calculate`);
    await ben.reload();
    const totals = ben.locator("[data-scope3-status=INCLUDED]");
    await expect(totals).toContainText("0.100 tCO₂e", { timeout: 30_000 });
    await expect(ben.locator("[data-category-status=NOT_RECORDED]")).toHaveCount(14); // each one named, none with a zero
    await expect(totals.getByText("Not known", { exact: true })).toHaveCount(1); // no uncertainty was stated
    await check(ben, "scope3-en");
    const bangla = await open(browser, c.ben, "supply-chain", "bn", 390);
    await expect(bangla.locator("[data-category-status=NOT_RECORDED]").first()).toContainText("নথিভুক্ত নয়", { timeout: 30_000 });
    await check(bangla, "scope3-bn-phone");
  });
});

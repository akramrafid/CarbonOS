// P06: the Decarbonization Studio on the demonstration data. Moving the budget or a measure changes the plan at once, every
// figure comes from the service, invented values carry their label, and nothing here changes the ledger.
import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const base = () => test.info().project.use.baseURL ?? "http://127.0.0.1:3100";
const API = process.env.E2E_API_URL ?? "http://127.0.0.1:8100";
const PLAN = "**/api/esg/decarbonization/calculate";

async function open(page: Page, query = "", language = "en") {
  await page.context().addCookies([{ name: "carbonos-lang", value: language, url: base() }]);
  await page.goto(`/platform/esg?section=decarbonization${query}`);
  const panel = page.locator('[data-workspace-section="decarbonization"]');
  await expect(panel.locator('[data-plan-fresh="true"]')).toBeVisible({ timeout: 60_000 });
  return panel;
}
const axe = async (page: Page, scope: string) => {
  await page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== "running")); // a drawer that is still fading in has pale text
  const found = await new AxeBuilder({ page }).include(scope).analyze();
  expect(found.violations.map((v) => `${v.id}: ${v.nodes[0].html}`)).toEqual([]);
};
/** On a narrow screen the panes stand behind tabs; on a wide one all are visible. */
const pane = async (page: Page, name: string) => {
  const tab = page.locator("[data-studio]").getByRole("tablist").first().getByRole("tab", { name, exact: true });
  if ((page.viewportSize()?.width ?? 0) < 1280) await tab.click();
};
const fresh = (page: Page) => expect(page.locator('[data-plan-fresh="true"]')).toBeAttached();
/** A request with the session of the open page. */
const ask = (page: Page, path: string, method = "GET") => page.evaluate(async ([api, address, verb]) => {
  const s = JSON.parse(sessionStorage.getItem("carbonos.esg.demo_session")!);
  const token = s.personas?.[s.active_persona || "owner"]?.token || s.access_token;
  return (await fetch(api + address, { method: verb, headers: { Authorization: `Bearer ${token}`, "X-Organization-Id": s.tenant_id } })).json();
}, [API, path, method]);

test("the plan comes from the service, names what it is, and shows what it rests on", async ({ page }) => {
  test.slow(); // two accessibility checks of a large page: about 20 s in WebKit on a CI machine
  const answer = page.waitForResponse(PLAN);
  const panel = await open(page);
  const result = await (await answer).json();
  expect(result.status).toBe("OPTIMAL");
  await expect(panel.locator("[data-plan-answer]")).toHaveText(`${result.portfolio.measures.length} of 19 measures`);
  await expect(panel.locator('[data-hero="change"]')).toContainText(result.portfolio.target_year.change_on_base_pct.toFixed(1));
  await expect(panel.locator('[data-hero="capex"]')).toContainText(`${result.portfolio.capex / 1e6} million BDT`);
  await expect(panel.locator("[data-planning-label]")).toContainText("Not a measured saving, not a verified reduction and not a carbon credit");
  await expect(panel.locator('[data-target="targetMissed"]')).toContainText("is not reached");
  await expect(panel.locator('[data-most="ready"] li')).toHaveCount(3, { timeout: 20_000 });
  await axe(page, '[data-workspace-section="decarbonization"]');

  await pane(page, "What it rests on");
  await expect(panel.locator('[data-illustrative="cost"]')).toHaveText("ILLUSTRATIVE COST");
  await expect(panel.locator('[data-illustrative="engineering"]')).toHaveText("ILLUSTRATIVE ENGINEERING ASSUMPTION");
  await expect(panel.locator('[data-base-year="LOCKED"]')).toContainText("8,268.0");
  await panel.getByRole("button", { name: "All assumptions" }).click();
  await expect(page.locator("[data-assumptions]")).toContainText("Invented for the demonstration");
  await axe(page, "[data-assumptions]");
  await page.keyboard.press("Escape");
});

test("moving the budget with the keyboard changes the plan at once and says which measures came and went", async ({ page }) => {
  const panel = await open(page);
  const answer = panel.locator("[data-plan-answer]");
  const before = await answer.textContent();
  const slider = panel.locator("[data-budget-slider]");

  // While the service works, the page shows the step of the curve that the new budget pays for, and says that it is working.
  let release = () => {};
  const held = new Promise<void>((done) => { release = done; });
  await page.route(PLAN, async (route) => { await held; await route.continue(); });
  await slider.focus();
  await page.keyboard.press("Home");
  await expect(answer).toHaveText("0 of 19 measures");
  await expect(panel.locator("[data-plan-status]")).toHaveText("Working out the plan…");
  release();
  await fresh(page);
  await expect(answer).toHaveText("0 of 19 measures");
  await expect(panel.locator("[data-plan-status]")).toContainText("LED lighting");

  await page.keyboard.press("End");
  await fresh(page);
  await expect(answer).not.toHaveText(before!);
  await expect(slider).toHaveAttribute("aria-valuetext", /million BDT.*tCO₂e/);
  await expect(panel.locator('[data-target="targetReached"]')).toBeVisible();
});

test("leaving a measure out, and one without its values, changes the plan and names what is missing", async ({ page }) => {
  const panel = await open(page);
  await pane(page, "Measures");
  const led = panel.locator('[data-measure="sp-led"]');
  await expect(led).toHaveAttribute("data-chosen", "true");
  await led.getByRole("checkbox").uncheck();
  await expect(led).toContainText("left out by you");
  await expect(led).not.toHaveAttribute("data-chosen", "true");
  await led.getByRole("checkbox").check();
  await expect(led).toHaveAttribute("data-chosen", "true");

  await led.getByRole("button").click();
  const drawer = page.locator("[data-measure-drawer]");
  await axe(page, "[data-measure-drawer]");
  await drawer.locator('[data-assumption="capex"]').getByRole("spinbutton").fill("");
  await drawer.getByRole("button", { name: "Use these values" }).click();
  await expect(led).toContainText("cannot be judged");
  await pane(page, "What it rests on");
  await expect(panel.locator('[data-missing="1"]')).toContainText("LED lighting");

  await pane(page, "Measures");
  await panel.getByRole("button", { name: "Add a measure" }).click();
  const library = page.locator("[data-library]");
  await expect(library.locator("[data-library-entry]")).toHaveCount(23);
  await axe(page, "[data-library]");
});

test("a target that cannot be paid for is refused with the reason and no figure", async ({ page }) => {
  const panel = await open(page);
  await pane(page, "Limits");
  await panel.getByLabel("Goal", { exact: true }).selectOption("reach_target");
  await pane(page, "Plan");
  await expect(panel.locator('[data-refused="INFEASIBLE"]')).toBeVisible();
  await expect(panel.locator('[data-reason="TARGET_NEEDS_MORE_MONEY"]')).toContainText("million BDT");
  await expect(panel.locator("[data-hero]")).toHaveCount(0);
  await pane(page, "Limits");
  await panel.getByRole("spinbutton", { name: /^Largest investment/ }).fill("200000000");
  await page.keyboard.press("Enter");
  await pane(page, "Plan");
  await expect(panel.locator('[data-target="targetReached"]')).toBeVisible();
});

test("an approved year with gaps is refused as base year, with the way to the missing records", async ({ page }) => {
  const panel = await open(page);
  await pane(page, "Limits");
  await panel.locator("summary", { hasText: "Years looked at" }).click();
  await panel.getByRole("combobox", { name: "Base year" }).selectOption({ label: "FY2025-26 (demonstration)" });
  await pane(page, "Plan");
  await expect(panel.locator('[data-refused="REFUSED"]')).toBeVisible();
  await expect(panel.locator("[data-hero]")).toHaveCount(0);
  await expect(panel.locator('[data-reason="BASE_PERIOD_INCOMPLETE"]')).toBeVisible();
  await expect(panel.locator("[data-refused] a")).toHaveAttribute("href", /section=ledger/);
});

test("the cost curve, the years and the what-if table show the figures of the service", async ({ page }) => {
  const answer = page.waitForResponse(PLAN);
  const panel = await open(page, "&view=curve");
  const { curve, portfolio } = await (await answer).json();
  await expect(panel.locator('[data-cost-curve="alone"]')).toContainText("without a bar", { ignoreCase: true });
  await panel.locator("summary", { hasText: "Cost of each measure as a table" }).click();
  await expect(panel.locator("[data-cost-row]")).toHaveCount(curve.alone.length);
  const bars = panel.locator("[data-cost-curve]").getByRole("slider");
  await bars.focus();
  await page.keyboard.press("End");
  await expect(bars).toHaveAttribute("aria-valuetext", /tCO₂e/);
  await panel.getByRole("tab", { name: "One after another" }).click();
  await expect(panel.locator("[data-cost-row]")).toHaveCount(portfolio.measures.length);
  await axe(page, "[data-studio-view]");

  await panel.getByRole("tab", { name: "Year by year" }).click();
  await expect(panel.locator("[data-studio-view]")).toContainText("Scenario, not a forecast");
  await panel.locator("summary", { hasText: "Years as a table" }).click();
  await expect(panel.getByRole("row", { name: /^2030/ })).toContainText(Math.round(portfolio.target_year.scenario_kg / 1e4).toString().slice(0, 1));
  await axe(page, "[data-studio-view]");

  await panel.getByRole("tab", { name: "What if" }).click();
  await expect(panel.locator("[data-case]").first()).toContainText("Energy prices", { timeout: 20_000 });
  await expect(panel.locator("[data-studio-view]")).toContainText("These are cases, not probabilities.");
  await axe(page, "[data-studio-view]");
});

test("versions stay as they are, are compared, reviewed by a second person and exported as planning documents", async ({ page }) => {
  test.slow(); // two versions, an export, a printed document and a second person: many steps, each with its usual limit
  const panel = await open(page, "&view=versions");
  const ledger = async () => JSON.stringify((await ask(page, "/api/esg/periods")));
  const before = await ledger();
  // The answer may wait for a workspace that is being filled for another browser: SQLite has one writer. The page may not.
  const save = async (button: string) => {
    const answer = page.waitForResponse((r) => r.request().method() === "POST" && r.url().endsWith("/decarbonization/scenarios"));
    await panel.getByRole("button", { name: button }).click();
    expect((await answer).status()).toBe(201);
  };
  await panel.getByLabel("Name of the plan").fill("Low budget");
  await save("Save as a new plan");
  await expect(panel.locator('[data-version="1"]')).toBeVisible();

  await panel.locator("[data-budget-slider]").focus();
  await page.keyboard.press("End");
  await fresh(page);
  await panel.getByLabel("What changed, or why").fill("More money");
  await save("Save as version 2");
  await expect(panel.locator('[data-version="2"]')).toBeVisible();
  await expect(panel.locator('[data-version="1"]')).toContainText("Low budget, Version 1");

  await panel.getByLabel("First", { exact: true }).selectOption({ label: "Low budget, Version 1" });
  await panel.getByLabel("Second", { exact: true }).selectOption({ label: "Low budget, Version 2" });
  await expect(panel.locator("[data-comparison]")).toContainText("Only in the second");
  await panel.locator('[data-version="1"]').getByRole("button", { name: "Work it out again" }).click();
  await expect(panel).toContainText("same result");

  const download = page.waitForEvent("download");
  await panel.locator('[data-version="1"]').getByRole("button", { name: "Download CSV" }).click();
  expect((await download).suggestedFilename()).toContain("PLANNING-ONLY");

  await panel.locator('[data-version="1"]').getByRole("button", { name: "Read and print" }).click();
  const paper = panel.locator('[data-report-document="plan"]');
  await expect(paper).toContainText("Planning estimate");
  await expect(paper.locator('[data-illustrative="cost"]')).toBeVisible();
  await expect(paper.locator('[data-document-figure="change"]')).toContainText(/[-−]15\.4 %/);
  await axe(page, '[data-report-document="plan"]');
  await paper.getByRole("button", { name: "Close" }).click();

  await page.getByRole("tab", { name: "Reviewer", exact: true }).click();
  await open(page, "&view=versions");
  await page.locator('[data-version="1"]').getByRole("button", { name: "Review" }).click();
  await page.locator("[data-review-form]").getByLabel("What you checked").fill("Prices compared with the bills.");
  await page.locator("[data-review-form]").getByRole("button", { name: "Record the review" }).click();
  await expect(page.locator('[data-version="1"]')).toContainText("assumptions checked", { ignoreCase: true });
  expect(await ledger()).toBe(before);
});

test("without a connection or with an error no old plan stays as an answer, and trying again works", async ({ page }) => {
  const panel = await open(page);
  await page.route(PLAN, (route) => route.abort());
  await panel.locator("[data-budget-slider]").focus();
  await page.keyboard.press("Home");
  await expect(panel.getByRole("alert")).toBeVisible({ timeout: 20_000 });
  await expect(panel.locator("[data-hero]")).toHaveCount(0);
  await page.unroute(PLAN);
  await panel.getByRole("button", { name: "Try again" }).click();
  await expect(panel.locator("[data-plan-answer]")).toHaveText("0 of 19 measures");
});

test("Bangla, dark and without motion: the whole page speaks one language and stays inside the screen", async ({ page }) => {
  await page.emulateMedia({ colorScheme: "dark", reducedMotion: "reduce" });
  await page.addInitScript(() => localStorage.setItem("carbonos-theme", "dark"));
  const panel = await open(page, "", "bn");
  await expect(panel.locator("[data-plan-answer]")).toHaveText("19টির মধ্যে 12টি ব্যবস্থা");
  await expect(panel.locator("[data-planning-label]")).toContainText("পরিকল্পনার আনুমানিক মান");
  for (const view of ["খরচের রেখা", "বছর অনুযায়ী", "যদি বদলায়", "সংস্করণ"]) {
    await panel.getByRole("tab", { name: view }).click();
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  }
  await axe(page, '[data-workspace-section="decarbonization"]');
});

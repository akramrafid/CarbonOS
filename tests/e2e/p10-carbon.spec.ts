// P10: carbon projects with two invented projects. What is invented says so, no project carries a green sign, figures are those of the
// service, a second person decides, and the pages say plainly that nothing is registered, issued or verified here.
import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { onPageError } from "./page-errors";

const PARTS = ["overview", "place", "method", "case", "risk", "evidence", "monitoring", "review", "outside", "units", "whatif", "history"];
const VIEWS = ["projects", "units", "checks", "prices", "reviews", "methods"];
const base = () => test.info().project.use.baseURL ?? "http://127.0.0.1:3100";
const panel = (page: Page) => page.locator("[data-carbon]");
const as = async (page: Page, name: string) => {
  await page.getByRole("tab", { name, exact: true }).first().click();
  await expect(page.getByRole("tab", { name, exact: true }).first()).toHaveAttribute("aria-selected", "true");
  await expect(panel(page)).toBeVisible({ timeout: 30_000 });
};
const axe = async (page: Page, scope: string) => {
  await page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== "running"));
  const found = await new AxeBuilder({ page }).include(scope).analyze();
  expect(found.violations.map((v) => `${v.id}: ${v.nodes[0].html}`)).toEqual([]);
};
const noSidewaysScroll = async (page: Page) => expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
/** The green sign of the design system stands for "done and right". Nobody outside looked at these projects, so it may not appear. */
const noGreenSign = async (page: Page) => expect(await panel(page).locator('[class*="status-success"], [class*="viz-emerald"]').count()).toBe(0);
const answer = async (page: Page, part: RegExp, act: () => Promise<unknown>) => {
  const waiting = page.waitForResponse((r) => part.test(r.url()) && r.ok(), { timeout: 60_000 });
  await act();
  return (await waiting).json();
};

async function open(page: Page, query = "", language = "en") {
  await page.context().addCookies([{ name: "carbonos-lang", value: language, url: base() }]);
  await page.goto(`/platform/esg?section=carbon-projects${query}`);
  await expect(panel(page)).toBeVisible({ timeout: 60_000 });
}
async function part(page: Page, id: string) {
  await expect(page.locator("[data-project-open]")).toBeVisible({ timeout: 30_000 });
  const wide = page.locator(`[data-part="${id}"]`);
  if (await wide.isVisible()) await wide.click();
  else await page.locator('nav select').last().selectOption(id);
  await expect(page.locator(`[data-project-part="${id}"]`)).toBeVisible({ timeout: 30_000 });
}
/** An own demonstration workspace with the two invented projects, as the data contributor. */
async function examples(page: Page) {
  await open(page);
  await expect(page.getByText("No project yet")).toBeVisible({ timeout: 30_000 });
  await as(page, "Contributor");
  const loaded = await answer(page, /carbon\/demonstration/, () => page.locator("[data-load-example]").click());
  await expect(page.locator("[data-project]")).toHaveCount(2, { timeout: 60_000 });
  return loaded as { projects: string[]; tried: { what: string; refused: boolean }[] };
}

test("the example says what it is, its figures are those of the service, and nothing about it looks verified", async ({ page }) => {
  test.setTimeout(240_000);
  const problems: string[] = [];
  onPageError(page, (m) => problems.push(m));
  const loaded = await examples(page);
  await expect(page.locator("[data-tried] li")).toHaveCount(4);
  await expect(page.locator("[data-refused]").filter({ hasText: /: Refused$/ })).toHaveCount(4);
  await expect(page.locator("[data-validated]")).toHaveAttribute("data-validated", "0");
  await expect(page.locator("[data-project] [data-example]")).toHaveCount(2);
  await noGreenSign(page);

  const detail = await answer(page, new RegExp(`projects/${loaded.projects[0]}$`), () => page.locator(`[data-project="${loaded.projects[0]}"]`).getByRole("button").click());
  await expect(page.locator("[data-project-open]")).toContainText("no outside body has looked at it");
  await expect(page.locator('[data-amount="none"]')).toHaveText("Not calculated here");
  for (const x of ["VALIDATION", "VERIFICATION"]) await expect(page.locator(`[data-outside="${x}"]`)).toHaveAttribute("data-state", "NONE_RECORDED");
  const ahead = detail.steps.find((s: { to: string }) => s.to === "UNDER_INTERNAL_REVIEW");
  expect(ahead.blockers.length).toBeGreaterThan(0);
  await expect(page.locator("[data-blocker]")).toHaveCount(ahead.blockers.length);
  await expect(page.locator('[data-form="step"]')).toHaveCount(0);

  // The address holds the place: after a reload the same part is open.
  await part(page, "method");
  await expect(page.locator('[data-verdict="INSUFFICIENT_EVIDENCE"]')).toBeVisible();
  await page.reload();
  await expect(page.locator('[data-project-part="method"]')).toBeVisible({ timeout: 60_000 });

  // Units: simulated, a prefix that no registry uses, and sums that are those of the service.
  const units = await answer(page, /carbon\/units\?project_id/, () => part(page, "units"));
  await expect(page.locator('[data-units="SIMULATED"]')).toBeVisible();
  const lot = units.items[0];
  expect(lot.prefix).toMatch(/^SIM-/);
  await expect(page.locator(`[data-lot="${lot.id}"] [data-sum="LEFT"] dd`)).toContainText(String(lot.left_quantity));
  await expect(page.locator(`[data-lot="${lot.id}"] [data-sum="RETIRED"] dd`)).toContainText(String(lot.retired_quantity));
  await expect(page.locator("[data-strip] [data-kind]")).toHaveCount(2);
  await noGreenSign(page);

  // The same bill in two projects is found, and the page says what it did not compare.
  await open(page, "&view=checks");
  await expect(panel(page)).toContainText("Two projects use the same evidence.");
  await expect(page.locator("[data-scope]")).toContainText("No registry was asked");
  await open(page, "&view=prices");
  await expect(page.locator('[data-prices="UNAVAILABLE"]')).toContainText("No price is available");
  await open(page, "&view=methods");
  await expect(page.locator('[data-method-state="PROPOSED"]').first()).toContainText("Proposal, not approved");
  expect(problems).toEqual([]);
});

test("a project from its first description to the units, with two people", async ({ page }) => {
  test.setTimeout(300_000);
  await examples(page);
  await page.getByRole("button", { name: "New project" }).click();
  const form = page.locator('[data-form="project"]');
  await form.locator('[name="name"]').fill("Biogas at the mill");
  await form.locator('[name="category"]').selectOption("METHANE");
  await form.locator('[name="start_date"]').fill("2026-01-01");
  await form.getByLabel("Name", { exact: true }).last().fill("Shapla Textiles (fictional)");
  await axe(page, '[data-form="project"]');
  await form.locator('button[type="submit"]').click();
  await expect(page.getByRole("heading", { name: "Biogas at the mill" })).toBeVisible({ timeout: 30_000 });
  await expect(page.locator('[data-record="PROJECT"][data-record-state="WAITING"]')).toBeVisible();
  await expect(page.locator('[data-form="decision"]')).toHaveCount(0); // the contributor wrote it

  // The next step stays closed until somebody else accepted the description.
  await expect(page.locator('[data-blocker="DESCRIPTION_NOT_ACCEPTED"]')).toBeVisible();
  await as(page, "Reviewer");
  const decision = page.locator('[data-form="decision"]');
  await decision.locator('[name="comment"]').fill("Compared with the plans.");
  await decision.getByRole("button", { name: "Accept" }).click();
  await expect(page.locator('[data-record="PROJECT"][data-record-state="ACCEPTED"]')).toBeVisible({ timeout: 30_000 });
  await as(page, "Contributor");
  await page.locator('[data-form="step"] [name="reason"]').fill("The description is accepted.");
  await page.locator('[data-form="step"] button[type="submit"]').click();
  await expect(page.locator('[data-step="IN_PREPARATION"]')).toHaveAttribute("data-place", "now", { timeout: 30_000 });

  // Answers without evidence are kept as statements. They do not make a methodology fit.
  await part(page, "method");
  await page.getByLabel("Methodology", { exact: true }).selectOption({ label: await page.locator("option", { hasText: "A6.4-AMM-001" }).textContent() ?? "" });
  const answers = page.locator('[data-form="method"] select');
  for (let i = 0; i < await answers.count(); i += 1) await answers.nth(i).selectOption("yes");
  await page.locator('[data-form="method"] button[type="submit"]').click();
  await expect(page.locator('[data-record="METHOD"]')).toBeVisible({ timeout: 30_000 });
  await expect(page.locator('[data-verdict="INSUFFICIENT_EVIDENCE"], [data-verdict="REQUIRES_SPECIALIST_REVIEW"], [data-verdict="NOT_APPLICABLE"]')).toBeVisible();

  // A block without the simulated prefix is refused in the demonstration; the author cannot confirm, the reviewer can.
  await part(page, "units");
  await page.getByRole("button", { name: "Record a block" }).click();
  const lot = page.locator('[data-form="lot"]');
  for (const [name, value] of Object.entries({ programme: "EXAMPLE PROGRAMME", registry_reference: "SIM-P2", issuance_reference: "SIM-B2", prefix: "REAL-", holder: "Shapla Textiles (fictional)", first_no: "1", last_no: "100", quantity: "100", vintage_start: "2026-01-01", vintage_end: "2026-12-31" })) await lot.locator(`[name="${name}"]`).fill(value);
  await lot.locator('button[type="submit"]').click();
  await expect(lot.getByRole("alert")).toBeVisible({ timeout: 30_000 });
  await lot.locator('[name="prefix"]').fill("SIM-BIOGAS-");
  await axe(page, '[data-form="lot"]');
  await lot.locator('button[type="submit"]').click();
  await expect(page.locator('[data-lot-state="WAITING"]')).toBeVisible({ timeout: 30_000 });
  await expect(page.locator('[data-form="lot-decision"]')).toHaveCount(0);
  await as(page, "Reviewer");
  await page.locator('[data-form="lot-decision"] [name="comment"]').fill("Compared with the document.");
  await page.locator('[data-form="lot-decision"]').getByRole("button", { name: "Accept" }).click();
  await expect(page.locator('[data-lot-state="ACCEPTED"] [data-sum="LEFT"] dd')).toContainText("100 t", { timeout: 30_000 });
  await noGreenSign(page);

  // A calculation is a scenario and says so.
  await part(page, "whatif");
  for (const [name, value] of Object.entries({ price: "10", quantity_t: "1000", delivered_pct: "100", cost_each: "2", cost_yearly: "0", fee_pct: "0", first_cost: "0", discount_pct: "0", years: "2" })) await page.locator(`[data-form="whatif"] [name="${name}"]`).fill(value);
  await page.locator('[data-form="whatif"] button[type="submit"]').click();
  await expect(page.locator("[data-result]")).toContainText("16,000", { timeout: 30_000 }); // 1000 t x (10 - 2) x 2 years
  await expect(page.locator("[data-scenario-label]")).toHaveText("Scenario, not expected income");

  await part(page, "history");
  await expect(page.locator('[data-event="ACCEPTED"]')).toHaveCount(2, { timeout: 30_000 });
});

test("the auditor may decide and is never offered to enter something", async ({ page }) => {
  test.setTimeout(120_000);
  const { projects } = await examples(page);
  await as(page, "Auditor");
  await expect(page.locator("[data-project]")).toHaveCount(2, { timeout: 30_000 });
  await expect(page.getByRole("button", { name: "New project" })).toHaveCount(0);
  for (const id of ["overview", "method", "case", "risk", "evidence", "monitoring", "outside", "units"]) {
    await open(page, `&project=${projects[0]}&part=${id}`);
    await expect(page.locator(`[data-project-part="${id}"]`)).toBeVisible({ timeout: 30_000 });
    await expect(page.getByRole("button", { name: /^(Change|Link evidence|Add a period|Write a report|Freeze a file|Record a block|Record what the registry did|Save the .*)$/ })).toHaveCount(0);
  }
});

test("the keyboard reaches every view and every part", async ({ page }) => {
  test.setTimeout(120_000);
  await examples(page);
  const tabs = panel(page).getByRole("tab");
  await tabs.first().focus();
  await page.keyboard.press("ArrowRight");
  await expect(tabs.nth(1)).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator('[data-carbon-view="units"]')).toBeVisible({ timeout: 30_000 });
  await page.keyboard.press("ArrowLeft");
  await page.keyboard.press("Enter");
  const first = page.locator("[data-project]").first().getByRole("button");
  await first.focus();
  await page.keyboard.press("Enter");
  await expect(page.locator("[data-project-open]")).toBeVisible({ timeout: 30_000 });
  const details = page.locator('[data-record="PROJECT"]').getByRole("button", { name: /Versions and comments/ });
  await details.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("dialog")).toBeVisible();
  await axe(page, "dialog");
  await page.keyboard.press("Escape");
  await expect(details).toBeFocused();
});

for (const [language, theme] of [["bn", "dark"], ["en", "light"], ["bn", "light"], ["en", "dark"]] as const) {
  test(`every view and part in ${language}, ${theme}: nothing sticks out, nothing fails the accessibility check, no text is missing`, async ({ page }) => {
    test.setTimeout(300_000);
    const missing: string[] = [];
    page.on("console", (m) => { if (/missing/i.test(m.text())) missing.push(m.text()); });
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.addInitScript((t) => localStorage.setItem("carbonos-theme", t), theme);
    const { projects } = await examples(page);
    const look = async () => {
      await noSidewaysScroll(page);
      await noGreenSign(page);
      await axe(page, "[data-carbon]");
      if (language === "bn") expect(await panel(page).innerText()).not.toMatch(/[০-৯]/); // Latin digits, as everywhere
    };
    for (const id of VIEWS) {
      await open(page, `&view=${id}`, language);
      await expect(page.locator(`[data-carbon-view="${id}"]`)).toBeVisible({ timeout: 30_000 });
      await expect(panel(page).locator("[aria-busy='true']")).toHaveCount(0, { timeout: 30_000 });
      await look();
    }
    await open(page, `&project=${projects[0]}`, language);
    for (const id of PARTS) {
      await part(page, id);
      await expect(panel(page).locator("[aria-busy='true']")).toHaveCount(0, { timeout: 30_000 });
      await look();
    }
    expect(missing).toEqual([]);
  });
}

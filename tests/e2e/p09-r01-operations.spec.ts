// P09-R01: checks by a timer, retention, people of single facilities, the way through the incidents and the early requests of the page.
import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const base = () => test.info().project.use.baseURL ?? "http://127.0.0.1:3100";
const axe = async (page: Page, scope: string) => {
  await page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== "running"));
  const found = await new AxeBuilder({ page }).include(scope).analyze();
  expect(found.violations.map((v) => `${v.id}: ${v.nodes[0].html}`)).toEqual([]);
};
const as = async (page: Page, name: string) => {
  await page.getByRole("tab", { name, exact: true }).first().click();
  await expect(page.getByRole("tab", { name, exact: true }).first()).toHaveAttribute("aria-selected", "true");
};
async function open(page: Page, query: string, ready = "[data-monitoring-view]") {
  await page.context().addCookies([{ name: "carbonos-lang", value: "en", url: base() }]);
  await page.goto(`/platform/esg?section=${query}`);
  await expect(page.locator(ready).first()).toBeVisible({ timeout: 60_000 });
}
async function factory(page: Page) {
  await open(page, "monitoring");
  await as(page, "Contributor");
  await page.locator("[data-load-simulation]").click();
  await expect(page.locator("[data-flow]")).toBeVisible({ timeout: 60_000 });
}

test("a check by the timer opens the incidents, writes its notices to a file and can be switched off", async ({ page }) => {
  test.setTimeout(240_000);
  await factory(page);
  await open(page, "monitoring&view=incidents", "[data-watch]");
  const panel = page.locator("[data-watch]");
  await expect(panel).toHaveAttribute("data-watch", "OFF");
  await expect(page.locator("[data-incident]")).toHaveCount(0);
  await panel.getByRole("button", { name: "Set up" }).click();
  await panel.getByLabel("Write a notice for").selectOption("medium");
  await axe(page, "[data-watch]");
  await panel.getByRole("button", { name: "Switch on" }).click();
  await expect(panel).not.toHaveAttribute("data-watch", "OFF");
  // Nobody presses "Check": the program of its own does it.
  await expect(async () => {
    await page.reload();
    await expect(page.locator("[data-incident]")).toHaveCount(3, { timeout: 5_000 });
  }).toPass({ timeout: 90_000 });
  await panel.locator("[data-watch-runs] summary").click();
  await expect(panel.locator('[data-run="DONE"]').first()).toContainText("3");
  await panel.locator("[data-notices] summary").click();
  await expect(panel.locator('[data-notice="DELIVERED"]')).toHaveCount(3);
  await expect(panel).toContainText("Nobody receives an email, a message or a call.");
  await axe(page, "[data-watch]");
  await panel.getByRole("button", { name: "Change" }).click();
  await panel.getByRole("button", { name: "Switch off" }).click();
  await expect(panel).toHaveAttribute("data-watch", "OFF");

  // From one incident to the next, the most important first, without going back to the list.
  await page.locator('[data-incident="IMPOSSIBLE"]').getByRole("button").click();
  const drawer = page.getByRole("dialog");
  await expect(drawer).toContainText("1 of 3");
  await expect(drawer.getByRole("button", { name: "Previous" })).toBeDisabled();
  await drawer.getByRole("button", { name: "Next" }).click();
  await expect(drawer).toContainText("2 of 3");
  await drawer.getByRole("button", { name: "Next" }).click();
  await expect(drawer.getByRole("button", { name: "Next" })).toBeDisabled();
});

test("a retention policy needs two people, an archive can be checked, and no reading disappears", async ({ page }) => {
  test.setTimeout(180_000);
  await factory(page);
  await open(page, "monitoring&view=devices", "[data-retention]");
  await as(page, "Administrator");
  const keep = page.locator("[data-retention]");
  const show = async () => { // it may still be open after a change of the role
    await expect(keep.getByRole("button", { name: "Show" }).or(keep.locator("[data-policy]"))).toBeVisible({ timeout: 30_000 });
    if (await keep.getByRole("button", { name: "Show" }).count()) await keep.getByRole("button", { name: "Show" }).click();
    await expect(keep.locator("[data-policy]")).toBeVisible({ timeout: 30_000 });
  };
  await show();
  await expect(keep.locator('[data-policy="none"]')).toContainText("Every reading is kept");
  await expect(keep.locator("[data-never-deletes]")).toContainText("Nothing here deletes a reading");
  const before = await keep.locator("tbody td").nth(1).innerText();
  await keep.getByRole("button", { name: "Propose a policy" }).click();
  const form = keep.locator('[data-form="retention"]');
  await form.locator('[name="archive"]').fill("7");
  await form.locator('[name="reason"]').fill("Test of the archive");
  await axe(page, "[data-retention]");
  await form.locator('button[type="submit"]').click();
  await expect(keep.locator("[data-proposal]")).toBeVisible();
  await expect(keep.locator("[data-proposal]").getByRole("button", { name: "Approve" })).toHaveCount(0); // who proposed it cannot approve it
  await as(page, "Reviewer");
  await show();
  await keep.locator("[data-proposal]").getByLabel("Why").fill("Seven days are enough here");
  await keep.locator("[data-proposal]").getByRole("button", { name: "Approve" }).click();
  await expect(keep.locator('[data-policy="1"]')).toBeVisible();
  await as(page, "Administrator");
  await show();
  await keep.getByRole("button", { name: /^Archive:/ }).first().click();
  await expect(keep.locator("[data-archive]")).toHaveCount(1, { timeout: 60_000 });
  await keep.locator("[data-archive]").getByRole("button").click();
  await expect(keep.locator("[data-archive]")).toContainText("Whole, same as here", { timeout: 30_000 });
  expect(await keep.locator("tbody td").nth(1).innerText()).toBe(before);
  await axe(page, "[data-retention]");
});

test("somebody limited to one facility sees that facility, and the workspace says so", async ({ page }) => {
  test.setTimeout(180_000);
  await factory(page);
  await as(page, "Administrator");
  await open(page, "team", "[data-facility-access]");
  await expect(page.locator("[data-facility-access]").first()).toBeVisible({ timeout: 30_000 });
  const row = page.getByRole("row").filter({ hasText: "Data contributor" }).filter({ has: page.locator("[data-facility-access]") }).first();
  await row.locator("[data-facility-access]").getByRole("button").click();
  const form = page.locator("[data-facility-form]");
  await form.locator('input[value="ASSIGNED"]').check();
  const boxes = form.getByRole("checkbox");
  expect(await boxes.count()).toBeGreaterThan(1);
  const name = (await form.locator("fieldset label").first().innerText()).trim();
  for (let i = 0; i < await boxes.count(); i += 1) await boxes.nth(i).setChecked(i === 0);
  await axe(page, "dialog");
  await form.locator('button[type="submit"]').click();
  await expect(form).toHaveCount(0);
  await expect(page.locator('[data-facility-access="ASSIGNED"]')).toContainText(name);

  await as(page, "Contributor");
  await open(page, "monitoring");
  const facility = page.getByRole("combobox", { name: "Facility", exact: true });
  await expect(facility.locator("option")).toHaveCount(1, { timeout: 30_000 });
  await expect(facility.locator("option")).toContainText(name);
  await open(page, "ledger", "main");
  await expect(page.locator("main")).toContainText("Industrial Monitoring", { timeout: 30_000 });
  await expect(page.locator("main table")).toHaveCount(0); // lists of the whole organisation stay closed
});

test("what the page asks for early is not asked again", async ({ page }) => {
  test.setTimeout(180_000);
  await factory(page);
  for (const view of ["site", "meter", "incidents", "compare"]) {
    const asked: string[] = [];
    const note = (r: { method(): string; url(): string }) => { if (r.method() === "GET" && /\/api\/esg\/meters/.test(r.url())) asked.push(r.url().replace(/^.*\/api/, "/api")); };
    page.on("request", note);
    await open(page, `monitoring&view=${view}`);
    await expect(page.locator(`[data-monitoring-view="${view}"]`)).toBeVisible();
    await page.waitForLoadState("networkidle");
    page.off("request", note);
    expect(asked.length).toBeGreaterThan(1);
    expect(asked.filter((u, i) => asked.indexOf(u) !== i), view).toEqual([]);
  }
});

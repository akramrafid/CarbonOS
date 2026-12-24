// P05: Climate Intelligence on the demonstration data. An estimate always comes with its range and its limits, a missing
// month is named and not filled, and a flag is checked, discussed and closed by people without touching the ledger.
import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const base = () => test.info().project.use.baseURL ?? "http://127.0.0.1:3100";
const API = process.env.E2E_API_URL ?? "http://127.0.0.1:8100";

async function open(page: Page, query = "", language = "en") {
  await page.context().addCookies([{ name: "carbonos-lang", value: language, url: base() }]);
  await page.goto(`/platform/esg?section=climate${query}`);
  const panel = page.locator('[data-workspace-section="climate"]');
  await expect(panel.locator("[data-climate-view]")).toBeVisible({ timeout: 60_000 });
  return panel;
}
const axe = async (page: Page, scope: string) => {
  // Colours are measured when nothing is still fading in.
  await page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== "running"));
  const found = await new AxeBuilder({ page }).include(scope).analyze();
  expect(found.violations.map((v) => `${v.id}: ${v.nodes[0].html}`)).toEqual([]);
};
/** A request with the session of the open page. */
const ask = (page: Page, path: string) => page.evaluate(async ([api, address]) => {
  const s = JSON.parse(sessionStorage.getItem("carbonos.esg.demo_session")!);
  const token = s.personas?.[s.active_persona || "owner"]?.token || s.access_token;
  return (await fetch(api + address, { headers: { Authorization: `Bearer ${token}`, "X-Organization-Id": s.tenant_id } })).json();
}, [API, path]);

test("an estimate comes with range, history, method and limits, and the chart is read with the keyboard", async ({ page }) => {
  const panel = await open(page);
  const answer = panel.locator('[data-forecast="FORECAST"]');
  await expect(answer).toBeVisible({ timeout: 30_000 });
  await expect(panel.locator("[data-suggested]")).toContainText("Shapla Spinning Mill"); // nobody chose it, and the page says so
  await expect(answer).toContainText("Model estimate");
  await expect(answer.locator("[data-estimate-value]")).toContainText("≈ 279");
  await expect(answer.locator("[data-estimate-range]")).toHaveText("Probably between 276 and 281 tCO₂e");
  await expect(answer).toContainText("not reported emissions");
  await expect(answer.locator("[data-history-quality]")).toContainText("24 of 24 needed months");
  await expect(answer.locator("[data-limits]")).toContainText("not been tested on factories in Bangladesh");
  await expect(answer.locator('[data-method-comparison="LOWER_PAST_ERROR"]')).toContainText("Simple: same month last year");

  const chart = answer.getByRole("slider");
  await chart.focus();
  await page.keyboard.press("End");
  await expect(chart).toHaveAttribute("aria-valuetext", /Dec 2026: Estimate ≈ 244 tCO₂e \(240 – 248\)/);
  await page.keyboard.press("ArrowLeft");
  await expect(answer.locator("[data-reading]")).toContainText("Nov 2026");
  await page.keyboard.press("Home");
  await expect(chart).toHaveAttribute("aria-valuetext", /Jul 2024: 267\.6 tCO₂e/);
  await answer.getByText("Show the figures as a table").click();
  await expect(answer.getByRole("row", { name: /Dec 2026/ })).toContainText("≈ 244");

  await answer.getByRole("button", { name: "Data and method" }).click();
  const drawer = page.locator("[data-method-drawer]");
  await expect(drawer).toContainText("carbonos-forecast-1/fading_growth_1_0.7@1");
  await expect(drawer).toContainText("±15.01 % (95 %)");
  await axe(page, "[data-method-drawer]");
  await page.keyboard.press("Escape");
  await axe(page, '[data-workspace-section="climate"]');
});

test("where the history cannot carry a forecast, the page says why and shows no estimate", async ({ page }) => {
  const panel = await open(page);
  await panel.getByRole("button", { name: "Why not the whole organisation?" }).click();
  const refused = panel.locator('[data-forecast="DECLINED"]');
  await expect(refused.locator('[data-reason="TOO_FEW_MONTHS_IN_PART"]')).toContainText("23 complete months in a row, 24 are needed. Open: Jun 2026 (no record)");
  await expect(panel.locator("[data-estimate-value], [data-estimate]")).toHaveCount(0);
  await expect(refused.locator("[data-missing]")).toHaveCount(1);
  await panel.getByLabel("Figure", { exact: true }).selectOption("scope1");
  await expect(panel.locator('[data-reason="NOT_MONTHLY"]').first()).toContainText("does not divide a longer record into invented months");
  await panel.getByLabel("Figure", { exact: true }).selectOption("scope3");
  await expect(panel.locator('[data-reason="SCOPE3_NOT_MONTHLY"]')).toBeVisible();
  await panel.getByLabel("Figure", { exact: true }).selectOption("scope2_location");
  await panel.getByRole("button", { name: /^Show Shapla Spinning Mill/ }).click();
  await expect(panel.locator('[data-forecast="FORECAST"]')).toBeVisible();
  await panel.getByLabel("Months ahead", { exact: true }).selectOption("12");
  await expect(panel.locator('[data-reason="HORIZON_TOO_LONG"]')).toContainText("Twelve months need 36");
  await page.reload(); // the choice is in the address
  await expect(panel.locator('[data-reason="HORIZON_TOO_LONG"]')).toBeVisible({ timeout: 60_000 });
});

test("a flag is found, looked into and closed, and no emission changes", async ({ page }) => {
  const panel = await open(page, "&view=alerts");
  await expect(panel.locator("[data-last-check]")).toHaveText("The records have not been checked yet.");
  await expect(panel).toContainText("Nobody has checked the records yet");
  const periods = await ask(page, "/api/esg/periods?limit=200");
  const totals = () => Promise.all(periods.items.map((p: any) => ask(page, `/api/esg/periods/${p.id}/calculations/latest`).then((r) => [r.id, r.total_location_based_kg])));
  const before = await totals();

  await panel.getByRole("button", { name: "Check the records now" }).click();
  await expect(panel.getByRole("status").filter({ hasText: "3 new flags" })).toBeVisible();
  await expect(panel.locator("[data-alert]")).toHaveCount(3);
  await expect(panel.locator("[data-timeline] button")).toHaveCount(3);
  await panel.getByLabel("Importance", { exact: true }).selectOption("low");
  await expect(panel.locator("[data-alert]")).toHaveCount(1);
  await panel.getByLabel("Importance", { exact: true }).selectOption("");

  await panel.locator("[data-alert]").getByRole("button", { name: /Natural gas, Feb 2026/ }).click();
  const drawer = page.locator("[data-alert-drawer]");
  await expect(drawer.locator("[data-alert-why]")).toContainText("Missing is not zero, so nothing was filled in.");
  await expect(drawer).toContainText("between 103,000 and 154,000 m³");
  await expect(drawer.locator("[data-expected]")).toHaveCount(1);
  await axe(page, "[data-alert-drawer]");
  await drawer.locator('[data-act="investigate"]').click();
  await expect(drawer.locator('[data-alert-status="INVESTIGATING"]')).toBeVisible();
  await drawer.locator('[data-act="resolve"]').click(); // no reason given: nothing is sent
  await expect(drawer.locator("textarea")).toBeFocused();
  await expect(drawer.locator('[data-alert-status="INVESTIGATING"]')).toBeVisible();
  await drawer.locator("textarea").fill("The bill was lost. The supplier sends a copy.");
  await drawer.locator('[data-act="resolve"]').click();
  await expect(drawer.locator('[data-alert-status="RESOLVED"]')).toBeVisible();
  await expect(drawer.locator("[data-alert-history] li")).toHaveCount(2);
  await expect(drawer.locator("[data-alert-history]")).toContainText("The supplier sends a copy");
  await page.keyboard.press("Escape");
  await expect(drawer).toHaveCount(0); // while it closes, the page has the status twice
  await expect(panel.locator('[data-alert-status="RESOLVED"]')).toBeVisible();
  await panel.getByRole("button", { name: "Check the records now" }).click();
  await expect(panel.getByRole("status").filter({ hasText: "0 new flags" })).toBeVisible(); // a decided flag does not come back
  expect(await totals()).toEqual(before);
  await axe(page, '[data-workspace-section="climate"]');
});

test("an auditor reads everything and changes nothing", async ({ page }) => {
  await open(page);
  await page.getByRole("tab", { name: "Auditor" }).click();
  const panel = page.locator('[data-workspace-section="climate"]');
  await expect(panel.locator('[data-forecast="FORECAST"]')).toBeVisible({ timeout: 60_000 });
  await expect(panel.getByRole("button", { name: "Save this estimate" })).toHaveCount(0);
  await panel.getByRole("tab", { name: "Unusual records" }).click();
  await expect(panel.locator("[data-last-check]")).toBeVisible();
  await expect(panel.getByRole("button", { name: "Check the records now" })).toHaveCount(0);
});

test("a saved estimate is listed for comparison, with the state of the data and the models", async ({ page }) => {
  const panel = await open(page);
  await panel.getByRole("button", { name: "Save this estimate" }).click();
  await expect(panel.getByRole("status").filter({ hasText: "The estimate is saved" })).toBeVisible();
  await expect(panel.getByRole("button", { name: "Save this estimate" })).toHaveCount(0);
  await panel.getByRole("tab", { name: "How well it works" }).click();
  await expect(panel.locator("[data-saved-forecasts]")).toContainText("nothing to compare yet");
  await expect(panel.locator("[data-models]")).toContainText("The running program is the tested one.");
  await expect(panel.locator("[data-models]")).toContainText("not checked from outside");
  await expect(panel.locator("[data-planted] li")).toHaveCount(9);
  await axe(page, '[data-workspace-section="climate"]');
});

test("the whole section is in Bangla, also after a switch of the language", async ({ page }) => {
  const panel = await open(page, "", "bn");
  await expect(panel.locator("[data-estimate-value]")).toContainText("≈ 279", { timeout: 30_000 }); // the same digits
  await expect(panel).toContainText("মডেলের আনুমানিক মান");
  for (const tab of await panel.getByRole("tab").all()) await expect(tab).toHaveText(/[ঀ-৿]/);
  await page.getByRole("button", { name: /English|EN/ }).first().click();
  await expect(panel).toContainText("Model estimate");
});

test("the service cannot be reached: no figure is shown", async ({ page }) => {
  await page.route("**/api/esg/climate/**", (route) => route.abort());
  const panel = await open(page);
  await expect(panel.locator('[data-state-view="offline"]')).toBeVisible();
  await expect(panel.locator("[data-estimate-value], [data-time-chart]")).toHaveCount(0);
});

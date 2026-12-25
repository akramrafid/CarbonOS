// What the demonstration does when something goes wrong: the service stops or is slow, the network is slow, the page is
// reloaded. F-numbers refer to docs/carbonos-v4/p00/08_END_TO_END_DEMO_TEST_PLAN.md. The rule in all of them: no figure
// appears that the service did not send.
import { test, expect, type Page } from "@playwright/test";

const API = `${process.env.E2E_API_URL ?? "http://127.0.0.1:8100"}/**`;
const UNREACHABLE = /The accounting service cannot be reached\. Nothing was changed or estimated\./;

async function readSampleBill(page: Page) {
  await page.goto("/platform/esg?section=evidence&view=intake");
  await page.getByRole("button", { name: "Use the sample bill" }).click();
  await expect(page.getByText(/Sample bill selected:/)).toBeVisible({ timeout: 15_000 });
  await page.getByRole("button", { name: "Read the bill" }).click();
  await expect(page.locator('[data-intake-step="check"]')).toBeVisible({ timeout: 30_000 });
}

async function confirmAll(page: Page) {
  const waiting = page.locator("[data-value]:not([data-state='verified']) [data-confirm-value]");
  for (let left = await waiting.count(); left > 0; left -= 1) {
    await waiting.first().click();
    await expect(waiting).toHaveCount(left - 1);
  }
}

/** The button in the header; a phone has the choice in the account menu. */
async function useDark(page: Page) {
  const button = page.getByRole("button", { name: "Use dark theme" });
  if (await button.isVisible()) return button.click();
  await page.locator("[popovertarget=account-menu]").click();
  await page.locator("#account-menu").getByRole("radio").nth(1).click();
  await page.keyboard.press("Escape");
}

const theme = (page: Page) => page.evaluate(() => document.documentElement.classList.contains("dark"));

test("F-02: the service stops while a bill is checked; a plain message within 2 s, and the retry works", async ({ page }) => {
  await readSampleBill(page);
  const row = page.locator('[data-value="energy.kwh.total"]');
  await page.route(API, (route) => route.abort("connectionrefused"));
  await row.locator("[data-confirm-value]").click();
  await expect(page.getByText(UNREACHABLE)).toBeVisible({ timeout: 2_000 });
  await expect(row).not.toHaveAttribute("data-state", "verified");
  await expect(row).toContainText("158,400 kWh"); // what the service sent before it stopped

  await page.unroute(API);
  await row.locator("[data-confirm-value]").click();
  await expect(row).toHaveAttribute("data-state", "verified");
  await expect(page.getByText(UNREACHABLE)).toHaveCount(0);
});

test("F-03: a service that needs 10 s leaves the page usable and gets one submission", async ({ page }) => {
  test.setTimeout(90_000);
  await readSampleBill(page);
  await confirmAll(page);
  await page.getByRole("button", { name: "Continue", exact: true }).click();
  let posts = 0;
  await page.route("**/api/esg/bills/*/post", async (route) => {
    posts += 1;
    await new Promise((resolve) => setTimeout(resolve, 10_000));
    await route.continue();
  });
  const send = page.getByRole("button", { name: "Add to the ledger and send for review" });
  await send.dblclick();
  await expect(page.getByRole("button", { name: "Sending…" })).toBeDisabled();
  await useDark(page); // the rest of the page still answers
  await expect.poll(() => theme(page)).toBe(true);
  await expect(page.locator('[data-intake-sent] [data-status="SUBMITTED"]')).toHaveCount(1, { timeout: 20_000 });
  expect(posts).toBe(1);
});

test("F-04: on a slow mobile network the first workspace figures appear within 8 s", async ({ page, browserName }) => {
  test.skip(browserName !== "chromium", "network limits need the Chromium protocol");
  test.setTimeout(60_000);
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("Network.enable");
  // 1.6 Mbit/s with 150 ms delay, the usual "slow 4G / fast 3G" limits. Packet loss cannot be set for HTTP here.
  await cdp.send("Network.emulateNetworkConditions", { offline: false, latency: 150, downloadThroughput: 1.6e6 / 8, uploadThroughput: 750e3 / 8 });
  const start = Date.now();
  await page.goto("/platform/esg", { waitUntil: "commit" });
  await expect(page.locator("[data-cc-total=ready]")).toBeVisible({ timeout: 40_000 });
  const ms = Date.now() - start;
  test.info().annotations.push({ type: "first figures (ms)", description: String(ms) });
  console.log(`F-04 first figures: ${ms} ms`);
  expect(ms).toBeLessThan(8_000);
});

// The total of all scopes comes from the calculation itself, so this is the only request it depends on.
for (const [part, address] of [["calculation", "**/api/esg/periods/*/calculations/latest"]]) {
  test(`when the ${part} cannot be read, no total is shown instead of a lower one`, async ({ page }) => {
    await page.route(address, (route) => route.fulfill({ status: 503, json: { detail: "The service is busy" } }));
    await page.goto("/platform/esg");
    await expect(page.locator("[data-cc-total=failed]")).toHaveText("Total not shown: part of the data could not be read", { timeout: 30_000 });
    await expect(page.locator("[data-command-center]")).not.toContainText("100.0%");
    // Every period says that it was not loaded; none claims that nothing was recorded.
    const periods = page.getByRole("table", { name: /By reporting period/ });
    await expect(periods.locator("[data-chart-row]").first()).toContainText("not loaded");
    await expect(periods).not.toContainText("no record");
    await expect(page.locator("[data-command-center]")).not.toContainText("no calculation run for this period yet");
    await page.unroute(address);
    await page.reload();
    await expect(page.locator("[data-cc-total=ready]")).toContainText("tCO₂e", { timeout: 30_000 });
  });
}

test("F-06: a reload keeps the place, the choices, the language and the theme", async ({ page }) => {
  test.setTimeout(60_000);
  await page.goto("/platform/esg");
  await useDark(page);
  await page.getByRole("button", { name: "বাংলায় দেখুন" }).click();
  await page.getByLabel("প্রতিষ্ঠান বা কারখানা").or(page.getByRole("combobox").nth(1)).first().selectOption({ label: "Shapla Dyeing Unit (fictional)" });
  await page.getByRole("combobox").first().selectOption({ index: 1 });
  const choices = () => page.getByRole("combobox").evaluateAll((all) => all.slice(0, 2).map((s) => (s as HTMLSelectElement).selectedOptions[0].text));
  const before = await choices();
  await page.reload();
  await expect(page.locator("[data-command-center]")).toBeVisible({ timeout: 15_000 });
  expect(await choices()).toEqual(before);
  expect(await theme(page)).toBe(true);
  await expect(page.locator("html")).toHaveAttribute("lang", "bn");

  await page.getByRole("button", { name: "View in English" }).click();
  await readSampleBill(page);
  await confirmAll(page);
  await page.getByRole("button", { name: "Continue", exact: true }).click();
  await expect(page.locator("[data-intake-preview]")).toBeVisible();
  await page.reload();
  await expect(page.locator("[data-intake-preview]")).toBeVisible({ timeout: 15_000 });
});

test("F-08: with the service down from the start there is an error and no demonstration data", async ({ page }) => {
  await page.route(API, (route) => route.abort("connectionrefused"));
  await page.goto("/platform/esg");
  await expect(page.getByRole("heading", { name: "The accounting service is not available" })).toBeVisible({ timeout: 10_000 });
  await expect(page.getByRole("table")).toHaveCount(0);
  await expect(page.locator("[data-cc-total]")).toHaveCount(0);
  expect(await page.locator("main").innerText()).not.toMatch(/Shapla|tCO₂e|kWh/);
  await page.unroute(API);
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.locator("[data-cc-total=ready]")).toBeVisible({ timeout: 15_000 });
});

test("F-09: an open workspace that loses the service says so; it never claims that nothing was set up", async ({ page }) => {
  await page.goto("/platform/esg");
  await expect(page.locator("[data-cc-total=ready]")).toBeVisible({ timeout: 30_000 });
  await page.route(API, (route) => route.abort("connectionrefused"));
  await page.reload();
  await expect(page.locator("[data-state-view=offline]")).toBeVisible({ timeout: 15_000 });
  await expect(page.getByRole("alert").filter({ hasText: /cannot be reached/ })).toHaveCount(1); // one message, not two
  await expect(page.getByText("No reporting period yet")).toHaveCount(0);
  await expect(page.locator("[data-cc-total=ready]")).toHaveCount(0);
  await page.unroute(API);
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.locator("[data-cc-total=ready]")).toBeVisible({ timeout: 15_000 });
});

import { test, expect } from "@playwright/test";

const KEY = "carbonos.esg.demo_session";
const banner = (page: import("@playwright/test").Page) => page.getByRole("complementary", { name: "Demo notice" });

test.describe("ESG demonstration session", () => {
  test("opens without sign-in, says it is a demonstration, and resets only after confirmation", async ({ page }) => {
    await page.goto("/platform/esg");
    await expect(banner(page).getByText("Demonstration only")).toBeVisible({ timeout: 15_000 });
    await expect(banner(page)).toContainText("Shapla Textiles is fictional.");

    await page.getByRole("button", { name: "Reset demo data" }).click();
    await expect(page.getByText("Reset demo workspace?")).toBeVisible();
    await page.getByRole("button", { name: "Cancel" }).click();
    await expect(page.getByText("Reset demo workspace?")).toHaveCount(0);

    await page.getByRole("button", { name: "Reset demo data" }).click();
    await page.getByRole("button", { name: "Confirm reset" }).click();
    await expect(page.getByText("The demonstration data is back to its starting state.")).toBeVisible({ timeout: 15_000 });
  });

  test("a session that ends says so, shows no figures, and continues in the same workspace", async ({ page }) => {
    await page.goto("/platform/esg");
    await expect(page.locator("[data-cc-total=ready]")).toBeVisible({ timeout: 15_000 });
    const workspaceId = () => page.evaluate((key) => JSON.parse(sessionStorage.getItem(key)!).tenant_id, KEY);
    const before = await workspaceId();

    // The service refuses the next read, as it does when the token has run out.
    // Counted here and not with `times: 1`: that switches the interception off in the middle of the page load, and a
    // reload hung now and then (3 of 4,501; none of 4,679 without it).
    let refused = false;
    await page.route("**/api/esg/organizations", (route) => {
      if (refused) return route.fallback();
      refused = true;
      return route.fulfill({ status: 401, json: { detail: "Token expired" } });
    });
    await page.reload();
    await expect(page.getByRole("heading", { name: "Your session has ended" })).toBeVisible({ timeout: 15_000 });
    await expect(page.getByRole("table")).toHaveCount(0);

    await page.getByRole("button", { name: "Continue", exact: true }).click();
    await expect(page.locator("[data-cc-total=ready]")).toBeVisible({ timeout: 15_000 });
    expect(await workspaceId()).toBe(before);
  });

  test("a token the service does not accept leads to a new workspace after one click", async ({ page }) => {
    await page.addInitScript((key) => {
      if (sessionStorage.getItem(key) === null) {
        sessionStorage.setItem(key, JSON.stringify({
          access_token: "invalid.expired.token", tenant_id: "org-expired-demo", is_demo: true, active_persona: "owner",
          expires_at: Math.floor(Date.now() / 1000) + 3600,
        }));
      }
    }, KEY);
    await page.goto("/platform/esg");
    await expect(page.getByRole("heading", { name: "Your session has ended" })).toBeVisible({ timeout: 15_000 });
    await expect(page.getByRole("table")).toHaveCount(0);
    await page.getByRole("button", { name: "Continue", exact: true }).click();
    await expect(banner(page).getByText("Demonstration only")).toBeVisible({ timeout: 15_000 });
  });
});

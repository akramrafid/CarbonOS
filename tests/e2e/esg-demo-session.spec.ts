import { test, expect } from "@playwright/test";

test.describe("ESG No-Login Demo Session Lifecycle", () => {
  test("no-login demo bootstrap and two-step reset confirmation", async ({ page }) => {
    await page.goto("/platform/esg");

    await expect(page.getByText(/DEMO WORKSPACE — SAMPLE DATA \/ NOT ASSURED/)).toBeVisible({ timeout: 15_000 });
    await expect(page.getByRole("button", { name: "Reset demo data" })).toBeVisible();

    // Two-step confirmation: Cancel closes the prompt without resetting
    await page.getByRole("button", { name: "Reset demo data" }).click();
    await expect(page.getByText("Reset demo workspace?")).toBeVisible();
    await expect(page.getByRole("button", { name: "Confirm reset" })).toBeVisible();
    await page.getByRole("button", { name: "Cancel" }).click();
    await expect(page.getByText("Reset demo workspace?")).toHaveCount(0);

    // Confirming reset executes backend reset and confirms completion
    await page.getByRole("button", { name: "Reset demo data" }).click();
    await page.getByRole("button", { name: "Confirm reset" }).click();
    await expect(page.getByText("Demo workspace successfully reset to initial benchmark state.")).toBeVisible({
      timeout: 15_000,
    });
  });

  test("expired or invalid demo token triggers explicit recovery UI", async ({ page }) => {
    await page.addInitScript(() => {
      if (sessionStorage.getItem("carbonos.esg.demo_session") === null) {
        sessionStorage.setItem(
          "carbonos.esg.demo_session",
          JSON.stringify({
            access_token: "invalid.expired.token",
            token: "invalid.expired.token",
            tenant_id: "org-expired-demo",
            is_demo: true,
            active_persona: "owner",
            expires_at: Math.floor(Date.now() / 1000) + 3600,
          }),
        );
      }
    });

    await page.goto("/platform/esg");

    await expect(page.getByRole("heading", { name: "Demo session expired" })).toBeVisible({ timeout: 15_000 });
    await expect(page.getByRole("table")).toHaveCount(0);

    await page.getByRole("button", { name: "Start fresh demo session" }).click();
    await expect(page.getByText(/DEMO WORKSPACE — SAMPLE DATA \/ NOT ASSURED/)).toBeVisible({ timeout: 15_000 });
  });
});

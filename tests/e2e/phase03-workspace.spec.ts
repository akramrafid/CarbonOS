// Phase 03 enterprise workspace: section URLs, honest Command Center, command palette, review queue, language.
// Runs against the E2E stack, whose ESG API serves an isolated, labelled demo organisation.
import { test, expect, type Page } from "@playwright/test";

async function openWorkspace(page: Page, query = "") {
  await page.goto(`/platform/esg${query}`);
  await expect(page.getByText(/DEMO WORKSPACE — SAMPLE DATA \/ NOT ASSURED/)).toBeVisible({ timeout: 30_000 });
}

test.describe("Phase 03 enterprise workspace", () => {
  test("Command Center shows the inventory with provenance and a readiness checklist, never a score", async ({ page }) => {
    await openWorkspace(page);
    const cc = page.locator("[data-command-center]");
    await expect(cc).toBeVisible();
    await expect(page.getByRole("heading", { level: 1, name: "Command Center" })).toBeVisible();
    await expect(cc.getByText("Internal calculation. Not externally assured or verified.")).toBeVisible();
    await expect(cc.getByText("Demo sample")).toBeVisible();
    await expect(cc.locator("[data-readiness]")).toHaveCount(6);
    await expect(cc.locator("[data-queue]")).toHaveCount(6);
    // No invented score, no reduction claim, no compliance verdict.
    await expect(cc.getByText(/\bscore\b/i)).toHaveCount(0);
    await expect(cc.getByText(/\breduc(ed|tion)\b/i)).toHaveCount(0);
    await expect(cc.getByText(/\bcompliant\b/i)).toHaveCount(0);
  });

  test("each section has its own URL and the sidebar marks the current one", async ({ page }, testInfo) => {
    test.skip(testInfo.project.name.startsWith("mobile-"), "the sidebar is a drawer on phones; the drawer test covers it");
    await openWorkspace(page);
    const sidebar = page.locator('aside[aria-label="Dashboard navigation"]');
    // Below 1280 px the sidebar starts as an icon rail; expand it to see group headings and planned items.
    const expand = sidebar.getByRole("button", { name: /Expand sidebar/ });
    if (await expand.isVisible()) await expand.click();
    const nav = sidebar.getByRole("navigation", { name: "Workspace sections" });
    await nav.getByRole("link", { name: "Carbon Ledger", exact: true }).click();
    await expect(page).toHaveURL(/\/platform\/esg\?section=ledger/);
    await expect(nav.getByRole("link", { name: "Carbon Ledger", exact: true })).toHaveAttribute("aria-current", "page");
    await expect(page.getByRole("heading", { level: 1, name: "Carbon Ledger" })).toBeVisible();
    // A planned module is listed with its status but is not a link.
    await expect(nav.getByText("Decarbonization Studio")).toBeVisible();
    await expect(nav.getByRole("link", { name: /Decarbonization Studio/ })).toHaveCount(0);
  });

  test("the mobile drawer offers the same sections and the app switcher", async ({ page }, testInfo) => {
    test.skip(!testInfo.project.name.startsWith("mobile-"), "phone layout only");
    await openWorkspace(page);
    await page.getByRole("button", { name: "Open mobile menu" }).click();
    const drawer = page.getByRole("dialog", { name: "Mobile Navigation Menu" });
    await expect(drawer.getByRole("link", { name: "Evidence Vault", exact: true })).toHaveAttribute("href", "/platform/esg?section=evidence");
    await drawer.getByRole("button", { name: "Field & Agriculture" }).click();
    await expect(drawer.getByRole("link", { name: /HarvestGuard/ })).toBeVisible();
  });

  test("command palette navigates by keyboard and never opens a planned module", async ({ page }) => {
    await openWorkspace(page);
    await page.keyboard.press("Control+k");
    const dialog = page.getByRole("dialog", { name: "Command Palette" });
    await expect(dialog).toBeVisible();
    const input = dialog.getByRole("combobox");
    await input.fill("decarbon");
    await expect(dialog.getByRole("option", { name: /Decarbonization Studio/ })).toHaveAttribute("aria-disabled", "true");
    await input.fill("emission factors");
    await page.keyboard.press("Enter");
    await expect(page).toHaveURL(/section=factors/);
    await expect(dialog).toHaveCount(0);
  });

  test("review queue links to the filtered ledger", async ({ page }) => {
    await openWorkspace(page);
    await page.getByRole("button", { name: /^Review queue/ }).click();
    const queue = page.getByRole("dialog", { name: "Review queue" });
    await expect(queue.getByRole("link", { name: /Activity records submitted/ })).toHaveAttribute(
      "href",
      "/platform/esg?section=ledger&status=SUBMITTED",
    );
  });

  test("the legacy /esg URL still opens the workspace section", async ({ page }) => {
    await page.goto("/esg?section=factors");
    await expect(page.getByRole("heading", { level: 1, name: "Emission Factors" })).toBeVisible({ timeout: 30_000 });
  });

  test("switching to Bangla in Settings translates the workspace and sets the page language", async ({ page }) => {
    await openWorkspace(page, "?section=settings");
    // The top bar also has a language toggle, so use the Settings group (its label is translated too).
    await page.getByRole("group", { name: "Language" }).getByRole("button", { name: "বাংলা" }).click();
    await expect(page.locator("html")).toHaveAttribute("lang", "bn");
    await expect(page.getByRole("heading", { level: 1, name: "সেটিংস" })).toBeVisible();
    await page.getByRole("group", { name: "ভাষা" }).getByRole("button", { name: "English" }).click();
    await expect(page.locator("html")).toHaveAttribute("lang", "en");
  });
});

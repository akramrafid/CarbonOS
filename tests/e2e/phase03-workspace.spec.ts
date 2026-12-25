// Phase 03 enterprise workspace: section URLs, honest Command Center, command palette, review queue, language.
// Runs against the E2E stack, whose ESG API serves an isolated, labelled demo organisation.
import { test, expect, type Page } from "@playwright/test";

async function openWorkspace(page: Page, query = "") {
  await page.goto(`/platform/esg${query}`);
  await expect(page.locator("[data-demo-runtime]")).toBeVisible({ timeout: 30_000 }); // shown once the workspace is open
}

test.describe("Phase 03 enterprise workspace", () => {
  test("Command Center shows the inventory with provenance and a readiness checklist, never a score", async ({ page }) => {
    await openWorkspace(page);
    const cc = page.locator("[data-command-center]");
    await expect(cc).toBeVisible();
    await expect(page.getByRole("heading", { level: 1, name: "Command Center" })).toBeVisible();
    await expect(cc.getByLabel("Gross inventory").getByText("Internal calculation. Not externally assured or verified.")).toBeVisible();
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
    // Listed since it exists (P06). Sections that do not exist yet are not listed.
    await expect(nav.getByRole("link", { name: /Decarbonization Studio/ })).toHaveAttribute("href", "/platform/esg?section=decarbonization");
    await expect(nav.getByText(/supplier portal/i)).toHaveCount(0);
  });

  test("the mobile drawer offers the same sections and the app switcher", async ({ page }, testInfo) => {
    test.skip(!testInfo.project.name.startsWith("mobile-"), "phone layout only");
    await openWorkspace(page);
    await page.getByRole("button", { name: "Open menu" }).click();
    const drawer = page.getByRole("dialog", { name: "Menu" });
    await expect(drawer.getByRole("link", { name: "Evidence Vault", exact: true })).toHaveAttribute("href", "/platform/esg?section=evidence");
    await expect(drawer.getByRole("link", { name: /Earth Observatory/ })).toHaveAttribute("href", "/platform/esg?section=observatory");
  });

  test("command palette navigates by keyboard and lists no module that does not exist", async ({ page }) => {
    await openWorkspace(page);
    await page.keyboard.press("Control+k");
    const dialog = page.getByRole("dialog", { name: "Command Palette" });
    await expect(dialog).toBeVisible();
    const input = dialog.getByRole("combobox");
    await input.fill("decarbon");
    await expect(dialog.getByRole("option", { name: /Decarbonization Studio/ })).toHaveCount(1);
    await input.fill("supplier portal");
    await expect(dialog.getByRole("option", { name: /supplier portal/i })).toHaveCount(0);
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

test("times with and without a zone are both shown: PostgreSQL sends a zone, SQLite does not", async ({ page }) => {
  const at = ["2026-12-25T02:43:52.796050+06:00", "2026-12-24T20:43:52.786761+00:00", "2026-12-24T20:43:52.786761"];
  await page.route(/\/api\/esg\/audit-events\?/, async (route) => {
    const answer = await route.fetch();
    const body = await answer.json();
    await route.fulfill({ response: answer, json: { ...body, items: body.items.slice(0, 3).map((e: any, i: number) => ({ ...e, created_at: at[i] })) } });
  });
  await page.goto("/platform/esg?section=overview");
  await expect(page.locator("[data-cc-total=ready]")).toBeVisible({ timeout: 30_000 });
  const rows = page.locator("section", { has: page.locator('a[href*="section=audit"]') }).last().locator("ol > li");
  await expect(rows).toHaveCount(3);
  const lines = await rows.allInnerTexts();
  // The same moment three times, so the same time of day whatever zone this computer is in.
  expect(new Set(lines.map((l) => l.match(/\d{1,2} \w{3} 2026, \d\d:\d\d/)?.[0])).size).toBe(1);
  expect(lines[0]).toMatch(/2026, \d\d:\d\d/);
});

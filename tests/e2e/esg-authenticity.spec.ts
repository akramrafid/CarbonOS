// No page may show invented values. The prototypes that did are taken down (docs/esg/06-data-authenticity-register.md);
// each old address shows one notice and no figures.
import { test, expect } from "@playwright/test";
import { RETIRED_ROUTES } from "../../src/config/retiredRoutes.js";
import { onPageError } from "./page-errors";

for (const path of Object.keys(RETIRED_ROUTES)) {
  test(`${path} shows a notice and no figures`, async ({ page }) => {
    const errors: string[] = [];
    onPageError(page, (m) => errors.push(m));
    await page.goto(path);
    const notice = page.locator("[data-prototype-notice]");
    await expect(notice.getByRole("heading", { level: 1, name: "This page has been taken down" })).toBeVisible();
    await expect(notice.getByRole("link", { name: "See what works and what does not" })).toHaveAttribute("href", "/company/trust#capabilities");
    expect(await notice.innerText()).not.toMatch(/tCO|৳|\$|\bBDT\b|\d{2,}/);
    expect(errors).toEqual([]);
  });
}

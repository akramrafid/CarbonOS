// Presentation mode: the walk through the real pages for a meeting. It hides menus, never the word "fictional", and it
// survives a link on the page and a reload. In both languages, on a projector and on a small laptop.
import { test, expect, type Page } from "@playwright/test";
import { PRESENTATION, STEPS } from "../../src/content/presentation.js";
import { PRESENTING_KEY } from "../../src/lib/presenting.js";

const bar = (page: Page) => page.locator("[data-presentation-step]");

for (const lang of ["en", "bn"] as const) {
  test(`every step opens its page and keeps the notice (${lang})`, async ({ page, baseURL, browserName }) => {
    test.setTimeout(120_000);
    const text = PRESENTATION[lang] as any;
    await page.context().addCookies([{ name: "carbonos-lang", value: lang, url: baseURL! }]);
    await page.goto("/platform/esg");
    await expect(page.locator("[data-cc-total=ready]")).toBeVisible({ timeout: 30_000 });
    const present = page.getByRole("button", { name: lang === "en" ? "Present" : "উপস্থাপনা", exact: true });
    if (await present.isVisible()) await present.click();
    else await page.goto("/?present=1"); // a phone does not offer it, but the address works there too
    for (const [i, step] of STEPS.entries()) {
      await expect(bar(page)).toHaveAttribute("data-presentation-step", step.id);
      await expect(page).toHaveURL(new URL(step.href, baseURL!).href);
      await expect(bar(page)).toContainText(text[step.id][0]);
      await expect(bar(page)).toContainText(text.notice);
      await expect(page.locator("h1").first()).toBeVisible();
      if (step.show) await expect(page.locator(step.show).first()).toBeInViewport({ timeout: 30_000 });
      await expect(page.locator("[data-frame]:visible")).toHaveCount(0);
      if (step.href.startsWith("/platform")) await expect(page.getByRole("complementary").filter({ hasText: lang === "en" ? "Demonstration only" : "শুধু প্রদর্শনীর জন্য" })).toBeAttached();
      expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
      if (i < STEPS.length - 1) await page.keyboard.press("PageDown");
    }
    await page.keyboard.press("PageUp");
    await expect(bar(page)).toHaveAttribute("data-presentation-step", STEPS.at(-2)!.id);
    await page.reload();
    await expect(bar(page)).toHaveAttribute("data-presentation-step", STEPS.at(-2)!.id);
    await bar(page).getByRole("button", { name: text.end }).click();
    await expect(bar(page)).toHaveCount(0);
    await expect(page.locator("[data-frame]:visible").first()).toBeVisible();
    // What a reload reads: nothing may be left of the presentation.
    expect(await page.evaluate((key) => sessionStorage.getItem(key), PRESENTING_KEY)).toBeNull();
    // Playwright's WebKit 26.0 crashes on any further page load after pushState and one reload, also on a plain HTML
    // page without our code (docs/carbonos-v4/p03/12_CROSS_BROWSER_VISUAL_QA.md). So the second reload is left out there.
    if (browserName === "webkit") return;
    await page.reload();
    await expect(page.locator("h1").first()).toBeVisible();
    await expect(bar(page)).toHaveCount(0);
  });
}

test("the arrow keys belong to a field, a tab list or a table while one has the focus", async ({ page }) => {
  await page.goto("/platform/esg?present=3");
  await expect(bar(page)).toHaveAttribute("data-presentation-step", "factory");
  await expect(page.locator("[data-cc-total=ready]")).toBeVisible({ timeout: 30_000 });
  await page.getByRole("combobox").first().focus();
  await page.keyboard.press("ArrowRight");
  await expect(bar(page)).toHaveAttribute("data-presentation-step", "factory");
});

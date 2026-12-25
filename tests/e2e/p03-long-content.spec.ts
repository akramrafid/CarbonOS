// Names of 120 letters and totals of a thousand million tonnes must not break a page. The answers of the service are
// changed on their way to the browser: this checks the layout only, no figure here means anything.
import { test, expect } from "@playwright/test";

const LONG = "Narayanganj Integrated Spinning, Weaving, Dyeing, Printing and Finishing Complex Number Two (Extension Block, fictional)";
const HUGE = "987654321987.654321";
const enlarge = (value: any): any => {
  if (Array.isArray(value)) return value.map(enlarge);
  if (!value || typeof value !== "object") return value;
  return Object.fromEntries(Object.entries(value).map(([key, v]) => [key,
    key === "name" ? LONG : /_kg$|^quantity$/.test(key) && v !== null && typeof v !== "object" ? HUGE : enlarge(v)]));
};

for (const [section, ready] of [["overview", "[data-cc-total=ready]"], ["ledger", "[data-record]"], ["periods", "[data-run-total]"], ["supply-chain", "[data-scope3-status], table"]]) {
  test(`long names and large numbers fit: ${section}`, async ({ browser, baseURL }) => {
    test.setTimeout(90_000);
    for (const [width, lang] of [[320, "bn"], [390, "en"], [768, "bn"], [1440, "en"]] as const) {
      const context = await browser.newContext({ viewport: { width, height: 900 }, baseURL });
      await context.addCookies([{ name: "carbonos-lang", value: lang, url: baseURL! }]);
      const page = await context.newPage();
      await page.route(/\/api\/esg\/(facilities|periods|activities|scope3-records)/, async (route) => {
        if (route.request().method() !== "GET") return route.continue();
        const response = await route.fetch();
        if (!response.headers()["content-type"]?.includes("json")) return route.fulfill({ response });
        return route.fulfill({ response, json: enlarge(await response.json()) });
      });
      await page.goto(`/platform/esg?section=${section}`);
      await expect(page.locator(ready).first()).toBeVisible({ timeout: 30_000 });
      await page.waitForLoadState("networkidle"); // every answer is in, so all long names are on the page
      const wide = await page.evaluate(() => {
        const inScroller = (el: Element | null): boolean => !!el && (/(auto|scroll|hidden|clip)/.test(getComputedStyle(el).overflowX) || inScroller(el.parentElement));
        const past = [...document.querySelectorAll("main *")].filter((el) => el.getBoundingClientRect().right > innerWidth + 1 && !inScroller(el.parentElement));
        return { page: document.documentElement.scrollWidth - innerWidth, past: past.slice(0, 3).map((el) => `${el.tagName}.${el.className}`.slice(0, 90)) };
      });
      expect(wide, `${section} ${width} ${lang}`).toEqual({ page: 0, past: [] });
      await page.unrouteAll({ behavior: "ignoreErrors" });
      await context.close();
    }
  });
}

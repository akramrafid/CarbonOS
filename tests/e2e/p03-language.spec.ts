import { expect, test, type Locator, type Page } from "@playwright/test";
import { onPageError } from "./page-errors";

// The language somebody chooses must take effect at once and stay chosen. F-06 (P02) failed now and then because a theme
// change covered the page with a 620 ms snapshot that swallowed the next click. These tests click by position, without
// waiting for the page to settle, as a person does: Playwright's own click would wait until nothing covers the button.
test.describe.configure({ retries: 0 }); // a pass on the second try would hide the defect

const BANGLA = "বাংলায় দেখুন";
const ENGLISH = /View in English/;
const HOME = "/platform/esg?section=settings";

async function clickAt(page: Page, name: string | RegExp, otherwise?: Locator) {
  const button = page.getByRole("button", { name }).first();
  const target = otherwise && !(await button.isVisible()) ? otherwise : button;
  await target.scrollIntoViewIfNeeded();
  const box = await target.boundingBox();
  await page.mouse.click(box!.x + box!.width / 2, box!.y + box!.height / 2);
}
const lang = (page: Page) => page.locator("html").getAttribute("lang"); // waits when the page is just being replaced
const open = async (page: Page, path = HOME) => {
  await page.goto(path);
  await expect(page.locator("[data-workspace-section], [data-page]").first()).toBeVisible({ timeout: 30_000 });
};

for (const wait of [0, 40, 150, 300, 500]) {
  test(`language: a click ${wait} ms after a theme change is not lost, and survives a reload`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: "light" });
    await open(page);
    await clickAt(page, "Use dark theme", page.locator("main").getByRole("radio").nth(1)); // a phone has the choice on this page only
    if (wait) await page.waitForTimeout(wait);
    await clickAt(page, BANGLA);
    await expect.poll(() => lang(page), { timeout: 1_000 }).toBe("bn");
    await page.reload();
    await expect(page.locator("html")).toHaveAttribute("lang", "bn");
    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
    await expect(page.getByRole("button", { name: ENGLISH }).first()).toBeVisible();
  });
}

test("language: rapid changes end on the last choice, in the page, the cookie and the server's next answer", async ({ page, context }) => {
  await open(page);
  for (const name of [BANGLA, ENGLISH, BANGLA, ENGLISH, BANGLA]) await clickAt(page, name);
  expect(await lang(page)).toBe("bn");
  // The page is left in the same moment as the click: the cookie is already written.
  await Promise.all([page.waitForEvent("load"), page.evaluate(() => window.location.reload())]);
  expect(await lang(page)).toBe("bn");
  expect((await context.cookies()).find((c) => c.name === "carbonos-lang")?.value).toBe("bn");
  const html = await (await context.request.get("/solutions")).text();
  expect(html).toMatch(/<html lang="bn"/);
});

test("language: server and browser agree in Bangla, so nothing is rendered twice", async ({ page, context }) => {
  const problems: string[] = [];
  page.on("console", (m) => { if (m.type() === "error") problems.push(m.text()); });
  onPageError(page, (m) => problems.push(m));
  await open(page);
  await clickAt(page, BANGLA);
  await expect.poll(() => lang(page)).toBe("bn");
  for (const path of ["/", "/solutions", "/platform/esg?section=observatory", "/platform/esg?section=monitoring", "/platform/esg?section=ledger"]) {
    await page.goto(path);
    expect(await lang(page)).toBe("bn");
    await expect(page.locator("h1").first()).toHaveText(/[ঀ-৿]/);
  }
  expect(problems.filter((p) => /hydrat|did not match|#4(18|23|25)/i.test(p))).toEqual([]);
  // A new tab starts in the chosen language.
  const tab = await context.newPage();
  await tab.goto("/pilot");
  await expect(tab.locator("html")).toHaveAttribute("lang", "bn");
});

test("language: moving inside the site, Back and Forward keep the choice", async ({ page }) => {
  await open(page);
  await clickAt(page, BANGLA);
  await expect.poll(() => lang(page)).toBe("bn");
  await page.goto("/solutions");
  await page.getByRole("button", { name: ENGLISH }).first().click();
  await expect.poll(() => lang(page)).toBe("en");
  await page.goBack(); // the browser may show the page it kept, which was in Bangla
  await expect.poll(() => lang(page)).toBe("en");
  await expect(page.getByRole("button", { name: BANGLA }).first()).toBeVisible();
  await page.goForward();
  await expect.poll(() => lang(page)).toBe("en");
});

test("language: another open tab follows when somebody returns to it", async ({ page, context }) => {
  await open(page);
  const other = await context.newPage();
  await other.goto("/solutions");
  await other.getByRole("button", { name: BANGLA }).first().click();
  await expect.poll(() => lang(other)).toBe("bn");
  await page.bringToFront();
  await page.evaluate(() => document.dispatchEvent(new Event("visibilitychange"))); // headless tabs never hide
  await expect.poll(() => lang(page)).toBe("bn");
});

test("language: a link followed right after the change is not lost, and the tab title follows without a new page", async ({ page }) => {
  // Requests of the page to its own server for page parts take a moment, as they do outside a laptop.
  await page.route("**/*", async (route) => {
    if (route.request().headers().rsc) await new Promise((done) => setTimeout(done, 400));
    await route.continue().catch(() => undefined);
  });
  await open(page, "/platform/esg?section=ledger");
  await expect(page).toHaveTitle("Carbon Ledger | CarbonOS");
  await clickAt(page, BANGLA);
  await expect(page).toHaveTitle(/^[\u0980-\u09ff].* \| CarbonOS$/);
  await page.evaluate(() => { window.location.href = "/solutions"; });
  await expect(page).toHaveURL(/\/solutions$/);
  await page.waitForLoadState();
  await expect(page).toHaveURL(/\/solutions$/);
  await expect(page).toHaveTitle("সমাধান | CarbonOS");
  // Moving on inside the site keeps the title in the chosen language, also back to a page first seen in the other one.
  await page.getByRole("button", { name: ENGLISH }).first().click();
  await expect(page).toHaveTitle("Solutions | CarbonOS");
  await page.locator('footer a[href="/company/about"]').click();
  await expect(page).toHaveTitle("About | CarbonOS");
  await page.getByRole("button", { name: BANGLA }).first().click();
  await expect(page).toHaveTitle("আমাদের সম্পর্কে | CarbonOS");
  await page.goBack();
  await expect(page).toHaveURL(/\/solutions$/);
  await expect(page).toHaveTitle("সমাধান | CarbonOS");
});

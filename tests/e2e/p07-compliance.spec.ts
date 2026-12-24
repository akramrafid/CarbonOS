// P07: the Compliance Command Center on the demonstration data. States come from the service, nothing claims conformity,
// and the buyer and the supplier work in two organizations that see only what the other one shares.
import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const base = () => test.info().project.use.baseURL ?? "http://127.0.0.1:3100";
const section = (page: Page) => page.locator('[data-workspace-section="compliance"]');
const view = (page: Page, id: string) => page.locator(`[data-compliance-view="${id}"]`);

async function open(page: Page, id = "", language = "en") {
  await page.context().addCookies([{ name: "carbonos-lang", value: language, url: base() }]);
  await page.goto(`/platform/esg?section=compliance${id ? `&view=${id}` : ""}`);
  await expect(view(page, id || "overview")).toBeVisible({ timeout: 60_000 });
}
const as = async (page: Page, name: string) => {
  await page.getByRole("tab", { name, exact: true }).click();
  await expect(page.getByRole("tab", { name, exact: true })).toHaveAttribute("aria-selected", "true");
};
const go = async (page: Page, group: string, name: string, id: string) => {
  await section(page).getByRole("tab", { name: group, exact: true }).click();
  await section(page).getByRole("tab", { name, exact: true }).click();
  await expect(view(page, id)).toBeVisible();
};
const axe = async (page: Page, scope: string) => {
  await page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== "running"));
  const found = await new AxeBuilder({ page }).include(scope).analyze();
  expect(found.violations.map((v) => `${v.id}: ${v.nodes[0].html}`)).toEqual([]);
};
const noSidewaysScroll = async (page: Page) => expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);

test("the overview counts the states of the service, and a requirement opens with its source and what is missing", async ({ page }) => {
  test.slow();
  const answer = page.waitForResponse((r) => r.url().includes("/api/esg/compliance/overview") && r.ok());
  await open(page);
  const d = await (await answer).json();
  await expect(view(page, "overview")).toContainText("does not say that the organization complies");
  const shown = await page.locator("[data-open-points] p:first-child").allTextContents();
  expect(shown.map(Number).reduce((a, b) => a + b, 0)).toBe(d.worklist.length);
  const gri = page.locator('[data-framework="gri-climate-2025"]');
  await expect(gri.locator('[data-class="MISSING_EVIDENCE"]')).toBeVisible();
  await expect(page.locator('[data-framework="gri-climate-2016"]')).toHaveAttribute("data-timing", "ENDED");
  await expect(page.locator('[data-framework="ifrs-s2-2025"]')).toHaveAttribute("data-timing", "EARLY_USE");
  await axe(page, '[data-workspace-section="compliance"]');

  await gri.getByRole("button", { name: /^Open/ }).click();
  await page.locator('[data-requirement="gri-102-5"]').getByRole("button", { name: /^Open/ }).click();
  const drawer = page.getByRole("dialog");
  await expect(drawer).toContainText("GRI 102: Climate Change 2025");
  await expect(drawer.locator('[data-need="ledger:gases"]')).toHaveAttribute("data-need-state", "BLOCKED");
  await axe(page, '[role="dialog"], dialog');
  await page.keyboard.press("Escape");
  await expect(drawer).toBeHidden();
  await noSidewaysScroll(page);
});

test("a bank's duty is not shown as the factory's, and an unread text stays unread", async ({ page }) => {
  await open(page, "applicability");
  await expect(page.locator('[data-requirement] [data-addressee="BANK"]').first()).toBeVisible();
  const banks = page.locator("[data-requirement]").filter({ has: page.locator('[data-addressee="BANK"]') });
  for (const row of await banks.all()) await expect(row.locator("[data-class]")).toHaveAttribute("data-class", "NOT_APPLICABLE");
  await expect(page.locator("[data-requirement]").filter({ hasText: "National grid emission factor" }).locator("[data-class]")).toHaveAttribute("data-class", "SOURCE_NOT_VERIFIED");
  await expect(page.locator('[data-category="ORANGE"]')).toHaveCount(2);
});

test("a written entry waits for a second person", async ({ page }) => {
  await open(page, "requirements");
  await as(page, "Contributor");
  await expect(view(page, "requirements")).toBeVisible();
  const row = page.locator('[data-requirement="gri-102-2"]');
  await row.getByRole("button", { name: /^Open/ }).click();
  const form = page.locator("[data-entry-form]");
  await form.locator("textarea").first().fill("Fictional: drainage was enlarged after the flood of 2024.");
  await form.getByRole("button", { name: "Save the entry" }).click();
  await expect(page.getByRole("dialog")).toContainText("Version 1 by Data contributor");
  await expect(page.locator("[data-review-form]")).toHaveCount(0); // not one's own
  await page.keyboard.press("Escape");
  await expect(row).toHaveAttribute("data-row-class", "PARTLY_SUPPORTED");

  await as(page, "Reviewer");
  await row.getByRole("button", { name: /^Open/ }).click();
  const review = page.locator("[data-review-form]");
  await review.getByLabel("Comment").fill("Read and compared with the works order");
  await review.getByRole("button", { name: "Save the decision" }).click();
  await page.keyboard.press("Escape");
  await expect(row).toHaveAttribute("data-row-class", "SUPPORTED");
});

test("request, answer, evidence, decision, Scope 3 draft and package: ten steps between two organizations", async ({ page }) => {
  test.setTimeout(240_000);
  // 1 to 3: what applies, what is missing, who can provide it
  await open(page, "worklist");
  await as(page, "Contributor");
  await expect(view(page, "worklist").locator("[data-requirement]").first()).toBeVisible();
  await go(page, "Suppliers", "Supplier network", "network");
  await page.locator('[data-link-status="ACTIVE"]').getByRole("button", { name: /^Request data/ }).click();
  const request = page.locator("[data-request-form]");
  await request.getByRole("button", { name: "Load the fictional example" }).click();
  await expect(request.getByLabel("Request", { exact: true })).toHaveValue("Dyes and auxiliaries 2025-26");
  await request.getByRole("button", { name: "Send the request" }).click();
  await expect(page.locator("[data-request-detail]")).toContainText("The supplier has not answered yet.");

  // 4 to 6: the supplier sees the request in its own organization, shares one document and answers
  await as(page, "Supplier");
  await expect(page.locator("[data-share-form]")).toBeVisible({ timeout: 30_000 }); // the same address, now from the other side
  await page.locator("[data-share-form] select").selectOption({ label: "meghna-dyes-statement-2025-26.pdf" });
  await page.locator("[data-share-form]").getByRole("button", { name: "Share", exact: true }).click();
  await expect(page.locator("[data-share]")).toHaveCount(1);
  await page.getByRole("button", { name: "Load the fictional example" }).click();
  await expect(page.locator("[data-answer-form]").getByLabel("Quantity").first()).toHaveValue("42000");
  await axe(page, "[data-request-detail]");
  await page.getByRole("button", { name: "Send to the buyer" }).click();
  await expect(page.locator('[data-state="SUBMITTED"]')).toBeVisible();

  // 7: a reviewer of the buyer decides. The finding says that the claim is not verified.
  await as(page, "Reviewer");
  await expect(page.locator('[data-finding="CLAIM_NOT_VERIFIED"]').first()).toBeVisible();
  await page.locator("[data-decision-form]").getByLabel("Comment").fill("Quantities match the statement");
  await page.locator("[data-decision-form]").getByRole("button", { name: "Save the decision" }).click();
  await expect(page.locator('[data-decision="ACCEPTED"]')).toBeVisible();

  // 8: an accepted line becomes a draft in the ledger and no more than a draft
  await as(page, "Contributor");
  await page.locator('[data-line="1"]').getByRole("button", { name: /^Propose/ }).click();
  await expect(page.locator('[data-proposed="1"]')).toBeVisible();
  await go(page, "Suppliers", "Scope 3 data quality", "scope3");
  await expect(page.locator('[data-from-supplier="true"]')).toContainText("Draft");
  await expect(page.locator('[data-from-supplier="true"]')).toContainText("Supplier statement, not verified");

  // 9 and 10: the package puts what is unresolved first and says what it is
  await go(page, "Packages and sources", "Packages", "packages");
  await page.locator("[data-package-form]").getByLabel("Framework").selectOption("gri-climate-2025");
  await page.getByRole("button", { name: "Save the package" }).click();
  const paper = page.locator('[data-report-document="compliance"]');
  await expect(paper.locator('[data-package-status="DRAFT_WITH_OPEN_POINTS"]')).toBeVisible();
  await expect(paper).toContainText("It is not a filing");
  await expect(paper).toContainText("FICTIONAL DEMONSTRATION DATA");
  expect(await paper.locator("[data-unresolved]").count()).toBeGreaterThan(5);
  await axe(page, '[data-report-document="compliance"]');
  await noSidewaysScroll(page);
});

test("the two calculations show a result with its limits, or what stops it", async ({ page }) => {
  await open(page, "cbam");
  const cbam = page.locator("[data-cbam]");
  await expect(cbam).toContainText("Textiles and garments are not CBAM goods");
  await cbam.getByRole("button", { name: "Calculate" }).click();
  await expect(cbam.locator('[data-state="NOT_CALCULABLE"]')).toBeVisible();
  await expect(cbam.locator('[data-problem="INSTALLATION_TOTAL_MISSING"]')).toBeVisible();
  await cbam.getByRole("button", { name: "Load the fictional example" }).click();
  await expect(cbam.locator("[data-problems]")).toHaveCount(0);
  await cbam.getByRole("button", { name: "Calculate" }).click();
  await expect(cbam.locator('[data-good="72142000"] [data-specific]')).toHaveText("4.60247");
  await cbam.getByRole("button", { name: "Save as a version" }).click();
  await expect(cbam.locator('[data-record="CBAM"] [data-state="NOT_REVIEWED"]')).toBeVisible();

  await go(page, "Products", "Product footprint", "footprint");
  const product = page.locator("[data-footprint]");
  await product.getByRole("button", { name: "Load the fictional example" }).click();
  await expect(product.getByLabel("Product code")).toHaveValue("DKF-01");
  await product.getByRole("button", { name: "Calculate" }).click();
  await expect(product.locator("[data-per-unit]")).toContainText("7.79442");
  await expect(product).toContainText("no practitioner has reviewed it");
  await axe(page, "[data-footprint]");
});

test("an invitation needs the right person, and its code is shown once", async ({ page }) => {
  await open(page, "network");
  await page.locator("[data-invite-form]").getByLabel("Name of the supplier").fill("Invented Yarn Ltd (fictional)");
  await page.locator("[data-invite-form]").getByLabel("Email of its administrator").fill("office@invented-yarn.example");
  await page.getByRole("button", { name: "Make an invitation" }).click();
  const code = (await page.locator("[data-invitation-code]").textContent())!;
  expect(code.length).toBeGreaterThan(30);
  await page.locator("[data-accept-form]").getByLabel("Invitation code").fill(code);
  await page.getByRole("button", { name: "Look at it" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "cannot be used" })).toBeVisible();
  await page.reload();
  await expect(page.locator('[data-link-status="INVITED"]')).toBeVisible({ timeout: 30_000 });
  await expect(page.locator("[data-invitation-code]")).toHaveCount(0);
});

test("a change of language in this section changes the whole page, in both directions", async ({ page }) => {
  const missing: string[] = [];
  page.on("console", (m) => { if (m.text().startsWith("No text for")) missing.push(m.text()); });
  await open(page);
  await page.getByRole("button", { name: "বাংলায় দেখুন" }).first().click();
  await expect(page.locator("h1")).toHaveText(/[ঀ-৿]/);
  await expect(page.locator("body")).not.toContainText(/\b(nav|workspace)\.[a-z]/);
  await page.getByRole("button", { name: "View in English" }).first().click();
  await expect(page.locator("h1")).toHaveText("Compliance Command Center");
  await expect(page.locator("body")).not.toContainText(/\b(nav|workspace)\.[a-z]/);
  expect(missing).toEqual([]);
});

test("Bangla: every view has its words, no key and no sideways scroll", async ({ page }) => {
  test.slow();
  await open(page, "", "bn");
  await expect(page.locator("html")).toHaveAttribute("lang", "bn");
  for (const [group, tabs] of [["প্রস্তুতি", 5], ["সরবরাহকারী", 3], ["পণ্য", 2], ["প্যাকেজ ও উৎস", 3]] as const) {
    await section(page).getByRole("tab", { name: group, exact: true }).click();
    const names = section(page).getByRole("tablist").nth(1).getByRole("tab");
    await expect(names).toHaveCount(tabs);
    for (let i = 0; i < tabs; i++) {
      await names.nth(i).click();
      await expect(section(page).locator('[aria-busy="true"]')).toHaveCount(0);
      expect(await section(page).innerText()).not.toMatch(/\b(?:class|state|need|detail|action|duty|timing|why|problem|finding|form|option)\.\w+|{{/);
      await noSidewaysScroll(page);
    }
  }
});

test("the keyboard reaches every view and an opened requirement gives the focus back", async ({ page, isMobile }) => {
  test.skip(isMobile, "the arrow keys belong to a keyboard");
  await open(page);
  await section(page).getByRole("tab", { name: "Readiness", exact: true }).focus();
  await page.keyboard.press("ArrowRight");
  await expect(view(page, "network")).toBeVisible();
  await page.keyboard.press("Home");
  await section(page).getByRole("tab", { name: "Overview", exact: true }).focus();
  await page.keyboard.press("ArrowRight");
  await page.keyboard.press("ArrowRight");
  await expect(view(page, "requirements")).toBeVisible();
  const button = page.locator('[data-requirement="gri-102-1"]').getByRole("button", { name: /^Open/ });
  await button.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(button).toBeFocused();
});

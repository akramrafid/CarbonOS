// Brief §1 customer journey through the real UI and API: organization → invite colleagues → facility →
// period → cited factor (dual approval) → activity with evidence → independent review → calculation →
// lock by a second person → reproducible export. Factor values are TEST fixtures.
import { test, expect, type Browser, type Page } from "@playwright/test";
import { createHmac, randomUUID } from "node:crypto";
import { E2E_JWT_SECRET } from "../../playwright.config";

test.use({ actionTimeout: 10_000 }); // a missing control fails here, not at the end of the test budget

const b64 = (o: object) => Buffer.from(JSON.stringify(o)).toString("base64url");
function jwt(sub: string, email: string) {
  const body = `${b64({ alg: "HS256", typ: "JWT" })}.${b64({ sub, email, email_verified: true, exp: Math.floor(Date.now() / 1000) + 3600 })}`;
  return `${body}.${createHmac("sha256", E2E_JWT_SECRET).update(body).digest("base64url")}`;
}

async function as(browser: Browser, sub: string, email: string, path = "/platform/esg"): Promise<Page> {
  const context = await browser.newContext();
  await context.addInitScript((token) => { (window as any).__ESG_E2E_TOKEN__ = token; }, jwt(sub, email));
  const page = await context.newPage();
  await page.goto(path);
  return page;
}

// Phase 03 replaced the in-page tab strip with URL-addressable sections (/platform/esg?section=…), reached from the
// sidebar. Tests open the section by URL so they behave the same on mobile, where the sidebar is a drawer.
const SECTION_FOR_TAB: Record<string, string> = {
  Members: "team",
  Setup: "organization",
  "Emission Factors": "factors",
  "Activity Ledger": "ledger",
  "E/S/G Metrics": "metrics",
  "Calculations & Reports": "periods",
  Disclosures: "compliance&view=disclosures",
  "Audit trail": "audit",
};

async function openTab(page: Page, _group: string, tab: string) {
  const section = SECTION_FOR_TAB[tab];
  if (!section) throw new Error(`No workspace section mapped for "${tab}"`);
  await page.goto(`/platform/esg?section=${section}`);
  await expect(page.locator(`[data-workspace-section="${section.split("&")[0]}"]`)).toBeVisible({ timeout: 30_000 });
}

async function invite(owner: Page, email: string, role: string) {
  await openTab(owner, "Governance", "Members");
  await owner.getByRole("button", { name: "Invite member" }).click();
  const form = owner.getByRole("form", { name: "Invite member" });
  await form.getByLabel("Email").fill(email);
  await form.getByLabel("Role").selectOption(role);
  await form.getByRole("button", { name: "Create invitation" }).click();
  await expect(owner.getByRole("cell", { name: email, exact: true })).toBeVisible(); // link below is now this invite's
  const url = new URL((await owner.getByText(/\/platform\/esg\?invite=/).textContent())!);
  return url.pathname + url.search;
}

test("organization admin completes the Scope 2 journey to a locked, reproducible report", async ({ browser }) => {
  test.setTimeout(120_000);
  const run = randomUUID().slice(0, 8);
  const owner = await as(browser, `owner-${run}`, `owner-${run}@example.test`);

  await owner.getByLabel("Organisation name").fill(`Alpha Textiles ${run}`);
  await owner.getByRole("button", { name: "Create organisation" }).click();
  await expect(owner.getByText("Organisation created. You are its owner.")).toBeVisible({ timeout: 15_000 });

  // Structure
  await openTab(owner, "Overview & Intake", "Setup");
  const add = async (what: string, fields: Record<string, string>) => {
    await owner.getByRole("button", { name: what }).click();
    const dialog = owner.getByRole("dialog", { name: what });
    for (const [label, value] of Object.entries(fields)) await dialog.getByLabel(label, { exact: true }).fill(value);
    await dialog.getByRole("button", { name: "Save", exact: true }).click();
    await expect(dialog).toHaveCount(0);
  };
  await add("Add legal entity", { Name: "Alpha Textiles Ltd", "Country (ISO-2)": "BD" });
  await expect(owner.getByRole("cell", { name: "Alpha Textiles Ltd" })).toBeVisible();
  await add("Add facility", { "Facility name": "Savar Plant", "Country (ISO-2)": "BD", "Factor region": "TEST-GRID" });
  await expect(owner.getByRole("cell", { name: "Savar Plant" })).toBeVisible();
  await add("Add period", { Name: "FY2025", "Start date": "2025-01-01", "End date": "2025-12-31" });
  await expect(owner.getByRole("cell", { name: "FY2025" })).toBeVisible();

  // Colleagues join as sibling members so approvals never cross inviter/invitee lineage.
  const adminLink = await invite(owner, `admin-${run}@example.test`, "esg_admin");
  const reviewerLink = await invite(owner, `reviewer-${run}@example.test`, "esg_admin");
  const contribLink = await invite(owner, `contrib-${run}@example.test`, "data_contributor");
  const admin = await as(browser, `admin-${run}`, `admin-${run}@example.test`, adminLink);
  await admin.getByRole("button", { name: "Join", exact: true }).click();
  await expect(admin.getByText(`You joined Alpha Textiles ${run}.`)).toBeVisible();
  const reviewer = await as(browser, `reviewer-${run}`, `reviewer-${run}@example.test`, reviewerLink);
  await reviewer.getByRole("button", { name: "Join", exact: true }).click();
  await expect(reviewer.getByText(`You joined Alpha Textiles ${run}.`)).toBeVisible();
  const contrib = await as(browser, `contrib-${run}`, `contrib-${run}@example.test`, contribLink);
  await contrib.getByRole("button", { name: "Join", exact: true }).click();
  await expect(contrib.getByText(`You joined Alpha Textiles ${run}.`)).toBeVisible();

  // Cited factor, created by admin and approved by sibling reviewer.
  await openTab(admin, "Accounting & Factors", "Emission Factors");
  await admin.getByRole("button", { name: "Add a factor" }).first().click();
  const ff = admin.getByRole("form", { name: "Add a factor" });
  await ff.getByLabel("Factor family").fill("test-grid");
  await ff.getByLabel("Activity").selectOption("electricity");
  await ff.getByLabel("Factor kind").selectOption("grid_average");
  await ff.getByLabel("kgCO₂e per canonical unit").fill("0.5");
  await ff.getByLabel("Region").fill("TEST-GRID");
  await ff.getByLabel("Valid from").fill("2024-01-01");
  await ff.getByLabel("Publisher").fill("TEST FIXTURE");
  await ff.getByLabel("Document").fill("E2E fixture — not a real factor");
  await ff.getByLabel("Source year").fill("2024");
  // A Bangladesh grid factor needs its document, page and file fingerprint before a report can be locked.
  await ff.getByLabel("Source URL").fill("https://example.test/not-a-real-factor.pdf");
  await ff.getByLabel("Page number").fill("1");
  await ff.getByLabel("SHA-256 of the file").fill("0".repeat(64));
  await ff.getByRole("button", { name: "Save draft factor" }).click();
  await expect(admin.getByText(/saved as DRAFT/)).toBeVisible();
  await expect(admin.getByRole("button", { name: /^Approve/ })).toHaveCount(0); // author cannot approve
  await openTab(reviewer, "Accounting & Factors", "Emission Factors");
  await reviewer.getByRole("button", { name: "Approve: test-grid v1" }).click();
  await expect(reviewer.getByText("Factor approved.")).toBeVisible();

  // Contributor records activity data with evidence and submits it.
  await openTab(contrib, "Accounting & Factors", "Activity Ledger");
  await contrib.getByRole("button", { name: "Add a record" }).first().click();
  const af = contrib.getByRole("form", { name: "Add a record" });
  await af.getByLabel("Activity").selectOption("electricity");
  await af.getByLabel("Quantity").fill("10");
  await af.getByLabel("Unit").selectOption("MWh");
  await af.getByLabel("From").fill("2025-01-01");
  await af.getByLabel("To").fill("2025-01-31");
  await af.getByLabel("Meter").fill("DESCO-HT-1");
  await af.getByLabel("Data quality").selectOption("billed");
  await af.getByLabel("Source reference").fill("Invoice 2025-01, page 1");
  await af.getByRole("button", { name: "Save draft" }).click();
  await expect(contrib.getByText("10,000 kWh")).toBeVisible();
  await expect(contrib.getByText("entered as 10 MWh")).toBeVisible();
  await contrib.getByRole("button", { name: "Submit: Grid electricity, Jan 2025" }).click();
  await expect(contrib.getByRole("table").getByText("Waiting for review", { exact: true })).toBeVisible();

  // Sibling admin reviews (neither creator nor inviter) and approves.
  await openTab(admin, "Accounting & Factors", "Activity Ledger");
  await admin.getByRole("button", { name: /^Approve/ }).click();
  await expect(admin.getByText("Approved. Calculate the period again to update the total.")).toBeVisible();

  // Environmental metric with evidence, independently approved by sibling admin.
  await openTab(contrib, "Accounting & Factors", "E/S/G Metrics");
  await contrib.getByRole("button", { name: "Add a figure" }).first().click();
  const mf = contrib.getByRole("form");
  await mf.getByLabel("Metric").selectOption("water_withdrawal");
  await mf.getByLabel("Value (m³)").fill("1200");
  await mf.getByLabel("Breakdown: source").selectOption("groundwater");
  await mf.getByLabel("Evidence reference").fill("WASA bills 2025");
  await mf.getByRole("button", { name: "Save draft" }).click();
  await contrib.getByRole("button", { name: /^Submit: / }).click();
  await expect(contrib.getByText("Sent for review.")).toBeVisible(); // stored, before the other person looks
  await openTab(admin, "Accounting & Factors", "E/S/G Metrics");
  await admin.getByRole("button", { name: /^Approve: / }).click();
  await expect(admin.getByText("Observation approved.")).toBeVisible();

  // Contributor prepares the calculation; contributors cannot lock.
  await openTab(contrib, "Accounting & Factors", "Calculations & Reports");
  await contrib.getByRole("button", { name: "Calculate", exact: true }).click();
  await expect(contrib.getByText("5.000 tCO₂e").first()).toBeVisible();
  await expect(contrib.getByText("No green power contract applies, so the grid average is used.")).toBeVisible(); // market-based disclosed fallback, never silent
  await expect(contrib.getByRole("button", { name: /lock/i })).toHaveCount(0);

  // Sibling admin reviews the contributor's run and locks the period.
  await openTab(admin, "Accounting & Factors", "Calculations & Reports");
  await expect(admin.getByText(new RegExp(`Calculated by contrib-${run}`))).toBeVisible();
  await admin.getByRole("button", { name: "Approve and lock the period" }).click();
  await admin.getByRole("dialog").getByRole("button", { name: "Approve and lock the period" }).click(); // says what a lock means first
  await expect(admin.getByText("Period locked and report saved.")).toBeVisible();

  const exports: string[] = [];
  for (let i = 0; i < 2; i++) {
    const download = admin.waitForEvent("download");
    await admin.getByRole("button", { name: /CSV/ }).click();
    exports.push(await (await download).createReadStream().then(async (s) => {
      const chunks: Buffer[] = [];
      for await (const c of s!) chunks.push(c as Buffer);
      return Buffer.concat(chunks).toString();
    }));
  }
  expect(exports[0]).toBe(exports[1]);
  expect(exports[0]).toContain("total_tco2e,scope2_location_based,5.000");
  expect(exports[0]).toContain("Not externally assured or verified.");

  // Disclosure coverage: evidence linked from the locked snapshot, gaps explicit, never "compliant".
  await openTab(admin, "Accounting & Factors", "Disclosures");
  const scope2 = admin.getByRole("row").filter({ hasText: "GRI 305-2" });
  await expect(scope2.getByText(/5\.000 tCO₂e/).first()).toBeVisible();
  await expect(admin.getByRole("row").filter({ hasText: "GRI 303-3" }).getByText(/water withdrawal: 1 approved value$/i)).toBeVisible();
  await expect(admin.getByRole("row").filter({ hasText: "GRI 305-3" }).getByText("The locked report contains no Scope 3")).toBeVisible();
  await expect(admin.getByText(/Gaps remain/)).toBeVisible();
  await expect(admin.getByRole("region", { name: "Disclosure coverage" }).getByText(/\bcompliant\b/i)).toHaveCount(0);

  // Audit trail records the journey.
  await openTab(admin, "Governance", "Audit trail");
  for (const action of ["invitation.accept", "factor.approve", "activity.approve", "calculation.run", "period.lock"]) {
    await expect(admin.getByRole("cell").getByText(action, { exact: true }).first()).toBeVisible();
  }
});

test("signed-out visitor sees no workspace data", async ({ page }) => {
  await page.goto("/platform/esg");
  const account = page.locator("[popovertarget=account-menu]");
  const signedOutMarker = page.getByText(/^Sign in$|The accounting service is not available/);
  await expect(page.locator("[data-demo-runtime]").or(signedOutMarker)).toBeVisible({ timeout: 15_000 });
  if (await page.locator("[data-demo-runtime]").isVisible()) {
    await expect(page.getByRole("complementary", { name: "Demo notice" }).getByText("Demonstration only")).toBeVisible();
    await account.click();
    await page.getByRole("button", { name: "Sign out" }).click();
  }
  await expect(signedOutMarker).toBeVisible({ timeout: 15_000 });
  await expect(page.getByRole("table")).toHaveCount(0);
});

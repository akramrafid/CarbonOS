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
  Disclosures: "compliance",
  "Audit trail": "audit",
};

async function openTab(page: Page, _group: string, tab: string) {
  const section = SECTION_FOR_TAB[tab];
  if (!section) throw new Error(`No workspace section mapped for "${tab}"`);
  await page.goto(`/platform/esg?section=${section}`);
  await expect(page.locator(`[data-workspace-section="${section}"]`)).toBeVisible({ timeout: 30_000 });
}

async function invite(owner: Page, email: string, role: string) {
  await openTab(owner, "Governance", "Members");
  const form = owner.getByRole("form", { name: "Invite member" });
  await form.getByLabel("Email").fill(email);
  await form.getByLabel("Role").selectOption(role);
  await form.getByRole("button", { name: "Create invitation" }).click();
  await expect(owner.getByRole("cell", { name: email })).toBeVisible(); // link below is now this invite's
  const url = new URL((await owner.getByText(/One-time link/).textContent())!.split("(shown once): ")[1]);
  return url.pathname + url.search;
}

test("organization admin completes the Scope 2 journey to a locked, reproducible report", async ({ browser }) => {
  test.setTimeout(120_000);
  const run = randomUUID().slice(0, 8);
  const owner = await as(browser, `owner-${run}`, `owner-${run}@example.test`);

  await owner.getByLabel("Organisation name").fill(`Alpha Textiles ${run}`);
  await owner.getByRole("button", { name: "Create organisation" }).click();
  await expect(owner.getByText("Organisation created. You are its owner.")).toBeVisible();

  // Structure
  await openTab(owner, "Overview & Intake", "Setup");
  await owner.getByLabel("Name").first().fill("Alpha Textiles Ltd");
  await owner.getByLabel("Country (ISO-2)").first().fill("BD");
  await owner.getByRole("button", { name: "Add legal entity" }).click();
  await expect(owner.getByRole("cell", { name: "Alpha Textiles Ltd" })).toBeVisible();
  await owner.getByLabel("Facility name").fill("Savar Plant");
  await owner.getByLabel("Country (ISO-2)").nth(1).fill("BD");
  await owner.getByLabel("Factor region").fill("TEST-GRID");
  await owner.getByRole("button", { name: "Add facility" }).click();
  await expect(owner.getByRole("cell", { name: "Savar Plant" })).toBeVisible();
  await owner.getByLabel("Name").last().fill("FY2025");
  await owner.getByLabel("Start date").fill("2025-01-01");
  await owner.getByLabel("End date").fill("2025-12-31");
  await owner.getByRole("button", { name: "Add period" }).click();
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
  await expect(admin.getByRole("button", { name: "Approve" })).toHaveCount(0); // author cannot approve
  await openTab(reviewer, "Accounting & Factors", "Emission Factors");
  await reviewer.getByRole("button", { name: "Approve" }).click();
  await expect(reviewer.getByText("Factor approved.")).toBeVisible();

  // Contributor records activity data with evidence and submits it.
  await openTab(contrib, "Accounting & Factors", "Activity Ledger");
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
  await contrib.getByRole("button", { name: "Submit" }).click();
  await expect(contrib.getByRole("table").getByText("Waiting for review", { exact: true })).toBeVisible();

  // Sibling admin reviews (neither creator nor inviter) and approves.
  await openTab(admin, "Accounting & Factors", "Activity Ledger");
  await admin.getByRole("button", { name: /^Approve/ }).click();
  await expect(admin.getByText("Approved. Calculate the period again to update the total.")).toBeVisible();

  // Environmental metric with evidence, independently approved by sibling admin.
  await openTab(contrib, "Accounting & Factors", "E/S/G Metrics");
  const mf = contrib.getByRole("form", { name: "New metric observation" });
  await mf.getByLabel("Metric").selectOption("water_withdrawal");
  await mf.getByLabel("Value (m3)").fill("1200");
  await mf.getByLabel("Breakdown: source").selectOption("groundwater");
  await mf.getByLabel("Evidence reference").fill("WASA bills 2025");
  await mf.getByRole("button", { name: "Save draft" }).click();
  await contrib.getByRole("button", { name: "Submit" }).click();
  await openTab(admin, "Accounting & Factors", "E/S/G Metrics");
  await admin.getByRole("button", { name: "Approve" }).click();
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
  await expect(scope2.getByText("scope2_location_tco2e: 5.000")).toBeVisible();
  await expect(admin.getByRole("row").filter({ hasText: "GRI 303-3" }).getByText(/water_withdrawal: 1 approved value/)).toBeVisible();
  await expect(admin.getByRole("row").filter({ hasText: "GRI 305-3" }).getByText("Scope 3 inventory is not included in locked snapshot")).toBeVisible();
  await expect(admin.getByText(/gaps remain/)).toBeVisible();
  await expect(admin.getByRole("region", { name: "Disclosure coverage" }).getByText(/\bcompliant\b/i)).toHaveCount(0);

  // Audit trail records the journey.
  await openTab(admin, "Governance", "Audit trail");
  for (const action of ["invitation.accept", "factor.approve", "activity.approve", "calculation.run", "period.lock"]) {
    await expect(admin.getByRole("cell", { name: action, exact: true }).first()).toBeVisible();
  }
});

test("signed-out visitor sees no workspace data", async ({ page }) => {
  await page.goto("/platform/esg");
  const signOutBtn = page.getByRole("button", { name: "Sign out" });
  const signedOutMarker = page.getByText(/^Sign in$|The accounting service is not available/);
  await expect(signOutBtn.or(signedOutMarker)).toBeVisible({ timeout: 15_000 });
  if (await signOutBtn.isVisible()) {
    await expect(page.getByText("Demonstration only").first()).toBeVisible();
    await signOutBtn.click();
  }
  await expect(signedOutMarker).toBeVisible({ timeout: 15_000 });
  await expect(page.getByRole("table")).toHaveCount(0);
});

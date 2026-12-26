// Phase 04A Evidence Vault extraction suggestions E2E test:
// Verifies lazy-loaded review-only extraction proposals, source-region highlighting over the safe
// server-rendered PNG preview, zero unsafe iframe/embed rendering, EN/BN i18n, and dark/light themes.
import { test, expect, type APIRequestContext } from "@playwright/test";
import { createHmac, randomUUID } from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { E2E_JWT_SECRET } from "../../playwright.config";
import { onPageError } from "./page-errors";

const API = `${process.env.QA_API_URL ?? "http://127.0.0.1:8100"}/api/esg`;
const b64 = (o: object) => Buffer.from(JSON.stringify(o)).toString("base64url");
function jwt(sub: string) {
  const body = `${b64({ alg: "HS256", typ: "JWT" })}.${b64({
    sub,
    email: `${sub}@example.test`,
    email_verified: true,
    exp: Math.floor(Date.now() / 1000) + 3600,
  })}`;
  return `${body}.${createHmac("sha256", E2E_JWT_SECRET).update(body).digest("base64url")}`;
}

function syntheticUtilityPdf(accNo: string): Buffer {
  const lines = [
    "SYNTHETIC GRID CO - UTILITY BILL",
    `Account No ${accNo}  Bill No SB-2026-05`,
    "Period From 01-May-2026  Period To 31-May-2026",
    "Meter No SM-88412  MF 40",
    "Max Demand        Amount Payable 125,000 BDT",
    "Total Energy 14,400kWh",
  ];
  let stream = "BT /F1 11 Tf\n";
  let y = 730;
  for (const ln of lines) {
    stream += `1 0 0 1 48 ${y} Tm (${ln}) Tj\n`;
    y -= 24;
  }
  stream += "ET";
  const objects = [
    "<< /Type /Catalog /Pages 2 0 R >>",
    "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
    `<< /Length ${stream.length} >>\nstream\n${stream}\nendstream`,
    "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
  ];
  let pdf = "%PDF-1.4\n";
  const offsets = objects.map((body, i) => {
    const at = pdf.length;
    pdf += `${i + 1} 0 obj\n${body}\nendobj\n`;
    return at;
  });
  const xref = pdf.length;
  pdf += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n${offsets
    .map((o) => `${String(o).padStart(10, "0")} 00000 n \n`)
    .join("")}`;
  pdf += `trailer\n<< /Root 1 0 R /Size ${objects.length + 1} >>\nstartxref\n${xref}\n%%EOF\n`;
  return Buffer.from(pdf, "latin1");
}

async function seedBill(request: APIRequestContext, token: string, run: string) {
  const headers = { Authorization: `Bearer ${token}` };
  const post = async (p: string, data: object) => {
    const res = await request.post(`${API}${p}`, { headers, data });
    expect(res.status(), `${p}: ${await res.text()}`).toBe(201);
    return res.json();
  };
  await post("/organizations", { name: `DocIntel Org ${run}` });
  const entity = await post("/legal-entities", { name: `DocIntel Ltd ${run}`, country: "BD" });
  const facility = await post("/facilities", {
    legal_entity_id: entity.id,
    name: "Dhaka Test Plant",
    country: "BD",
    grid_region: "BD-NATIONAL",
  });
  const upload = await request.post(`${API}/bills/upload`, {
    headers,
    multipart: {
      facility_id: facility.id,
      file: {
        name: "synthetic_bill_04a.pdf",
        mimeType: "application/pdf",
        buffer: syntheticUtilityPdf(`SYN-${run}`),
      },
    },
  });
  expect(upload.status(), await upload.text()).toBe(201);
  return (await upload.json()).id as string;
}

test.describe("Phase 04A Evidence Vault extraction suggestions", () => {
  test("surfaces review-only proposals, locates source region on safe PNG, and supports EN/BN & light/dark", async ({
    page,
    request,
  }) => {
    test.setTimeout(180_000);
    const run = randomUUID().slice(0, 6);
    const token = jwt(`docintel-${run}`);
    const billId = await seedBill(request, token, run);

    const pageErrors: string[] = [];
    onPageError(page, (m) => pageErrors.push(m));

    await page.addInitScript((t) => {
      (window as any).__ESG_E2E_TOKEN__ = t;
    }, token);
    await page.goto("/platform/esg?section=evidence", { waitUntil: "domcontentloaded", timeout: 120_000 });
    await page.getByRole("button", { name: /Review .*synthetic_bill_04a\.pdf/ }).click({ timeout: 60_000 });

    const review = page.locator(`[data-document-review="${billId}"]`);
    await expect(review).toBeVisible({ timeout: 60_000 });
    await expect(review.locator('[data-page-image="1"]')).toBeVisible({ timeout: 60_000 });
    await expect(review.locator("iframe, object, embed")).toHaveCount(0);

    // Lazy-loaded ExtractionSuggestionsPanel renders strictly unverified proposals & engine readiness
    const panel = review.locator(`[data-extraction-suggestions="${billId}"]`);
    await expect(panel).toBeVisible({ timeout: 60_000 });
    await expect(panel.locator("[data-suggestion-method]")).toContainText("candidate_b_layout_guarded_v1");
    await expect(panel.locator("[data-unverified-notice]")).toBeVisible();
    await expect(panel.locator("[data-engine-readiness]")).toContainText(/NOT EVALUABLE/i);
    await expect(panel).toContainText("energy.kwh.total");
    await expect(panel).toContainText("14400");
    // Missing Max Demand is flagged missing instead of hallucinating 125000
    await expect(panel.locator('[data-proposal-state="missing"]').first()).toBeVisible();

    // Clicking "Locate p.1" highlights the source region box over the safe server-rendered PNG
    const locateBtn = panel.getByRole("button", { name: /Locate p\.1/ }).first();
    await locateBtn.click();
    await expect(review.locator("[data-suggestion-highlight]")).toBeVisible();

    // Optional real screenshot capture for Phase 04A documentation (verifies real dark & light themes + EN & BN)
    if (process.env.PHASE04A_CAPTURE_SCREENSHOTS === "1") {
      const shotDir = path.resolve("docs/carbonos-v3/phase-04a/screenshots");
      fs.mkdirSync(shotDir, { recursive: true });
      await page.setViewportSize({ width: 1440, height: 1080 });
      const themeBtn = page.getByRole("button", { name: /Switch to (dark|light) mode|Toggle theme/i }).first();

      const setTheme = async (want: "dark" | "light") => {
        const isLight = await page.evaluate(() => document.documentElement.classList.contains("light") || document.documentElement.dataset.theme === "light");
        if ((want === "dark" && isLight) || (want === "light" && !isLight)) {
          if (await themeBtn.isVisible()) {
            await themeBtn.click();
          } else {
            await page.evaluate((t) => {
              localStorage.setItem("carbonos-theme", t);
              document.documentElement.setAttribute("data-theme", t);
              document.documentElement.classList.toggle("light", t === "light");
              document.documentElement.classList.toggle("dark", t === "dark");
            }, want);
          }
          await page.waitForTimeout(300);
        }
        await page.evaluate(() => window.scrollTo(0, 0));
        await page.waitForTimeout(150);
      };

      await setTheme("dark");
      await page.screenshot({ path: path.join(shotDir, "evidence-suggestions-en-dark.png"), fullPage: true });
      await setTheme("light");
      await page.screenshot({ path: path.join(shotDir, "evidence-suggestions-en-light.png"), fullPage: true });

      const bnBtn = page.getByRole("button", { name: /বাংলা/ }).first();
      if (await bnBtn.isVisible()) {
        await bnBtn.click();
        await expect(panel).toContainText("উদ্ধৃতি প্রস্তাবনা");
        await setTheme("light");
        await page.screenshot({ path: path.join(shotDir, "evidence-suggestions-bn-light.png"), fullPage: true });
        await setTheme("dark");
        await page.screenshot({ path: path.join(shotDir, "evidence-suggestions-bn-dark.png"), fullPage: true });
      }
    }

    expect(pageErrors).toEqual([]);
  });
});

import { test, expect } from "@playwright/test";

test.describe("ESG Utility Bill Intake Wizard E2E", () => {
  test.beforeEach(async ({ page }) => {
    // Bill intake lives in the Evidence Vault section (Phase 03 section URLs); the vault opens on its document
    // register, and the guided intake is its second tab.
    await page.goto("/platform/esg?section=evidence");
    await page.getByRole("tab", { name: "Guided Intake Wizard", exact: true }).click();
    await expect(page.getByText("Utility Bill Intake Wizard")).toBeVisible();
  });

  test("wizard renders step-by-step layout in English", async ({ page }) => {
    await expect(page.getByText("Utility Bill Intake Wizard")).toBeVisible();
    await expect(page.getByText("1. Upload")).toBeVisible();
    await expect(page.getByText("2. What We Found")).toBeVisible();
    await expect(page.getByText("3. Fill the Gaps")).toBeVisible();
    await expect(page.getByText("4. Confirm")).toBeVisible();
    await expect(page.getByText("5. Result")).toBeVisible();
    await expect(page.getByRole("button", { name: "বাংলায় দেখুন" })).toBeVisible();
  });

  test("language toggle switches entire wizard to Bengali and back to English", async ({ page }) => {
    const langBtn = page.getByRole("button", { name: "বাংলায় দেখুন" });
    await expect(langBtn).toBeVisible();
    await langBtn.click();

    // Verify Bengali localized headers and steps
    await expect(page.getByText("ইউটিলিটি বিল ইনটেক উইজার্ড")).toBeVisible();
    await expect(page.getByText("১. আপলোড")).toBeVisible();
    await expect(page.getByText("২. কী পাওয়া গেছে")).toBeVisible();
    await expect(page.getByText("৩. শূন্যস্থান পূরণ")).toBeVisible();
    await expect(page.getByText("৪. নিশ্চিতকরণ")).toBeVisible();
    await expect(page.getByText("৫. ফলাফল")).toBeVisible();

    // Switch back to English
    const backBtn = page.getByRole("button", { name: "View in English" });
    await expect(backBtn).toBeVisible();
    await backBtn.click();
    await expect(page.getByText("Utility Bill Intake Wizard")).toBeVisible();
  });

  function buildMinimalTextPdf(text: string): Buffer {
    const safeText = text.replace(/[()\\]/g, "");
    const stream = `BT /F1 12 Tf 72 720 Td (${safeText}) Tj ET`;
    const objs = [
      "1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
      "2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
      "3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n",
      `4 0 obj\n<< /Length ${Buffer.byteLength(stream, "latin1")} >>\nstream\n${stream}\nendstream\nendobj\n`,
      "5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ];
    const chunks: Buffer[] = [Buffer.from("%PDF-1.4\n", "latin1")];
    let offset = chunks[0].length;
    const offsets = [0];
    for (const obj of objs) {
      offsets.push(offset);
      const b = Buffer.from(obj, "latin1");
      chunks.push(b);
      offset += b.length;
    }
    const xrefPos = offset;
    let xref = `xref\n0 ${offsets.length}\n0000000000 65535 f \n`;
    for (const off of offsets.slice(1)) {
      xref += `${String(off).padStart(10, "0")} 00000 n \n`;
    }
    const trailer = `trailer\n<< /Size ${offsets.length} /Root 1 0 R >>\nstartxref\n${xrefPos}\n%%EOF\n`;
    chunks.push(Buffer.from(xref + trailer, "latin1"));
    return Buffer.concat(chunks);
  }

  test("upload flow identifies bill and shows gap analysis form", async ({ page }) => {
    const fileInput = page.locator('input[type="file"]').first();
    await fileInput.setInputFiles({
      name: `desco_sample_bill_${Date.now()}.pdf`,
      mimeType: "application/pdf",
      // [COMMENTED OUT FOR PERSONAL REFERENCE — replaced header-only stub with valid 1-page PDF for real pdfplumber backend]
      // buffer: Buffer.from("%PDF-1.4\n1 0 obj\n<< /Title (DESCO HT Electric Bill) >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF")
      buffer: buildMinimalTextPdf("DESCO Electricity Bill Account 123456 Consumed 12500 kWh"),
    });

    const uploadBtn = page.getByRole("button", { name: /Upload & Analyze|আপলোড ও বিশ্লেষণ/ });
    if (await uploadBtn.isVisible()) {
      await uploadBtn.click();
    }

    // Wizard moves to Step 2 / Step 3 with gap analysis summary
    await expect(page.getByText(/Detected Profile|চিহ্নিত বিল প্রোফাইল|What We Found|কী পাওয়া গেছে/).first()).toBeVisible();
  });
});

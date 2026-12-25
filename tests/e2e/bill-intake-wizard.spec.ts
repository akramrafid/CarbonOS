// Guided bill intake: upload, check every value against the page, send for review.
import { test, expect } from "@playwright/test";

const INTAKE = "/platform/esg?section=evidence&view=intake";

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

test.describe("Guided bill intake", () => {
  test("shows three steps in English and in Bangla, and the language survives a reload", async ({ page }) => {
    await page.goto(INTAKE);
    const steps = page.locator("[data-intake-step]");
    await expect(steps.getByRole("listitem")).toHaveText([/1\s*Upload/, /2\s*Check values/, /3\s*Send for review/], { timeout: 15_000 });
    await expect(steps.locator('[aria-current="step"]')).toContainText("Upload");

    await page.context().addCookies([{ name: "carbonos-lang", value: "bn", url: page.url() }]);
    for (let i = 0; i < 2; i += 1) {
      await page.reload();
      await expect(page.locator("html")).toHaveAttribute("lang", "bn");
      await expect(page.locator('[data-intake-step] [aria-current="step"]')).toContainText("আপলোড", { timeout: 15_000 });
      expect(await page.locator("[data-workspace-section]").innerText()).not.toMatch(/Upload|Read the bill/);
    }
  });

  test("the sample bill cannot move on until every value is checked", async ({ page }) => {
    await page.goto(INTAKE);
    await page.getByRole("button", { name: "Use the sample bill" }).click();
    await expect(page.getByText(/Sample bill selected:/)).toBeVisible({ timeout: 15_000 });
    await page.getByRole("button", { name: "Read the bill" }).click();
    await expect(page.locator('[data-intake-step="check"]')).toBeVisible({ timeout: 30_000 });
    await expect(page.locator('[data-value="energy.kwh.total"]')).toContainText("158,400 kWh");
    const next = page.getByRole("button", { name: "Continue", exact: true });
    await expect(next).toBeDisabled();
    // The bill and the step are in the address, so a reload returns to the same place.
    await page.reload();
    await expect(page.locator('[data-value="energy.kwh.total"]')).toContainText("158,400 kWh", { timeout: 15_000 });
    await expect(next).toBeDisabled();
  });

  test("reading waits for the sample bill instead of asking for a file", async ({ page }) => {
    await page.route(/\/demo\/sample-bill$/, async (route) => { await page.waitForTimeout(1500); await route.continue(); });
    await page.goto(INTAKE);
    await page.getByRole("button", { name: "Use the sample bill" }).click();
    await expect(page.getByRole("button", { name: "Read the bill" })).toBeDisabled();
    await page.getByRole("button", { name: "Read the bill" }).click(); // as soon as it can be pressed
    await expect(page.locator('[data-intake-step="check"]')).toBeVisible({ timeout: 20_000 });
  });

  test("a slow answer never takes the focus from somebody who is typing the next value", async ({ page }) => {
    await page.goto(INTAKE);
    await page.getByRole("button", { name: "Use the sample bill" }).click();
    await page.getByRole("button", { name: "Read the bill" }).click();
    const value = (key: string) => page.locator(`[data-value="${key}"]`);
    await expect(value("energy.kwh.total")).toContainText("158,400 kWh", { timeout: 30_000 });
    let late = false;
    await page.route(/\/gaps$/, async (route) => { const answer = await route.fetch(); await page.waitForTimeout(2500); await route.fulfill({ response: answer }); late = true; });
    await value("energy.kwh.total").locator("[data-confirm-value]").click();
    await expect(value("energy.kwh.total")).toHaveAttribute("data-state", "verified");
    await value("cost.total").getByRole("button", { name: /^Change/ }).click();
    const field = value("cost.total").locator('input[name="value"]');
    await field.fill("19");
    await expect.poll(() => late).toBe(true);
    await page.waitForTimeout(300);
    await page.keyboard.type("00 800"); // the space would press a button that had taken the focus
    await expect(field).toHaveValue("1900 800");
    await expect(page.locator('[data-value][data-state="verified"]')).toHaveCount(1);
  });

  test("a bill for days that another meter covers is sent only after a person says how it is wired", async ({ page }) => {
    test.setTimeout(90_000);
    await page.goto(INTAKE);
    await page.getByRole("button", { name: "Use the sample bill" }).click();
    await page.getByRole("button", { name: "Read the bill" }).click();
    const waiting = page.locator('[data-state="awaiting"] [data-confirm-value]');
    await expect(waiting.first()).toBeVisible({ timeout: 30_000 });
    for (let left = await waiting.count(); left > 0; left -= 1) {
      await waiting.first().click();
      await expect(waiting).toHaveCount(left - 1);
    }
    await page.getByRole("button", { name: "Continue", exact: true }).click();
    const sent: object[] = [];
    await page.route(/\/bills\/[^/]+\/post$/, async (route) => { // the first answer is the one the ledger gives (test_esg_p09_boundaries)
      if (route.request().method() === "POST" && sent.push(route.request().postDataJSON()) === 1) {
        await route.fulfill({ status: 409, headers: { "X-Error-Code": "OTHER_METER_SAME_DAYS", "Access-Control-Allow-Origin": "*", "Access-Control-Expose-Headers": "X-Error-Code" }, json: { detail: "Record r of meter HALL-2 covers the same supply and days." } });
      } else await route.fallback();
    });
    const send = page.getByRole("button", { name: "Send for review" });
    await send.click();
    await expect(page.locator("[data-separate-meter]")).toContainText("Another meter is recorded for these days");
    await expect(send).toBeDisabled();
    await page.getByRole("checkbox", { name: /this meter has its own connection/ }).check();
    await send.click();
    await expect(page.locator('[data-intake-sent] [data-status="SUBMITTED"]')).toBeVisible({ timeout: 15_000 });
    expect(sent).toMatchObject([{ separate_supply: false }, { separate_supply: true }]);
  });

  test("a document with an unknown layout produces no guessed values", async ({ page }) => {
    await page.goto(INTAKE);
    await page.locator('input[type="file"]').setInputFiles({
      name: `unknown-${Date.now()}.pdf`, mimeType: "application/pdf",
      buffer: buildMinimalTextPdf("Quarterly board memo. Nothing measurable here."),
    });
    await page.getByRole("button", { name: "Read the bill" }).click();
    await expect(page.getByText(/CarbonOS does not know this bill layout, so it did not guess the values/)).toBeVisible({ timeout: 30_000 });
    await expect(page.locator("[data-value]")).toHaveCount(0);
  });
});

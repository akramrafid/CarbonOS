// Phase 03-R: the Evidence Vault never renders an uploaded file in the application's origin. A harmless canary PDF
// (a JavaScript open action plus an HTML tail that would set window.__evidenceCanary) is uploaded through the real
// API with document retention on; the review must show only the server's rendered PNG, leave the canary untouched,
// and offer the original as a download. No real customer files and nothing leaves the local test stack.
import { test, expect, type APIRequestContext, type Page } from "@playwright/test";
import { createHmac, randomUUID } from "node:crypto";
import { E2E_JWT_SECRET } from "../../playwright.config";

const API = `${process.env.QA_API_URL ?? "http://127.0.0.1:8100"}/api/esg`;
const b64 = (o: object) => Buffer.from(JSON.stringify(o)).toString("base64url");
function jwt(sub: string) {
  const body = `${b64({ alg: "HS256", typ: "JWT" })}.${b64({ sub, email: `${sub}@example.test`, email_verified: true, exp: Math.floor(Date.now() / 1000) + 3600 })}`;
  return `${body}.${createHmac("sha256", E2E_JWT_SECRET).update(body).digest("base64url")}`;
}

function canaryPdf(title: string): Buffer {
  const content = `BT /F1 12 Tf 72 712 Td (${title}) Tj ET`;
  const objects = [
    `<< /Title (${title}) /Type /Catalog /Pages 2 0 R /OpenAction << /S /JavaScript /JS (app.alert(1)) >> >>`,
    "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R >>",
    `<< /Length ${content.length} >>\nstream\n${content}\nendstream`,
  ];
  let pdf = "%PDF-1.4\n";
  const offsets = objects.map((body, i) => {
    const at = pdf.length;
    pdf += `${i + 1} 0 obj\n${body}\nendobj\n`;
    return at;
  });
  const xref = pdf.length;
  pdf += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n${offsets.map((o) => `${String(o).padStart(10, "0")} 00000 n \n`).join("")}`;
  pdf += `trailer\n<< /Root 1 0 R /Size ${objects.length + 1} >>\nstartxref\n${xref}\n%%EOF\n`;
  return Buffer.from(`${pdf}<html><script>parent.__evidenceCanary = 1; window.__evidenceCanary = 1</script></html>`);
}

async function seedRetainedBill(request: APIRequestContext, token: string, run: string) {
  const headers = { Authorization: `Bearer ${token}` };
  const post = async (path: string, data: object) => {
    const res = await request.post(`${API}${path}`, { headers, data });
    expect(res.status(), `${path}: ${await res.text()}`).toBe(201);
    return res.json();
  };
  await post("/organizations", { name: `Preview Canary ${run}` });
  const entity = await post("/legal-entities", { name: `Canary Ltd ${run}`, country: "BD" });
  const facility = await post("/facilities", { legal_entity_id: entity.id, name: "Canary Mill", country: "BD", grid_region: "BD-NATIONAL" });
  const upload = await request.post(`${API}/bills/upload`, {
    headers,
    multipart: { facility_id: facility.id, file: { name: "canary.pdf", mimeType: "application/pdf", buffer: canaryPdf(`Canary ${run}`) } },
  });
  expect(upload.status(), await upload.text()).toBe(201);
  return (await upload.json()).id as string;
}

async function openReview(page: Page, token: string) {
  await page.addInitScript((t) => { (window as any).__ESG_E2E_TOKEN__ = t; }, token);
  await page.goto("/platform/esg?section=evidence", { waitUntil: "domcontentloaded", timeout: 120_000 });
  await page.getByRole("button", { name: /Review .*canary\.pdf/ }).click({ timeout: 60_000 });
  return page.locator("[data-document-review]");
}

const canaryTripped = (page: Page) =>
  Promise.all(page.frames().map((f) => f.evaluate(() => (window as any).__evidenceCanary).catch(() => undefined)));

test.describe("Evidence Vault preview isolation", () => {
  test("shows a server-rendered page image, never the uploaded bytes, and downloads the original", async ({ page, request, browserName }) => {
    test.setTimeout(180_000);
    const token = jwt(`preview-${randomUUID().slice(0, 8)}`);
    const billId = await seedRetainedBill(request, token, randomUUID().slice(0, 6));
    const dialogs: string[] = [];
    page.on("dialog", (d) => { dialogs.push(d.message()); void d.dismiss(); });
    // Record the type of every blob the page turns into a URL: only the server's PNG and an opaque download may appear.
    await page.addInitScript(() => {
      const original = URL.createObjectURL.bind(URL);
      (window as any).__blobTypes = [];
      URL.createObjectURL = (obj: Blob | MediaSource) => { (window as any).__blobTypes.push((obj as Blob).type); return original(obj); };
    });

    const review = await openReview(page, token);
    await expect(review).toHaveAttribute("data-document-review", billId);
    const pageImage = review.locator('[data-page-image="1"]');
    await expect(pageImage).toBeVisible({ timeout: 60_000 });
    await expect(pageImage).toHaveAttribute("aria-label", /Page 1 of the original document/);

    // The only document surface is an <image> of a PNG the server rendered; it decodes as an image.
    const href = await pageImage.locator("image").getAttribute("href");
    expect(href).toMatch(/^blob:/);
    const naturalWidth = await page.evaluate((src) => new Promise<number>((resolve) => {
      const img = new Image();
      img.onload = () => resolve(img.naturalWidth);
      img.onerror = () => resolve(0);
      img.src = src as string;
    }), href);
    expect(naturalWidth).toBeGreaterThan(0);
    await expect(review.locator("iframe, object, embed")).toHaveCount(0);
    await expect(review.getByText(/links and embedded content in the original are not active here/)).toBeVisible();

    // The original is offered only as a file download.
    const button = review.getByRole("button", { name: "Download original file" });
    await expect(button).toBeVisible();
    if (browserName === "firefox") {
      // Playwright's Firefox build fails any fetch() whose response carries Content-Disposition: attachment (reproduced
      // with a bare four-header test server, outside CarbonOS), so the in-page download cannot run under automation.
      // Covered in Chromium and WebKit; real Firefox is not evaluated.
      test.info().annotations.push({ type: "not-evaluated", description: "Firefox download under Playwright automation" });
    } else {
      const [download] = await Promise.all([page.waitForEvent("download"), button.click()]);
      expect(download.suggestedFilename()).toMatch(/canary\.pdf$/);
      expect(await page.evaluate(() => (window as any).__blobTypes)).toContain("application/octet-stream");
    }
    const blobTypes: string[] = await page.evaluate(() => (window as any).__blobTypes);
    expect(blobTypes.filter((t) => t !== "image/png" && t !== "application/octet-stream")).toEqual([]);

    expect(await canaryTripped(page)).toEqual(page.frames().map(() => undefined));
    expect(dialogs).toEqual([]);
  });

  test("fails closed when the preview response is not the server's PNG", async ({ page, request }) => {
    test.setTimeout(180_000);
    const token = jwt(`preview-${randomUUID().slice(0, 8)}`);
    await seedRetainedBill(request, token, randomUUID().slice(0, 6));
    // Simulates tampered storage metadata or an intermediary answering with active content: a mocked response,
    // used only to exercise the client's refusal, not as evidence about the server.
    await page.route("**/document/pages/**", (route) =>
      route.fulfill({ status: 200, contentType: "text/html", headers: { "X-Coord-Width": "612", "X-Coord-Height": "792" }, body: "<script>parent.__evidenceCanary = 1</script>" }));

    const review = await openReview(page, token);
    await expect(review.locator("[data-preview-unavailable]")).toBeVisible({ timeout: 60_000 });
    await expect(review.locator("[data-page-image]")).toHaveCount(0);
    await expect(review.locator("iframe, object, embed")).toHaveCount(0);
    await expect(review.getByRole("button", { name: "Download original file" })).toBeVisible();
    expect(await canaryTripped(page)).toEqual(page.frames().map(() => undefined));
  });

  test("the way on to checking the values stays in its place while the slow parts of the page arrive", async ({ page, request }) => {
    test.setTimeout(180_000);
    const token = jwt(`preview-${randomUUID().slice(0, 8)}`);
    const billId = await seedRetainedBill(request, token, randomUUID().slice(0, 6));
    let arrive = () => {};
    const late = new Promise<void>((resolve) => { arrive = resolve; });
    for (const slow of ["**/document/pages/**", "**/extraction-suggestions", "**/document-intelligence/status", "**/evidence-documents/*"]) {
      await page.route(slow, async (route) => { await late; await route.continue(); });
    }
    const review = await openReview(page, token);
    const link = review.getByRole("link", { name: "Continue checking this bill" });
    await link.scrollIntoViewIfNeeded();
    const before = (await link.boundingBox())!;
    // A press that starts before the picture arrives and ends after it: it has to reach the link.
    await page.mouse.move(before.x + before.width / 2, before.y + before.height / 2);
    await page.mouse.down();
    arrive();
    await expect(review.locator('[data-page-image="1"]')).toBeVisible({ timeout: 60_000 });
    await expect(review.locator("[data-evidence-record]")).toBeVisible();
    const after = (await link.boundingBox())!;
    expect(Math.abs(after.y - before.y), "the link moved under the pointer").toBeLessThan(1);
    await page.mouse.up();
    await expect(page).toHaveURL(new RegExp(`view=intake.*bill=${billId}|bill=${billId}.*view=intake`));
  });
});

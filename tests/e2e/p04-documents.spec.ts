// P04: a source document from upload to approval through the real API and the reading service. The person who uploaded
// it cannot approve it; the text is quoted as read; a refusal is worded in the reader's language.
import { test, expect, type APIRequestContext, type Browser } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { createHmac, randomUUID } from "node:crypto";
import { E2E_JWT_SECRET } from "../../playwright.config";

const API = `${process.env.QA_API_URL ?? "http://127.0.0.1:8100"}/api/esg`;
const b64 = (o: object) => Buffer.from(JSON.stringify(o)).toString("base64url");
function jwt(sub: string) {
  const body = `${b64({ alg: "HS256", typ: "JWT" })}.${b64({ sub, email: `${sub}@example.test`, email_verified: true, exp: Math.floor(Date.now() / 1000) + 3600 })}`;
  return `${body}.${createHmac("sha256", E2E_JWT_SECRET).update(body).digest("base64url")}`;
}

function pdf(...lines: string[]): Buffer {
  const content = `BT /F1 12 Tf 72 712 Td ${lines.map((l) => `(${l}) Tj 0 -18 Td`).join(" ")} ET`;
  const objects = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
    `<< /Length ${content.length} >>\nstream\n${content}\nendstream`, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"];
  let out = "%PDF-1.4\n";
  const at = objects.map((body, i) => { const start = out.length; out += `${i + 1} 0 obj\n${body}\nendobj\n`; return start; });
  const xref = out.length;
  out += `xref\n0 6\n0000000000 65535 f \n${at.map((o) => `${String(o).padStart(10, "0")} 00000 n \n`).join("")}trailer\n<< /Root 1 0 R /Size 6 >>\nstartxref\n${xref}\n%%EOF\n`;
  return Buffer.from(out);
}

async function organization(request: APIRequestContext, run: string) {
  const owner = `docs-owner-${run}`, auditor = `docs-auditor-${run}`;
  const call = async (sub: string, path: string, data: object) => {
    const res = await request.post(`${API}${path}`, { headers: { Authorization: `Bearer ${jwt(sub)}` }, data });
    expect(res.ok(), `${path}: ${await res.text()}`).toBeTruthy();
    return res.json();
  };
  await call(owner, "/organizations", { name: `Synthetic Documents ${run}` });
  const invitation = await call(owner, "/invitations", { email: `${auditor}@example.test`, role: "auditor" });
  await call(auditor, "/invitations/accept", { token: invitation.token });
  return { owner, auditor };
}

async function as(browser: Browser, sub: string, path: string, language = "en") {
  const context = await browser.newContext();
  await context.addCookies([{ name: "carbonos-lang", value: language, url: test.info().project.use.baseURL ?? "http://127.0.0.1:3100" }]);
  await context.addInitScript((token) => { (window as any).__ESG_E2E_TOKEN__ = token; }, jwt(sub));
  const page = await context.newPage();
  await page.goto(path);
  return page;
}

test("a document is uploaded, read, refused to its uploader and approved by somebody else", async ({ browser, request }) => {
  test.setTimeout(120_000);
  const run = randomUUID().slice(0, 6);
  const { owner, auditor } = await organization(request, run);

  const mine = await as(browser, owner, "/platform/esg?section=evidence");
  await mine.getByRole("button", { name: "Upload a document" }).first().click();
  const form = mine.locator("[data-document-upload]");
  await form.getByLabel("Kind of document").selectOption("supplier_declaration");
  await form.locator('input[type="file"]').setInputFiles({ name: "not-a-pdf.pdf", mimeType: "application/pdf", buffer: Buffer.from("MZ a program") });
  await form.getByRole("button", { name: "Upload", exact: true }).click();
  await expect(mine.getByRole("alert").filter({ hasText: "The content is checked, not the file name" })).toBeVisible();
  await form.locator('input[type="file"]').setInputFiles({ name: "declaration.pdf", mimeType: "application/pdf", buffer: pdf("SUPPLIER DECLARATION", `Fictional supplier ${run}`, "Recycled share 40 percent") });
  await form.getByRole("button", { name: "Upload", exact: true }).click();

  const record = mine.locator("[data-evidence-record]");
  await expect(record).toHaveAttribute("data-evidence-status", "NEEDS_REVIEW", { timeout: 60_000 }); // the service's own state
  await expect(mine.locator("[data-read-text]")).toContainText("Recycled share 40 percent");
  await expect(mine.locator('[data-page-image="1"]')).toBeVisible();
  await expect(mine.locator('[data-blocker="OWN_UPLOAD"]')).toBeVisible();
  await expect(mine.getByRole("button", { name: "Approve document" })).toBeDisabled();
  await expect(record.getByText("Not scanned: no scanner is connected")).toBeVisible(); // never called scanned
  const address = new URL(mine.url());

  const theirs = await as(browser, auditor, address.pathname + address.search, "bn");
  await expect(theirs.locator("[data-read-text]")).toContainText("Recycled share 40 percent"); // quoted, not translated
  const axe = await new AxeBuilder({ page: theirs }).include("[data-text-document]").withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
  expect(axe.violations.map((v) => `${v.id}: ${v.nodes[0]?.target}`)).toEqual([]);
  await theirs.getByRole("button", { name: "নথি অনুমোদন করুন" }).click();
  await expect(theirs.locator("[data-evidence-record]")).toHaveAttribute("data-evidence-status", "APPROVED");

  await mine.reload();
  await expect(record).toHaveAttribute("data-evidence-status", "APPROVED");
  await mine.getByRole("button", { name: "Back to documents" }).click();
  await expect(mine.getByRole("row").filter({ hasText: "declaration.pdf" })).toContainText("Approved");
});

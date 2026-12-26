// P08: the Earth Observatory on the demonstration data. The images are genuine public scenes; every figure on the page is
// compared with the answer of the service, drafts are "not sent" until the service has them, and no credit is ever shown.
import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { onPageError } from "./page-errors";

const base = () => test.info().project.use.baseURL ?? "http://127.0.0.1:3100";
const view = (page: Page, id: string) => page.locator(`[data-observatory-view="${id}"]`);
const shown = (page: Page) => page.locator("[data-layer-shown]");
const tab = (page: Page, name: string) => page.getByRole("tab", { name, exact: true }).click();

async function open(page: Page, query = "", language = "en") {
  await page.context().addCookies([{ name: "carbonos-lang", value: language, url: base() }]);
  await page.route(/arcgisonline\.com|basemaps/, (r) => r.abort()); // the background is not evidence and not needed
  await page.goto(`/platform/esg?section=observatory${query}`);
  await expect(page.locator("[data-observatory-view]")).toBeVisible({ timeout: 60_000 });
}
const as = async (page: Page, name: string) => {
  await tab(page, name);
  await expect(page.getByRole("tab", { name, exact: true })).toHaveAttribute("aria-selected", "true");
  await expect(page.locator("[data-observatory-view]")).toBeVisible({ timeout: 30_000 });
};
const axe = async (page: Page, scope: string) => {
  await page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== "running"));
  const found = await new AxeBuilder({ page }).include(scope).exclude(".maplibregl-ctrl-attrib").analyze();
  expect(found.violations.map((v) => `${v.id}: ${v.nodes[0].html}`)).toEqual([]);
};
const noSidewaysScroll = async (page: Page) => expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
const answerOf = (page: Page, part: string | RegExp) => page.waitForResponse((r) => (typeof part === "string" ? r.url().includes(part) : part.test(r.url())) && r.ok()); // the figures, not the picture beside them

test("ten steps: from a genuine image to an honest answer about credits", async ({ page }) => {
  test.setTimeout(240_000);
  const problems: string[] = [];
  onPageError(page, (m) => problems.push(m));
  // 1 and 2: the site, its newest clear image and where the image comes from
  const list = answerOf(page, "/scenes");
  await open(page);
  const scenes = await (await list).json();
  await as(page, "Contributor");
  await expect(shown(page)).toHaveAttribute("data-layer-shown", /^picture:.*true_colour/);
  await expect(page.locator("[data-observatory-notice]")).toContainText("No project or landholder takes part");
  await page.getByRole("button", { name: "About this image" }).click();
  const drawer = page.getByRole("dialog");
  const newest = scenes.filter((s: any) => s.source === "sentinel-2").at(-1);
  await expect(drawer).toContainText(newest.item_id);
  await expect(drawer).toContainText("Contains modified Copernicus Sentinel data");
  await drawer.getByRole("button", { name: "Compare with the stored file" }).click();
  await expect(drawer.locator('[data-check="SAME"]')).toBeVisible();
  await axe(page, '[role="dialog"], dialog');
  await page.keyboard.press("Escape");

  // 3 and 4: through time with the keyboard; a cloudy date is marked and gives no average
  const line = page.getByRole("slider", { name: "Date of the image" });
  await line.focus();
  await page.keyboard.press("Home");
  await expect(page.locator("[data-shown-date]")).toHaveAttribute("data-shown-date", "2001-01-21");
  await page.keyboard.press("End");
  await expect(page.locator("[data-shown-date]")).toHaveAttribute("data-shown-date", newest.observed_on);

  // 5: another layer, with its legend
  await page.getByLabel("Layer", { exact: true }).selectOption("ndvi");
  await expect(shown(page)).toHaveAttribute("data-layer-shown", /name=ndvi/);
  await expect(page.locator('[data-legend="ndvi"]')).toBeVisible();
  await page.getByLabel("Layer", { exact: true }).selectOption("land_cover");
  await expect(shown(page)).toHaveAttribute("data-layer-shown", /name=land_cover/);
  await expect(page.locator('aside [data-kind="CLASS"]')).toBeVisible();

  // 6: two dates and a divider that the keyboard moves
  await tab(page, "Two dates");
  await expect(shown(page)).toHaveAttribute("data-layer-shown", /^compare/);
  const divider = page.locator('[data-divider] input[type="range"]');
  await divider.focus();
  await page.keyboard.press("ArrowRight");
  await expect(divider).toHaveValue("51");

  // 7: what changed, in the hectares of the service; a second later date takes away what only one image shows
  const answer = answerOf(page, "/change?");
  await tab(page, "What changed");
  const change = await (await answer).json();
  const result = page.locator("[data-change]");
  await expect(result.locator('[data-class="LOSS"]')).toContainText(String(Math.round(change.hectares.LOSS)));
  await expect(result).toContainText("The image does not show why a place changed");
  const second = page.getByLabel("Second later image");
  const again = answerOf(page, /\/change\?.*confirm_id=/);
  await second.selectOption({ index: 1 });
  const confirmed = await (await again).json();
  expect(confirmed.hectares.LOSS).toBeLessThan(change.hectares.LOSS);
  await expect(result.locator('[data-class="NOT_CONFIRMED"]')).toBeVisible();
  await axe(page, '[data-observatory-view="atlas"]');

  // 8: the result is kept, and worked out again from the stored images
  await result.getByRole("button", { name: "Keep this result" }).click();
  await result.getByRole("button", { name: "Evidence and steps" }).click();
  await page.locator('[data-result="CHANGE"]').getByRole("button", { name: /^Open/ }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Check again" }).click();
  await expect(page.getByRole("dialog").locator('[data-check="SAME"]')).toBeVisible({ timeout: 30_000 });
  await page.keyboard.press("Escape");

  // 9: the steps to a credit. The service says no, with reasons, and gives no amount
  await expect(page.locator("[data-gate]")).toHaveAttribute("data-gate", "NOT_CREDITABLE");
  await expect(page.locator("[data-gate]")).toContainText("No credit can be claimed");
  await expect(page.locator('[data-step="FIELD_PLOTS"], [data-step][data-step-state="MISSING"]').first()).toBeVisible();
  await expect(view(page, "evidence")).not.toContainText(/tCO2e|\$|৳/);
  await axe(page, '[data-observatory-view="evidence"]');

  // 10: a summary that can be downloaded
  await page.getByRole("button", { name: "Make a summary" }).click();
  const row = page.locator('[data-report="1"]');
  await expect(row).toBeVisible({ timeout: 30_000 });
  const [file] = await Promise.all([page.waitForEvent("download"), row.getByRole("button", { name: /^JSON/ }).click()]);
  const stream = await file.createReadStream();
  const parts: Buffer[] = [];
  for await (const c of stream) parts.push(c as Buffer);
  const report = JSON.parse(Buffer.concat(parts).toString("utf8"));
  expect(JSON.stringify(report)).toContain("NOT_CREDITABLE");
  await noSidewaysScroll(page);
  expect(problems).toEqual([]);
});

// 24 by 16 pixels, taken with the camera turned; its hidden data hold a position and the name "SecretPhone".
const TURNED_PHOTO = "/9j/4AAQSkZJRgABAQAAAQABAAD/4QCsRXhpZgAATU0AKgAAAAgAAwEPAAIAAAAMAAAAMgESAAMAAAABAAYAAIglAAQAAAABAAAAPgAAAABTZWNyZXRQaG9uZQAABAABAAIAAAACTgAAAAACAAUAAAADAAAAdAADAAIAAAACRQAAAAAEAAUAAAADAAAAjAAAAAAAAAAVAAAAAQAAADMAAAABAAAAJAAAAAEAAABZAAAAAQAAADAAAAABAAAAAAAAAAH/2wBDAAoHBwgHBgoICAgLCgoLDhgQDg0NDh0VFhEYIx8lJCIfIiEmKzcvJik0KSEiMEExNDk7Pj4+JS5ESUM8SDc9Pjv/2wBDAQoLCw4NDhwQEBw7KCIoOzs7Ozs7Ozs7Ozs7Ozs7Ozs7Ozs7Ozs7Ozs7Ozs7Ozs7Ozs7Ozs7Ozs7Ozs7Ozs7Ozv/wAARCAAQABgDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwDnaVaSlWvos1/3Ofy/NGGR/wDIwp/P/wBJYtFFFfDn6Of/2Q==";

test("a field record waits on the device without a connection and is sent once", async ({ page, context, browserName }) => {
  test.setTimeout(180_000);
  await open(page, "&view=field");
  await as(page, "Contributor");
  const form = page.locator("[data-field-form]");
  await form.getByRole("button", { name: "Save on this device" }).click();
  await expect(form.getByRole("alert")).toContainText("Who was there"); // nothing incomplete is kept
  // The WebKit of these tests cannot read any file, not even one on the device, while it is set offline; Safari only loses the network.
  if (browserName === "webkit") {
    await page.route(/^http/, (route) => route.abort("internetdisconnected"));
    await page.evaluate(() => Object.defineProperty(navigator, "onLine", { configurable: true, get: () => false }));
  } else await context.setOffline(true);
  await page.evaluate(() => window.dispatchEvent(new Event("offline")));
  await form.getByLabel("What do you record?").selectOption("COAST");
  await form.getByLabel("Who was there").fill("Surveyor 3");
  await form.getByLabel("Species").fill("Sundri");
  await form.getByLabel("Photos").setInputFiles({ name: "p.jpg", mimeType: "image/jpeg", buffer: Buffer.from(TURNED_PHOTO, "base64") });
  await expect(form.locator("[data-photo-count]")).toHaveAttribute("data-photo-count", "1");
  await form.getByRole("button", { name: "Save on this device" }).click();
  const draft = page.locator("[data-draft]");
  await expect(draft).toHaveCount(1);
  const kept = await page.evaluate(() => new Promise<any>((resolve) => {
    const db = indexedDB.open("carbonos-field");
    db.onsuccess = () => { const all = db.result.transaction("drafts").objectStore("drafts").getAll(); all.onsuccess = async () => {
      const photo: ArrayBuffer = all.result[0].photos[0], image = new Image();
      image.src = URL.createObjectURL(new Blob([photo]));
      await image.decode();
      db.result.close();
      resolve({ size: [image.naturalWidth, image.naturalHeight], text: String.fromCharCode(...new Uint8Array(photo)) });
    }; };
  }));
  expect(kept.size).toEqual([16, 24]); // upright
  // And without the name of the camera and the field for the position (0x8825). Safari writes an Exif part of its own: the size only.
  for (const hidden of [/SecretPhone/, /Exif[^]{0,300}\x88\x25/]) {
    expect(Buffer.from(TURNED_PHOTO, "base64").toString("latin1")).toMatch(hidden);
    expect(kept.text).not.toMatch(hidden);
  }
  await expect(page.locator("[data-online]")).toHaveAttribute("data-online", "false");
  await expect(draft.getByRole("button", { name: "Send", exact: true })).toBeDisabled();
  await expect(page.locator("[data-field-record]")).toHaveCount(0); // not called received

  if (browserName === "webkit") await page.unroute(/^http/);
  else await context.setOffline(false);
  await page.evaluate(() => window.dispatchEvent(new Event("online")));
  await page.reload(); // the draft outlives the page
  await expect(draft).toHaveCount(1, { timeout: 60_000 });
  await draft.getByRole("button", { name: "Send", exact: true }).click();
  await expect(page.locator('[data-field-record="COAST"]')).toBeVisible({ timeout: 30_000 });
  await expect(draft).toHaveCount(0);
  await expect(page.locator('[data-field-record="COAST"] [data-state]')).not.toHaveAttribute("data-state", "ACCEPTED_INTERNALLY");
  await axe(page, '[data-observatory-view="field"]');
  await noSidewaysScroll(page);

  // One's own record is not one's own to accept; the reviewer accepts in two steps and nothing is called verified.
  await page.locator("[data-field-record]").getByRole("button", { name: /^Open/ }).click();
  const drawer = page.getByRole("dialog");
  await expect(drawer.locator("[data-field-facts]")).toContainText("Sundri");
  await drawer.locator("[data-decide]").getByLabel("Reason").fill("Please read");
  await drawer.locator("[data-decide]").getByRole("button").click();
  await expect(drawer.locator("[data-decide]")).toHaveCount(0, { timeout: 30_000 });
  await page.keyboard.press("Escape");
  await as(page, "Reviewer");
  await expect(page.locator("[data-field-form]")).toHaveCount(0);
  await page.locator("[data-field-record]").getByRole("button", { name: /^Open/ }).click();
  await expect(drawer.locator("[data-decide] select option")).toHaveText(["Looked at by a second person", "Rejected"]);
  await drawer.locator("[data-decide]").getByLabel("Reason").fill("Compared with the photo");
  await drawer.locator("[data-decide]").getByRole("button").click();
  await expect(drawer).toContainText("Compared with the photo", { timeout: 30_000 }); // SQLite: one writer at a time, other workers write too
});

test("a site is registered from typed corners; without consent the service refuses", async ({ page }) => {
  let asked = 0;
  await open(page);
  await as(page, "Contributor");
  await page.getByRole("button", { name: "Register a site" }).click();
  const form = page.locator("[data-site-form]");
  await form.getByLabel("Name of the site").fill("Test block");
  await form.getByText("Or type corners", { exact: true }).first().click();
  await form.locator("textarea").fill("21.8600, 89.8000\n21.8600, 89.8050\n21.8650, 89.8050\n21.8650, 89.8000");
  await form.getByRole("button", { name: "Use these corners" }).click();
  await expect(form).toContainText("4 corners");
  await axe(page, "[data-site-form]");
  await form.getByRole("button", { name: "Register the site" }).click();
  await expect(form.getByRole("alert")).toContainText("the landholder agreed");
  await form.getByRole("checkbox").check();
  await form.getByLabel("Label for the landholder").fill("Farmer 7");
  await form.getByRole("button", { name: "Register the site" }).click();
  await expect(page.locator("[data-site]")).toContainText(/2[89] ha/, { timeout: 30_000 });
  // An outside company learns nothing about a private site: its background is loaded only when somebody asks for it.
  page.on("request", (r) => { if (r.url().includes("arcgisonline")) asked += 1; });
  await page.reload();
  await page.getByLabel("Site", { exact: true }).selectOption({ label: "Test block" });
  asked = 0;
  await page.reload();
  await expect(page.locator("[data-site]")).toContainText(/2[89] ha/, { timeout: 60_000 });
  const background = page.getByRole("button", { name: "Background: plain" });
  if (await page.evaluate(() => Boolean(document.createElement("canvas").getContext("webgl2")))) {
    await expect(page.locator('[data-atlas-map="map"] canvas')).toBeVisible({ timeout: 30_000 });
    await page.waitForLoadState("networkidle");
    expect(asked).toBe(0);
    await background.click();
    await expect.poll(() => asked).toBeGreaterThan(0);
  } else { // Firefox on the test computer cannot draw a map: it is said, and nobody outside is asked
    await expect(page.locator('[data-atlas-map="light"]')).toContainText("cannot draw", { timeout: 30_000 });
    await expect(background).toHaveCount(0);
    await page.waitForLoadState("networkidle");
    expect(asked).toBe(0);
  }
  await noSidewaysScroll(page);
});

test("the same pictures without a map, and a map that cannot be drawn", async ({ page }) => {
  await page.addInitScript(() => { HTMLCanvasElement.prototype.getContext = new Proxy(HTMLCanvasElement.prototype.getContext, { apply: (f, self, a: any) => (String(a[0]).includes("webgl") ? null : Reflect.apply(f, self, a)) }); });
  await open(page, "&mode=change");
  const flat = page.locator('[data-atlas-map="light"]');
  await expect(flat).toHaveAttribute("data-layer-shown", /^change/, { timeout: 30_000 });
  await expect(flat.getByRole("img")).toHaveAccessibleName(/21 Feb 2018 to 9 Feb 2026/);
  const coloured = await flat.locator("canvas").last().evaluate((c: HTMLCanvasElement) => c.getContext("2d")!.getImageData(0, 0, c.width, c.height).data.filter((_, i) => i % 4 === 3).some((v) => v > 0));
  expect(coloured).toBe(true);
  await page.getByRole("button", { name: "Read the middle of the map" }).click();
  await expect(page.locator("[data-point] table")).toBeVisible();
  await expect(page.locator("[data-point]")).toContainText("Landsat");
});

test("Bangla, dark, methods: tests and limits are stated, a proposal is never in force", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("carbonos-theme", "dark"));
  await open(page, "&view=methods", "bn");
  await expect(view(page, "methods").locator("h2, h3").first()).toHaveText(/[ঀ-৿]/);
  await expect(page.locator("[data-agreement]")).toContainText("33.9 %");
  await expect(page.locator('[data-methodology^="AMS"] [data-state]')).not.toHaveAttribute("data-state", "ACTIVE");
  await axe(page, '[data-observatory-view="methods"]');
  await noSidewaysScroll(page);
});

test("the old address of the Climate Atlas leads here", async ({ page }) => {
  await page.goto("/carbon-monitoring");
  await expect(page).toHaveURL(/section=observatory/);
});

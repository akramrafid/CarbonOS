// P09: industrial monitoring with the invented factory. Every figure on the page is compared with the answer of the service, what
// is simulated says so, what is not measured stays unmeasured, and nobody closes an incident about their own meter.
import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { onPageError } from "./page-errors";

const base = () => test.info().project.use.baseURL ?? "http://127.0.0.1:3100";
const view = (page: Page, id: string) => page.locator(`[data-monitoring-view="${id}"]`);
const as = async (page: Page, name: string) => {
  await page.getByRole("tab", { name, exact: true }).first().click();
  await expect(page.getByRole("tab", { name, exact: true }).first()).toHaveAttribute("aria-selected", "true");
  await expect(page.locator("[data-monitoring-view]")).toBeVisible({ timeout: 30_000 });
};
const axe = async (page: Page, scope: string) => {
  await page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== "running"));
  const found = await new AxeBuilder({ page }).include(scope).analyze();
  expect(found.violations.map((v) => `${v.id}: ${v.nodes[0].html}`)).toEqual([]);
};
const noSidewaysScroll = async (page: Page) => expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
const answer = async (page: Page, part: RegExp, act: () => Promise<unknown>) => {
  const waiting = page.waitForResponse((r) => part.test(r.url()) && r.ok(), { timeout: 60_000 });
  await act();
  return (await waiting).json();
};
const figure = (v: string | number) => { const n = Number(v); const d = Math.abs(n) >= 1000 ? 0 : Math.abs(n) >= 100 ? 1 : 2; return Number(n.toFixed(d)).toLocaleString("en-US", { maximumFractionDigits: 3 }); };

async function open(page: Page, query = "", language = "en") {
  await page.context().addCookies([{ name: "carbonos-lang", value: language, url: base() }]);
  await page.goto(`/platform/esg?section=monitoring${query}`);
  await expect(page.locator("[data-monitoring-view]")).toBeVisible({ timeout: 60_000 });
}
/** An own demonstration workspace with the simulated factory, as the data contributor. */
async function factory(page: Page) {
  await open(page);
  await expect(page.locator("[data-nothing-yet]")).toBeVisible();
  await as(page, "Contributor");
  await page.locator("[data-load-simulation]").click();
  await expect(page.locator("[data-flow]")).toBeVisible({ timeout: 60_000 });
}

test("from an empty register to a closed incident", async ({ page }) => {
  test.setTimeout(240_000);
  const problems: string[] = [];
  onPageError(page, (m) => problems.push(m));
  await factory(page);

  // Everything simulated says so, and the page does not claim that something is happening now.
  await expect(page.locator("[data-simulated-notice]")).toContainText("not measured");
  await expect(page.locator("main, body").first()).not.toContainText(/\blive\b/i);

  // Figures: exactly those of the service, for the main meter and for the parts behind it.
  const balance = await answer(page, /meters\/balance/, () => page.reload());
  const main = balance.items[0];
  const flow = page.locator("[data-flow]");
  await expect(flow).toContainText(`${figure(main.amount)} kWh`, { timeout: 30_000 });
  for (const part of main.below) await expect(flow.locator(`[data-flow-part="${part.point_id}"]`)).toContainText(`${figure(part.amount)} kWh`);
  await expect(flow.locator('[data-flow-part="rest"]')).toContainText(`${figure(main.rest)} kWh`);
  await expect(page.locator("[data-site-amount]").first()).toHaveAttribute("data-site-amount", main.amount);

  // One slider reads every meter at the same instant; the planted gap is "not measured", never 0.
  await expect(page.locator("[data-strip-row]")).toHaveCount(7);
  await expect(page.locator("[data-strip-row] [data-curve]")).toHaveCount(7, { timeout: 30_000 });
  const slider = page.getByRole("slider", { name: /Instant/ });
  await slider.focus();
  await page.keyboard.press("Home");
  await expect(page.locator("[data-instant]")).not.toHaveText("Choose with the slider");
  await expect(page.locator("[data-strip-value]").first()).toContainText("kW");
  expect(await page.locator('[data-strip-row="SIM-MAIN"] [data-gap]').count()).toBeGreaterThan(0);
  await axe(page, '[data-monitoring-view="site"]');

  // Down to one meter, to one day, to the readings as they were sent.
  await flow.getByRole("button", { name: "Sewing line A" }).click();
  await expect(page.locator('[data-meter="SIM-LINE-A"]')).toBeVisible();
  const curve = page.getByRole("slider", { name: /Sewing line A/ });
  await expect(curve).toBeVisible({ timeout: 30_000 });
  await curve.focus();
  await page.keyboard.press("ArrowRight");
  await expect(page.locator("[data-reading]")).toContainText("kW");
  await expect(page.locator('[data-finding="IMPOSSIBLE"]')).toBeVisible();
  await axe(page, '[data-monitoring-view="meter"]');
  const day = await answer(page, /report\?.*step=quarter/, () => page.locator('[data-finding="IMPOSSIBLE"]').getByRole("button").click());
  expect(day.step).toBe("quarter");
  await expect(page.locator("[data-amount]")).toHaveAttribute("data-amount", day.summary.amount);
  const raw = await answer(page, /\/readings\?/, () => page.getByRole("button", { name: "See the readings" }).click());
  const drawer = page.getByRole("dialog");
  await expect(drawer.locator("[data-raw-value]").first()).toHaveText(raw.items[0].value);
  expect(raw.items.some((r: any) => r.value === "999999999.000" && r.state === "INVALID")).toBe(true); // kept, marked, not used
  await expect(drawer).toContainText("999999999.000");
  await axe(page, "dialog");
  await page.keyboard.press("Escape");

  // The rules find what was planted and nothing else.
  await page.getByRole("tab", { name: /^Incidents/ }).click();
  await page.locator("[data-check]").click();
  await expect(page.locator("[data-incident]")).toHaveCount(3, { timeout: 30_000 });
  for (const rule of ["IMPOSSIBLE", "STUCK", "AFTER_HOURS"]) await expect(page.locator(`[data-incident="${rule}"]`)).toHaveCount(1);
  await axe(page, '[data-monitoring-view="incidents"]');
  await page.locator('[data-incident="AFTER_HOURS"]').getByRole("button").click();
  await expect(drawer.locator("[data-incident-why]")).toContainText("Outside the working hours");
  await expect(drawer.locator('[data-around] [data-band="AFTER_HOURS"]')).not.toHaveCount(0, { timeout: 30_000 });
  await expect(drawer.locator('[data-act="resolve"]')).toHaveCount(0); // the contributor set the meter up
  await drawer.locator('[data-act="acknowledge"]').click();
  await expect(drawer.locator('[data-incident-state="OPEN"]')).toBeVisible();
  await axe(page, "dialog");
  await page.keyboard.press("Escape");

  // Another person closes it, with a reason and with what it was.
  await as(page, "Reviewer");
  await page.locator('[data-incident="AFTER_HOURS"]').getByRole("button").click();
  await drawer.getByLabel("Note").fill("The night shift finished an urgent order.");
  await drawer.locator('[data-act="resolve"]').click();
  await expect(drawer.getByRole("alert")).toContainText("Say what it was");
  await drawer.getByLabel("What it was").selectOption("EXPECTED");
  await drawer.locator('[data-act="resolve"]').click();
  await expect(drawer.locator('[data-incident-state="RESOLVED"]')).toBeVisible();
  await expect(drawer.locator("[data-history]")).toContainText("urgent order");
  await page.keyboard.press("Escape");
  await expect(page.locator("[data-incident]")).toHaveCount(2);

  // Comparisons: the parts add up, no bill is invented, and the way into the ledger is explained.
  await page.getByRole("tab", { name: "Comparisons" }).click();
  await expect(page.locator('[data-balance-row="rest"]')).toBeVisible({ timeout: 30_000 });
  await expect(page.locator("[data-bills]")).toContainText("No approved bill carries the number");
  await expect(page.locator("[data-ledger-rule]")).toContainText("Simulated meters are always refused");
  await axe(page, '[data-monitoring-view="compare"]');
  expect(problems).toEqual([]);
});

test("a device, a point and a setting need two people, and a key is shown once", async ({ page }) => {
  test.setTimeout(240_000);
  const said: string[] = [];
  page.on("console", (m) => said.push(m.text()));
  page.on("request", (r) => said.push(r.url()));
  await factory(page);
  await page.getByRole("tab", { name: "Devices" }).click();
  await expect(page.locator("[data-physical-blocked]")).toContainText("not released");

  const register = async (values: Record<string, string>, selects: Record<string, string>) => {
    await page.getByRole("button", { name: "Register a device" }).click();
    const form = page.locator('[data-form="device"]');
    for (const [label, value] of Object.entries(selects)) await form.getByLabel(label, { exact: true }).selectOption({ label: value });
    for (const [label, value] of Object.entries(values)) await form.getByLabel(label, { exact: true }).fill(value);
    await form.getByRole("button", { name: "Register a device" }).click();
    await expect(form).toHaveCount(0, { timeout: 30_000 }); // on SQLite a write waits while another test loads its factory
  };
  await register({ Name: "Meter for steam", Maker: "Test", Model: "T1", "Serial number": "S-1" }, { "Kind of device": "Meter", Gateway: "Simulated gateway" });
  await register({ Name: "Real meter", Maker: "Test", Model: "T1", "Serial number": "R-1" }, { "Real or simulated": "Real (planning only)" });
  await register({ Name: "Second gateway", Maker: "Test", Model: "T1", "Serial number": "G-2" }, { "Kind of device": "Gateway" });

  await page.getByRole("button", { name: "Register a measuring point" }).click();
  const point = page.locator('[data-form="point"]');
  await point.getByLabel("Code", { exact: true }).fill("STEAM");
  await point.getByLabel("What is measured there").fill("Steam pressure");
  await point.getByLabel("What it measures").selectOption("pressure");
  await expect(point.getByLabel("Unit of the meter")).toHaveValue("bar");
  await axe(page, '[data-form="point"]');
  await point.getByRole("button", { name: "Register a measuring point" }).click();
  await expect(page.getByText("“Steam pressure” is registered.")).toBeVisible();

  // The proposal waits; who made it cannot decide; the reviewer can.
  await page.getByRole("tab", { name: "Meter", exact: true }).click();
  await page.getByRole("combobox", { name: "Meter", exact: true }).selectOption({ label: "Steam pressure (STEAM)" });
  await page.getByRole("button", { name: "Propose a change" }).click();
  const setting = page.locator('[data-form="setting"]');
  await setting.getByLabel("Device", { exact: true }).selectOption({ label: "Meter for steam" });
  await setting.getByLabel("Highest possible (bar)").fill("12");
  await setting.getByLabel("Reason").fill("New meter in the boiler house");
  await axe(page, '[data-form="setting"]');
  await setting.getByRole("button", { name: "Send for approval" }).click();
  await expect(page.locator('[data-setting="WAITING"]')).toBeVisible();
  await expect(page.locator("[data-decision]")).toHaveCount(0);
  await as(page, "Reviewer");
  await page.locator("[data-decision]").getByLabel("Why").fill("Compared with the plate");
  await page.locator("[data-decision]").getByRole("button", { name: "Approve" }).click();
  await expect(page.locator('[data-setting="APPROVED"]')).toBeVisible();

  // A real device cannot be put into service, by nobody. The simulated gateway can, by somebody who did not enter it.
  await page.getByRole("tab", { name: "Devices" }).click();
  await page.getByRole("button", { name: "Real meter" }).click();
  await expect(page.getByRole("dialog")).toContainText("They get no key and cannot send");
  await expect(page.getByRole("dialog").getByRole("button", { name: "Let it send" })).toHaveCount(0);
  await page.keyboard.press("Escape");
  await page.getByRole("button", { name: "Second gateway" }).click();
  await page.getByRole("dialog").getByLabel("Reason", { exact: true }).fill("Checked");
  await page.getByRole("dialog").getByRole("button", { name: "Let it send" }).click();
  await expect(page.getByRole("dialog").locator('[data-state="IN_SERVICE"]')).toBeVisible();
  await page.keyboard.press("Escape");

  await as(page, "Administrator");
  await page.getByRole("button", { name: "Second gateway" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Make a key" }).click();
  const shown = page.locator("[data-new-key]");
  await expect(shown).toHaveText(/^cbn_gw_.{40,}$/);
  const key = (await shown.textContent())!;
  await axe(page, "dialog");
  await page.getByRole("button", { name: "I have copied it" }).click();
  await expect(shown).toHaveCount(0);
  await page.reload();
  await expect(page.locator("[data-monitoring-view]")).toBeVisible({ timeout: 60_000 });
  await page.getByRole("button", { name: "Second gateway" }).click();
  await expect(page.locator("[data-keys]")).toContainText(`…${key.slice(-4)}`);
  const kept = await page.evaluate(() => document.documentElement.outerHTML + JSON.stringify({ ...localStorage }) + JSON.stringify({ ...sessionStorage }) + document.cookie + location.href);
  expect(kept.includes(key) || said.some((s) => s.includes(key))).toBe(false);
});

test("reading roles see everything and are offered nothing", async ({ page }) => {
  test.setTimeout(120_000);
  await factory(page);
  await as(page, "Auditor");
  await expect(page.locator("[data-flow]")).toBeVisible({ timeout: 30_000 });
  await page.getByRole("tab", { name: "Meter", exact: true }).click();
  await expect(page.locator("[data-setting]")).toBeVisible();
  await expect(page.getByRole("button", { name: "Propose a change" })).toHaveCount(0);
  await page.getByRole("tab", { name: "Devices" }).click();
  await expect(page.locator("[data-gateway-health]")).toBeVisible();
  await expect(page.getByRole("button", { name: /^Register/ })).toHaveCount(0);
  await page.getByRole("tab", { name: /^Incidents/ }).click();
  await expect(page.locator("[data-check]")).toHaveCount(0);
});

for (const [language, theme] of [["bn", "dark"], ["en", "light"]] as const) {
  test(`every view in ${language}, ${theme}: nothing sticks out, nothing fails the accessibility check, no text is missing`, async ({ page }) => {
    test.setTimeout(240_000);
    const missing: string[] = [];
    page.on("console", (m) => { if (/missing/i.test(m.text())) missing.push(m.text()); });
    await page.addInitScript((t) => localStorage.setItem("carbonos-theme", t), theme);
    await factory(page);
    for (const id of ["site", "meter", "devices", "incidents", "compare"]) {
      await open(page, id === "site" ? "" : `&view=${id}`, language);
      await expect(view(page, id)).toBeVisible();
      if (id === "site") await expect(page.locator("[data-strip-row] [data-curve]")).toHaveCount(7, { timeout: 30_000 });
      if (id === "meter") await expect(page.locator("[data-heat]")).toBeVisible({ timeout: 30_000 });
      if (id === "compare") await expect(page.locator('[data-balance-row="whole"]')).toBeVisible({ timeout: 30_000 });
      await noSidewaysScroll(page);
      await axe(page, `[data-monitoring-view="${id}"]`);
      if (language === "bn") expect(await view(page, id).innerText()).not.toMatch(/[০-৯]/); // Latin digits, as everywhere
    }
    expect(missing).toEqual([]);
  });
}

test("a service that fails shows no figure", async ({ page }) => {
  test.setTimeout(120_000);
  await factory(page);
  await page.route(/meters\/(balance|points\/[^/]+\/report)/, (r) => r.fulfill({ status: 503, body: "{}" }));
  await page.reload();
  await expect(page.locator("[data-strip-row]").first()).toBeVisible({ timeout: 60_000 });
  await expect(page.locator('[data-flows] [data-state-view="error"]')).toBeVisible({ timeout: 30_000 });
  await expect(page.locator("[data-curve]")).toHaveCount(0);
  await expect(page.locator("[data-site-amount]").first()).toHaveAttribute("data-site-amount", "");
  await page.route(/meters\/overview/, (r) => r.abort());
  await page.reload();
  await expect(page.locator('[data-state-view="offline"]')).toBeVisible({ timeout: 60_000 });
  await expect(page.locator("[data-monitoring-view]")).toHaveCount(0);
});

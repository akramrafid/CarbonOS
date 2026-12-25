// A-02: the demonstration path, from the sample bill to the evidence-linked report, with the keyboard only and with a
// visible focus on every control that is used. The mouse is never touched.
import { test, expect, type Locator, type Page } from "@playwright/test";
import { WORKSPACE_I18N } from "../../src/content/workspace/workspaceI18n.js";

async function tabTo(page: Page, target: Locator) {
  await expect(target).toBeEnabled({ timeout: 20_000 });
  for (let i = 0; i < 160; i += 1) {
    if (await target.evaluate((el) => el === document.activeElement)) {
      const visible = await target.evaluate((el) => {
        const s = getComputedStyle(el);
        return (s.outlineStyle !== "none" && parseFloat(s.outlineWidth) > 0) || s.boxShadow !== "none";
      });
      expect(visible, `focus is not visible on ${await target.innerText()}`).toBe(true);
      return;
    }
    await page.keyboard.press("Tab");
  }
  throw new Error(`Tab never reached ${target}`);
}

for (const lang of ["en", "bn"] as const) {
  test(`the demonstration path by keyboard (${lang})`, async ({ page, baseURL }, info) => {
    test.skip(info.project.name.startsWith("mobile"), "a phone has no Tab key; the phone layout is tested by touch in esg-demo-session");
    test.setTimeout(120_000);
    const T = (WORKSPACE_I18N as any)[lang].workspace;
    const button = (name: string | RegExp) => page.getByRole("button", typeof name === "string" ? { name, exact: true } : { name }).first();
    const press = async (target: Locator, key = "Enter") => { await tabTo(page, target); await page.keyboard.press(key); };
    const persona = async (id: string) => {
      const tabs = page.getByRole("tablist").filter({ has: page.getByRole("tab", { name: T.demoBanner[id], exact: true }) });
      await tabTo(page, tabs.locator('[role="tab"][aria-selected="true"]'));
      const wanted = tabs.getByRole("tab", { name: T.demoBanner[id], exact: true });
      for (let i = 0; i < 4 && (await wanted.getAttribute("aria-selected")) !== "true"; i += 1) {
        await page.keyboard.press("ArrowRight");
        await page.waitForTimeout(150);
      }
      await expect(wanted).toHaveAttribute("aria-selected", "true");
    };
    await page.context().addCookies([{ name: "carbonos-lang", value: lang, url: baseURL! }]);

    await page.goto("/platform/esg?section=evidence&view=intake");
    await expect(page.locator("[data-demo-runtime]")).toBeVisible({ timeout: 30_000 }); // the roles cannot be reached before
    await persona("contributor");
    await press(button(T.intake.sample));
    await expect(page.getByText(T.intake.sampleReady.split("{{")[0])).toBeVisible({ timeout: 15_000 });
    await press(button(T.intake.upload));
    await expect(page.locator('[data-intake-step="check"]')).toBeVisible({ timeout: 30_000 });
    const waiting = page.locator('[data-state="awaiting"] [data-confirm-value]');
    for (let left = await waiting.count(); left > 0; left -= 1) {
      await press(waiting.first());
      await expect(waiting).toHaveCount(left - 1);
    }
    await press(button(T.intake.toSend));
    await press(button(T.intake.previewRun));
    await expect(page.locator("[data-intake-preview]")).toContainText("101,376 kg");
    await press(button(T.intake.send));
    await expect(page.locator('[data-intake-sent] [data-status="SUBMITTED"]')).toBeVisible({ timeout: 15_000 });

    await press(page.getByRole("link", { name: T.intake.openLedger }));
    await expect(page.locator('[data-workspace-section="ledger"]')).toBeVisible();
    await persona("reviewer");
    await press(page.getByRole("row").filter({ hasText: "158,400" }).getByRole("button", { name: new RegExp(`^${T.ledgerPage.approve}`) }));
    await expect(page.getByText(T.ledgerPage.done.approve)).toBeVisible();
    await persona("contributor");
    await press(page.getByRole("complementary").getByRole("link", { name: T.sections.periods, exact: true }).first());
    await press(button(T.reports.run));
    await expect(page.locator('[data-run-total="scope2-location"]')).toContainText("4,309.408", { timeout: 15_000 });
    await press(button(T.reports.view));
    await expect(page.locator('[data-report-document="open"]')).toBeVisible();
    await press(page.locator('[data-report-document="open"]').getByRole("button", { name: T.report.close }).first());
    await expect(page.locator('[data-report-document="open"]')).toHaveCount(0);
  });
}

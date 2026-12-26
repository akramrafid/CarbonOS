// Every route in both languages and both themes, at the width of the running project: no WCAG 2.2 A or AA violation
// that axe can find, the page language set by the server, no console or hydration error, no sideways scrolling, and a
// layout shift of at most 0.1. A visitor's language choice is a cookie, so it must hold on each route after a load.
import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { RETIRED_ROUTES } from "../../src/config/retiredRoutes.js";
import { WORKSPACE_SECTIONS } from "../../src/config/workspaceSections.js";
import { onPageError } from "./page-errors";

const ROUTES = [
  "/", "/how-it-works", "/technology", "/solutions", "/pilot", "/bangladesh-pilot",
  ...["solar-irrigation", "rice-methane", "clean-cookstoves", "waste-to-energy", "mangrove-carbon", "brick-kilns"].map((s) => `/sectors/${s}`),
  ...["about", "trust", "framework-docs", "api-docs", "careers", "privacy", "terms"].map((s) => `/company/${s}`),
  "/farmers-ai", Object.keys(RETIRED_ROUTES)[0], "/forbidden", "/no-such-page",
  "/platform/esg?section=evidence&view=intake",
  ...WORKSPACE_SECTIONS.filter((s: any) => !s.planned && !s.path).map((s: any) => `/platform/esg?section=${s.id}`),
];

for (const route of ROUTES) {
  test(route, async ({ browser, baseURL, viewport }) => {
    test.setTimeout(120_000);
    const found: string[] = [];
    for (const lang of ["en", "bn"]) {
      for (const theme of ["light", "dark"] as const) {
        const at = `${lang} ${theme}`;
        const context = await browser.newContext({ viewport, baseURL, colorScheme: theme, reducedMotion: "reduce" });
        await context.addCookies([{ name: "carbonos-lang", value: lang, url: baseURL! }]);
        await context.addInitScript((value) => {
          localStorage.setItem("carbonos-theme", value);
          (window as any).__cls = 0;
          (window as any).__moved = [];
          new PerformanceObserver((list) => {
            for (const e of list.getEntries() as any[]) if (!e.hadRecentInput) {
              (window as any).__cls += e.value;
              // What moved, so that a failure on another computer can be understood from its message.
              if (e.value > 0.02) (window as any).__moved.push(`${e.value.toFixed(3)} at ${Math.round(e.startTime)} ms: ${e.sources.map((x: any) => `${x.node?.nodeName}.${String(x.node?.className ?? "").slice(0, 40)} y${Math.round(x.previousRect.y)}→${Math.round(x.currentRect.y)} h${Math.round(x.previousRect.height)}→${Math.round(x.currentRect.height)}`).join("; ")}`);
            }
          }).observe({ type: "layout-shift", buffered: true });
        }, theme);
        const page = await context.newPage();
        onPageError(page, (m) => found.push(`${at}: page error ${m.slice(0, 200)}`));
        page.on("console", (m) => {
          // Map tiles and the satellite service are outside this computer; every other error counts.
          if (m.type() === "error" && !(route === "/no-such-page" && m.text().includes("404")) && !/^https?:\/\/(?!127\.0\.0\.1)/.test(m.location().url)) found.push(`${at}: console ${m.text().slice(0, 200)}`);
        });
        const response = await page.goto(route, { waitUntil: "load" });
        const html = await response!.text();
        if (html.match(/data-route-path[\s\S]*?<\/main>/)?.[0].includes('<template id="B:')) found.push(`${at}: the server sent a placeholder instead of the page`);
        const sent = html.match(/<html[^>]*\blang="(\w+)"/)?.[1];
        if (sent !== lang) found.push(`${at}: the server sent lang="${sent}"`);
        await expect(page.locator("h1").first()).toBeVisible({ timeout: 15_000 });
        if (route.startsWith("/platform/esg")) await expect(page.locator("[data-workspace-section]")).toBeVisible({ timeout: 20_000 });
        await page.waitForTimeout(700);
        const state = await page.evaluate(() => ({
          lang: document.documentElement.lang, cls: (window as any).__cls as number, moved: (window as any).__moved as string[],
          overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        }));
        if (state.lang !== lang) found.push(`${at}: the page changed to lang="${state.lang}"`);
        if (state.overflow > 1) found.push(`${at}: ${state.overflow}px wider than the screen`);
        if (state.cls > 0.1) found.push(`${at}: layout shift ${state.cls.toFixed(3)} (${state.moved.join(" | ")})`);
        const { violations } = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
        for (const v of violations) found.push(`${at}: ${v.id} (${v.impact}) ${v.nodes.slice(0, 3).map((n) => n.target.join(" ")).join(" | ")}`);
        await context.close();
      }
    }
    expect(found).toEqual([]);
  });
}

// WCAG 1.4.10: at 320 px (a 1280 px screen at 400 % zoom) nothing needs sideways scrolling except inside a table or tab
// list. 720 px is a 1440 px screen at 200 % zoom.
const WIDTHS = [320, 390, 720, 768, 1440, 1920, 2560];
for (const lang of ["en", "bn"]) {
  test(`every route fits every width (${lang})`, async ({ browser, baseURL }, info) => {
    test.skip(!info.project.name.startsWith("mobile"), "one project is enough: the width is set here");
    test.setTimeout(240_000);
    const context = await browser.newContext({ viewport: { width: 320, height: 640 }, baseURL, reducedMotion: "reduce" });
    await context.addCookies([{ name: "carbonos-lang", value: lang, url: baseURL! }]);
    const page = await context.newPage();
    const found: string[] = [];
    for (const route of ROUTES) {
      await page.goto(route, { waitUntil: "load" });
      if (route.startsWith("/platform/esg")) await expect(page.locator("[data-workspace-section]")).toBeVisible({ timeout: 20_000 });
      for (const width of WIDTHS) {
      await page.setViewportSize({ width, height: 800 });
      await page.waitForTimeout(width === 320 ? 500 : 120);
      found.push(...(await page.evaluate((width) => {
        const inScroller = (el: Element | null): boolean => !!el && (/(auto|scroll)/.test(getComputedStyle(el).overflowX) || inScroller(el.parentElement));
        const wide = [...document.querySelectorAll("main :is(h1,h2,h3,p,li,label,button,a,input,select,dt,dd)")].filter((el) => {
          const box = el.getBoundingClientRect();
          return box.width > 0 && box.right > width + 2 && box.left < width && !el.closest(".sr-only,[aria-hidden=true]") && !inScroller(el);
        });
        const extra = document.documentElement.scrollWidth - document.documentElement.clientWidth;
        return [...(extra > 1 ? [`${extra}px wider than the screen`] : []), ...wide.slice(0, 3).map((el) => `cut off: ${el.tagName} "${(el.textContent || "").trim().slice(0, 50)}"`)];
      }, width)).map((text) => `${route} at ${width}: ${text}`));
      }
    }
    await context.close();
    expect(found).toEqual([]);
  });
}

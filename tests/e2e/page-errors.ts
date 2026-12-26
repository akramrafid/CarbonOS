import type { Page } from "@playwright/test";

/**
 * Tells about script errors of the page. When a page is left while its requests are still running, WebKit reports each of them as
 * "... due to access control checks."; that is a cancelled request and no error of the page. A real refusal between origins would still
 * show: its data would be missing in every browser, and Chromium and Firefox run the same tests.
 */
export function onPageError(page: Page, tell: (message: string) => void) {
  page.on("pageerror", (e) => {
    if (!/ due to access control checks\.$/.test(e.message)) tell(e.message);
  });
}

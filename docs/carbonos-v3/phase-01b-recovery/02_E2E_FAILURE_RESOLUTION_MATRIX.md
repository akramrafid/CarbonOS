# 02 — Playwright E2E Failure Resolution Matrix

**Baseline Failing Run:** `esg-ci` Run `48002155939` (`frontend` job `147259627635`, HEAD `896a377`)  
**Baseline Outcome:** `10 failed, 3 flaky, 6 did not run, 326 passed` (13 total failing/flaky test items + 6 skipped due to serial-block abort)  
**Recovery Commit:** `df9ebb6` (`fix(e2e): restore verified ESG authenticity and user journey contracts`)

---

## 1. Complete 13-Item Baseline Failure & Flake Inventory

| # | Spec File & Line | Test Name | Viewport Project | Baseline Status | Exact Baseline Failure | Root Cause Class | Resolution |
|---:|---|---|---|---|---|---|---|
| 1 | `esg-authenticity.spec.ts:10` | `unextractable upload shows an error, not sample consumption` | `desktop-chromium` | **FAILED** | `Locator: getByText(/Extraction failed/)` timed out (5000 ms) | **App hydration race + ephemeral 4s toast UX** | Imported `ExecutiveOverviewPanel` eagerly (default initial tab), added `data-hydrated="true"` readiness marker, added persistent inline `<div role="alert">` for `extractionError`, waited for hydration in `beforeEach`. |
| 2 | `esg-authenticity.spec.ts:18` | `demo sample is labelled as demo, never as verified` | `desktop-chromium` | **FAILED** | `Locator: getByRole('status').filter({ hasText: 'DEMO SAMPLE' })` timed out | **App hydration race** (SSR button clicked before React attached `onClick`) | Same eager hydration + `[data-hydrated="true"]` readiness wait in `beforeEach`. |
| 3 | `esg-journey.spec.ts:38` | `organization admin completes the Scope 2 journey to a locked, reproducible report` | `desktop-chromium` | **FAILED** | `GRI 305-3` row expected `"Scope 3 accounting is not implemented"` | **Outdated pre-0012 test expectation** (`esg_metrics.py:169` now reports `"Scope 3 inventory is not included in locked snapshot"` after Scope 3 Cat 1–15 was implemented) | Updated line 164 assertion to `"Scope 3 inventory is not included in locked snapshot"` while preserving strict `MISSING_DATA` gap verification and zero `"compliant"` claims. |
| 4 | `phase01a-smoke.spec.ts:49` | `homepage renders cleanly across all 5 required viewports` | `desktop-chromium` | **FAILED** (+2 serial tests did not run) | `net::ERR_CONNECTION_REFUSED at http://127.0.0.1:3105/` | **Hardcoded port mismatch** (`phase01a-smoke.spec.ts` ignored Playwright `baseURL` on `:3000`) | Wired `phase01a-smoke.spec.ts` to use Playwright fixture `baseURL` (with `QA_BASE_URL` override), defaulted output to `test-results/phase01a-smoke` unless `QA_OUT_DIR` is set, and added explicit per-test timeouts for multi-route axe loops. |
| 5 | `esg-authenticity.spec.ts:10` | `unextractable upload shows an error, not sample consumption` | `tablet-chromium` | **FLAKY** (failed attempt 1, passed retry) | `getByText(/Extraction failed/)` timed out | **App hydration race + ephemeral toast** | Fixed identically via #1. |
| 6 | `esg-authenticity.spec.ts:18` | `demo sample is labelled as demo, never as verified` | `tablet-chromium` | **FLAKY** (failed attempt 1, passed retry) | `getByRole('status').filter({ hasText: 'DEMO SAMPLE' })` timed out | **App hydration race** | Fixed identically via #2. |
| 7 | `esg-journey.spec.ts:38` | `organization admin completes the Scope 2 journey to a locked, reproducible report` | `tablet-chromium` | **FAILED** | `GRI 305-3` pre-0012 string mismatch | **Outdated pre-0012 test expectation** | Fixed identically via #3. |
| 8 | `phase01a-smoke.spec.ts:49` | `homepage renders cleanly across all 5 required viewports` | `tablet-chromium` | **FAILED** (+2 serial tests did not run) | `net::ERR_CONNECTION_REFUSED at http://127.0.0.1:3105/` | **Hardcoded port mismatch** | Fixed identically via #4. |
| 9 | `esg-authenticity.spec.ts:18` | `demo sample is labelled as demo, never as verified` | `mobile-chromium` | **FLAKY** (failed attempt 1, passed retry) | `getByRole('status').filter({ hasText: 'DEMO SAMPLE' })` timed out | **App hydration race** | Fixed identically via #2. |
| 10 | `esg-authenticity.spec.ts:10` | `unextractable upload shows an error, not sample consumption` | `mobile-chromium` | **FAILED** | `getByText(/Extraction failed/)` timed out | **App hydration race + ephemeral toast** | Fixed identically via #1. |
| 11 | `esg-authenticity.spec.ts:24` | `assistant failure shows unavailable state without citations` | `mobile-chromium` | **FAILED** | `getByText(/ESG assistant is unavailable/)` timed out | **App hydration race** (SSR `Run AI` button clicked before React hydrated) | Fixed identically via #1/#2 (`data-hydrated="true"` + eager `ExecutiveOverviewPanel`). |
| 12 | `esg-journey.spec.ts:38` | `organization admin completes the Scope 2 journey to a locked, reproducible report` | `mobile-chromium` | **FAILED** | `GRI 305-3` pre-0012 string mismatch | **Outdated pre-0012 test expectation** | Fixed identically via #3. |
| 13 | `phase01a-smoke.spec.ts:49` | `homepage renders cleanly across all 5 required viewports` | `mobile-chromium` | **FAILED** (+2 serial tests did not run) | `net::ERR_CONNECTION_REFUSED at http://127.0.0.1:3105/` | **Hardcoded port mismatch** | Fixed identically via #4. |

---

## 2. Files Modified (Zero Weakened Assertions)

- `src/views/platform/SaaSDashboard.jsx`: Eagerly imported default initial tab `ExecutiveOverviewPanel` (eliminating Suspense flash on initial load) and exposed `data-hydrated="true"` once client hydration completes.
- `src/features/saas/hooks/useSaaSRagAndExtraction.js`, `src/features/saas/components/ExecutiveOverviewPanel.jsx`, `src/features/saas/components/overview/InvoiceFootprintSection.jsx`: Added persistent `extractionError` state and accessible `<div role="alert">` inline banner so extraction failures remain visible instead of disappearing when the 4 s toast closes.
- `tests/e2e/esg-authenticity.spec.ts`: Waited for `[data-hydrated="true"]` and interactive button mount in `beforeEach`; zero assertions weakened or removed.
- `tests/e2e/esg-journey.spec.ts`: Updated line 164 to assert `"Scope 3 inventory is not included in locked snapshot"`, matching `inference/esg_rag/esg_metrics.py:169`.
- `tests/e2e/phase01a-smoke.spec.ts`: Resolved URLs from Playwright fixture `baseURL` (with `QA_BASE_URL` override) and isolated default artifact writes to `test-results/phase01a-smoke`.

---

## 3. Local Verification Evidence

| Run | Scope | Passed | Failed | Flaky | Skipped | Notes |
|---|---|---:|---:|---:|---:|---|
| Targeted recovery verification | `esg-authenticity.spec.ts`, `esg-journey.spec.ts`, `phase01a-smoke.spec.ts` (all 3 viewports) | **30** | **0** | **0** | **0** | All 13 baseline failures/flakes + 6 previously unrun serial tests passed on first attempt (`1.2m`). |
| Full local matrix (`logs/playwright-full-e2e.log`) | All 9 specs across `desktop`, `tablet`, `mobile` (`345` tests, `retries: 0`) | **344** | **1** | **0** | **0** | 1 transient local CPU-contention `goto` timeout in `card-clipping.spec.ts:119` while parallel lint/Django/pytest ran simultaneously. |
| Clean re-verification of `card-clipping.spec.ts` | All 3 viewports (`36` tests, `retries: 0`) | **36** | **0** | **0** | **0** | Passed `36/36` cleanly in `1.0m` with zero retries. |
| Production server (`next start`) smoke + axe | `phase01a-smoke.spec.ts` (`desktop-chromium`) | **3** | **0** | **0** | **0** | `0` critical axe violations, `7/8` routes `0` violations, `/platform/mrv-dashboard` unchanged at `12` serious contrast nodes. |

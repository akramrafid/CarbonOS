# 09 — Browser Smoke QA Baseline

- **Execution Date:** 2026-12-08
- **Target Tested:** Local production Next.js 16.5.1 build (`npm run build && next start -H 127.0.0.1 -p 3105`)
- **Test Specification:** `tests/e2e/phase01a-smoke.spec.ts` (Playwright `@playwright/test 1.56.1`, `desktop-chromium` project)
- **Raw Machine Log:** `docs/carbonos-v3/phase-01a/logs/playwright-smoke-baseline.json`
- **Outcome:** **3 / 3 Playwright test suites PASSED (`22.4s`)**; 13 baseline screenshots captured under `docs/carbonos-v3/phase-01a/screenshots/`.

---

## 1. Homepage Multi-Viewport Smoke Matrix (5 Required Viewports)

| Viewport | HTTP Status | Horizontal Overflow | `<h1>` Count | Console Errors | Uncaught Page Errors | Screenshot |
|---|---:|---:|---:|---:|---:|---|
| `1920 × 1080` | 200 | `0 px` | 1 | 0 | 0 | `screenshots/local-home-1920x1080.png` |
| `1440 × 900` | 200 | `0 px` | 1 | 0 | 0 | `screenshots/local-home-1440x900.png` |
| `768 × 1024` | 200 | `0 px` | 1 | 0 | 0 | `screenshots/local-home-768x1024.png` |
| `390 × 844` | 200 | `0 px` | 1 | 0 | 0 | `screenshots/local-home-390x844.png` |
| `360 × 800` | 200 | `0 px` | 1 | 0 | 0 | `screenshots/local-home-360x800.png` |

---

## 2. Essential Routes Smoke Matrix (`1440 × 900` Desktop)

| Route | Expected HTTP | Actual HTTP | Overflow | `<h1>` | Console Errors | Page Errors | Notes |
|---|---:|---:|---:|---:|---:|---:|---|
| `/` | 200 | **200** | `0 px` | 1 | 0 | 0 | Clean render |
| `/platform/esg` | 200 | **200** | `0 px` | 1 | 0 | 0 | Clean render (offline local demo fallback active when `NEXT_PUBLIC_FASTAPI_API_URL` unset) |
| `/carbon-monitoring` | 200 | **200** | `0 px` | 1 | **6** | 0 | **Recorded Defect:** 6 `net::ERR_CONNECTION_REFUSED` errors attempting to reach unstarted local API `:8000` (tracked for Phase 01B/01C graceful offline guard) |
| `/platform/carbon-registry` | 200 | **200** | `0 px` | 1 | 0 | 0 | Clean render |
| `/platform/mrv-dashboard` | 200 | **200** | `0 px` | 1 | 0 | 0 | **Verified Fixed:** `<DataProvenanceBadge />` import fix prevents runtime crash (`0` pageErrors) |
| `/platform/marketplace` | 200 | **200** | `0 px` | 1 | 0 | 0 | Clean render |
| `/forbidden` | 200 | **200** | `0 px` | 1 | 0 | 0 | Clean 403 UI recovery page |
| `/nonexistent-phase01a-404` | 404 | **404** | `0 px` | 1 | 1 (404 resource log) | 0 | Clean branded 404 UI |
| `/platform/esg` (Signed-Out Flag) | 200 | **200** | `0 px` | 1 | 0 | 0 | Confirmed `carbonos.esg.demo_signed_out=true` prevents auto-provisioning (`screenshots/local-esg-signed-out-1440x900.png`) |

---

## 3. Playwright Configuration Fixed for Next.js 16

Updated `playwright.config.ts` to replace broken Vite flags (`npm run dev -- --host ... --strictPort`, `VITE_*`, forced system `channel: "chrome"`) with Next.js 16 flags (`npm run dev -- -H 127.0.0.1 -p 3000`, `NEXT_PUBLIC_*`, optional `CHROMIUM_EXEC_PATH`).

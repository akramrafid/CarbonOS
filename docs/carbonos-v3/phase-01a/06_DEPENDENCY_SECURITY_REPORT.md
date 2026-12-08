# 06 — Dependency Security Remediation Report

- **Remediation Date:** 2026-12-08
- **Method:** Controlled, non-forced surgical remediation (`npm uninstall puppeteer`, `npm install i18next@latest`, non-forced `npm audit fix`). `npm audit fix --force` was **NOT** used.
- **Evidence Files:** `docs/carbonos-v3/phase-01a/logs/npm-audit-before.json` and `npm-audit-after.json`

---

## 1. Before vs After Summary (Measured)

| Severity | Phase 0 / Pre-01A Baseline | Phase 01A After Remediation | Delta |
|---|---:|---:|---:|
| **Critical** | 0 | **0** | 0 |
| **High** | **7** | **0** | **-7 (100% resolved)** |
| **Moderate** | **4** | **0** | **-4 (100% resolved)** |
| **Low** | 0 | **0** | 0 |
| **Total** | **11** | **0** | **-11 (100% resolved)** |

---

## 2. Vulnerability-by-Vulnerability Audit & Resolution Matrix

| Package | Severity | Direct / Transitive | Exposure Scope | Advisory / Risk | Action Taken | Verification |
|---|---|---|---|---|---|---|
| `puppeteer` (`^25.1.0`) | **High** | Direct (`devDependencies`) | Dev/test only (only referenced by obsolete `scripts/run_e2e_screenshots.mjs`) | Pulled vulnerable `puppeteer-core` & `chromium-bidi` | Removed `puppeteer` (`npm uninstall puppeteer`) and deleted unused `scripts/run_e2e_screenshots.mjs`; standardized browser automation on `@playwright/test` | `npm test` + Playwright smoke PASS |
| `puppeteer-core` | **High** | Transitive (`puppeteer`) | Dev/test only | Via `chromium-bidi` | Removed with `puppeteer` | Eliminated from lockfile |
| `chromium-bidi` | **High** | Transitive (`puppeteer`) | Dev/test only | Via `zod` | Removed with `puppeteer` | Eliminated from lockfile |
| `ws` (`<=8.22.2`) | **High** | Transitive (`puppeteer`) | Dev/test only | Memory exhaustion DoS via unbounded automatic pong responses | Removed with `puppeteer` | Eliminated from lockfile |
| `zod` (`<4.6.6`) | **High** | Transitive (`puppeteer`) | Dev/test only | Memory exhaustion validating oversized collections | Removed with `puppeteer` | Eliminated from lockfile |
| `i18next` (`<26.3.4`) | **Moderate** | Direct (`dependencies`) | **Production runtime** | `deepExtend` recurses into inherited built-ins (DoS) | Upgraded to patched `i18next@latest` (`>=26.3.4`) | `npm test` (i18n tests PASS) + `next build` PASS |
| `browserslist` (`<=4.28.6`) | **High** | Transitive (`tailwindcss`/`autoprefixer`) | Build-time only | Unbounded cache memory growth / untrusted `browserslist-stats.json` crash | Patched via non-forced `npm audit fix` | `next build` PASS |
| `source-map-js` (`1.0.0–1.2.1`) | **High** | Transitive (`postcss`) | Build-time only | Event-loop DoS through indexed source-map section offsets | Patched via non-forced `npm audit fix` | `next build` PASS |
| `baseline-browser-mapping` | **Moderate** | Transitive (`browserslist`) | Build-time only | Process termination on invalid input | Patched via non-forced `npm audit fix` | `next build` PASS |
| `postcss-selector-parser` | **Moderate** | Transitive (`tailwindcss`) | Build-time only | Quadratic selector parsing CPU exhaustion / AST recursion | Patched via non-forced `npm audit fix` | `next build` PASS |
| `protobufjs` (`7.5.0–7.6.4`) | **Moderate** | Transitive (`onnxruntime-web`) | Runtime/WASM tooling | Infinite loop in `.proto` option parsing | Upgraded to `protobufjs@7.6.6` via non-forced `npm audit fix` | `next build` PASS |

**Final Gate Verification:** `npm audit --audit-level=high` exits `0` (`found 0 vulnerabilities`), and is now enforced as a required step (`npm run audit:deps`) in both `.github/workflows/frontend-quality.yml` and `.github/workflows/esg-ci.yml`.

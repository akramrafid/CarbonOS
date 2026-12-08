# 11 — Performance, Accessibility & QA Assessment

- **Audit Date:** 2026-12-08
- **Environment:** macOS Apple Silicon, Node `v25.2.0`, npm `11.16.0`, Python `3.12.6`, Next.js `16.5.1` (Turbopack), Playwright `@playwright/test 1.56.1` (`chromium_headless_shell-1248`).

---

## 1. Actual Executed Commands & Measured Outputs

| Check | Exact Command Run | Exit Code | Measured Result | Critical Audit Critique |
|---|---|---:|---|---|
| **Frontend JS Unit Tests** | `npm test` (`node --test tests/js/*.test.mjs`) | `0` | **88 / 88 PASS** (`304.3 ms`) | **Important Limitation:** Most of the 88 tests are **static file-content regex assertions** (reading source files with `fs.readFileSync`) rather than rendered DOM/React Testing Library behavioral tests. They did NOT catch the live bottom-navbar overlap, truncated KPI text (`100% Eligi`), 25 unlabeled inputs, or offline `/platform/esg`. |
| **Color Literal Check** | `node scripts/check_colors.mjs` | `0` | **PASS** (0 raw hex class literals in `src/`) | Good static hygiene, though `editorial.css` maintains separate custom CSS outside Tailwind checks. |
| **Token Contrast Script** | `node scripts/check_contrast.mjs` | `0` | **PASS** (`74` token pairs >= 4.5:1) | Checks `tokens.css` variables only, not computed contrast on all live components or `editorial.css`. |
| **TypeScript Check** | `npm run lint` (`tsc --noEmit`) | `0` | **0 errors** | **Critical QA Blindspot:** `tsconfig.json` sets `"strict": false`, omits `"checkJs": true`, and **0 of 318 `src/` files are `.ts`/`.tsx`** — `tsc` checks zero application code! Furthermore, **ESLint is not installed or configured** (`lint` is just an alias for `tsc --noEmit`). |
| **Next.js Production Build** | `npm run build` (`next build`) | `0` | **PASS** (`15s`; `43/43` static + `1` dynamic = `44` routes) | Clean compile (`4.8s`), warns on parent `package-lock.json` (`turbopack.root` unset) and 7-month-old `caniuse-lite`. |
| **Orchestrator Doctor & Unit Tests** | `python3 -m orchestrator doctor` & `python3 -m unittest tests/test_orchestrator.py -v` | `0` | **35 / 35 PASS** (`0.588s`) | Tests the vendored `akstack` orchestrator only — not CarbonOS product logic. |
| **BD Grid Factor Tests** | `python3 -m unittest tests/test_bd_grid.py` | `0` | **13 / 13 PASS** | Confirms derivation engine blocks cleanly when primary BD grid files are missing. |
| **ESG / dMRV / Django Python Suites** | `python3 -m unittest tests/test_dmrv_allometry.py ...` | `1` (Error) | **Blocked locally** (`ModuleNotFoundError: sqlalchemy`, `django`, `pytest`, `chromadb`, `hypothesis` absent in local pyenv — no `.venv` created) | Recorded transparently as **UNEXECUTED LOCALLY** due to absent Python virtualenv; last recorded RAG/Bill eval metrics verified from `tests/eval_results.json`. |
| **Dependency Vulnerability Audit** | `npm audit --json` | `1` | **11 vulnerabilities** (`7 High`, `4 Moderate`, `0 Critical`) | Fixable immediately via removing `puppeteer` & updating `i18next` + lockfile. |
| **Playwright Multi-Viewport Live Audit** | Custom Playwright Chromium audit (`phase0_browser_audit.mjs` + CWV script) | `0` | **7 viewports × `/` + 23 desktop routes + 7 mobile routes** | Saved full JSON logs + 28 screenshots in `docs/carbonos-v3/phase-00/`. |
| **Lighthouse CLI / Axe-Core / Field CrUX** | `which lighthouse` → not found; `axe-core` not in `package.json`; no field RUM | N/A | **NOT MEASURED** | Explicitly flagged as unverified; must be added to CI in Phase 1 (`@axe-core/playwright` + Lighthouse CI). |

---

## 2. Production Bundle Analysis (Measured from `.next/static/`)

- **Total `.next/static` size:** **38 MB** (`6.3 MB` in `.next/static/chunks/`, `31.7 MB` in `.next/static/media/`)
- **Largest Single Assets Found:**
  1. `ort-wasm-simd-threaded.jsep.*.wasm` — **26.83 MB** (lazy-loaded only on `/farmers-ai`, never on `/`)
  2. **`maplibre-gl-dev.*.mjs` (2.54 MB) + `maplibre-gl-worker-dev.*.mjs` (1.29 MB)** — **BUILD DEFECT:** Turbopack copied **3.83 MB of development MapLibre bundles** into production `.next/static/media/` alongside prod `maplibre-gl.mjs` (`1.11 MB`) and `maplibre-gl-worker.mjs` (`551 KB`)!
  3. Largest compiled JS chunk (`0x8ukvu3hafcn.js`) — **1.07 MB** uncompressed.
  4. Largest CSS bundle (`3kr029-3j3mq3.css`) — **194 KB** uncompressed.
- **Unoptimized Public Raster Assets (`public/`):** `Hero.png` (**2.1 MB**), `footer_landscape.png` (**1.0 MB**), `farmers_hero_banner.png` (**934 KB**), `hero_landscape.png` (**930 KB**), `School_Bus_clean.png` (**365 KB**), `logo-green.png` (**266 KB**). Because `next.config.mjs:7` sets `images: { unoptimized: true }`, raw multi-megabyte PNGs ship directly to browsers.

---

## 3. Laboratory Performance Measurements (Live `https://carbon-os-beta.vercel.app/`, Unthrottled Desktop Broadband)

> **Lab vs Field Distinction:** The metrics below are **unthrottled desktop laboratory measurements** captured via headless Chromium on `2026-12-08`. **Zero real-user field measurements (CrUX / RUM INP / mobile 4G LCP)** currently exist. Targets are NOT yet verified as achieved in the field.

| Live Route | TTFB (Lab) | FCP (Lab) | LCP (Lab) | CLS (Lab) | TBT Proxy (Lab) | Total Transfer | JS Transfer | Image Transfer | Assessment vs Target |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `/` (Cold 1440px) | 147 ms | 812 ms | 812 ms | `0.0006` | `0 ms` | **3,637 KB** | **511 KB** | **3,061 KB** | **FAILS Asset Budget:** 3.06 MB images will breach `LCP <= 2.5s` on Bangladesh 4G mobile (~3–5 Mbps). |
| `/platform/esg` | 155 ms | 432 ms | 432 ms | `0.0010` | `0 ms` | 910 KB | **717 KB** | 83 KB | Heavy JS payload (`717 KB`) for an offline screen. |
| `/platform/saas-dashboard` | 144 ms | 420 ms | 500 ms | **`0.0718`** | `0 ms` | 965 KB | **760 KB** | 83 KB | Elevated CLS (`0.0718`) approaching `0.10` limit due to lazy panel shifts; heavy JS (`760 KB`). |
| `/carbon-monitoring` | 129 ms | 408 ms | 492 ms | `0.0463` | `0 ms` | 896 KB | **708 KB** | 83 KB | Heavy JS (`708 KB`); defer MapLibre strictly to map tab. |
| `/platform/marketplace` | 130 ms | 424 ms | 520 ms | **`0.0724`** | `0 ms` | 926 KB | **740 KB** | 83 KB | Elevated CLS (`0.0724`); heavy JS (`740 KB`). |

---

## 4. Accessibility Audit Summary (WCAG 2.2 AA Readiness)

### Confirmed Passes
- Zero horizontal overflow (`0 px`) across all **7 viewports** (`360px` to `1920px`) on `/` and across all 23 audited desktop routes + 7 mobile routes.
- Exactly `1` `<h1>` element on all 23 audited live routes.
- Zero broken `<img>` elements (`naturalWidth === 0`) and zero `<img>` missing `alt` attributes across all 23 audited routes.
- Reduced-motion (`MotionConfig reducedMotion="user"`) and modal focus-trap hooks exist in `src/components/Providers.jsx` and `src/components/ui/Modal.jsx`.

### Confirmed Accessibility Failures
1. **25 Unlabeled Form Controls (WCAG 1.3.1 / 3.3.2 / 4.1.2 Fail):** `/platform/saas-dashboard` (`12`), `/farmers-ai` (`5`), `/platform/marketplace` (`4`), `/harvestguard/dashboard` (`4`).
2. **Bottom-Docked Navbar Content Obstruction (WCAG 2.4.11 Focus Not Obscured Fail):** On all `(marketing)` pages, `Navbar.jsx` fixed at bottom visually obscures focused footer links and content.
3. **Truncated KPI Values & Sidebar Links (`100% Eligi`, `Merkle C...`, `GIS Biomass Heat...`)** fail clarity and reflow readability at 1440px and zoom levels.
4. **No Automated Axe-Core Gate in CI:** `playwright.config.ts` exists, but `@axe-core/playwright` is not installed or run in `.github/workflows/frontend-quality.yml`.

---

## 5. Recommended CarbonOS 3.0 Performance & QA Targets

| Metric | Target | Enforcement Mechanism |
|---|---|---|
| **LCP (Mobile 4G Lab & Field P75)** | `<= 2.5 s` | Enable Next.js Image Optimization (AVIF/WebP), replace 3.06 MB PNGs with `< 250 KB` responsive WebP/SVG, Lighthouse CI mobile throttling gate. |
| **INP (Field P75)** | `<= 200 ms` | Instrument Web Vitals RUM beacon (`web-vitals`) in production; cap per-route initial JS transfer to `<= 250 KB` on marketing & `<= 350 KB` on dashboard. |
| **CLS (Lab & Field P75)** | `<= 0.10` (aim `<= 0.02`) | Explicit skeleton heights on all lazy-loaded dashboard panels (`SaaSDashboard`, `MarketplaceBrowse`). |
| **Accessibility** | **WCAG 2.2 AA (0 Critical/Serious)** | Install `@axe-core/playwright`; fail CI on any `critical`/`serious` violation across all primary routes in dark & light themes. |
| **Static Quality Gates** | Real TS + ESLint + Behavioral Tests | Migrate core types/hooks to `.ts`/`.tsx` (or enable `checkJs` incrementally), install ESLint (`eslint-config-next` + `jsx-a11y`), add rendered Playwright E2E + React Testing Library behavioral tests, and provision reproducible Python CI test venv (`pytest` + `eval.py`). |

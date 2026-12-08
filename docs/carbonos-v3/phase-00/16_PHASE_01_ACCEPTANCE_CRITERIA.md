# 16 — Phase 1 Acceptance Criteria & Exit Gates

- **Audit Date:** 2026-12-08
- **Purpose:** Objective, measurable pass/fail criteria that **must** be verified before Phase 1 (`P0 Stabilization, Truthfulness, Brand Identity & Design System`) can be marked `PASS` and before Phase 2 begins.

---

## 1. Branch Unification & Repository Hygiene Gates

- [ ] **P1-AC-01 (Branch Reconciliation):** All verified Scope 3, dated ownership, base-year policy, migration `0012`, linked evidence auth (`d4545ac`), and honest company page commits from `origin/integration/unify-main` and `origin/Asif` are reconciled cleanly onto the Phase 1 trunk with zero regression.
- [ ] **P1-AC-02 (Dead Code & Clutter Removal):** All 11 orphaned legacy landing components (`Hero.jsx` through `Pricing.jsx` and unused subdirs), `src/assets/vite.svg`, `backend/ml_pipeline/dummy_datasets/`, root prompt markdown files, and `test_home.cjs`/`test_nav.cjs` are removed or cleanly archived.
- [ ] **P1-AC-03 (Packaging Ownership):** `pyproject.toml` identifies CarbonOS cleanly (decoupled from `akstack` root metadata) and `.env.example` reflects actual Next.js (`FASTAPI_BACKEND_URL`, `DJANGO_BACKEND_URL`) and FastAPI variables with zero obsolete `VITE_*` references.

## 2. Scientific Truthfulness & Provenance Gates

- [ ] **P1-AC-04 (Zero Contradictory Badges):** Zero demo or offline screens display `AUDITED`, `Live Active`, `Live STAC / GEE`, `Scope 1–3 Assured`, `SYSTEM: NOMINAL`, `12,408 ACTIVE IOT NODES`, `99.98% financial SLA`, `1M+ smallholder rural farmers`, `97% DIRECT PAYOUT`, or `PEOPLE'S REPUBLIC OF BANGLADESH · DOE Article 6 DNA`.
- [ ] **P1-AC-05 (Real Org Names Scrubbed from Mocks):** `East Delta University`, `TechCorp Global`, and `EcoBrands Ltd` are replaced in all mock/demo fixtures with clearly fictional sandbox entities (`Sample RMG Group A [SANDBOX]`).
- [ ] **P1-AC-06 (Fake Production Generators Removed):** `random_trigger_fire_alert` (`inference/carbon_monitoring/router.py:285`) and `"engine": "DuckDB-Vectorized-OLAP"` (`inference/esg_rag/router.py:570`) are removed/corrected; `SyntheticControlEngine` output carries explicit `provenance_tier: "SIMULATED_COUNTERFACTUAL"` and `vvb_eligible: false` until real donor STAC time-series replace it in Phase 6.
- [ ] **P1-AC-07 (Honest Company Pages):** `/company/careers` has zero dead `Apply` buttons; `/company/api-docs` documents ONLY real implemented endpoints.

## 3. Brand Identity & Design System Gates

- [ ] **P1-AC-08 (100% Unified CarbonOS Brand):** Zero occurrences of `CarbonZero`, `Carbon Zero BD`, or `Protocol Node Mainnet v2.4` remain in rendered DOM, `<title>`, OpenGraph tags, logos, or footers across all routes.
- [ ] **P1-AC-09 (Dual-Mode WCAG 2.2 AA/AAA Token System):** `src/styles/tokens.css` and `tailwind.config.js` implement **Obsidian Forest (Dark)** and **Corrected Editorial Ivory (Light)** with automated contrast verification (`scripts/check_contrast.mjs`) proving:
  - Normal text pairs `>= 4.5:1` (including Ivory muted `#52645B` `5.75:1` and secondary accent `#256D67` `5.53:1`).
  - Interactive control borders `>= 3.0:1` (`#4F786A` dark `3.30:1`, `#788B81` light `3.62:1`).
  - Button ink on dark `#A4E66E` accent is `#091612` (`12.44:1`), never white.
- [ ] **P1-AC-10 (SVG Logo & Core UI Primitives):** Raster `266 KB` `logo-green.png` replaced with `< 2 KB` crisp inline SVG CarbonOS logo; shared `Button`, `Input`, `Select`, `DataTable`, `ProvenanceBadge`, `Modal`, and `PageHeader` enforce explicit labels (`0` unlabeled inputs across all routes) and `<= 1` primary CTA per viewport.

## 4. Security, Connectivity & Build Quality Gates

- [ ] **P1-AC-11 (Live Staging Connectivity & Signed-Out Honesty):** `src/lib/esgApi.js` routes cleanly through configured API proxy with warm backend healthcheck (`HTTP 200 /api/esg/health`) OR offers a working one-click `Launch Sandbox Demo` button on the offline state; unauthenticated users never see `MR Workspace Session Tenant Operator`.
- [ ] **P1-AC-12 (Dependency & Router Security):** `npm audit --audit-level=high` exits `0` (`0` Critical, `0` High vulnerabilities — `puppeteer` removed, `i18next` upgraded); `bill_router.py` enforces explicit `admin` / `platform_operator` dependencies at the router boundary; `vercel.json` production CSP removes `http://localhost:*` and `http://127.0.0.1:*`.
- [ ] **P1-AC-13 (Real Static Analysis & Build Optimization):**
  - ESLint (`eslint-config-next` + `eslint-plugin-jsx-a11y`) installed and passing (`0` errors).
  - TypeScript configured with incremental strict checking (`.ts`/`.tsx` or `checkJs` enabled on `src/lib/` & `src/components/ui/`).
  - `next.config.mjs` removes `images: { unoptimized: true }` (or adds explicit WebP/AVIF pipeline) and resolves Turbopack copying `3.83 MB` of `maplibre-gl-dev` files into `.next/static/media/`.
  - `@axe-core/playwright` installed and executed in CI with `0` critical/serious accessibility violations across key routes in both Obsidian Forest and Editorial Ivory themes.
  - Reproducible Python `.venv` / CI workflow runs the full `pytest` ESG & dMRV test suite cleanly with exit code `0`.

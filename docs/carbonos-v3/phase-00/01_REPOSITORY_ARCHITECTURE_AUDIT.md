# 01 — Repository & Architecture Audit

- **Audit Date:** 2026-12-08
- **Repository:** `https://github.com/akramrafid/CarbonOS`
- **Baseline:** `main` @ `0e8a59abe6dbe27f65021d0379e2330be50c9e60`
- **Working Tree State at Audit Start:** Clean (`## main...origin/main`)

---

## 1. Git History, Branch Archaeology & `upgrade/carbonos-v2` Investigation

### 1.1 `upgrade/carbonos-v2` Verification (Confirmed)
Running `git ls-remote origin` and `git branch -a` confirmed that **`upgrade/carbonos-v2` DOES NOT EXIST** on `https://github.com/akramrafid/CarbonOS` (nor in local refs or tags). The string `v2` only appears in commit messages such as `b6cd0a8` (`latest version 2.0`) and `c562806` (`test: add comprehensive test suites for farmers AI, DMRV v2...`).

### 1.2 Actual Remote Branches & Divergence vs `main` (`0e8a59a`)

| Branch | HEAD Commit | Commit Date | Commits `main` Ahead | Commits Branch Ahead of `main` | Relationship / Status |
|---|---|---|---:|---:|---|
| `origin/main` | `0e8a59a` | 2026-12-08 | 0 | 0 | Baseline; merged `latest-ui-haul` (`bab4ed7`) migrating Vite → Next.js 16 App Router |
| `origin/latest-ui-haul` | `bab4ed7` | 2026-12-08 | 18 | 0 | Fully merged into `main` |
| `origin/ui-overhaul` | `48a2f63` | 2026-11-20 | 30 | 0 | Ancestor of `main` |
| `origin/esg/bd-scope12-verifier-inventory` | `5bd3ba8` | 2026-11-02 | 77 | 0 | Ancestor of `main` |
| `origin/esg/p0-security-baseline` | `e96594f` | 2026-10-25 | 98 | 0 | Ancestor of `main` |
| **`origin/integration/unify-main`** | **`7ece727`** | **2026-12-08** | **19** | **4** | **UNMERGED CRITICAL WORK:** Scope 3, dated ownership, base-year policy, CBAM & migration `0012` (`8549ebc`), institutional dMRV P1 honesty fixes (`7efe55f`), JCM epoch-delta + honest Careers/Weather/dMRV UI (`5920144`), universal dMRV spine (`7ece727`) |
| **`origin/Asif`** | **`375ecf2`** | **2026-11-05** | **98** | **36** | **UNMERGED HARDENING WORK:** `fix(site)` honest Careers/API Docs/Technology copy, `fix(security)` linked evidence auth, `fix(accounting)` explicit market/region validation, demo sign-out persistence |

**Confirmed Architectural Risk:** Merging `latest-ui-haul` directly into `main` left critical scientific, security, and UI honesty fixes stranded on `origin/integration/unify-main` and `origin/Asif`. For example, `src/views/company/Careers.jsx` and `src/views/company/APIDocs.jsx` on `main` still ship dead fake job buttons and non-existent `/api/v1/mrv/telemetry` docs even though fixes already exist on sibling branches.

### 1.3 Live Deployment vs Source Parity (Confirmed)
Live inspection of `https://carbon-os-beta.vercel.app/` via Playwright confirmed:
- Framework signals (`/_next/`, `__NEXT_DATA__`), `<title>` (`CarbonZero | Digital MRV & Carbon Accounting Workspace`), and rendered DOM (`EditorialLanding`) **match `main` (`0e8a59a`)**, NOT an older Vite build.
- However, the live deployment points its ESG client to `https://carbonos-inference.onrender.com`, which is **offline/cold-starting/unreachable**, causing `/platform/esg` to fail into an offline state.

---

## 2. High-Level System Architecture (As-Is)

CarbonOS currently operates as a **monolithic multi-runtime repository containing 4 distinct codebases plus a meta-orchestration framework**:

```text
CarbonOS/
├── src/                      # Frontend: Next.js 16.5.1 App Router + React 19.2.6 + Tailwind 3.4 (318 .jsx files, 0 .ts/.tsx)
├── inference/                # Backend #1 (Port 8000): FastAPI — ESG RAG + GHG Scope 1-2 Ledger + dMRV Carbon Monitoring + PyTorch /predict
├── backend/                  # Backend #2 (Port 8001): Django 6 / DRF / Channels / Celery — Farmers AI + National Registry Bridge + ML training scripts
├── factors/                  # Emission factor derivation scripts & IPCC 2006 PDFs (BD grid primary sources missing)
├── orchestrator/, agents/,   # Foreign Framework: `akstack` v2.2.0 (`pyproject.toml:name="akstack"`) merged directly into product root!
│   phases/, templates/, bin/
├── public/                   # Static assets (3.06MB unoptimized landing PNGs + 8 int8 crop ONNX models totaling 9.0MB + editorial.html)
├── scripts/                  # 23 QA/codemod/screenshot/eval scripts (many still reference Vite paths)
├── tests/                    # 47 Python test files + 16 JS static/unit test files + 8 Playwright E2E specs
├── docs/, qa/, qa-screenshots/, scratch/  # Extensive legacy audit docs, 62+ tracked/untracked QA screenshots, scratch artifacts
```

---

## 3. Detailed Repository Map

### 3.1 Frontend (`src/`, `next.config.mjs`, `vercel.json`, `tailwind.config.js`)
- **Framework Migration Status:** Migrated from Vite to Next.js 16.5.1 (Turbopack) in commit `bab4ed7`.
  - `next.config.mjs` defines proxy rewrites for `/api/esg/*`, `/api/carbon/*`, `/predict`, `/health` → `FASTAPI_BACKEND_URL` (default `http://127.0.0.1:8000`) and `/api/farmers-ai/*`, `/api/registry-bridge/*`, `/api/diagnose` → `DJANGO_BACKEND_URL` (default `http://127.0.0.1:8001`).
  - **Config Mismatch Bug:** `src/lib/esgApi.js:6` calls `process.env.NEXT_PUBLIC_FASTAPI_API_URL || 'http://localhost:8000'` directly instead of using relative `/api/esg/*` Next.js rewrites, while `.env.example` still documents obsolete Vite variables (`VITE_FASTAPI_API_URL`, `VITE_DJANGO_API_URL`).
  - **Vite Remnants Confirmed:** `src/assets/vite.svg`, `src/assets/typescript.svg`, `.env.example` (`VITE_*`), `docs/performance/report.md` (still reports Vite `dist/assets`), `scripts/` referencing old `src/pages/` paths.
- **Styling & Tokens:** `src/styles/tokens.css` (dual theme dark `#080F0B` / light `#F2F3EE`, RGB CSS vars for Tailwind v3 alpha modifiers), `src/components/editorial/editorial.css` (separate standalone CSS architecture for `EditorialLanding`), `tailwind.config.js`.
- **Two Separate Layout & Styling Systems:** `EditorialLanding.jsx` uses bespoke `ed-*` CSS classes and its own top header/footer, whereas `(marketing)` pages use `MarketingLayout` + bottom-docked `Navbar.jsx` + `Footer.jsx`, and `(dashboard)` pages use `DashboardLayout` + `DashboardSidebar` + `TopBar` + `MobileTabBar`.
- **State & Context:** `src/context/ThemeContext.jsx`, `src/context/ToastContext.jsx`, `src/lib/useHarvestStore.js` (localStorage state), `src/lib/esgApi.js` (in-memory session + `esgDemoFixtures.js` offline store).
- **Internationalization:** `src/i18n.js` (283 lines, `en` + `bn`). Only **11 of 318 `.jsx` files (3.5%)** import `useTranslation`.

### 3.2 Backend #1 — FastAPI Inference & ESG Core (`inference/`)
- **Entrypoint:** `inference/main.py` (mounts `carbon_router`, `esg_router`, and `/predict` PyTorch leaf classifier; initializes SQLAlchemy tables on startup). Also `inference/esg_app.py` (standalone ESG entrypoint).
- **ESG Accounting & RAG (`inference/esg_rag/`):**
  - `accounting.py`: Pure `Decimal` GHG Scope 1 & 2 calculation engine (`carbonos-ghg-scope12-1.3`), IPCC 2006 Approach 1 uncertainty, Scope 2 market-based hierarchy, refrigerant mass balance, biomass split.
  - `ledger.py`, `ledger_models.py`, `ledger_router.py`: Full multi-tenant organizational hierarchy (`LegalEntity`, `Facility`, `ReportingPeriod`, `Equipment`, `EmissionFactor`, `ActivityRecord`, `CalculationRun`, `CalculationLine`, `ReportSnapshot`, `AuditEvent`, `MetricObservation`, `DisclosureResponse`).
  - `bill_router.py`, `bill_service.py`, `bill_extract.py`, `bill_rules.py`, `bill_profiles/`: YAML-driven Bangladesh utility bill parameter/profile extraction & human-in-the-loop review workflow.
  - `regulatory_exports.py`: Deterministic EU CBAM Transitional Registry XML & JSON generator (`eu-cbam-transitional-2023-1773-v1`).
  - `hybrid_retriever.py`, `bm25.py`, `generator.py`, `ocr.py`: Dense (ChromaDB) + Sparse (BM25) + RRF RAG + Gemini generator + Tesseract OCR fallback.
  - `calculation_engine.py`: Legacy unverified demo calculator falsely tagged `"DuckDB-Vectorized-OLAP"` (zero DuckDB dependency).
  - `esg_migrations/versions/`: Alembic migrations `0001` through `0011` (`0012` sits unmerged on `origin/integration/unify-main`).
- **Carbon Monitoring / dMRV (`inference/carbon_monitoring/`):**
  - `router.py`, `models.py`, `database.py`, `auth.py`, `rate_limiter.py`.
  - `satellite.py`, `external_apis.py` (AWS Element84 STAC, Copernicus CDSE, NASA Earthdata GEDI, Google Earth Engine optional).
  - `estimator.py`, `fusion_model.py`, `baseline.py`, `uncertainty.py`, `tiering.py`, `provenance.py`, `registry_export.py`, `report_generator.py`.

### 3.3 Backend #2 — Django Farmers AI & National Registry Bridge (`backend/`)
- **Project:** `backend/farmers_ai_project/` (Django 6.0.6, DRF, Channels/Daphne, Celery, Redis, CORS).
- **App 1 (`backend/farmers_ai/`):** Farmer phone/password session auth, `/diagnose/` proxy to FastAPI `/predict`, agronomist review, weather risk engine, IoT telemetry save/history (`CarbonTelemetry`).
- **App 2 (`backend/national_registry_bridge/`):** Local Django mirror models (`RegistryProject`, `PositiveNegativeRule`, `MonitoringReportSubmission`, `CorrespondingAdjustment`), `registry_client.py` (configurable sandbox/live HTTP client targeting `https://registry.doe.gov.bd/national-api`), `jcm_connector.py`, `article6_cad_trust.py`, `btr_export.py`.
- **ML Pipeline (`backend/ml_pipeline/`):** PyTorch `MultiHeadFarmerAIModel` training/export scripts + `dummy_datasets/` (2 tiny dummy JPEGs per class committed to Git). Trained weights `multi_head_farmer_ai.pth` are **missing**.

### 3.4 Infrastructure & CI/CD
- `docker-compose.yml`: Defines `db` (Postgres), `redis`, `inference` (FastAPI :8000), `backend` (Django :8001). Note: `db` uses standard Postgres image (PostGIS not verified/configured in `docker-compose.yml`), and frontend is deployed separately on Vercel.
- `.github/workflows/esg-ci.yml` & `.github/workflows/frontend-quality.yml`: Automated CI workflows exist for ESG Python tests and frontend quality gates.

---

## 4. Unused Components, Duplicated Logic, Dead Code & Technical Debt

| Category | Confirmed Evidence | Impact |
|---|---|---|
| **Orphaned Legacy Landing Components (11 files + 4 dirs)** | `Hero.jsx`, `TrustBar.jsx`, `ClientShowcase.jsx`, `LiveMetrics.jsx`, `PlatformModules.jsx`, `CorporateSaaSPipeline.jsx`, `Roadmap.jsx`, `SectorFocus.jsx`, `Philosophy.jsx`, `FrameworkAlignment.jsx`, `Pricing.jsx` are commented out in `src/views/Home.jsx` and have **0 active imports** anywhere in `src/`. | Dead code bloat, misleading maintenance surface, stale unverified claims left in `src/i18n.js` (`90K+ Active Users`, `10M+ tCO2e Reduced`). |
| **Duplicate ESG Dashboards** | `/platform/esg` (`EsgWorkspace.jsx`, real FastAPI ledger) vs `/platform/saas-dashboard` (`SaaSDashboard.jsx`, hardcoded demo UI with `esgMetricsCalculator.js`). Plus duplicate alias routes: `/esg`, `/platform/saas`, `/demo-showcase`, `/carbon-registry` vs `/platform/carbon-registry`. | Severe user confusion, duplicated calculators, contradictory data states. |
| **Root Repository Clutter** | `akstack` meta-framework (`orchestrator/`, `agents/`, `phases/`, `templates/`, `AGENTS.md`, `pyproject.toml`) shares root with CarbonOS; plus root prompt files (`CarbonOS_Claude_*.md`, `CarbonOS_ESG_*.md`), `test_home.cjs`, `test_nav.cjs`, `scratch/`, `qa/`, `qa-screenshots/`, `migration_add_dmrv_provenance.sql`, `public/editorial.html`. | `pyproject.toml` identifies the repo as `akstack` instead of `carbonos`, breaking standard Python packaging. |
| **Dual Backend Fragmentation** | FastAPI (`inference/main.py`) and Django (`backend/`) share overlapping table names (`farmers_ai_analysisjob`, `farmers_ai_carbonresult`) across separate ORM layers (SQLAlchemy vs Django ORM), risking schema drift and migration collisions. | High SRE and migration failure risk in production Postgres. |
| **Zero Effective Type Checking & No ESLint** | `tsconfig.json` has `strict: false`, no `checkJs: true`, and `0` `.ts`/`.tsx` files in `src/`. No ESLint package or config exists. | Silent runtime prop/API contract regressions. |
| **Heavy Static/Media Bloat** | `public/models/` (9.0 MB ONNX), `inference/models/` (8.6 MB synthetic joblib/ubj), `backend/ml_pipeline/dummy_datasets/` (100+ dummy JPEGs), `public/Hero.png` (2.1 MB), `footer_landscape.png` (1.0 MB), `hero_landscape.png` (930 KB). | Bloated git repo and 3.64 MB homepage cold load. |

---

## 5. Evaluation of Public Engineering Skill Repositories (Section 5 Requirement)

Before adopting any external skills, all 5 candidate repositories were evaluated via public documentation/licensing metadata (accessed 2026-12-08; no external install scripts were executed):

| Repository | Availability | License | Compatibility & Evaluation | Recommendation |
|---|---|---|---|---|
| `https://github.com/anthropics/skills` | Public (source-available) | **Proprietary / Restricted** (`LICENSE.txt` tied to Anthropic Terms of Service; prohibits extraction/redistribution outside Anthropic services) | **Do NOT vendor or copy** into CarbonOS repo due to restrictive license terms. Reference high-level concepts only where compliant. | **Reject for vendoring** |
| `https://github.com/vercel-labs/agent-skills` | Public | **MIT License** | High relevance for Next.js 16 App Router, React 19 performance, RSC boundaries, and Vercel deployment best practices. | **Approve (selective adoption in Phase 1–2)** |
| `https://github.com/addyosmani/web-quality-skills` | Public | **MIT License** | Directly addresses CarbonOS's core gaps: Core Web Vitals (LCP/INP/CLS), image optimization, accessibility (WCAG 2.2 AA), and technical SEO. | **Approve (high priority for Phase 1–2)** |
| `https://github.com/nextlevelbuilder/ui-ux-pro-max-skill` | Public | **MIT License** | Useful design-system checklists and typography/spacing heuristics; verify against custom enterprise guidelines to avoid templated aesthetics. | **Conditional (reference selectively)** |
| `https://github.com/remotion-dev/skills` | Public | **Tied to Remotion Commercial License** (free for individuals/teams ≤3; paid company license for larger commercial teams; no top-level OSI license file noted) | Only needed if programmatically rendering MP4 product marketing videos via Remotion; **not needed** for interactive web UI. | **Defer (evaluate license before any video pipeline)** |

**Locally Available Authorized Skills Verified:** `impeccable`, `design-taste-frontend`, `VibeSec-Skill`, `redesign-existing-projects`, `high-end-visual-design`, `akstack` (already in `.agents/skills/`), plus Playwright (`@playwright/test` + cached Chromium headless shell) for automated multi-viewport visual/QA verification.

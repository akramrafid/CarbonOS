# CarbonOS 3.0 — Phase 0 Executive Summary

- **Audit Date:** 2026-12-08
- **Target Repository:** `https://github.com/akramrafid/CarbonOS`
- **Production URL Audited:** `https://carbon-os-beta.vercel.app/`
- **Baseline Branch & Commit:** `main` @ `0e8a59abe6dbe27f65021d0379e2330be50c9e60` (`Merge branch 'latest-ui-haul' into main`)
- **Audit Branch:** `audit/carbonos-v3-phase-00`
- **Phase 0 Verdict:** **CONDITIONAL PASS** (Complete codebase archaeology, live multi-viewport Playwright browser audit across all 7 viewports and 23 routes, Next.js build & bundle analysis, JS unit tests, npm audit, WCAG contrast math, and competitor benchmarking completed with verified evidence; full Python pytest suite, Lighthouse CLI, axe-core CLI, and field CrUX/RUM telemetry remain unexecuted/unavailable in the local environment and are explicitly logged as unverified in [17_PHASE_00_EVIDENCE_MANIFEST.md](./17_PHASE_00_EVIDENCE_MANIFEST.md).)

---

## 1. Strategic Verdict

CarbonOS is **not** a hollow prototype, nor is it ready for enterprise sale. It is an unusually ambitious, partially engineered multi-service platform containing **genuinely rigorous deterministic GHG Scope 1 & 2 accounting code** (`inference/esg_rag/accounting.py`, Alembic migrations `0001`–`0011`, dual-control factor governance, IPCC 2006 Approach 1 uncertainty) trapped inside a **severely fragmented product shell** with:

1. **Broken live production backend connectivity:** On `https://carbon-os-beta.vercel.app/platform/esg`, the core ESG Accounting Workspace is completely offline (`The remote API server (https://carbonos-inference.onrender.com) is signed out, cold-starting, or unreachable`), with no working fallback CTA to enter a demo session.
2. **Split brand identity ("CarbonZero" vs "CarbonOS" vs "Carbon Zero BD" vs "HarvestGuard"):** Every audited live page mixes `CarbonZero` (header logo, `<title>`, OpenGraph, `carbonzerobd.com`) with `CarbonOS` (copy, workspace titles, codebase), `Carbon Zero BD (CarbonOS)` (footer), and `HarvestGuard` (embedded crop-storage app inside the enterprise sidebar).
3. **Contradictory data-integrity & sovereign claims in live UI:** While `inference/esg_rag/` enforces strict scientific honesty, live frontend views display unverified massive-scale claims (`1M+ smallholder rural farmers`, `97% DIRECT PAYOUT`, `12,408 active IoT nodes`, `450,000 tCO2e`, `99.98% High Availability Uptime Guarantee with financial SLA`), sovereign government badges (`PEOPLE'S REPUBLIC OF BANGLADESH · DOE Article 6 DNA · World Bank PMI Workstream B`), and `AUDITED` / `Scope 1–3 Assured` pills on the same screen as a yellow `DEMO DASHBOARD` warning banner.
4. **Severe Git branch divergence:** The referenced branch `upgrade/carbonos-v2` **does not exist** on `origin`. Instead, `main` (`0e8a59a`) sits **4 commits behind `origin/integration/unify-main`** (which contains Scope 3, base-year policy, migration `0012`, and honest UI fixes) and **36 commits behind `origin/Asif`**.
5. **Unverified & failing AI/ML baselines:** `tests/eval_results.json` records **FAIL** on `emission_determinism` (`0.0` vs `9.54858240 tCO2e`), **FAIL** on `safety_and_injection` (`3/4 = 75%` prompt injection resistance), and **NOT EVALUABLE** on `rag_retrieval` (`hit@5 = 0.0`, `0` verbatim official corpus documents ingested). The dMRV models are synthetic (`0.2.0-synthetic`, `vvb_eligible: false`), the multimodal fusion model has zero trained weights, `SyntheticControlEngine` generates random `np.random.normal` counterfactuals, and `backend/multi_head_farmer_ai.pth` is absent from the repository.
6. **Three-way navigation schizophrenia & visual defects:** Homepage (`/`) uses a top header, sub-marketing pages (`/how-it-works`, `/company/*`, `/404`) pin a floating bottom dock (`Navbar.jsx:129`) that covers footer headings and displays literal `[Request Demo]` brackets, and dashboard routes use a 15-item sidebar with truncated labels (`GIS Biomass Heat...`), clipped KPI values (`100% Eligi`, `Merkle C...`), and stacked double-row tab bars.
7. **Zero real TypeScript checking & no ESLint:** `npm run lint` runs `tsc --noEmit`, but `tsconfig.json` has `"strict": false`, omits `"checkJs": true`, and **100% of `src/` consists of `.js`/`.jsx` files** — so `tsc` validates zero application code.
8. **38 MB `.next/static` output and 3.64 MB homepage cold load:** Unoptimized PNGs (`3,061 KB` on `/` due to `images: { unoptimized: true }`), duplicated dev+prod MapLibre workers in `.next/static/media/`, and `11` `npm audit` vulnerabilities (`7 High`, `4 Moderate`).

---

## 2. Core Confirmed Findings by Discipline

| Discipline | Maturity | Key Confirmed Evidence |
|---|---|---|
| **Git & Repo Hygiene** | Poor | `upgrade/carbonos-v2` absent; `main` behind `integration/unify-main` (4 commits) & `Asif` (36 commits); `akstack` (`orchestrator/`, `agents/`, `phases/`) mixed into repo root (`pyproject.toml:name="akstack"`); 11 orphaned legacy landing components; 29+ root markdown/scratch files. |
| **Live Deployment Parity** | Partial / Broken API | Live `https://carbon-os-beta.vercel.app/` matches Next.js `main` (`EditorialLanding`), NOT old Vite. However, remote FastAPI backend (`carbonos-inference.onrender.com`) is unreachable/offline on `/platform/esg`, and `esgApi.js:6` defaults to `http://localhost:8000` when env var is absent. |
| **Brand & Visual UX** | Weak / Fragmented | Split `CarbonZero` / `CarbonOS` / `HarvestGuard` branding; bottom-docked `Navbar` overlaps footers on marketing pages; KPI card text truncated (`100% Eligi`, `Merkle C...`) at 1440px; nested tab overload on `/platform/saas-dashboard`; 3.5% i18n coverage (`11/318` JSX files use `useTranslation`). |
| **Carbon Accounting (Ledger)** | Strong Core / Incomplete Scope | `inference/esg_rag/accounting.py` implements pure `Decimal` GHG Scope 1 & 2, location + market-based hierarchy, refrigerant mass balance, IPCC 2006 Approach 1 uncertainty, dual-control factor approval, and EU CBAM XML export. **Gaps on `main`:** Scope 3 is `"NOT_INCLUDED"`, base-year recalculation absent on `main`, BD grid primary sources (`BPDB`, `Petrobangla`, `BPC`, `CEA`) are `NOT_LOCATED` / `AWAITING_OWNER_FILE`, and `/duckdb-calculate` falsely labels plain Python dict math as `"DuckDB-Vectorized-OLAP"`. |
| **Digital MRV & Geospatial** | Prototype / Synthetic | Real STAC/Copernicus/NASA Earthdata HTTP clients exist, plus SHA-256 hash chaining & Ed25519 signing scaffolding. **Critical blockers:** `carbon_model_meta.json` is `0.2.0-synthetic` (`vvb_eligible: false`), `baseline.py` generates `np.random.normal` donor plots, `router.py:285` has `random_trigger_fire_alert` (20% random fire alerts), and live UI shows `Live STAC / GEE` + `450,000 tCO2e` without a demo banner. |
| **AI/ML & RAG** | Failing Eval Gates | `eval_results.json`: `emission_determinism: FAIL`, `safety_and_injection: FAIL (3/4)`, `rag_retrieval: NOT EVALUABLE (0 official docs)`, `bill_extraction: 3 synthetic cases, 0 real bills`. Farmers AI `multi_head_farmer_ai.pth` missing; `dummy_datasets/` has 2 dummy JPGs/class; `etclPredictor.js` is a deterministic heuristic formula. |
| **Security & Multi-Tenancy** | Hardened Core / Gaps Remain | Strong P0 hardening already present (no hardcoded secrets matched, tenant scoping in ESG/dMRV/Django, dual-control approval, bounded uploads, strict CSP in `vercel.json`). **Remaining risks:** `bill_router.py` declares `require("read")` on mutating POST routes (delegating `admin` check to service layer); `npm audit` shows `7 High / 4 Moderate` vulns; `safety_and_injection` eval fails 1/4 prompt injections; SQLite fallback in dev vs PostGIS unconfigured; no virus/malware scanning on uploads; `NEXT_PUBLIC_` API config mismatch. |
| **Performance & Accessibility** | Needs Remediation | Live `/` transfers **3,637 KB** (`3,061 KB` unoptimized images, `511 KB` JS); dashboard routes transfer **708–760 KB JS**; `/platform/saas-dashboard` has `12` unlabeled inputs, `/farmers-ai` has `5` unlabeled inputs + `NotSupportedError` camera console error on landing load; `/platform/marketplace` & `/harvestguard/dashboard` have `4` unlabeled inputs each; `0px` horizontal overflow across all 7 viewports. |

---

## 3. Recommended Strategic Direction for CarbonOS 3.0

1. **Unified Brand & Dual-Theme Visual Direction:** Unify completely under **CarbonOS** (*"The Climate Intelligence Operating System — Measure. Verify. Transform."*). Adopt a calibrated dual-mode system combining **Direction A (Obsidian Forest)** for the cinematic marketing web, geospatial Climate Atlas, and dark-mode studio with a **WCAG-corrected Direction B (Editorial Ivory)** as the default light-mode financial-grade accounting workspace (fixing `#64776D` muted text from `4.35:1` to `#52645B` `5.75:1` and `#6BA6A0` secondary accent from `2.52:1` to `#256D67` `5.53:1`).
2. **Focused Initial Commercial Beachhead (Beachhead First, Expand Later):** Target **Bangladesh Tier-1 & Tier-2 Export-Oriented RMG & Textile Manufacturers** facing EU CSRD/buyer Scope 3 primary data mandates, Higg FEM / ISO 14064-1 audits, and upcoming LDC graduation (late 2026) / EU CBAM trajectory — anchored on **Carbon Ledger + Evidence Vault (DESCO/DPDC/Titas/Diesel Bill-to-Carbon) + Compliance Hub**. Decouple HarvestGuard / Farmer Crop Disease AI from the enterprise navigation shell into a separate AgroCarbon/field workspace or secondary product line.
3. **Roadmap Re-Sequencing Required by Audit Evidence:** Before building new marketing polish or advanced AI features, **Phase 1 must incorporate a P0 Branch Unification & Truthfulness Gate** (reconciling `origin/integration/unify-main`, removing fake/contradictory UI claims, fixing the live backend deployment / offline demo UX, and turning on real TypeScript/ESLint checks) so that Phase 2's cinematic public site never advertises broken or misrepresented product capabilities.

---

## 4. Phase 0 Deliverable Index

All 18 mandatory audit deliverables are stored in `docs/carbonos-v3/phase-00/`:

| # | Deliverable | Primary Focus |
|---|---|---|
| 00 | [00_EXECUTIVE_SUMMARY.md](./00_EXECUTIVE_SUMMARY.md) | Executive verdict, key confirmed findings, strategic direction |
| 01 | [01_REPOSITORY_ARCHITECTURE_AUDIT.md](./01_REPOSITORY_ARCHITECTURE_AUDIT.md) | Git archaeology, branch divergence, repo map, tech debt, skills audit |
| 02 | [02_ROUTE_AND_FEATURE_INVENTORY.md](./02_ROUTE_AND_FEATURE_INVENTORY.md) | All 44 Next.js routes, API endpoints, 15-module maturity inventory |
| 03 | [03_VISUAL_UX_AUDIT.md](./03_VISUAL_UX_AUDIT.md) | Live 7-viewport + 23-route visual/UX audit with screenshot evidence |
| 04 | [04_COMPETITOR_BENCHMARK.md](./04_COMPETITOR_BENCHMARK.md) | 10 global + South Asian/Bangladesh competitor benchmark (accessed 2026-12-08) |
| 05 | [05_BRAND_AND_DESIGN_SYSTEM_PROPOSAL.md](./05_BRAND_AND_DESIGN_SYSTEM_PROPOSAL.md) | Obsidian Forest + WCAG-validated Editorial Ivory token & component system |
| 06 | [06_MOTION_AND_CREATIVE_DIRECTION.md](./06_MOTION_AND_CREATIVE_DIRECTION.md) | Earth-to-Bangladesh hero, MapLibre/GSAP/Motion/SVG budgets & fallbacks |
| 07 | [07_CARBON_ACCOUNTING_AND_MRV_AUDIT.md](./07_CARBON_ACCOUNTING_AND_MRV_AUDIT.md) | GHG Protocol/ISO 14064/ISSB/CBAM/VM0047 audit + 3 end-to-end math traces |
| 08 | [08_AI_ML_ENGINE_AUDIT.md](./08_AI_ML_ENGINE_AUDIT.md) | Inventory of all ML/ONNX/XGBoost/RAG/OCR models, evals & roadmap |
| 09 | [09_DATA_PROVENANCE_AUDIT.md](./09_DATA_PROVENANCE_AUDIT.md) | 6-tier provenance classification of every exposed dataset & UI metric |
| 10 | [10_SECURITY_AND_PRIVACY_AUDIT.md](./10_SECURITY_AND_PRIVACY_AUDIT.md) | Non-destructive security, RBAC, tenancy, upload, prompt-injection & npm audit |
| 11 | [11_PERFORMANCE_ACCESSIBILITY_QA.md](./11_PERFORMANCE_ACCESSIBILITY_QA.md) | Build, bundle, lab CWV, accessibility, unit tests & QA gap analysis |
| 12 | [12_ENTERPRISE_ARCHITECTURE_PROPOSAL.md](./12_ENTERPRISE_ARCHITECTURE_PROPOSAL.md) | Multi-tenant enterprise blueprint preserving Next.js + FastAPI + Postgres/PostGIS |
| 13 | [13_FEATURE_GAP_MATRIX.md](./13_FEATURE_GAP_MATRIX.md) | CarbonOS vs global/regional leaders across 15 modules & enterprise pillars |
| 14 | [14_COMMERCIAL_PRODUCT_STRATEGY.md](./14_COMMERCIAL_PRODUCT_STRATEGY.md) | ICP segmentation, RMG beachhead GTM, pricing, onboarding & adoption barriers |
| 15 | [15_MASTER_IMPLEMENTATION_ROADMAP.md](./15_MASTER_IMPLEMENTATION_ROADMAP.md) | Dependency-aware Phases 0–9 with scope, risks, tests & rollback plans |
| 16 | [16_PHASE_01_ACCEPTANCE_CRITERIA.md](./16_PHASE_01_ACCEPTANCE_CRITERIA.md) | Verifiable exit gates & DoD for Phase 1 approval |
| 17 | [17_PHASE_00_EVIDENCE_MANIFEST.md](./17_PHASE_00_EVIDENCE_MANIFEST.md) | Complete index of commands, logs, screenshots, unverified items & git state |

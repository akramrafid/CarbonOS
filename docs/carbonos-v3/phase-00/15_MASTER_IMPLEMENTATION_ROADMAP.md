# 15 — Master Implementation Roadmap (Phases 0–9)

- **Audit Date:** 2026-12-08
- **Audit-Driven Re-Sequencing Decision (Critical):**
  Audit evidence uncovered four P0 blockers that **cannot wait until Phase 4 or Phase 9**:
  1. **Branch Divergence (`origin/integration/unify-main` & `origin/Asif` unmerged):** Scope 3, base-year policy, migration `0012`, linked evidence auth (`d4545ac`), and honest company pages sit unmerged off `main`.
  2. **Severe Live Misrepresentation & Brand Split:** Fake `AUDITED` / `12,408 IoT nodes` / `PEOPLE'S REPUBLIC OF BANGLADESH` / `99.98% SLA` / `1M+ farmers` claims and `CarbonZero` vs `CarbonOS` split exist live today.
  3. **Live ESG Backend Offline & `npm audit` High Vulns (`7 High`):** `/platform/esg` is unreachable on production.
  4. **Zero Real TypeScript/ESLint Enforcement & Broken Build Assets:** `3.83 MB` dev MapLibre bundles copied into `.next/static/media/`, `images: { unoptimized: true }`, and zero ESLint/axe gates.

  Therefore, **Phase 1 explicitly incorporates a Phase 1A P0 Stabilization & Truthfulness Gate** alongside the Brand Identity & Design System foundation, so Phase 2 (Public Website) and Phase 3 (Enterprise Dashboard) build on a unified, truthful, secure, and tested trunk.

---

## Dependency Overview

```text
Phase 0 (Audit & Approval)
   │
   ▼
Phase 1 (P0 Branch Unification, Truthfulness, Security Hygiene + Brand & Design System)
   ├─────────────────────────┐
   ▼                         ▼
Phase 2 (Cinematic Public    Phase 3 (Unified Enterprise Dashboard, Navigation & i18n)
         Website & Docs)          │
                                  ▼
                             Phase 4 (Carbon Accounting Scope 1–3, Evidence Vault S3 & BD Factors)
                                  ├─────────────────────────┐
                                  ▼                         ▼
                             Phase 5 (AI/ML, Real Bill     Phase 6 (Climate Atlas & Real-Data
                                      OCR & Climate Copilot)        Calibrated Digital MRV)
                                  │                         │
                                  ▼                         ▼
                             Phase 7 (Decarbonization      Phase 8 (Carbon Asset & Registry
                                      & Supply Chain Intel)         Workflows — Auth-Gated)
                                  └────────────┬────────────┘
                                               ▼
                             Phase 9 (Enterprise Hardening, RLS, SOC 2 Prep & Production SRE)
```

---

## Phase-by-Phase Execution Plan

### Phase 0 — Comprehensive Product, Design & Engineering Audit *(CURRENT — COMPLETE)*
- **Scope:** Repository archaeology, 7-viewport + 23-route live Playwright audit, competitor benchmarking, WCAG palette validation, scientific/AI/security/QA audits, 18 baseline documents.
- **Dependencies:** None.
- **Deliverables:** `docs/carbonos-v3/phase-00/00_*.md` through `17_*.md` + screenshots + audit logs on `audit/carbonos-v3-phase-00`.
- **Gate:** Owner review & explicit approval before starting Phase 1.

---

### Phase 1 — P0 Truthfulness, Branch Unification & CarbonOS Design System Foundation
- **Dependencies:** Owner sign-off on Phase 0.
- **Scope:**
  - **1A (P0 Trunk & Integrity Gate):** Reconcile `origin/integration/unify-main` (`8549ebc`, `7efe55f`, `5920144`, `7ece727`) and security/honesty fixes from `origin/Asif` (`d4545ac`, `c19e8eb`, `f895cdd`) onto a clean integration branch; delete 11 orphaned landing components, `dummy_datasets/`, `vite.svg`, root prompt dumps; isolate `akstack` from `pyproject.toml`; fix `7 High / 4 Moderate` `npm audit` vulns (remove `puppeteer`, upgrade `i18next`); remove fake `AUDITED`, `12,408 IoT`, `PEOPLE'S REPUBLIC OF BANGLADESH`, `99.98% SLA`, `random_trigger_fire_alert`, and fake `"DuckDB-Vectorized-OLAP"` labels; restore live/warm staging FastAPI backend & fix `esgApi.js` same-origin proxy + signed-out UI state.
  - **1B (Brand & Design System):** Unify brand 100% on **CarbonOS** (SVG logo `< 2 KB`, metadata, copy); ship WCAG 2.2 AA/AAA validated **Obsidian Forest + Corrected Editorial Ivory** semantic tokens (`src/styles/tokens.css`, `tailwind.config.js`); build/harden core UI primitives (`Button`, `Input`, `Select`, `DataTable`, `ProvenanceBadge`, `Modal`, `Tabs`, `PageHeader`) with explicit labels; install `eslint-config-next`, `jsx-a11y`, `@axe-core/playwright`, and enable incremental strict TypeScript.
- **Files Affected:** `src/styles/tokens.css`, `tailwind.config.js`, `src/components/ui/*`, `src/components/BrandLogo.jsx`, `src/app/layout.jsx`, `src/lib/esgApi.js`, `next.config.mjs`, `package.json`, `pyproject.toml`, `inference/carbon_monitoring/router.py`, `inference/esg_rag/router.py`.
- **Implementation Risks:** Merge conflicts reconciling `origin/integration/unify-main` with `bab4ed7` Next.js migration (Mitigation: file-by-file conflict review + full Python & JS test suite run).
- **Acceptance Criteria:** Defined exhaustively in [16_PHASE_01_ACCEPTANCE_CRITERIA.md](./16_PHASE_01_ACCEPTANCE_CRITERIA.md).
- **Testing Strategy:** `npm test`, `npm run lint` (ESLint + `tsc`), `npm run build`, `@axe-core/playwright` (`0` critical/serious), `npm audit --audit-level=high` (`0` high/critical), full Python `pytest` suite in reproducible `.venv`.
- **Rollback Plan:** Feature branch (`feat/carbonos-v3-phase-01`) merged via squash/PR only after green CI; instant revert commit or Vercel previous-deployment alias rollback if regression occurs.

---

### Phase 2 — Cinematic Public Website & Developer Trust Hub
- **Dependencies:** Phase 1 complete.
- **Scope:** Replace split `EditorialLanding` + bottom-docked `Navbar` with one unified CarbonOS marketing shell (sticky top nav, clean 4-column footer); build Obsidian Forest Earth-to-Bangladesh hero (lightweight vector/globe `< 60 KB`, mobile static SVG fallback); interactive Stripe-style **Bill-to-Carbon** live walkthrough; truthful industry pages (RMG & Textiles primary); auto-generated OpenAPI `/company/api-docs`; optimize all images (WebP/AVIF, `next/image` enabled, total `/` transfer `<= 1.0 MB`, mobile 4G `LCP <= 2.5s`); full EN + BN marketing parity.
- **Deliverables:** Unified `MarketingLayout`, new `/` homepage, updated `/how-it-works`, `/technology`, `/company/*`, `/sectors/*`, Lighthouse CI config.
- **Files Affected:** `src/app/(marketing)/*`, `src/app/page.jsx`, `src/components/Navbar.jsx`, `src/components/Footer.jsx`, `src/views/Home.jsx`, `public/*` (optimized assets).
- **Implementation Risks:** WebGL hero performance on low-end mobile (Mitigation: strict `< 768px` static SVG fallback + `prefers-reduced-motion` guard + Lighthouse mobile 4G CI gate).
- **Acceptance Criteria:** Zero bottom-docked navbar overlap; `/` cold transfer `<= 1.0 MB`; mobile 4G lab `LCP <= 2.5s`, `CLS <= 0.05`; `0` axe violations across all 7 viewports; 100% EN/BN coverage on public routes.
- **Testing Strategy:** Playwright 7-viewport visual regression + Lighthouse CI + axe-core + i18n key-parity test.
- **Rollback Plan:** Route-level feature flag or Vercel instant production promotion to Phase 1 release.

---

### Phase 3 — Unified Enterprise Dashboard, Navigation & Bilingual Workspace
- **Dependencies:** Phase 1 complete (can parallelize partially with Phase 2).
- **Scope:** Retire duplicate `/platform/saas-dashboard` mock views into the single unified **CarbonOS Enterprise Workspace** (`/platform/esg` → consolidated `/app/*` with permanent redirects from legacy URLs); streamline 15-item sidebar into 4 clean domains (`Accounting & Governance`, `Intelligence & Planning`, `Geospatial & dMRV`, `Administration`) with zero truncation at 1280px/1440px; eliminate nested double tab bars; adopt tree-shaken **Apache ECharts** with explicit axis units & ARIA labels; move AgroCarbon/HarvestGuard behind an explicit App Switcher; complete EN/BN localization across core dashboard flows.
- **Deliverables:** Consolidated `DashboardLayout`, unified `Overview`, `Ledger`, `Evidence`, `Factors`, `Compliance`, `Organization`, `Audit Trail` views; redirect map for legacy routes.
- **Files Affected:** `src/components/layout/*`, `src/config/nav.config.js`, `src/views/platform/*`, `src/features/saas/*`, `src/i18n/*`.
- **Implementation Risks:** Breaking bookmarked routes or existing E2E tests (Mitigation: Next.js `redirects()` in `next.config.mjs` for `/esg`, `/platform/saas`, `/carbon-registry`).
- **Acceptance Criteria:** Zero duplicate ESG dashboards; zero nested tab bars; zero truncated KPI/sidebar labels at `1280px–1920px`; `CLS <= 0.05` on all dashboard routes; `0` unlabeled form inputs; `100%` EN/BN parity in workspace.
- **Testing Strategy:** Playwright E2E user journeys (desktop + mobile `390x844`), React behavioral tests, axe-core in dark & light themes.
- **Rollback Plan:** Keep legacy redirect targets reversible via single PR revert; database schema untouched in Phase 3.

---

### Phase 4 — Carbon Accounting (Scope 1–3), S3 Evidence Vault & Authoritative BD Factors
- **Dependencies:** Phase 1 & Phase 3 complete.
- **Scope:** Expose full Scope 1, 2 (location + market + I-RECs), and Scope 3 (Cat 1–15 + dated facility ownership + base-year recalculation policy) in unified UI; migrate `document_store.py` from local container disk to **S3/R2 encrypted object storage** with ClamAV async scanning and WORM lock on locked periods; enforce DB-level immutability on `esg_audit_event` & `esg_report_snapshot`; procure & ingest verified **Bangladesh grid factor primary sources** (`BPDB`, `Petrobangla`, `IFI`, `Ember`) with dual-control approval; upgrade `regulatory_exports.py` to **EU CBAM definitive period (2026–2027)** + ISO 14064-1 & Higg FEM audit export packs; build free read-only **External Auditor / VVB Portal**; version all endpoints `/api/v1/*`.
- **Deliverables:** Alembic migrations (`0012+`), S3 Evidence Vault service, verified BD Grid Factor Pack, CBAM/ISO/Higg exporters, External Auditor RBAC flow.
- **Files Affected:** `inference/esg_rag/{accounting,ledger,ledger_router,bill_router,document_store,regulatory_exports}.py`, `factors/bd_grid/*`, `inference/esg_migrations/versions/*`.
- **Implementation Risks:** Sourcing official BPDB/Petrobangla PDFs may have external bureaucracy lag (Mitigation: support dual-control tenant-cited factors & Ember/IFI verified interim dataset with explicit provenance class).
- **Acceptance Criteria:** `100%` pass on GHG Scope 1/2/3 property tests (`Hypothesis`), `emission_determinism` eval gate `PASS`, S3 WORM prevents deletion of locked evidence, CBAM XML validates against official EU XSD schema.
- **Testing Strategy:** `pytest` unit + property tests, integration tests against ephemeral Postgres + MinIO (S3 local), end-to-end Bill-to-Locked-Snapshot Playwright test.
- **Rollback Plan:** Expand-and-contract Alembic migrations (backwards-compatible additive columns first); dual-read local/S3 fallback during migration window.

---

### Phase 5 — AI / ML Hardening, Real Bill OCR & Evidence-Grounded Climate Copilot
- **Dependencies:** Phase 4 complete.
- **Scope:** Collect 50–100 anonymized real Bangladesh utility bills (DESCO, DPDC, BPDB, BREB, Titas Gas — EN + BN) into secure private eval set; upgrade OCR pipeline (deskew/contrast + PaddleOCR / structured vision JSON extraction with bounding boxes) achieving `>= 92%` field F1 on real bills; ingest **verbatim official regulatory corpus** (GHG Protocol, IPCC 2006/2019, ISO 14064-1, CBAM, Bangladesh DoE gazettes) into `pgvector`/Chroma with multilingual embeddings (`bge-m3` / `multilingual-e5-large`); harden prompt-injection defenses to `100%` pass rate; move LLM budgets & rate limits to Redis; ship statistical anomaly detection (Z-score / duplicate SHA-256 / tariff sanity) & PII redaction before external LLM calls.
- **Deliverables:** Real-bill OCR benchmark report, verified official RAG corpus manifest, hardened Copilot service, Redis quota manager, statistical anomaly QA module.
- **Files Affected:** `inference/esg_rag/{ocr,bill_extract,hybrid_retriever,generator,eval,ratelimit}.py`, `tests/eval_results.json`.
- **Implementation Risks:** External LLM API latency/cost spikes or data residency concerns (Mitigation: tenant-level opt-in toggle, deterministic non-LLM fallback mode, strict Redis daily caps).
- **Acceptance Criteria:** `tests/eval_results.json` shows **100% PASS** across all 5 gates (`bill_extraction >= 0.90 F1` on real bills, `gap_recall = 1.0`, `rag_hit@5 >= 0.85` EN & BN, `emission_determinism = PASS`, `injection_resistance = 1.00`).
- **Testing Strategy:** Automated offline eval harness in CI + adversarial prompt-injection test suite + human-override telemetry logging.
- **Rollback Plan:** Versioned model/prompt registry allows instant rollback to previous extractor/prompt SHA without DB rollback.

---

### Phase 6 — Climate Atlas & Real-Data Calibrated Digital MRV
- **Dependencies:** Phase 3 & Phase 4 complete.
- **Scope:** Consolidate onto **MapLibre GL only** (remove `leaflet`/`react-leaflet` and fix Turbopack bundling of 3.83 MB dev MapLibre files); migrate spatial storage to **PostgreSQL + PostGIS**; replace `SyntheticControlEngine` `np.random.normal` donor plots with real historical Sentinel-2/1 STAC time-series matching; collect & ingest real Bangladesh ground-truth forest/mangrove calibration plots + GEDI L4A footprints to retrain/calibrate biomass models with spatial cross-validation (unlocking `CarbonFusionEstimator` only when `>= MIN_REAL_SAMPLES_GATE`); replace `random_trigger_fire_alert` with real NASA FIRMS active fire API integration; move async dMRV jobs from in-process `BackgroundTasks` to Redis/Celery workers.
- **Deliverables:** Unified Climate Atlas MapLibre UI, PostGIS spatial schema, calibrated dMRV model card + CV metrics, NASA FIRMS alert worker.
- **Files Affected:** `src/features/carbon-monitoring/*`, `src/components/DmrvMapStudio.jsx`, `inference/carbon_monitoring/{baseline,estimator,fusion_model,satellite,router,models}.py`.
- **Implementation Risks:** Obtaining sufficient licensed ground-truth forest plots in Sundarbans/CHT (Mitigation: partner with Bangladesh Forest Dept / universities / NGO grant programs; keep `vvb_eligible = false` enforced transparently until threshold met).
- **Acceptance Criteria:** Zero Leaflet dependency; zero synthetic random alerts/baselines in production; PostGIS spatial overlap queries `< 50 ms`; real spatial CV R²/RMSE published on model card.
- **Testing Strategy:** Spatial PostGIS integration tests, mocked STAC/FIRMS contract tests, model calibration regression suite.
- **Rollback Plan:** Keep `vvb_eligible` model version toggleable in `model_registry`; isolate new PostGIS tables in `dmrv` schema.

---

### Phase 7 — Decarbonization Studio, Supply Chain Intelligence & Climate Risk
- **Dependencies:** Phase 4 & Phase 5 complete.
- **Scope:** Build bottom-up **Decarbonization Studio** (RMG rooftop solar, boiler retrofit, captive-to-grid, I-REC abatement levers + interactive ECharts MACC curve + SBTi pathway tracking); launch **Supply Chain Intelligence** (Tier-2 supplier invite portal, primary data questionnaires, spend-based-to-primary upgrade tracking); ship **Industrial Digital Twin** facility energy schematic; build **Climate Risk Engine** (Bangladesh flood/cyclone/heat-stress spatial overlays for factory sites + EU CBAM carbon price sensitivity modeling); prototype **Product Carbon Passport** (garment SKU PCF allocation).
- **Deliverables:** Abatement modeling engine, Supplier Portal UI + API, Physical & Transition Climate Risk module, Factory Digital Twin SVG view.
- **Files Affected:** New `inference/decarbonization/`, `inference/supply_chain/`, `src/views/platform/{decarbonization,supply-chain,climate-risk}/*`.
- **Implementation Risks:** Low Tier-2 supplier participation (Mitigation: offer free *Supplier Starter* onboarding with 1-click utility bill upload).
- **Acceptance Criteria:** Deterministic MACC abatement calculations verified against spreadsheet reference cases; supplier invitation & scoped data submission passes cross-tenant isolation tests.
- **Testing Strategy:** Unit math verification tests, multi-tenant authorization E2E tests, load tests on supplier submission endpoints.
- **Rollback Plan:** Modular feature flags per org (`features.decarbonization`, `features.supply_chain`) allowing instant per-tenant disablement.

---

### Phase 8 — Carbon Asset Registry & Marketplace Workflows (Authorization-Gated)
- **Dependencies:** Phase 6 complete + **External Institutional Authorizations / MOUs** (DoE / Verra / Gold Standard / MFS payment licenses).
- **Scope:** Migrate/unify `national_registry_bridge` schemas cleanly; generate VVB-ready Verra VM0047 v1.1 & JCM monitoring dossiers with cryptographic Ed25519 validator signatures; enable live National Registry / CAD Trust API transmission **strictly for authorized tenants with signed credentials**; if commercial marketplace licensing & escrow banking partnerships are secured, replace static `marketplaceSeedData` with real order-book, escrow settlement, and registry retirement callbacks (otherwise keep Marketplace explicitly gated as a partner-only module).
- **Deliverables:** Signed VVB Dossier generator, authorized Registry Bridge connector, escrow/retirement ledger (only if licensed).
- **Files Affected:** `backend/national_registry_bridge/*` (or unified `inference/registry/`), `src/views/platform/registry/*`, `src/components/marketplace/*`.
- **Implementation Risks:** Regulatory & payment-licensing delays (Bangladesh Bank MFS/escrow rules, Article 6 DNA operationalization). Mitigation: ship VVB Dossier export independently without blocking on live registry APIs.
- **Acceptance Criteria:** Zero unverified sovereign badges; every submitted dossier validates cryptographic hash chain + AOI overlap check; live retirement requires verified external registry receipt ID.
- **Testing Strategy:** Cryptographic signature & tamper-detection tests, sandbox registry contract tests, double-counting polygon overlap tests.
- **Rollback Plan:** Sandbox/live adapter strictly gated by signed per-org integration credentials (`REGISTRY_LIVE_ENABLED=false` default).

---

### Phase 9 — Enterprise Hardening, Green Finance (PCAF) & Production SRE Readiness
- **Dependencies:** Phases 4–7 complete.
- **Scope:** Enforce PostgreSQL Row-Level Security (RLS) across all tenant tables; full OpenTelemetry + Prometheus + Grafana + Sentry observability stack; automated WAL PITR backup + documented & executed disaster recovery drill (`RPO <= 15m`, `RTO <= 1h`); SOC 2 Type I control readiness + independent external penetration test; real-user Core Web Vitals (RUM) monitoring (`LCP <= 2.5s`, `INP <= 200ms`, `CLS <= 0.10`); optional **Green Finance Intelligence** (PCAF Category 15 financed emissions for Bangladesh commercial banks) as Wave 2 expansion.
- **Deliverables:** SRE runbooks, DR test report, pen-test remediation report, RUM dashboard, SOC 2 evidence pack, PCAF module (Wave 2).
- **Files Affected:** `infra/`, `docker-compose.yml`, Terraform/K8s manifests, `.github/workflows/*`, `inference/middleware/observability.py`.
- **Implementation Risks:** RLS migration performance regressions on complex joins (Mitigation: benchmark EXPLAIN ANALYZE on realistic multi-tenant datasets before cutover).
- **Acceptance Criteria:** Zero Critical/High findings in external pen-test; passing DR restore drill under 60 minutes; 99.9% measured staging uptime over 30-day soak test before publishing any SLA; P75 field CWV green.
- **Testing Strategy:** k6 load testing (100 concurrent tenant users), chaos/failover restore drill, automated security DAST (OWASP ZAP) & `pip-audit`/`npm audit`.
- **Rollback Plan:** Blue-green / canary container deployment with automated health-check rollback.

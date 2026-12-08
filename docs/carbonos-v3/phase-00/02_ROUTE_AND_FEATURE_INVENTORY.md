# 02 — Route & Feature Inventory

- **Audit Date:** 2026-12-08
- **Source Verified:** `src/app/` (44 Next.js App Router routes compiled in `next build`), `inference/` (FastAPI routers), `backend/` (Django URLconfs)

---

## 1. Complete Frontend Route Inventory (44 Next.js Routes)

### 1.1 Public & Marketing Routes (18 Routes)

| Route | App Router File | View Component | Layout Shell | Live HTTP (1440px) | Notes / Confirmed Issues |
|---|---|---|---|---:|---|
| `/` | `src/app/page.jsx` | `EditorialLanding` (via `Home.jsx`) | Custom top header/footer | 200 | Brand split (`CarbonZero` x8, `CarbonOS` x14); unverified `1M+ farmers` & `97% direct payout`; 3.64 MB cold transfer |
| `/how-it-works` | `src/app/(marketing)/how-it-works/page.jsx` | `HowItWorks.jsx` | `MarketingLayout` | 200 | Bottom-docked `Navbar` overlaps content/footer; unverified `50,000+ Readings/Hour` & `first end-to-end registry in South Asia` |
| `/technology` | `src/app/(marketing)/technology/page.jsx` | `Technology.jsx` | `MarketingLayout` | 200 | Bottom-docked `Navbar`; mixes real architecture with aspirational IoT/telemetry copy |
| `/company/about` | `src/app/(marketing)/company/about/page.jsx` | `company/About.jsx` | `MarketingLayout` | 200 | Bottom-docked `Navbar`; brand mismatch (`CarbonZero`) |
| `/company/trust` | `src/app/(marketing)/company/trust/page.jsx` | `company/Trust.jsx` | `MarketingLayout` | 200 | Honest privacy/AI boundaries, but still uses bottom-docked `Navbar` |
| `/company/careers` | `src/app/(marketing)/company/careers/page.jsx` | `company/Careers.jsx` | `MarketingLayout` | 200 | **Confirmed Defect:** Hardcoded fake job listings (`Senior Data Engineer`, `Carbon Policy Analyst`) with dead `<Button>Apply</Button>` (no handler) |
| `/company/api-docs` | `src/app/(marketing)/company/api-docs/page.jsx` | `company/APIDocs.jsx` | `MarketingLayout` | 200 | **Confirmed Defect:** Documents non-existent endpoint `POST /api/v1/mrv/telemetry` |
| `/company/framework-docs` | `src/app/(marketing)/company/framework-docs/page.jsx` | `company/FrameworkDocs.jsx` | `MarketingLayout` | 200 | Static framework reference page |
| `/company/privacy` | `src/app/(marketing)/company/privacy/page.jsx` | `company/Privacy.jsx` | `MarketingLayout` | 200 | Static privacy notice |
| `/company/terms` | `src/app/(marketing)/company/terms/page.jsx` | `company/Terms.jsx` | `MarketingLayout` | 200 | Static terms page |
| `/sectors/brick-kilns` | `src/app/(marketing)/sectors/brick-kilns/page.jsx` | `sectors/BrickKilns.jsx` | `MarketingLayout` | — | Sector explainer page (static prerendered) |
| `/sectors/clean-cookstoves` | `src/app/(marketing)/sectors/clean-cookstoves/page.jsx` | `sectors/CleanCookstoves.jsx` | `MarketingLayout` | — | Sector explainer page (static prerendered) |
| `/sectors/mangrove-carbon` | `src/app/(marketing)/sectors/mangrove-carbon/page.jsx` | `sectors/MangroveCarbon.jsx` | `MarketingLayout` | 200 | Sector explainer page (verified live) |
| `/sectors/rice-methane` | `src/app/(marketing)/sectors/rice-methane/page.jsx` | `sectors/RiceMethane.jsx` | `MarketingLayout` | — | Sector explainer page (static prerendered) |
| `/sectors/solar-irrigation` | `src/app/(marketing)/sectors/solar-irrigation/page.jsx` | `sectors/SolarIrrigation.jsx` | `MarketingLayout` | — | Sector explainer page (static prerendered) |
| `/sectors/waste-to-energy` | `src/app/(marketing)/sectors/waste-to-energy/page.jsx` | `sectors/WasteToEnergy.jsx` | `MarketingLayout` | — | Sector explainer page (static prerendered) |
| `/forbidden` & `/unauthorized` | `src/app/(marketing)/{forbidden,unauthorized}/page.jsx` | `Forbidden.jsx` | `MarketingLayout` | — | Error recovery pages (both render `Forbidden.jsx`) |
| `/_not-found` (404) | `src/app/not-found.jsx` | `NotFound.jsx` | `MarketingLayout` | 404 | Verified via `/nonexistent-audit-404`; clean 404 UI, but bottom `Navbar` overlaps footer |

### 1.2 Authenticated / Application Dashboard Routes (26 Routes)

| Route | View Component | Live HTTP | Backing Status & Confirmed Issues |
|---|---|---:|---|
| `/platform/esg` (alias: `/esg`) | `esg/EsgWorkspace.jsx` | 200 | **Real FastAPI backend**, but **OFFLINE on live production** (`carbonos-inference.onrender.com` unreachable); no "Start Demo" CTA on offline card |
| `/platform/esg/callback` | `EsgWorkspace.EsgCallback` | — | OIDC PKCE callback handler (`ssr: false`) |
| `/platform/saas-dashboard` (aliases: `/platform/saas`, `/demo-showcase`) | `SaaSDashboard.jsx` | 200 | **Mock-data dependent** (`East Delta University` fake metrics); contradicts its own `DEMO DASHBOARD` banner with `AUDITED`, `Live Active`, `Scope 1-3 Assured`; 12 unlabeled inputs |
| `/carbon-monitoring` | `CarbonMonitoring.jsx` | 200 | Partial FastAPI + offline fallback; displays `Live STAC / GEE` & `450,000 tCO2e` without Demo banner when backend is offline; clipped card badges (`Abadie et`, `VM0047 Sec`) |
| `/platform/carbon-registry` (alias: `/carbon-registry`) | `CarbonRegistry.jsx` | 200 | **Mock-data dependent** (`registryData.js` fallback); unverified sovereign `PEOPLE'S REPUBLIC OF BANGLADESH` badge; KPI cards truncated (`100% Eligi`, `Merkle C...`) |
| `/platform/marketplace` | `MarketplaceBrowse.jsx` | 200 | **UI-only / Mock-data** (`marketplaceSeedData1/2.js`); clipped ticker; misleading `৳112.4M Direct Farmer Disbursal` & `< 6.8s Smart Escrow`; 4 unlabeled inputs |
| `/platform/mrv-dashboard` | `MRVDashboard.jsx` | 200 | **Contradictory UI:** Hardcoded `12,408 ACTIVE IOT NODES` / `SYSTEM: NOMINAL` directly above `DISCONNECTED` / `OFFLINE` ESP8266 card |
| `/platform/impact` | `Impact.jsx` | 200 | **Mock-data** (`impactData.js` static payouts for fictional names) |
| `/platform/ai-detection` | `AIDetection.jsx` | 200 | **UI-only / Mock-data** |
| `/platform/project-onboarding` | `ProjectOnboarding.jsx` | 200 | **UI-only:** Primary `Submit New PIN` button is intentionally `disabled` because no backend intake endpoint exists |
| `/platform/verification-workflow` | `VerificationWorkflow.jsx` | 200 | **UI-only / Mock-data** (static sample VVB task cards) |
| `/farmers-ai` | `FarmersAILanding.jsx` | 200 | **Misplaced sub-brand:** Renders HarvestGuard landing page inside enterprise dashboard sidebar; duplicate language toggle; console `NotSupportedError` on load; 5 unlabeled inputs |
| `/farmers-ai/camera` | `CameraCapture.jsx` | — | Client-side ONNX/camera leaf scanner (`ssr: false`) |
| `/farmers-ai/result` | `DiagnosisResult.jsx` | — | Crop diagnosis result viewer (`ssr: false`) |
| `/harvestguard/dashboard` | `HarvestGuardDashboard.jsx` | 200 | Separate post-harvest crop storage app using `localStorage` + `mockWeatherAPI.js` + `etclPredictor.js`; 4 unlabeled inputs |
| `/harvestguard/register-batch` | `BatchRegistration.jsx` | — | LocalStorage crop batch form |
| `/harvestguard/risk-analysis/[batchId]` | `WeatherRiskWidget.jsx` | — | Dynamic route (`ƒ`) using simulated weather risk |
| `/harvestguard/risk-map` | `LocalRiskMap.jsx` | — | Leaflet client-side map (`ssr: false`) |
| `/dashboard/farmer` | `FarmerCreditsWidget.jsx` | — | Static farmer credit balance widget |
| `/dashboard/farmer/earnings` | `FarmerEarnings.jsx` | 200 | **Hardcoded demo transactions** (`TechCorp Global`, `EcoBrands Ltd`, `৳ 15,400`, `SETTLED`) |

---

## 2. Backend API Surface Inventory

| Service | Prefix | Endpoint Count | Auth Mechanism | Persistence |
|---|---|---:|---|---|
| FastAPI ESG Core (`inference/esg_rag/router.py`) | `/api/esg/*` | 14 endpoints | Bearer JWT / OIDC / isolated demo JWT | SQLAlchemy (SQLite dev / Postgres prod) + ChromaDB |
| FastAPI ESG Ledger (`inference/esg_rag/ledger_router.py`) | `/api/esg/*` | 30+ endpoints | `require("read"/"write"/"approve"/"admin")` | SQLAlchemy (Alembic `0001`–`0011`) |
| FastAPI ESG Bill Intake (`inference/esg_rag/bill_router.py`) | `/api/esg/*` | 18 endpoints | `require("read"/"write")` + service-level `_need("admin")` | SQLAlchemy + local disk `document_store.py` |
| FastAPI ESG Members (`inference/esg_rag/members.py`) | `/api/esg/*` | 7 endpoints | Role-checked RBAC | SQLAlchemy |
| FastAPI Carbon Monitoring (`inference/carbon_monitoring/router.py`) | `/api/carbon/*` | 24 endpoints | `CarbonUser` Bearer JWT + `require_permission` | SQLAlchemy (`farmers_ai_*` & `carbon_mrv_*` tables) |
| FastAPI Farmers Predict (`inference/main.py`) | `/predict`, `/health` | 2 endpoints | `get_current_user` + `rate_limit_predict` | Stateless PyTorch / Gemini fallback (checkpoint missing) |
| Django Farmers AI (`backend/farmers_ai/urls.py`) | `/api/farmers-ai/*` (+ legacy aliases) | 12 endpoints (x2 aliased) | Django session auth (`IsAuthenticated`, `IsAdminUser`, `AllowAny` on login/register/me) | Django ORM (SQLite/Postgres) |
| Django National Registry Bridge (`backend/national_registry_bridge/urls.py`) | `/api/registry-bridge/*` | 6 ViewSets/Views | DRF `IsAuthenticated` / `IsAdminUser` + org scoping | Django ORM + sandbox/live HTTP adapter |

---

## 3. Target Module Maturity Inventory (15 Proposed CarbonOS 3.0 Modules)

| # | Target Module | Classification | Primary Evidence Paths | Dependencies & Technical Risks |
|---|---|---|---|---|
| 1 | **Carbon Ledger** | **Partially implemented** | `inference/esg_rag/accounting.py`, `ledger.py`, `ledger_models.py`, `src/views/platform/esg/LedgerPanel.jsx` | Strong Scope 1 & 2 deterministic engine; Scope 3 & base-year policy unmerged on `integration/unify-main`; live API offline; duplicate demo UI in `SaaSDashboard.jsx`. |
| 2 | **Evidence Vault** | **Partially implemented** | `inference/esg_rag/document_store.py`, `bill_router.py`, `evidence.py`, `src/views/platform/esg/BillIntakeWizard.jsx` | SHA-256 content-addressed storage & bounding-box review exist, but stores files on local filesystem (not S3/R2 object storage), no antivirus scanning, 0 real utility bill evals. |
| 3 | **Climate Atlas** | **Partially implemented** | `src/components/DmrvMapStudio.jsx`, `src/features/carbon-monitoring/`, `inference/carbon_monitoring/satellite.py` | MapLibre GL + Leaflet work; live STAC search client exists, but fallback data shows `Live STAC / GEE` dishonestly, dual map libs bloat bundle (`>5MB` dev+prod MapLibre artifacts). |
| 4 | **Digital MRV** | **Mock-data dependent / Partially implemented** | `inference/carbon_monitoring/{estimator,baseline,uncertainty,provenance,router}.py`, `src/views/platform/MRVDashboard.jsx` | Provenance hash-chain & Ed25519 signing code exist, but RF/XGB models are `0.2.0-synthetic` (`vvb_eligible: false`), `baseline.py` uses `np.random.normal`, `router.py:285` generates random fire alerts, IoT station is disconnected. |
| 5 | **Climate Copilot** | **Partially implemented / Failing QA** | `inference/esg_rag/{hybrid_retriever,generator,router}.py`, `src/views/platform/esg/EvidenceAssistantPanel.jsx` | Hybrid dense+BM25+RRF architecture exists, but `eval_results.json` shows `rag_retrieval: NOT EVALUABLE` (0 verbatim official docs) and `safety_and_injection: FAIL (3/4)`. |
| 6 | **Decarbonization Studio** | **UI-only / Mock-data dependent** | `src/views/platform/SaaSDashboard.jsx`, `src/features/saas/components/` | Static target glidepaths (`-15% targeted reduction`) with no MACC curve, abatement cost engine, or scenario solver. |
| 7 | **Supply Chain Intelligence** | **Missing (on `main`) / UI-only** | `inference/esg_rag/calculation_engine.py` (unverified EEIO dict), `src/features/saas/` | No supplier portal, no Tier-1/Tier-2 primary data collection workflow, no Scope 3 Cat 1–15 ledger on `main`. |
| 8 | **Compliance Hub** | **Partially implemented** | `inference/esg_rag/regulatory_exports.py`, `disclosures_catalog.py`, `src/views/platform/esg/DisclosuresPanel.jsx` | Real EU CBAM transitional XML/JSON exporter & disclosure checklist exist, but requires definitive-period (2026–2027) CBAM schema update, IFRS S2 / GRI / ISO 14064 assurance pack templates. |
| 9 | **Carbon Digital Twin** | **Missing** | None (only static schematic SVG in `EditorialHeroPipeline` & `HowItWorks`) | Requires facility-level process/asset energy modeling (boilers, ETP, captive gas gensets, chillers) & IoT SCADA ingestion. |
| 10 | **Product Carbon Passport** | **Missing** | Mentioned in copy (`4 Active sites & passports`) only | Requires SKU/batch-level LCA/PCF allocation (ISO 14067 / EU DPP / apparel garment PCF) linked to facility energy & material BOM. |
| 11 | **Carbon Asset Registry** | **Requires external authorization / Mock-data dependent** | `backend/national_registry_bridge/*`, `src/views/platform/CarbonRegistry.jsx` | Solid data model & sandbox adapter for UNDP D4C / JCM / Article 6.2 LoA, but **no authorized live DOE/Verra/CAD Trust credentials or government MOU**; UI renders hardcoded `registryData.js`. |
| 12 | **Carbon Marketplace** | **UI-only / Mock-data dependent** | `src/components/marketplace/*` | Static demo lots (`84,250 tCO2e`), no order book, no payment gateway/bKash/escrow backend, no registry retirement API. |
| 13 | **AgroCarbon** | **Partially implemented (Fragmented)** | `backend/farmers_ai/*`, `public/models/*_head_int8.onnx`, `src/views/farmers-ai/*`, `src/views/platform/FarmerEarnings.jsx` | 8 client-side ONNX leaf models + HarvestGuard local storage app exist, but PyTorch server weights missing, weather is `mockWeatherAPI.js`, payouts are hardcoded, and no verified AWD/soil-carbon MRV pipeline connects farmers to credits. |
| 14 | **Climate Risk Engine** | **UI-only / Mock-data dependent** | `src/lib/etclPredictor.js`, `src/lib/mockWeatherAPI.js`, `backend/farmers_ai/risk_engine.py` | Only a simple heuristic crop-spoilage ETCL timer; **missing** TCFD/IFRS S2 physical risk (flood/cyclone/heat-stress GIS layers for factories) and transition risk (carbon pricing/CBAM exposure). |
| 15 | **Green Finance Intelligence** | **Missing** | None | Missing PCAF Category 15 financed emissions calculator, Bangladesh Bank Sustainable Finance / SLL covenant tracker, and bank portfolio decarbonization analytics. |

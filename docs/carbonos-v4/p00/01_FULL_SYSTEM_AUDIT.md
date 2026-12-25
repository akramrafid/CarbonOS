# 01. Full-system audit

Audited commit: `f88ac45d34230e8a9a778dbf16fd83d9e63aef30` (`main`), 22–23 December 2026.

How to read the evidence column:

- **Reproduced**: we ran the code and saw the defect. Scripts are in [`evidence/repro/`](evidence/repro/).
- **Observed**: seen in the running app, the live deployment or a tool report.
- **Read**: established from the source only. Treat it as a strong lead and confirm it with a failing test before fixing.

## 1. Repository and delivery state

| Item | State |
|---|---|
| Default branch | `main` at `f88ac45`, dated 2026-12-17. Working tree clean before and after the audit |
| Size | 2,723 tracked files; about 327 MB in Git LFS, nearly all in `public/models` |
| Visibility | Public repository with no licence file, no tags, no issues, and no branch protection on `main` |
| Production | Vercel production is deployed from `f88ac45` |
| Unmerged work | `upgrade/carbonos-v3-phase-04b` at `3c15f32`: 9 commits ahead of `main` and 1 behind, 38 files. This is the 04B recovery for the copilot |
| Pull requests | 1 and 3–9 merged. PR 2 (branch `Asif`) is open, conflicting, 234 commits behind and 36 ahead |
| CI workflows | `esg-ci`, `frontend-quality`, `phase03-qa` |
| CI on `f88ac45` | Success (runs 49985844893 and 49985844927) |
| CI on `3c15f32` | Success (run 50202464573), mutation score 81.93% against a minimum of 80% |

Other branches: `audit/carbonos-v3-phase-00`, `esg/bd-scope12-verifier-inventory`, `esg/p0-security-baseline`, `integration/unify-main` (4 ahead), `latest-ui-haul`, `ui-overhaul`, and `upgrade/carbonos-v3-phase-01a` to `04a`. None was changed.

## 2. What is real

Verified by running it:

- **Scope 1 and 2 accounting.** Decimal arithmetic, dated factors, no default grid factor, refusal of combined-margin factors, and location- and market-based Scope 2.
- **Ledger governance.** Different people must submit and approve. Locked periods produce snapshots with SHA-256 hashes. CSV export is protected against formula injection.
- **Tenant isolation in the ESG service.** Its tests pass on SQLite and PostgreSQL 16.
- **Factor approval.** Synthetic factors are refused at approval, and TEST factors are rejected at input.
- **Evidence handling.** Files are addressed by content hash, with source regions linked to extracted values.
- **Honest marketing home page.** It states which data is modelled or demonstration data, and where verification stops.

Works only as demonstration or simulation: biomass credits, the registry and JCM bridge, marketplace, impact page, farmer credits, and MRV dashboard.

Does not exist: forecasting, anomaly detection, abatement cost curves, scenarios, optimisation, AWD rice MRV, livestock MRV, and sensor ingestion. Section 3 of [02](02_ENGINE_COMPLETENESS_MATRIX.md) gives the detail.

## 3. Critical issues

Fix these before any external presentation or real customer data.

### C-01. The CBAM export certifies goods it should reject
- **Where:** `inference/esg_rag/regulatory_exports.py`, `inference/esg_rag/ledger_router.py:822`, `src/lib/esgOfflineHandler.js:892`
- **Evidence (reproduced, L6):** A viewer exported from an unlocked run. A cotton T-shirt (CN 6109) and hot-rolled steel (CN 7208) from one site were each assigned 100% of that site's emissions. The response said `VALIDATED_FOR_SUBMISSION`.
- **Why it is wrong:** Textiles are not a CBAM sector. The two goods double-count the same emissions. The export also targets the transitional regime, which ended on 31 December 2025.
- **Business impact:** An exporter could send a buyer or authority a false declaration carrying our name.
- **Fix:** Disable the endpoint and remove the claim now (P01). Rebuild it for the definitive regime in P07, with a CN-code check, allocation by production process, precursors and verifier status.

### C-02. Existing forest carbon is presented as creditable
- **Where:** `inference/carbon_monitoring/baseline.py`
- **Evidence (reproduced, `mrv_defects.py`):** "Net creditable" came out at 702 tCO2e/ha for a Sundarbans point, 504 for the Chittagong Hill Tracts and 368 for ordinary farmland. The counterfactual is simulated and leakage is 0.
- **Why it is wrong:** The code subtracts a simulated stock from the total standing stock, soil included. Credits come from a *change* against a baseline over time, not from carbon that is already there.
- **Business impact:** This is the claim most likely to destroy credibility with a carbon-market expert.
- **Fix:** Stop returning any creditable figure in P01. Rebuild the baseline in P08.

### C-03. A locked period can be wrong after an ownership change
- **Where:** `inference/esg_rag/ledger.py:1131` (`_input_hash`) and `ledger.py:1281` (`lock_period`)
- **Evidence (reproduced, L2):** Ownership was set to zero control after calculation. The stale run still locked (HTTP 201) with 6.173 t.
- **Business impact:** The locked, hashed report can disagree with the ledger it claims to represent.
- **Fix:** Include dated ownership in the input hash, and recompute the hash at lock.

### C-04. A period locks while Scope 3 records are pending
- **Where:** `ledger.py:1281`
- **Evidence (reproduced, L1):** The lock succeeded with a submitted 3,000 t Scope 3 record. The report says `NOT_INCLUDED`.
- **Fix:** Block the lock while any record is submitted or draft, unless it is excluded with a written reason that appears in the report.

### C-05. The application can rewrite the audit trail
- **Where:** `inference/esg_rag/ledger_models.py:462`
- **Evidence (reproduced, L5):** The application's own database connection updated 12 audit rows and one locked snapshot. The test then rolled back.
- **Business impact:** Claims such as "immutable" cannot be supported.
- **Fix:** Add database triggers that reject UPDATE and DELETE, a hash chain over audit rows, and a separate migration role.

### C-06. Public pages state things that are not true
- **Where and what:**

| Location | Claim |
|---|---|
| `src/views/HowItWorks.jsx:86` | "50,000+ Readings / Hour" |
| `src/views/HowItWorks.jsx:95` | "LoRaWAN Active" |
| `src/views/HowItWorks.jsx:165` | "Instant Farmer Payout" |
| `src/views/HowItWorks.jsx:199` | "the first end-to-end registry in South Asia" |
| `src/views/platform/Impact.jsx:72` | "Realized Carbon Impact Outcomes" |
| `src/views/platform/impact/ImpactStatCards.jsx:16` | 1,420,950 offsets "under Verra VCS & Gold Standard" |
| `src/views/platform/components/EsgReportGenerator.jsx` | Copies a verification attestation from "CarbonZero Bangladesh Assurance Services" |
| `src/views/platform/components/activity-workspace/EvidenceDetailModal.jsx` | "Official verification record under ISAE 3410 assurance" |
| `src/views/platform/AIDetection.jsx` | "Our proprietary machine learning models continuously analyze…" |
| `src/views/platform/VerificationWorkflow.jsx` | "Accredited auditor portal for final issuance approvals" |
| `src/views/platform/registry/registryData.js` | DoE circular numbers, a DNA confirmation ID and a JCM serial that we could not trace to any source |

- **Evidence:** Observed. No sensors, issued credits, registry link or payout system exist in the code. How It Works carries no demonstration label. The Impact and registry pages carry a banner, but the wording contradicts it.
- **Business impact:** False claims of issuance and official approval, on a page anyone can open.
- **Fix:** Rewrite or remove in P01. Add a CI check for banned phrases.

### C-07. One user can read another user's farm diagnoses
- **Where:** `backend/farmers_ai/views.py:191` (`get_journal`)
- **Evidence (reproduced):** A second user received the first user's journal entry (HTTP 200). There is no owner or tenant filter.
- **Exposure:** We found no public deployment of the Django service.
- **Fix:** Filter by authenticated owner and tenant, and add a cross-user test to every Django list endpoint.

### C-08. Credentials are exposed in public Git history
- **Evidence (observed):** Third-party API keys are present in the repository and its history. This repository is public, so the locations are reported to the owner separately and not printed here. We did not test whether the keys still work.
- **Fix:** Rotate the keys first, then redact the document. Rewriting history is optional once the keys are dead, and needs the owner's decision.

### C-09. The live demo has no working backend
- **Evidence (observed, 22 December, 23:19–23:55):** The home page loads in about 0.5 s. The workspace shows "ESG Workspace Offline" because every request to the Render service times out.
- **Likely cause (read):** `inference/Dockerfile` starts the combined `inference.main:app`, which loads PyTorch and Earth Engine. The standalone ESG service starts in 0.8–1.1 s and uses 115 MB before the first retrieval query. We have no access to the Render logs to confirm.
- **Fix:** Deploy the standalone ESG service for the workspace, on an instance that does not sleep.

## 4. High-severity issues

| ID | Issue | Where | Evidence | Impact | Fix |
|---|---|---|---|---|---|
| H-01 | Known vulnerabilities: 15 in the ESG requirements, including denial-of-service in form parsing; 8 more in the combined service (chromadb, orjson) | `inference/requirements-esg.txt`, `inference/requirements.txt` | Observed (pip-audit) | An upload could stall the service | Upgrade FastAPI, Starlette, python-multipart and Pillow together. Add pip-audit to CI |
| H-02 | A shared factor's uncertainty is treated as independent on every line | `inference/esg_rag/accounting.py:218`, `:951` | Reproduced: 12 monthly bills report 2.89%; the correct figure is 10% | Reported uncertainty is far too small | Group by factor, add linearly within a group, then combine groups in quadrature |
| H-03 | The date control was acquired is ignored | `ledger.py:1200` | Reproduced, L3: control from 1 July still counts the January bill | Wrong inventory after an acquisition | Apply ownership by activity date |
| H-04 | One person can reopen a locked period | `ledger.py:1324` | Reproduced, L4 | Breaks the two-person rule at the step that matters most | Make dual control the default |
| H-05 | The energy summary omits on-site renewables and exports, and counts captive generation as purchased | `accounting.py:984`; uncited gas value at `:981` | Reproduced: 100 MWh reported, 140 expected | Wrong GRI 302 / 103 disclosures | Correct the balance and cite the gas value |
| H-06 | The analytics endpoint reports a "DuckDB SIMD" engine, latency and cache hit that do not exist. Its audit hash changes on identical input | `inference/esg_rag/calculation_engine.py`, `router.py:808` | Reproduced, L7 | Fake performance and a meaningless audit seal | Delete the labels; hash only the inputs and results |
| H-07 | A default national-registry URL is assumed, and "hash chain intact" is hard-coded | `backend/national_registry_bridge/registry_client.py:62`, `:235`, `:270` | Read | Suggests a government system we could not find | Remove the default URL. Report "not checked" |
| H-08 | The saved baseline drops its "simulated" label | `inference/carbon_monitoring/baseline.py`, `BaselineAssessment` table | Read | A later reader sees a credit figure without its warning | Store data origin; make it required in the response |
| H-09 | Registry export invents pool splits (72/28), ±15% uncertainty and "VM0047-compliant" | `inference/carbon_monitoring/registry_export.py:63` | Read | Invented evidence in a project document | Fail when data is missing |
| H-10 | An unrecognised AI label becomes the first permitted disease; journal advice is the same for every disease | `inference/main.py:316`, `backend/farmers_ai/views.py` | Read | A farmer may apply the wrong treatment | Return "not identified" and refer to an extension officer |
| H-11 | At least 12 places calculate emissions in the browser with different factors (0.55, 0.62, 0.634, 0.64 kgCO2e/kWh, or spend × 0.065) | See section 6 | Read | Two screens can show two totals for one bill | The server is the only calculator |
| H-12 | The combined service and four dMRV routers trust role and organisation claims in a shared-secret token | `inference/carbon_monitoring/auth.py` | Read | A leaked secret gives any role in any tenant | Use the ESG service's OIDC and membership checks everywhere |
| H-13 | A public satellite route uses server-held credentials with no sign-in or rate limit | `src/app/api/carbon/pixel-inspect/route.js` | Read | Strangers can spend our quota | Require a session, add a limit and cache |
| H-14 | `main` is unprotected and deploys to production | GitHub settings | Observed | One push can change production | Require a pull request and passing CI |
| H-15 | The language choice is lost on every reload | `src/i18n.js:333` | Observed on 32 of 32 routes | Bangla users restart in English on every page load | Persist it and render the correct language on the server |
| H-16 | Form fields without labels, and invisible or low-contrast text | saas-dashboard, farmers-ai, harvestguard, impact, farmer dashboard | Observed (axe) | Blocks screen-reader users; fails WCAG 2.2 AA | Label the fields and use colour tokens |
| H-17 | The demo tenant is too thin to present | `inference/esg_rag/demo.py` | Read: one site, one approved record, no documents, no calculated run | The demo opens on "Not calculated" | A versioned fixture, see [07](07_PM_PRESENTATION_DEMO_BLUEPRINT.md) |

## 5. Medium-severity issues

| ID | Issue | Where | Evidence | Fix |
|---|---|---|---|---|
| M-01 | Several small structural changes never trigger base-year recalculation | `accounting.py:1139` | Reproduced: four changes of 4% | Test the cumulative change |
| M-02 | Combined uncertainty silently drops a scope whose uncertainty is unknown | `accounting.py:1233` | Reproduced | Return "unknown" with the reason |
| M-03 | Scope 3 ignores the equity share | `ledger.py` | Read | Apply inclusion share or require a documented reason |
| M-04 | Base-year trigger accepts a typed-in change from one administrator | `ledger.py:313` | Read | Derive it from recorded events and require approval |
| M-05 | Editing an activity does not re-check period dates or the captive meter | `ledger.py:1035` | Read | Reuse the create-time validation |
| M-06 | No way to retire a factor; no rate limits on 68 ledger routes | `ledger_router.py` | Read | Add both |
| M-07 | Running the dMRV tests overwrites tracked model files | `inference/models/` | Observed | Write to a temporary folder |
| M-08 | Test requirements omit `sentence-transformers`, so two tests fail on a fresh SQLite setup | `requirements-test.txt` | Observed | Add it, or skip with a stated reason |
| M-09 | Biomass model is trained on synthetic data, validated with a random split and described as "IPCC Tier-3" | `inference/carbon_monitoring/estimator.py:634`, `:1073` | Read | Relabel now; spatial validation on field plots in P08 |
| M-10 | Confidence is invented (0.88 minus cloud), and "rapid decline" is raised from one observation | `inference/carbon_monitoring/router.py:159`, `:320`, `:748` | Read | Remove the number; require a time series |
| M-11 | Uncertainty is labelled "split conformal" while its status says it is not | `inference/carbon_monitoring/uncertainty.py` | Read | Correct the label |
| M-12 | "Deforestation-free verified" rests on one mean-NDVI difference | `inference/carbon_monitoring/eudr_tnfd.py` | Read | Rename it to a screening result |
| M-13 | A biochar grid factor of 0.62 has no source | `inference/carbon_monitoring/biochar_engine.py:29` | Read | Require an approved factor |
| M-14 | The JCM connector defaults to a methodology ID we could not find | `backend/national_registry_bridge/jcm_connector.py:20` | Read | Remove the default |
| M-15 | A "Sylvera AAA" rating is hard-coded in demo data | `router.py:913`, `:943` | Read | Remove another company's rating |
| M-16 | React hydration error #418 on four routes | project-onboarding, carbon-registry, marketplace, farmer dashboard | Observed | Render dates and random values after mount |
| M-17 | Layout shift of 0.381 on the SaaS dashboard; mobile LCP of 3.76 s on the workspace | `/platform/saas-dashboard`, `/platform/esg` | Observed (Lighthouse, local) | Reserve space; reduce first-load JavaScript |
| M-18 | Scope 2 and Scope 3 chart colours are almost the same | `src/styles/tokens.css:207`, `:386` | Observed: difference 6.5 in the light theme and 12.6 in dark, against a minimum of 15 | Use the validated palette in [04](04_PREMIUM_UI_DESIGN_DIRECTION.md) |
| M-19 | Compose file sets production mode without an identity provider; uploads are not on a volume | `docker-compose.yml` | Read | Fix in P11, or label it development-only |
| M-20 | Rate limits live in process memory; OIDC tokens are in sessionStorage; the CSP allows inline scripts | several | Read | Shared store; server-side session; nonces |
| M-21 | Real third-party company logos remain in `public/` | `public/` | Observed | Remove unless permission is on file |

Static security scan (bandit): 2 high (MD5 used for non-security hashing), 7 medium and 79 low findings in 45,756 lines. We found no exploitable path in the two high findings.

## 6. Browser-side calculators

The ledger is authoritative. The files below produce competing figures and must be removed, converted to server calls, or labelled as illustrations.

| File | What it does |
|---|---|
| `src/components/marketing/home/sectorProfilesData.js` | Grid factor 0.634 |
| `src/views/platform/esgMetricsCalculator.js` | Grid factor 0.55 |
| `src/features/saas/constants/categoryMatrix.js` | Own category factors |
| `src/features/saas/hooks/useSaaSEmissionsCalculator.js` | Spend × 0.065 |
| `src/lib/esgOfflineHandler.js` | Multiplies every activity, whatever its type, by 0.634, and lets one user approve their own record |
| `src/lib/carbonFallbackEstimator.js` | Biomass estimate; mostly unused |
| `src/lib/copernicusServer.js` | Biomass estimate on the web server |
| `src/lib/marketing/billToCarbon.js` | Marketing illustration |
| `src/views/platform/components/verification-readiness/useVerificationReadinessState.js` | Invents a CBAM benchmark as factor × 0.72 |
| `src/views/platform/components/EsgReportGenerator.jsx` | Own report totals |
| `src/features/saas/components/EsgAnalyticsPanel.jsx` | 1.24 kgCO2e per taka |
| `src/components/farmers-ai/LocalRiskMap.jsx` | Random map offsets |

The offline handler must not be used as the presentation backup in its current form.

## 7. Duplicated, unused and stale material

- **Unreachable source:** 36 files, 5,132 of 68,743 lines. Examples are `Pricing`, `Hero`, `LiveMetrics`, `Roadmap`, `CorporateSaaSPipeline`, `CheckoutModal`, `GisLeafletViewer` and `views/platform/Marketplace.jsx`.
- **Duplicate routes:** `/carbon-registry` and `/platform/carbon-registry`; `/esg` and `/platform/esg`; `/platform/saas`, `/platform/saas-dashboard` and `/demo-showcase`; `/forbidden` and `/unauthorized`.
- **Commented-out code:** 116 blocks marked "commented out for personal reference".
- **README:** describes Vite and Python 3.13, and makes claims such as "premier sovereign" and "certified Article 6" that the code does not support.
- **Strategy:** `docs/competitive/COMPETITOR-GAP-MATRIX.md` targets garment exporters facing CBAM. Garments are not covered. [03](03_COMPETITOR_AND_DIFFERENTIATION.md) sets out the replacement.

## 8. Corrections made during this audit

- We suspected a synthetic factor could reach the audited ledger. It cannot: the API refuses it. The concern was dropped.
- We first assumed all dMRV routes used the weaker token check. Only four routers and the combined service do.
- An early browser run failed 441 of 450 tests because the pinned browser was not installed. Those failures were ours. The valid run is in [11](11_VERIFICATION_EVIDENCE.md).

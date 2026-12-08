# 02 — Commit-by-Commit Branch Reconciliation Matrix

- **Reconciliation Baseline:** `origin/main` @ `0e8a59abe6dbe27f65021d0379e2330be50c9e60`
- **Target Branch:** `upgrade/carbonos-v3-phase-01a`
- **Checkpoint Commit:** `ac1bd7050dd25c14c85468b6959b2f8d4b61ac5e` (`feat(integration): reconcile verified carbon accounting and evidence improvements`)

---

## 1. Branch `origin/integration/unify-main` (4 Commits Ahead of `origin/main`)

| # | Commit SHA | Author | Date | Functionality Introduced | Migration & Security Impact | Conflicts | Decision | Justification |
|---|---|---|---|---|---|---|---|---|
| 1 | `8549ebc` | Afridi Akbar Ifty | 2026-12-07 | Scope 3 ledger (`esg_scope3_record`), dated facility ownership (`esg_facility_ownership`), GHG Protocol Ch. 5 base-year policy (`esg_base_year_policy`), `factors/ipcc2006_loader.py`, CBAM/disclosures updates | Adds Alembic `0012_scope3_and_dated_ownership.py`; preserves dual-control & Decimal determinism | **None** | **INCLUDE** | High-value deterministic carbon accounting upgrades directly requested for Phase 01A. |
| 2 | `7efe55f` | Afridi Akbar Ifty | 2026-12-07 | Institutional dMRV engines (`baseline.py`, `estimator.py`, `eudr_tnfd.py`, `osm_intelligence.py`, `overture_adapter.py`, `spatial_analytics.py`, `job_queue.py`) + rate-limiting & P1 honesty fixes | Adds `inference/carbon_migrations/` (`0001`–`0002`); enforces tenant/chain indexes & validators | **None** | **INCLUDE** | Adds Alembic governance for dMRV tables and institutional P1/P2 tests (`test_p1_p2_institutional.py`). |
| 3 | `5920144` | Afridi Akbar Ifty | 2026-12-07 | JCM epoch-delta/views fixes (`national_registry_bridge`), `src/lib/cityWeather.js`, honest `Careers.jsx`, `HarvestGuardDashboard.jsx`, `CarbonMonitoring.jsx`, JS tests | Hardens JCM export verification gate; removes fake job listings | Auto-merged `src/pages/*` → `src/views/*`; fixed `react-router-dom` → `next/link` in `Careers.jsx` | **INCLUDE (Adapted to Next.js)** | Fixes real Careers honesty defect and JCM accounting delta verification (28/28 Django tests pass). |
| 4 | `7ece727` | Afridi Akbar Ifty | 2026-12-08 | Universal dMRV spine (`spine_*`, `evidence_vault.py`, `biochar_*`, `forestry_*`, `solar_*`), `DataProvenanceBadge.jsx`, `offlineSyncQueue.js`, `Scope3Panel.jsx`, `ComplianceAndBoundariesPanel.jsx`, `RegulatoryExportsSection.jsx` | Adds `esg_migrations/0013_period_restatement_requests.py` + `carbon_migrations/0003`–`0006`; accidentally committed `backend/db.sqlite3-shm` & `backend/db.sqlite3-wal` | 3 directory-rename conflicts (`src/pages/platform/esg/*` → `src/views/platform/esg/*`); Vite `import.meta.env` in `VvbAuditPortalCard.jsx`; missing `DataProvenanceBadge` import in `MRVDashboard.jsx`; 2 SQLite binaries removed | **INCLUDE (Sanitized & Adapted)** | Preserves all contributor dMRV spine, Scope 3 UI, restatement requests & provenance badge work while stripping binary SQLite WAL blobs and fixing Next.js imports. |

---

## 2. Branch `origin/Asif` (36 Commits Ahead of `origin/main` — Audited Commit-by-Commit)

Forensic comparison proved that `origin/Asif` (Nov 2–5, 2026) was previously squash-integrated into `b6cd0a8` / `origin/main` (`carbonos-ghg-scope12-1.3`), whereas `origin/Asif` remained on the older Vite `src/pages/*` tree and older `carbonos-ghg-scope12-1.0.2`. **Blindly merging `origin/Asif` would regress accounting from `1.3` back to `1.0.2` and re-introduce Vite paths.**

| # | Commit SHA | Author | Date | Summary | Status vs `origin/main` | Decision | Justification |
|---|---|---|---|---|---|---|---|
| 1 | `f6f8fe8` | Asif Zman | 2026-11-02 | Responsive nav & ESG layouts | Superseded by Next.js App Router (`bab4ed7`) | **EXCLUDE** | Obsolete Vite `src/pages/` layout already replaced on `main`. |
| 2 | `3ba08e7` | Asif Zman | 2026-11-02 | Summit ESG demo showcase | Already superseded on `main` | **EXCLUDE** | Older Vite demo state. |
| 3 | `655a067` | Asif Zman | 2026-11-02 | Evidence-checked hybrid RAG & eval | Already present on `main` (`hybrid_retriever.py`, `eval.py`) | **EXCLUDE** | Already integrated in `origin/main`. |
| 4 | `ffc5ffc` | Asif Zman | 2026-11-02 | Focus workflows & pilot planning | Superseded on `main` | **EXCLUDE** | Older Vite marketing pages. |
| 5 | `7531f46` | Asif Zman | 2026-11-02 | Enterprise gap audit docs | Already present in `docs/transformation/` on `main` | **EXCLUDE** | Duplicate documentation. |
| 6 | `bc6db2a` | Asif Zman | 2026-11-02 | Theme-safe ESG tokens | Already present in `src/styles/tokens.css` | **EXCLUDE** | Superseded by Phase 2 token system on `main`. |
| 7 | `e1de8a6` | Asif Zman | 2026-11-02 | Connect ESG field help & errors | Already present in `src/views/platform/esg/ui.jsx` | **EXCLUDE** | Already integrated. |
| 8 | `ec62268` | Asif Zman | 2026-11-02 | Responsive tests (390px & FHD) | Superseded by Phase 01A 5-viewport Playwright suite | **EXCLUDE** | Vite-specific E2E selectors. |
| 9 | `4f05dcc` | Asif Zman | 2026-11-02 | Route loading & render failure recovery | Already present (`ErrorBoundary.jsx`, `PageSkeleton.jsx`) | **EXCLUDE** | Already integrated on `main`. |
| 10 | `9c79d42` | Asif Zman | 2026-11-02 | Remove weather key & fabricated fallback (`cityWeather.js`) | Ported via `5920144` (`origin/integration/unify-main`) | **INCLUDED via `5920144`** | `src/lib/cityWeather.js` & `tests/js/cityWeather.test.mjs` now reconciled. |
| 11 | `08d0b69` | Asif Zman | 2026-11-02 | Remove browser Blynk tokens & false live metrics | Blynk token already stripped on `main` (`MRVDashboard.jsx:15`) | **EXCLUDE (Already applied)** | Server-side credential rule already enforced on `main`. |
| 12 | `b31e35e` | Asif Zman | 2026-11-02 | Pin CI browser runners | Superseded by Phase 01A CI hardening | **EXCLUDE** | Replaced by modern Node 22 CI gates. |
| 13 | `566d260` | Asif Zman | 2026-11-02 | Quality contract docs | Older docs on `Asif` | **EXCLUDE** | Superseded by `docs/carbonos-v3/`. |
| 14 | `c7e9e05` | Asif Zman | 2026-11-02 | Correct MRV screen contract | Older docs | **EXCLUDE** | Superseded by `docs/carbonos-v3/`. |
| 15 | `5374377` | Asif Zman | 2026-11-03 | Store browser reports under build output | Already configured in `playwright.config.ts` | **EXCLUDE** | Already applied. |
| 16 | `ac2fdab` | Asif Zman | 2026-11-03 | Static styles without raw HTML APIs | Already applied on `main` | **EXCLUDE** | Already integrated. |
| 17 | `d7ab77b` | Asif Zman | 2026-11-03 | Semantic homepage/nav colors | Already applied (`check_colors.mjs` passes 0 raw hex) | **EXCLUDE** | Already integrated. |
| 18 | `919f1cb` | Asif Zman | 2026-11-03 | Inspect source passages & export records | Already present (`evidenceRecord.js`, `test_esg_source_passages.py`) | **EXCLUDE** | Already integrated on `main`. |
| 19 | `c2d3565` | Asif Zman | 2026-11-03 | Retain answer history in memory | Already present in `EvidenceAssistantPanel.jsx` | **EXCLUDE** | Already integrated. |
| 20 | `e37e4de` | Asif Zman | 2026-11-03 | Restrict RAG queries to selected docs | Already present (`test_esg_document_queries.py`) | **EXCLUDE** | Already integrated. |
| 21 | `8c226b8` | Asif Zman | 2026-11-03 | Compare two authorized documents | Already present (`DocumentComparisonPanel.jsx`) | **EXCLUDE** | Already integrated. |
| 22 | `afde0dd` | Asif Zman | 2026-11-04 | Prevent stale ESG requests | Already present in `src/views/platform/esg/ui.jsx` | **EXCLUDE** | Already integrated. |
| 23 | `0ae1fec` | Asif Zman | 2026-11-04 | Unique list keys on disclosure gaps | Already present in `DisclosuresPanel.jsx` | **EXCLUDE** | Already integrated. |
| 24 | `077203e` | Asif Zman | 2026-11-04 | Filter activity types & ledger pagination | Already present in `ledger_router.py` | **EXCLUDE** | Already integrated. |
| 25 | `70de23b` | Asif Zman | 2026-11-04 | Ledger filters & evidence metadata review | Already present (`ledgerEvidence.js` + `LedgerPanel.jsx`) | **EXCLUDE** | Already integrated. |
| 26 | **`d4545ac`** | Asif Zman | 2026-11-04 | **Authorize linked evidence documents on ledger & metric creation** | `_check_source_document` already on `main`; **missing `min_length=1, max_length=36` Pydantic constraint & `tests/test_esg_evidence_links.py`!** | **SELECTIVE INCLUDE** | Ported `tests/test_esg_evidence_links.py` + `Field(None, min_length=1, max_length=36)` on all 4 `source_document_id` schemas in `ledger_router.py` (all tests PASS). |
| 27 | `8778fd9` | Asif Zman | 2026-11-04 | Block explicit location factors from other regions | Already present in `accounting.py` (`SELECTED_FACTOR_OTHER_REGION`) | **EXCLUDE (Already applied)** | Verified present and covered by passing `test_esg_accounting.py`. |
| 28 | `0962c6c` | Asif Zman | 2026-11-04 | Reject explicitly invalid market factor selections | Superseded by stronger `accounting.py` `1.3` market hierarchy (`MARKET_HIERARCHY_VIOLATION`) | **EXCLUDE (Superseded)** | Verified covered by passing `test_esg_market_based.py`. |
| 29 | `2f72427` | Asif Zman | 2026-11-04 | Preserve facility completeness & version report units | Superseded by `main` `carbonos.esg.report/2` + Scope 3 `8549ebc` | **EXCLUDE (Superseded)** | Preserving `main` + `8549ebc` newer schema avoids regression. |
| 30 | `bd3699b` | Asif Zman | 2026-11-04 | Replace unsupported technology claims | Targets Vite `src/pages/Technology.jsx` with `CompanyPage` component absent from `main` | **DEFER TO PHASE 01B** | Phase 01B handles full UI truthfulness/copy rewrite consistently across Next.js. |
| 31 | `023da8f` | Asif Zman | 2026-11-04 | Publish real framework references | Targets Vite `CompanyPage` layout | **DEFER TO PHASE 01B** | Deferred to Phase 01B truthfulness & content alignment. |
| 32 | `b2c8965` | Asif Zman | 2026-11-04 | Separate tenant evidence from random IDs | Covered by `test_esg_corpus_honesty.py` & `test_tenant_isolation.py` on `main` | **EXCLUDE** | Existing tests already cover tenant corpus separation. |
| 33 | `f895cdd` | Asif Zman | 2026-11-04 | Honest API docs | Targets Vite `CompanyPage` layout & `react-router-dom` | **DEFER TO PHASE 01B** | Scheduled in Phase 01B/02 OpenAPI-backed docs. |
| 34 | `c19e8eb` | Asif Zman | 2026-11-04 | Honest Careers state | Ported via `5920144` (`Careers.jsx` fixed to `next/link`) | **INCLUDED via `5920144`** | Dead `Apply` buttons removed cleanly. |
| 35 | `d1b9f55` | Asif Zman | 2026-11-05 | Resolve design contract color findings | Superseded by `main` (`check_colors.mjs` & `check_contrast.mjs` pass) | **EXCLUDE** | Older Vite color patch. |
| 36 | **`375ecf2`** | Asif Zman | 2026-11-05 | **Keep demo signed out until explicitly restarted** | `DEMO_SIGNED_OUT_KEY` already in `src/lib/esgAuth.js`; **regression test `tests/js/esgAuth.test.mjs` missing!** | **SELECTIVE INCLUDE** | Ported & adapted `tests/js/esgAuth.test.mjs` to `main`'s `safeStorage` + explicit backend contract (5/5 tests PASS). |

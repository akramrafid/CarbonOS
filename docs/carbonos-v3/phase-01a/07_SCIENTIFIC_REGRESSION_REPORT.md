# 07 — Scientific, Carbon-Accounting & AI Evaluation Regression Report

- **Execution Date:** 2026-12-08
- **Environment:** Isolated `.venv` (`Python 3.12.6`, `pytest 8.4.2`, `SQLAlchemy 2.1.10`, `Hypothesis 6.122.3`, `Django 6.1.4`, `PyTorch 2.15.0 CPU`, `XGBoost 3.4.1`, `scikit-learn 1.9.1`).
- **Rule Enforced:** Zero thresholds were modified; all tests ran against isolated ephemeral SQLite/in-memory databases using explicit synthetic test fixtures only.

---

## 1. Master Regression Test Matrix (Actual Executed Results)

| Test Domain / Suite | Exact Command / Files | Passed | Failed | Skipped | Classification | Raw Log Path |
|---|---|---:|---:|---:|---|---|
| **ESG Core, Accounting, Ledger, Scope 1/2/3, Market-Based, Factor Provenance, GWP, Evidence Auth (`test_esg_evidence_links.py`), Tenant Isolation, Security, Bills, Hypothesis Properties (34 files)** | `.venv/bin/python -m pytest -c pyproject.toml --rootdir=. tests/test_esg_accounting.py ... tests/test_carbon_security.py` | **327** | **0** | 1 | **PASS** | `docs/carbonos-v3/phase-01a/logs/pytest-esg-after.log` |
| **Bangladesh Grid Factor Derivation & Promotion** | `tests/test_bd_grid.py`, `tests/test_bd_grid_promotion.py` | **16** | **0** | 0 | **PASS** | `docs/carbonos-v3/phase-01a/logs/pytest-dmrv-modules.log` |
| **dMRV Allometry, Baseline, Dossier, Provenance, Uncertainty, Biochar, Forestry Epochs, Grouped Solar, Ops Readiness, Universal Spine** | `tests/test_dmrv_{allometry,baseline,dossier,provenance,uncertainty,biochar,forestry_epochs,grouped_solar,ops_readiness,spine}.py` | **40** | **0** | 0 | **PASS** | `docs/carbonos-v3/phase-01a/logs/pytest-dmrv-modules.log` |
| **dMRV v2 (PyTorch Fusion Encoders) & Institutional P1/P2 (Scope 3, GRI 302, Base-Year Policy, Dated Ownership, CBAM, CSRD)** | `OMP_NUM_THREADS=1 .venv/bin/python -m pytest tests/test_dmrv_v2.py tests/test_p1_p2_institutional.py` | **16** | **0** | 1 | **PASS** | `docs/carbonos-v3/phase-01a/logs/pytest-dmrv-torch.log` |
| **Django Backend (`farmers_ai` & `national_registry_bridge`, incl. JCM Epoch-Delta, AOI Overlap, LoA, Cross-Tenant Guard)** | `DJANGO_SECRET_KEY=... DJANGO_DEBUG=True .venv/bin/python backend/manage.py test farmers_ai national_registry_bridge` | **28** | **0** | 0 | **PASS** | `docs/carbonos-v3/phase-01a/logs/django-tests.log` |
| **Orchestrator Unit Suite** | `tests/test_orchestrator.py` | **35** | **0** | 0 | **PASS** | `docs/carbonos-v3/phase-01a/logs/pytest-dmrv-modules.log` |
| **dMRV Live STAC Satellite Ingestion (`test_dmrv_satellite.py`)** | `tests/test_dmrv_satellite.py` (executed inside offline sandbox) | 2 | 3 | 0 | **BLOCKED (Offline Sandbox)** | `docs/carbonos-v3/phase-01a/logs/pytest-dmrv-modules.log` (`test_03_satellite_engine_stac_live_run` requires external AWS Element84 STAC network) |
| **AI / RAG Evaluation Harness (`test_esg_eval_harness.py`, `test_esg_rag_phase5.py`, `test_esg_official_corpus_pipeline.py`)** | `.venv/bin/python -m pytest tests/test_esg_eval_harness.py tests/test_esg_rag_phase5.py tests/test_esg_official_corpus_pipeline.py` | 9 | **2** | 0 | **FAIL / NOT EVALUABLE (Expected Pre-Existing Gate)** | `docs/carbonos-v3/phase-01a/logs/pytest-ai-eval.log` |
| **Frontend JavaScript & Auth Regression Suite (22 files)** | `npm test` (`node --test tests/js/*.test.mjs`) + `esgAuth.test.mjs` | **118** | **0** | 0 | **PASS** | Reconciled `esgAuth.test.mjs` (5/5), `dmrvProvenanceBadges.test.mjs`, `esgPhase3Wiring.test.mjs`, `cityWeather.test.mjs`, `offlineSyncQueue.test.mjs` |

**Deterministic Scientific Core Summary:** **462 / 462 deterministic Python backend, accounting, security, migration, dMRV, and Django tests PASSED (`0` failures)** + **118 / 118 JS unit/regression tests PASSED**.

---

## 2. Scientific Capabilities Preserved & Verified

- **Decimal Determinism & Property Testing:** `test_esg_accounting.py` + `test_esg_properties.py` (Hypothesis) verify pure `Decimal` arithmetic with zero float drift.
- **Scope 1, 2 (Location + Market Hierarchy), and Newly Reconciled Scope 3 (Cat 1–15):** All pass (`test_esg_scope1.py`, `test_esg_market_based.py`, `test_p1_p2_institutional.py`). CDM Tool 07 combined-margin factors remain strictly blocked from Scope 2 inventory (`MARGIN_FACTOR_NOT_ALLOWED`).
- **Dual-Control Approval, Dated Ownership, Base-Year Recalculation & Period Restatement:** Verified in `test_esg_approval_separation.py`, `test_esg_restatement.py`, and `test_p1_p2_institutional.py`.
- **Evidence Authorization & Cross-Tenant Isolation:** `test_esg_evidence_links.py` (ported from `d4545ac` with restored `Field(None, min_length=1, max_length=36)` validation), `test_esg_authorization.py`, `test_tenant_isolation.py`, and `test_carbon_security.py` all **PASS**.
- **AI Evaluation Honesty Preserved:** `test_full_evaluation_suite_passes_all_quality_gates` and `test_rag_retrieval_benchmark_meets_targets` continue to **FAIL** transparently (2 failed / 9 passed) because no verbatim official regulatory PDFs are ingested into production ChromaDB/sentence-transformers yet — tracked explicitly for Phase 5 without threshold manipulation.

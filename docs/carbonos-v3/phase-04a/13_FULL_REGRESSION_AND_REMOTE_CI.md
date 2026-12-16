# 13 — Full Regression and Exact-SHA Remote CI Report (Gate I)

## 1. Exact Commit & Branch Lineage

- **Branch:** `upgrade/carbonos-v3-phase-04a` (branched from `origin/main` `81085e8549b168357c52839517806d9756cca0f0`; `main` untouched)
- **Focused Conventional Commits (Code + Tests + CI):**
  1. `a3a0177` — `feat(ml): add typed document extraction contracts, adapters and RAG eval contract`
  2. `5fda330` — `test(ml): add deterministic EN/BN document extraction benchmark and eval harness`
  3. `7f6fb3c` — `feat(evidence): surface lazy-loaded review-only extraction suggestions`
  4. `5e93346` — `fix(security): enforce Origin allow-list on demo session and wire Phase 04A CI` (exposed top-level `cv2` import gap on lightweight `requirements-esg.txt` CI runner)
  5. `f85eace9e412e6afa2240e9f544c9922c5b84536` — `fix(ml): lazy-load optional OCR check so lightweight ESG runtime starts without cv2` (**Exact Final Code SHA**)
- **Final Documentation-Only Commit:** Follows `f85eace9e412e6afa2240e9f544c9922c5b84536` and modifies **exclusively `docs/carbonos-v3/phase-04a/**`** (zero runtime, test, or workflow changes; `phase03-qa` safely skipped via `paths-ignore: ["docs/**"]` while `frontend-quality` and `esg-ci` re-verify the final docs HEAD).

---

## 2. Exact-SHA Remote CI Workflows on Final Code SHA `f85eace9e412e6afa2240e9f544c9922c5b84536`

| Workflow | Run ID & URL | Jobs & IDs | Status / Conclusion |
| --- | --- | --- | --- |
| **`frontend-quality`** | [`49793306874`](https://github.com/akramrafid/CarbonOS/actions/runs/49793306874) | `static-and-build` (`153406193746`) | **`completed / success`** |
| **`esg-ci`** | [`49793306443`](https://github.com/akramrafid/CarbonOS/actions/runs/49793306443) | `backend` (`153406191921`), `mutation` (`153406191732`), `django-backend` (`153406191637`), `frontend` (`153406191110`) | **`completed / success`** |
| **`phase03-qa`** | [`49793306561`](https://github.com/akramrafid/CarbonOS/actions/runs/49793306561) | `qa` (`153406370232`) | **`completed / success`** |

---

## 3. Non-Overlapping Suite Results & Skip Inventory (Never Summed Across Overlapping Suites)

| Suite / Gate | Environment | Passed | Skipped | Failed | Exact Evidence / Skip Justification |
| --- | --- | --- | --- | --- | --- |
| **Environment, Deps, Lint, Typecheck, Design Contract, Color & Contrast** | Local + CI `49793306874` / `49793306443` | ALL PASS | `0` | `0` | `0` high/critical npm vulns, `0` ESLint errors, `0` TS errors, `0` raw hex literals, `74/74` contrast pairs `>= 4.5:1`, `frontend-check --area all` `[OK]` |
| **JavaScript Unit & Regression Suite (`npm test`)** | Local + CI `49793306874` / `49793306443` | **`221`** | `0` | `0` | Up from `217` baseline (+4 new tests in `tests/js/evidenceSuggestions.test.mjs`) |
| **Next.js Production Build** | Local + CI `49793306874` / `49793306443` | **`47/47` static pages** | `0` | `0` | Clean Turbopack build |
| **Orchestrator Unit Tests (`tests.test_orchestrator`)** | Local + CI `153406191921` | **`35`** | `0` | `0` | `0.289 s` in CI |
| **ESG Suite — SQLite (`test_esg*.py`)** | CI `153406191921` | **`395`** (`399` ran) | `4` | `0` | Up from `382` (+17 new Phase 04A tests); `4` pre-existing skips (2 PG-only constraint tests + 2 real-sample tests awaiting owner bills) |
| **ESG Suite — PostgreSQL 16 + Alembic Migrations (`test_esg*.py`)** | CI `153406191921` | **`397`** (`399` ran) | `2` | `0` | `2` pre-existing skips (`test_esg_real_samples.py` awaiting consented real bills); Alembic `command.check` PASS |
| **Live Tesseract `ben+eng` OCR Smoke (`ESG_REQUIRE_OCR=1`)** | CI `153406191921` | **PASS** | `0` | `0` | Fails instead of skipping when Tesseract missing; executed with `tesseract-ocr` + `tesseract-ocr-ben` |
| **Document Intelligence Offline Benchmark Smoke (`--split val --ocr-smoke`)** | CI `153406191921` | **PASS** | `0` | `0` | Deterministic manifest `17e55b039296`, `baseline F1=0.7967` vs `candidate_b F1=1.0000`, `dF1=+0.2033 [+0.1221, +0.3049]` |
| **Bangladesh Grid Factor Derivation & Promotion (`test_bd_grid*.py`)** | Local + CI `153406191921` | **`16`** | `0` | `0` | Unchanged synthetic + dual-approval promotion guards |
| **dMRV & Geospatial Suite (`test_dmrv*.py`)** | Local + CI `153406191921` | **`68`** (`71` ran) | `3` | `0` | `3` pre-existing skips (live GEE / external satellite credential tests) |
| **7 Mandatory Scientific & Security Modules** | CI `153406191921` | **`37`** | `0` | `0` | `test_tenant_isolation` (4), `test_carbon_security` (12), `test_scientific_integrity` (3), `test_provenance_contract` (4), `test_phase01b_security_rbac` (5), `test_p1_p2_institutional` (5), `test_db_ownership_enforcement` (4) |
| **Accounting Mutation Testing (`mutmut` on `accounting.py`)** | CI `153406191732` | **`81.93%`** (`1938` killed + `3` timeout / `2369` total; `428` survived) | `0` | `0` | Threshold `>= 80%` strictly preserved |
| **Django Backend (`farmers_ai` + `national_registry_bridge`)** | CI `153406191637` | **`28`** | `0` | `0` | `4.188 s` in CI |
| **Primary Chromium E2E (4 Viewports)** | CI `153406191110` | **`434`** | **`13`** | `0` | Up from `431` (+3 viewport executions of `phase04a-evidence-suggestions.spec.ts`); **0 new skips** (same `13` pre-existing viewport/mode skips from Phase 03-R) |
| **Cross-Browser E2E (`desktop-firefox`, `desktop-webkit`, `mobile-webkit`)** | CI `153406370232` | **`39`** | **`3`** | `0` | Same `3` pre-existing Playwright cross-browser skips from Phase 03-R (`0` unexpected, `0` flaky) |
| **Automated `axe-core` Accessibility Audits (EN + BN, Dark + Light)** | CI `153406370232` | **`36`** (`26` EN + `10` BN) | `0` | `0` | **`0` critical/serious violations** |
| **Lighthouse Lab Audits (6 Routes × 2 Profiles × 3 Runs)** | CI `153406370232` | **`36`** | `0` | `0` | **`0` errored runs**; all desktop `>= 97`, public/core mobile `>= 94`, ESG mobile `87` (`LCP 3.93 s`, `CLS 0`) |

> **Reminder:** Green CI proves software engineering reliability, security boundaries, and deterministic regression safety. It does **NOT** establish real-world document extraction accuracy or production official-corpus RAG accuracy (both remain explicitly `NOT_EVALUABLE`).

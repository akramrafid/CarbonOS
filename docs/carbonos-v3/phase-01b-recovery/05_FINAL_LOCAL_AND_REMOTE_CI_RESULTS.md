# 05 — Final Local & Remote CI Regression Results

All suites below were executed cleanly without overlapping counts, weakened assertions, hidden skips, or lowered thresholds.

---

## 1. Local Non-Overlapping Regression Matrix (Post-Recovery)

| Suite | Command / Runner | Status | Passed | Failed | Skipped | Artifact / Notes |
|---|---|:---:|---:|---:|---:|---|
| **Core Python ESG, Security, Science, Provenance, DB Ownership & Orchestrator (`tests/` SQLite)** | `.venv/bin/python -m pytest -c pyproject.toml --rootdir=. tests/ --ignore=tests/test_esg_eval_harness.py --ignore=tests/test_dmrv_v2.py --ignore=tests/test_p1_p2_institutional.py --ignore=tests/test_esg_properties.py -q` | **PASS** | **462** | 0 | 8 | `logs/pytest-core-sqlite.log` (run prior to `test_esg_accounting_extended.py`; +13 extended accounting unit tests passed in `0.002s` -> **475** total core SQLite tests) |
| **Extended Accounting Unit Tests (`test_esg_accounting_extended.py`)** | `.venv/bin/python -m unittest tests.test_esg_accounting_extended -v` | **PASS** | **13** | 0 | 0 | `0.002s`; closes all `511` `no_tests` mutants |
| **Hypothesis Property Suite (`ci` strict profile)** | `.venv/bin/python -m pytest -c pyproject.toml --rootdir=. tests/test_esg_properties.py -v` | **PASS** | **19** | 0 | 0 | Strict default `ci` profile (`100` examples, full health checks) |
| **Isolated PostgreSQL `16.14` ESG + Alembic `0001`→`0014` Suite** | `ESG_TEST_DATABASE_URL=postgresql+psycopg2://esg@127.0.0.1:55432/esg_test .venv/bin/python -m unittest discover -s tests -p "test_esg*.py" -v` | **PASS (local eval-harness caveat)** | **353** | 2* | 2 | `logs/postgres-esg-suite.log` (`0` CheckViolation errors; *only the 2 `test_esg_eval_harness` tests require `sentence-transformers`, which passed in remote CI `368/368`) |
| **PostgreSQL `16.14` Incremental `0013`→`0014` & `alembic.command.check`** | Disposable `esg_inc_test` + `esg_test` databases | **PASS** | **17/17 + check** | 0 | 0 | `No new upgrade operations detected.` |
| **PyTorch dMRV v2 & Institutional Suite** | `OMP_NUM_THREADS=1 .venv/bin/python -m pytest tests/test_dmrv_v2.py tests/test_p1_p2_institutional.py -v` | **PASS** | **16** | 0 | 1 | `logs/pytorch-dmrv.log` |
| **Orchestrator + BD Grid Derivation + dMRV Discovery** | `unittest` (`test_orchestrator`, `test_bd_grid*`, `test_dmrv*` with `OMP_NUM_THREADS=1`) | **PASS** | **All** | 0 | 0 | `logs/orchestrator-grid-dmrv.log` |
| **Django System Check (`farmers_ai.E001`) & Unit Tests** | `backend/manage.py check && backend/manage.py test farmers_ai national_registry_bridge --verbosity=2` | **PASS** | **28** | 0 | 0 | `logs/django-tests.log` (`0` issues) |
| **Targeted Security, RBAC, DB Ownership, Provenance, Science & Copilot Suite** | `pytest` across 8 security/governance test modules | **PASS** | **44** | 0 | 0 | `logs/security-provenance-regression.log` (subset of core) |
| **Frontend Static, Env, Audit, ESLint, TS, Colors, WCAG Contrast & JS Unit Suite** | `env:check`, `audit:deps`, `lint`, `typecheck`, `check:colors`, `check:contrast`, `npm test` | **PASS** | **7/7 gates + 124 JS tests** | 0 | 0 | `logs/frontend-static-and-unit.log` (`0` high/critical vulns, `0` lint/TS errors, `74/74` contrast pairs) |
| **Orchestrator Frontend Design Contract** | `python3 -m orchestrator.cli frontend-check --area all` | **PASS** | **100% `[OK]`** | 0 | 0 | `logs/frontend-check.log` |
| **Next.js Production Build** | `npm run build` | **PASS** | **43/43 routes** | 0 | 0 | `logs/next-build.log` |
| **Local Standalone Backend Recovery (`esg_app:app` + PostgreSQL 16.14)** | Live HTTP probe (`/healthz`, `/readyz`, `401`, `/api/esg/demo/session`, `/api/esg/me`, `/api/esg/organizations`) | **PASS** | **6/6 probes** | 0 | 0 | `logs/local-backend-recovery.log` |
| **Playwright Production Smoke + `@axe-core/playwright` (`next start`)** | `phase01a-smoke.spec.ts` (`desktop-chromium`) | **PASS** | **3/3 specs** | 0 | 0 | `logs/axe-baseline.json`, `logs/playwright-smoke-baseline.json` (`0` critical, `7/8` routes `0` violations, `/platform/mrv-dashboard` `12` nodes, `/carbon-monitoring` `0` console errors) |
| **Lighthouse Desktop & Mobile 4G Non-Regression (`next start`)** | `node scripts/run_lighthouse_baseline.mjs` | **PASS** | **8 audits** | 0 | 0 | `logs/lighthouse-baseline.json` (Desktop `/` Perf `97` / LCP `930 ms`; Mobile 4G `/` Perf `80` / LCP `4,859 ms` vs `6,887 ms` Phase 01B baseline) |
| **Full Official Primary Regulatory Corpus Retrieval** | `inference/esg_rag/corpus/official/` (`2` IPCC 2006 PDFs only) | **NOT EVALUABLE** | — | — | — | Requires operator-licensed DoE / GHG Protocol PDFs |
| **Hosted Production Render Backend Recovery** | `https://carbonos-inference.onrender.com` | **BLOCKED** | — | — | — | `PRODUCTION RECOVERY BLOCKED — OWNER AUTHORIZATION REQUIRED` |

---

## 2. Remote GitHub Actions CI Progression & Verified Green Runs

### Baseline (Phase 01B HEAD `896a3770a7655124d74c017f566d1ddae56ae3df`)

- `frontend-quality` Run `48002156114`: `success`
- `esg-ci` Run `48002155939`: `failure` (`django-backend` `success`; `backend` `failure` on Postgres `ck_esg_bill_value_status`; `frontend` `failure` on 13 E2E items; `mutation` `failure` on Hypothesis `differing_executors`)

### Intermediate Code Verification (HEAD `df9ebb6c68c24fa4ae0ce1962feb32bf9f554f47`)

- `frontend-quality` Run `48067103355`: `success`
- `esg-ci` Run `48067103267`: `failure` (`django-backend` `success`, `backend` `success`, `frontend` `success` 345/345, `mutation` `mutmut run` succeeded and exposed `60.83%` score due to `511` `no_tests` mutants)

### Code-Complete All-Green Verification (HEAD `abb1bf56f1e8b990a954812b8350384997645df8`)

| Workflow | Run ID & URL | Job & Job ID | Conclusion | Exact Verified Metric |
|---|---|---|:---:|---|
| **`frontend-quality`** | [`48071312629`](https://github.com/akramrafid/CarbonOS/actions/runs/48071312629) | `static-and-build` (`147494591533`) | **SUCCESS** | All 14 gates (`frontend-check`, audit, lint, typecheck, contrast, `124` JS tests, `next build`, production smoke & axe) green |
| **`esg-ci`** | [`48071312514`](https://github.com/akramrafid/CarbonOS/actions/runs/48071312514) | `django-backend` (`147494591374`) | **SUCCESS** | `28/28` Django tests + `farmers_ai.E001` ownership check green |
| **`esg-ci`** | [`48071312514`](https://github.com/akramrafid/CarbonOS/actions/runs/48071312514) | `backend` (`147494591253`) | **SUCCESS** | Orchestrator, SQLite ESG (incl. `sentence-transformers` eval harness), OCR `ben+eng`, Grid derivation, dMRV, **PostgreSQL + Alembic `0014` (`368` tests OK, `2` skipped)**, **`Migrations match models (ESG & Carbon)`** green |
| **`esg-ci`** | [`48071312514`](https://github.com/akramrafid/CarbonOS/actions/runs/48071312514) | `frontend` (`147494590674`) | **SUCCESS** | **`345/345` Playwright E2E tests passed (`0` failed, `0` flaky, `0` skipped)** across `desktop`, `tablet`, `mobile` |
| **`esg-ci`** | [`48071312514`](https://github.com/akramrafid/CarbonOS/actions/runs/48071312514) | `mutation` (`147494591380`) | **SUCCESS** | **`2,369` total, `1,938` killed, `3` timeout, `428` survived, `0` `no_tests`, `81.93%` (`>= 80%`)** |

*(Final documentation-commit remote CI run IDs on the pushed final SHA are verified immediately after pushing this documentation commit and reported in the Final Delivery Report.)*

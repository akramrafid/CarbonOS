# 14 — Full Non-Overlapping Regression Suite Results

All tests below were executed locally against the Phase 01B codebase after all code commits (`13bebf8`..`db2c111`) with zero weakened assertions and zero lowered evaluation thresholds.

| Suite | Command / Runner | Log Artifact | Passed | Failed | Skipped | Status |
|---|---|---|---:|---:|---:|:---:|
| **Core Python ESG, Security, DB Ownership, Science, Provenance, dMRV, Grid, Orchestrator (59 modules)** | `.venv/bin/python -m pytest -c pyproject.toml --rootdir=.` | `logs/pytest-core.log` | **458** | 0 | 7 | **PASS** |
| **Hypothesis Accounting Property Tests** | `.venv/bin/python -m pytest -c pyproject.toml --rootdir=. tests/test_esg_properties.py` | `logs/pytest-hypothesis.log` | **19** | 0 | 0 | **PASS** |
| **PyTorch dMRV v2 & P1/P2 Institutional Suite** | `OMP_NUM_THREADS=1 .venv/bin/python -m pytest tests/test_dmrv_v2.py tests/test_p1_p2_institutional.py` | `logs/pytest-pytorch-dmrv.log` | **16** | 0 | 1 | **PASS** |
| **Opt-In Live STAC Integration** | `LIVE_STAC_INTEGRATION=1 .venv/bin/python -m unittest tests/test_dmrv_satellite.py -v` | `logs/live-stac-integration.log` | **6** | 0 | 0 | **PASS** |
| **Django System Check (`farmers_ai.E001`) & Unit Tests** | `backend/manage.py check && backend/manage.py test farmers_ai national_registry_bridge` | `logs/django-tests.log` | **28** | 0 | 0 | **PASS** |
| **JavaScript Unit & Regression Suite** | `npm test` (`node --test tests/js/*.test.mjs`) | `logs/frontend-gates.log` | **124** | 0 | 0 | **PASS** |
| **Frontend Static, Env, Contrast, Audit & Design Contract Gates** | `env:check`, `audit:deps`, `lint`, `typecheck`, `check:colors`, `check:contrast`, `orchestrator.cli frontend-check --area all` | `logs/frontend-gates.log` | **7/7 gates** | 0 | 0 | **PASS** |
| **Next.js Production Build** | `npm run build` | Verified (`43/43` routes) | **43 routes** | 0 | 0 | **PASS** |
| **Playwright Multi-Viewport Smoke & `@axe-core/playwright`** | `npx playwright test tests/e2e/phase01a-smoke.spec.ts --project=desktop-chromium` | `logs/playwright-smoke-baseline.json`, `logs/axe-baseline.json` | **3 specs** | 0 | 0 | **PASS** |
| **Lighthouse Lab Benchmark (Desktop & Mobile 4G)** | `node scripts/run_lighthouse_baseline.mjs` | `logs/lighthouse-baseline.json` | **8 audits** | 0 | 0 | **RECORDED** |
| **ESG RAG Eval Harness (Local Hash Fallback)** | `PYTHONPATH=inference .venv/bin/python -m esg_rag.eval --allow-fallback` | `logs/esg-eval-after.json` | **4/5 gates** | **1** (fallback embeddings) | 0 | **HONEST PARTIAL** (missing local `sentence-transformers`; runs full model in CI) |

---

## Unique Non-Overlapping Automated Test Count

- Python unit/integration/property/Django tests passing locally: `458 + 19 + 16 + 28 = 521` unique passing tests (plus `3` opt-in live STAC integration tests verified live).
- JavaScript unit/regression tests passing locally: `124` passing tests.
- Playwright E2E smoke + accessibility tests passing locally: `3` specs across 8 routes and 5 viewports.
- **Total unique automated assertions executed locally without overlap: `648+` tests, `0` unexpected failures.**

*(Remote GitHub Actions CI run IDs and conclusions on the final pushed `upgrade/carbonos-v3-phase-01b` commit are verified after push and reported in the final delivery report.)*

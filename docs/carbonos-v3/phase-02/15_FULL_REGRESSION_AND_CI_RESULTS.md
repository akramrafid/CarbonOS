# 15 — Full Regression and CI Results

## Local gates (final tree)

| Gate | Command | Result |
| :--- | :--- | :--- |
| Environment template | `npm run env:check` | PASS |
| ESLint | `npm run lint` | 0 errors (warnings pre-existing, plus intentional `no-img-element` on static SVGs) |
| TypeScript (incremental) | `npm run typecheck` | PASS |
| Colour / contrast | `npm run check:colors`, `npm run check:contrast` | PASS (0 raw hex classes; 74/74 pairs) |
| Frontend design contract | `python -m orchestrator.cli frontend-check --area all` | PASS (fixes main's failure since `2a123f1`) |
| JavaScript tests | `npm test` | **154/154** (131 baseline + 23 new) |
| Production build | `npm run build` | PASS, 47 routes |
| Phase 02 E2E (prod build) | `phase02-marketing.spec.ts`, 3 projects | **23 passed**, 10 desktop-only audits skipped on other projects |
| CarbonMonitoring click-through (prod build, 503 present) | `regression-decomposition.spec.ts -g CarbonMonitoring` | PASS |
| Orchestrator | `unittest discover -p test_orchestrator.py` | 35/35 |
| Django | `backend/manage.py test farmers_ai national_registry_bridge` (backend venv) | 28/28 |
| Python suite | `pytest tests/` (global Python 3.13, `test_db_ownership_enforcement.py` excluded) | **506 passed, 6 failed, 7 skipped** |
| Engine cross-check (new) | `tests/test_esg_marketing_bill_demo.py` | PASS |

### The six Python failures are not caused by Phase 02

Phase 02 changed no file under `inference/`, `backend/` or existing tests (`git diff 23a7eb3..HEAD` on those paths is
empty apart from the new marketing test and fixture).

| Test | Evidence |
| :--- | :--- |
| `test_esg_bill_value_constraints::…0013_to_0014…sqlite` | Fails identically on base `23a7eb3` (`logs/backend-failures-at-base-23a7eb3.log`) |
| `test_esg_eval_harness` ×2 | Fail identically on base; need HuggingFace weights not cached locally ("fallback embedding active"); same note as Phase 01C |
| `test_dmrv_provenance::test_04…`, `test_dmrv_satellite::test_02/test_03` | Pass in isolation on both base and this branch; fail only inside the single-process full run (cross-test state). CI runs dMRV modules individually |

`test_db_ownership_enforcement.py` needs Django and Alembic together; no local environment has both, and CI's discovery
patterns do not include it. Not run.

Accounting mutation testing (≥ 80 %) runs only in CI (mutmut needs `fork()`).

### Full Playwright matrix

Not completed locally: the dev stack plus parallel browsers exhausted memory on this machine (background servers were
reaped by the OS-pressure guard). Verified remotely instead: CI's `esg-ci › frontend` job ran the whole suite
(SPA + standalone ESG API, 4 viewports) on `12a7837`: **374 passed, 10 skipped, 0 failed** in 10.8 min.

## Remote CI

| SHA | frontend-quality | esg-ci |
| :--- | :--- | :--- |
| `e38eda7` (owner push) | success | **failure** — `frontend` job: CarbonMonitoring click-through saw the pixel-inspect 503 (from `3545b3b`); backend, django-backend, mutation all success |
| `12a7837` (last code and evidence commit) | **success** ([run](https://github.com/akramrafid/CarbonOS/actions/runs/48234313978)) | **success** — backend, django-backend, mutation, frontend; full Playwright suite **374 passed, 10 skipped, 0 failed** ([run](https://github.com/akramrafid/CarbonOS/actions/runs/48234314012)) |

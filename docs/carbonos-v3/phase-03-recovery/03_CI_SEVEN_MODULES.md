# 03 — Seven security and scientific modules now required in CI (Phase 03-R, item D)

**Status: CLOSED with remote evidence** (commit `603db04`, esg-ci `backend` job).

## Why they never ran

esg-ci's backend job discovers `test_esg*.py`, `test_dmrv*.py`, `test_bd_grid*.py`, `test_esg_ocr_smoke.py` and
`tests.test_orchestrator`. Listing `tests/test_*.py` against those patterns leaves exactly these seven modules, plus
`test_orchestrator`, which already runs by name:

| Module | Tests | What it asserts |
| :--- | ---: | :--- |
| `tests/test_tenant_isolation.py` | 4 | Retrieval never returns another tenant's documents; corpus scoping |
| `tests/test_carbon_security.py` | 12 | Carbon API auth, organisation scoping, rate limiter |
| `tests/test_scientific_integrity.py` | 3 | Carbon router and dynamic-baseline integrity checks |
| `tests/test_provenance_contract.py` | 4 | Provenance records built from actual sources |
| `tests/test_phase01b_security_rbac.py` | 5 | RBAC and evidence-document access |
| `tests/test_p1_p2_institutional.py` | 5 | Institutional P1/P2 rules across ESG and carbon stores |
| `tests/test_db_ownership_enforcement.py` | 4 | FastAPI-owned legacy tables; the Django migration guard |
| **Total** | **37** | Unique: none matches an existing pattern, so there is no overlap |

The reason was **selection** (naming), not dependencies. One module also needs **Django** importable alongside the ESG
stack, because the migration guard imports `django.core.checks`. That is why it failed to load in earlier local runs.

## Change (`.github/workflows/esg-ci.yml`)

- **Required step:** a new step in the `backend` job runs each module by name with
  `python -m unittest discover -s tests -p "<module>.py" -v`.
- **Fails on missing modules:** a renamed or empty module fails the step, because unittest exits 5 when no tests ran.
- **Isolated database:** a throwaway SQLite database (`DATABASE_URL=sqlite:///$RUNNER_TEMP/regression.sqlite3`). The
  modules' own fixtures create their temporary stores.
- **Pinned Django:** `Django>=6.1,<6.2`, the series the `django-backend` job resolves (6.1.4).
- **Nothing suppressed:** no `continue-on-error`, no skip rules. Credentialed live-EO tests are not part of this step.

## Collection before and after

- **Before:** backend unittest collection = orchestrator + `test_esg*` (370, run on SQLite and PostgreSQL) +
  `test_esg_ocr_smoke` + `test_bd_grid*` + `test_dmrv*` (71).
- **After:** the same, plus the 37 tests above as a separate step. Nothing else changed: the strict Hypothesis
  profile, mutation ≥ 80 %, migration checks and exact-SHA runs are untouched.

## Evidence

- **Local:** all seven pass. `test_db_ownership_enforcement` ran in a throwaway virtual environment with Django 6.1.4
  and passed 4/4.
- **Remote:** esg-ci run `49220741935` on `603db04`, `backend` job **success**. The step log shows "Successfully
  installed Django-6.1.4", then 4, 12, 3, 4, 5, 5 and 4 tests, each `OK` (37/37). Results for the final commit are
  in `00_RECOVERY_SUMMARY.md`.

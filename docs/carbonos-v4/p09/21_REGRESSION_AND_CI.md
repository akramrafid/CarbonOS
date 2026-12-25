# 21. Regression and CI

- **Commit tested:** `d7edf7567f70661d02b64241ded0995a8b51aec7`, which contains every change to the product and the tests. After it come only documents. The runs of the very last commit are listed in the pull request.
- **CI:** GitHub Actions, Linux, Python 3.12, PostgreSQL 16.

| Workflow | Run | Result |
|---|---|---|
| `esg-ci` | [51754328861](https://github.com/akramrafid/CarbonOS/actions/runs/51754328861) | **PASS**, all 17 jobs |
| `demo-rehearsal` | [51754328727](https://github.com/akramrafid/CarbonOS/actions/runs/51754328727) | **PASS**, all 4 jobs |
| `frontend-quality` | [51754328741](https://github.com/akramrafid/CarbonOS/actions/runs/51754328741) | **PASS** |

All 22 jobs passed at the first try. No browser test needed a second try.

## Results compared with P08

| Area | P08 (CI) | P09, laptop | P09, CI |
|---|---|---|---|
| Ledger service, SQLite | 976 run, 50 skipped | **1,071 run, 0 failed** | **1,071 run, 56 skipped, 0 failed** |
| Ledger service, PostgreSQL 16 | 976 run, 2 skipped | **1,071 run, 1 skipped, 0 failed** | **1,071 run, 2 skipped, 0 failed** |
| Orchestrator, satellite, isolation and others | 35 and 64 and 16 | **170 run in 26 modules, 0 failed** | **Pass**: 35; 64 (3 skipped); 16; eight regression modules |
| Django | 14 | **18 run, 0 failed** | **18 run, 0 failed** |
| JavaScript | 221 | **230 of 230** | **230 of 230** |
| Browser, desktop (Chromium) | 264 passed, 3 skipped | See below | **274 passed, 3 skipped** |
| Browser, tablet (Chromium, PostgreSQL) | 254 passed, 13 skipped | See below | **263 passed, 14 skipped** |
| Browser, phone (Chromium) | 253 passed, 14 skipped | See below | **262 passed, 15 skipped** |
| Firefox and WebKit | 249 passed, 12 skipped | WebKit: meters 6 of 6 in two sizes. Firefox does not start on this macOS | **272 passed, 13 skipped** |
| Demonstration without a network | 45 of 45 | Meters 5 of 5, main walk 2 of 2 | **51 of 51**, 17 in each of three browsers |
| Lint | 0 errors, 42 warnings | 0 errors, 44 warnings | 0 errors, 44 warnings |
| Types, claims, colours, contrast | Pass | **Pass** | **Pass** |
| Mutation | 92.78 to 98.98 % | See CI | **Pass**: the six accounting files 92.78 to 98.98 %, the three files for meters 84.78 to 90.30 % (minimum 80 %) |

**Why the counts rose:** 95 tests in the ledger service (R00 and P09), 9 in JavaScript for the pages, 4 in Django for the old address, 6 browser tests for the new pages and 2 for the corrected bills, one more route in three browser audits and in the language test. No test was removed or switched off. More tests are skipped on SQLite because they need PostgreSQL; there they run, and the number skipped is unchanged at 2. One new browser test sets its own screen sizes and runs only on the desktop. The tests changed by R00 are named in [06](06_R00_OLD_FAULTS_CORRECTED.md).

On the laptop these browser tests ran: the six new ones in three sizes on PostgreSQL, all passed; the 112 of the audits, the language, the workspace, the satellite pages and all routes on the desktop, all passed. CI runs all.

## Is the accounting still right?

`accounting.py`, `uncertainty.py`, `energy.py`, `base_year.py`, `scope3.py`, `replay.py`, `cbam.py`, `footprint.py`, `climate_forecast.py` and `climate_anomalies.py` are the same byte for byte as in P08. The expected totals of the main walk are unchanged.

## Failures on the way

| What failed | Cause | Answer |
|---|---|---|
| Load limit, first official run | One process for everything | Own process ([16](16_PERFORMANCE.md)) |
| Load limit, method | The processor slept in the quiet part | Stricter method |
| Flags, seven of nine cases | The rule | Experimental ([07](07_FLAG_TEST_PROTOCOL.md)) |
| 2 of 60 planted errors not noticed | Missing tests | Added |
| A closed incident could be "confirmed" again | Missing check | Corrected, tested |
| A refused transaction in a parallel test on PostgreSQL | Approval and rejection took two locks in different order | Same order |
| One month of one point took 536 ms | The same steps calculated for each hour | Calculated once |
| Browser tests on PostgreSQL: pages without a workspace | **Old fault:** missing indexes ([18](18_SECURITY.md)) | Migration 0025 |
| Browser test: a form stayed open for more than 5 s on SQLite | SQLite has one writer; other tests loaded their factories | The test waits longer. Measured: up to 1.4 s with four at once |
| Two regions of a page with the same name | Table and section named alike | Own names for tables |
| The page stated 95 %, the service demands 99 % | Wrong text | Corrected, with a test |

CI itself had no failure for P09. The branch was pushed only after the checks on the laptop.

## Security

| Check | Result |
|---|---|
| gitleaks 8.30.1, all commits of P09 | Nothing found. **The older history still contains the values of P01** |
| Packages | No package added |
| New addresses and tables | All in the sweep across organizations |

## Commands

```bash
python -m unittest discover -s tests -p "test_*.py"
python tests/validation/meter_planted.py
python tests/validation/meter_reliability.py load out.json --database postgresql+psycopg2://... --own-process
python tests/validation/meter_reliability.py offline out.json --database ...
python tests/validation/meter_reliability.py faults out.json --database ... --cluster DIR --pg-ctl PATH
python tests/validation/meter_speed.py out.json --database ...           # about 20 GB
npm run lint && npm run typecheck && npm test && npm run check:claims && npm run check:colors && npm run check:contrast
node scripts/demo/rehearse.mjs --no-network --monitoring
```

## Not run or not evaluated

| Item | Why |
|---|---|
| Real meter, gateway, factory, calibration | None |
| Encryption, proxy, server | Gate G00-B |
| Outside check of method or security | No reviewer |
| Real screen reader, phones, projector; fluent review of the Bangla texts | Not available |
| Energy auditor, person from a factory | Not available |

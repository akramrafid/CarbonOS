# 21. Regression and CI

- **Commit tested:** `446cd544413693a2a5a80d38532b4c3468d5636d`, which contains every change to the product and the tests. After it come only documents. The runs of the very last commit and of the pull request are listed in the [pull request](https://github.com/akramrafid/CarbonOS/pull/18).
- **CI:** GitHub Actions, Linux, Python 3.12, PostgreSQL 16.

| Workflow | Run | Result |
|---|---|---|
| `esg-ci` | [51676356989](https://github.com/akramrafid/CarbonOS/actions/runs/51676356989) | **PASS**, all 14 jobs |
| `demo-rehearsal` | [51676356936](https://github.com/akramrafid/CarbonOS/actions/runs/51676356936) | **PASS**, all 4 jobs, one of them at the second try |
| `frontend-quality` | [51676356886](https://github.com/akramrafid/CarbonOS/actions/runs/51676356886) | **PASS** |

No browser test needed a second try. The WebKit job of `demo-rehearsal` was stopped after 30 minutes at the first try, while packages of the operating system were still being downloaded; no test had started. It was started again without any change.

Two earlier commits failed in `demo-rehearsal`: [`57300bb`](https://github.com/akramrafid/CarbonOS/actions/runs/51665730571) and [`351408d`](https://github.com/akramrafid/CarbonOS/actions/runs/51670759912). The causes are listed below.

## Results compared with P07

| Area | P07 (CI) | P08, laptop | P08, CI |
|---|---|---|---|
| Ledger service, SQLite | 936 run, 49 skipped | **0 failed** ¹ | **976 run, 50 skipped, 0 failed** |
| Ledger service, PostgreSQL 16 | 936 run, 2 skipped | **0 failed** ¹ | **976 run, 2 skipped, 0 failed** |
| JavaScript | 226 | **221 of 221** ² | **221 of 221** |
| Browser, desktop (Chromium) | 271 passed, 3 skipped | See "Not run" | **264 passed, 3 skipped** ² |
| Browser, tablet (Chromium) | 261 passed, 13 skipped | See "Not run" | **254 passed, 13 skipped** ², on PostgreSQL for the first time |
| Browser, phone (Chromium) | 260 passed, 14 skipped | See "Not run" | **253 passed, 14 skipped** ² |
| Firefox and WebKit | 225 passed, 12 skipped | See "Not run" | **249 passed, 12 skipped** |
| Demonstration without a network | 39 of 39 | **7 of 7** | **45 of 45**, 15 in each of three browsers |
| Lint | 0 errors, 39 warnings | 0 errors, 42 warnings | 0 errors, 42 warnings |
| Types, claims, colours, contrast | Pass | **Pass** | **Pass** |
| Orchestrator, satellite, grid, Django, mutation | Pass | See ¹ | **Pass**: 35; 64 (3 skipped); 16; 14; the six accounting files between 92.78 and 98.98 % (minimum 80 %) |

¹ Complete run of all 105 test modules, not only those of the ledger service: 1,144 run, 52 skipped on SQLite (`57300bb`) and 4 skipped on PostgreSQL (shortly before). Afterwards two tests of the demonstration were added; the 30 tests of its two files then ran again, 0 failed. CI ran everything on the commit above.

² Fewer than in P07, because the old Climate Atlas is gone and its tests with it: 12 in JavaScript and the browser files `phase03-atlas` and `regression-decomposition`. New are 7 in JavaScript, 6 for the Observatory in each browser, and one each for the first page and for the check of a bill.

## Is the accounting still right?

`accounting.py`, `uncertainty.py`, `energy.py`, `base_year.py`, `scope3.py`, `replay.py`, `cbam.py` and `footprint.py` are the same byte for byte as in P07. So are `climate_forecast.py` and `climate_anomalies.py`, whose hashes belong to the evaluation of P05, and the model, solver and library of P06.

| Check | Result |
|---|---|
| Main walk of the demonstration with its expected totals | Passed |
| No work in the Observatory changes any other table | `test_nothing_outside_the_observatory_changes` compares every row before and after |
| Old routes with figures from the made-up model | 401 without a login, 409 with one |

## Failures on the way

| What failed | Cause | Answer |
|---|---|---|
| Five older test modules on SQLite and 50 on PostgreSQL, in the first complete run | Most on PostgreSQL: **a new database could not be created**, because migration 0017 did not know two new tables. The others: a refusal before the login, a retired status, a new module in a fixed list, a test image that the haze test now refuses | Corrected ([01](01_BASELINE_AND_SATELLITE_AUDIT.md)) and all run again |
| **The first page of the workspace stopped on PostgreSQL** | A time zone in the time. **Older than P08, since P03.** Found when the browser tests ran on PostgreSQL for the first time | Corrected. New test; one screen size in CI now uses PostgreSQL |
| 4 of 36 planted errors not noticed | Missing tests | Added; 38 of 38 |
| The first satellite image on a slow phone after 8 s | Large files, and the image waited for the map program | 4 s ([19](19_PERFORMANCE_AND_RESOURCE_USE.md)) |
| Rehearsal, step 7: "missing evidence is not listed" | The script counted before the list had arrived | It waits for the list |
| Loss and gain in colours that some people cannot tell apart | Not found by a test | Other colours ([16](16_PREMIUM_CLIMATE_ATLAS.md)) |
| Browser tests on the laptop with four to six browsers: pages without a workspace after 20 s. In CI on PostgreSQL two tests needed a second try for the same reason | Every visitor in a run cost two workspaces. **Older than P08.** On the laptop other programs used the computer as well | Corrected in `e2bd298`, with a test ([19](19_PERFORMANCE_AND_RESOURCE_USE.md)). The affected files then passed on the laptop |
| CI, `e2bd298`: two keyboard tests on the tablet size still waited more than 30 s | Workspaces were made for visitors who had already left the page. **Older than P08** | Corrected in `cb91307`, with a test ([19](19_PERFORMANCE_AND_RESOURCE_USE.md)) |
| CI, `e2bd298`: rehearsal in WebKit, a typed bill value lost its end | **A real fault, since P01**: a slow answer took the focus away from the field ([01](01_BASELINE_AND_SATELLITE_AUDIT.md)) | Corrected in `37c79bc`. The new test fails on the build before |
| CI, `57300bb`: the new test of times needed a second try in two sizes | The test read the list before it had arrived | It waits for the list |
| CI, `57300bb` and `351408d`: the photo of a field record in WebKit, two sizes | The WebKit of the tests cannot read any file of the device while it is set offline. **Not a fault of the product. Commit `351408d` gives a wrong reason** (an option Safari would refuse); `446cd54` corrects it | In WebKit the test now cuts only the network. The search did find a real fault: Safari keeps no picture object in the database of a private window, so photos are now stored as plain bytes. Measured in the WebKit of macOS |
| CI, `57300bb`: a picture without content for screen readers, in Firefox | A device that cannot draw a map, and an area without images: the empty frame was announced as a picture | It is left out (`351408d`) |
| CI, `351408d`: registering a site in Firefox | The CI machine cannot draw a map there, and the test demanded one | The test expects the note "cannot draw the map" and that no outside company is asked |
| CI, `446cd54`: WebKit rehearsal stopped after 30 minutes | The download of system packages took 24 minutes. No test had started | Not a fault of the code. Started again |

## Security

| Check | Result |
|---|---|
| Secrets, gitleaks 8.30.1, all P08 commits | Nothing found. **The older history still contains the keys of P01** |
| Packages | `npm audit`: 0, no JavaScript package added. **Three Python packages are new**: rasterio (BSD), pyproj (MIT), shapely (BSD). CI looks for known faults in them with pip-audit |
| Access across organizations | Every new address is in the sweep. Pictures, exports and messages of another organization: not found |
| Damaged and oversized images, shapes with too many corners, a figure of eight, double records, old results | Refused or marked, with tests ([14](14_GEOSPATIAL_SECURITY_AND_PRIVACY.md)) |

## Commands

```bash
python -m unittest discover -s tests -p "test_*.py"
python tests/validation/geo_planted.py
npm run lint && npm run typecheck && npm test && npm run check:claims && npm run check:colors && npm run check:contrast
tests/e2e/serve.sh &  BASE_URL=http://127.0.0.1:3100 npx playwright test
E2E_DATABASE_URL=postgresql+psycopg2://... tests/e2e/serve.sh      # the same on PostgreSQL
node scripts/demo/rehearse.mjs --no-network --observatory
python docs/carbonos-v4/p08/evidence/make_evidence.py
```

## Not run or not evaluated

| Item | Why |
|---|---|
| The complete browser tests on the laptop | Started and stopped, because other programs used the computer. CI ran all |
| Firefox on the laptop | It does not start here; CI runs it. The WebKit of the tests runs here for the Observatory and the check of bills: all passed |
| Field plots, real project, real farmer | None |
| Remote-sensing specialist, carbon specialist, verifier | No reviewer |
| Fluent review of the Bangla texts | No reviewer |
| Real screen reader, iPhone, Android phone, projector | Not available |

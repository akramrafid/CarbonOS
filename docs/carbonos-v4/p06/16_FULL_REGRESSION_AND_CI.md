# 16. Regression and CI

- **Commit tested:** `1cc7a12e6dd28eacd084c15b7e38491b76f3ab43`, the last commit that changes the product or a browser test. After it come this document and one correction of the sweep between organizations, a test only (see "Failures on the way"). The runs of the very last commit are listed in the [pull request](https://github.com/akramrafid/CarbonOS/pull/16).
- **CI:** GitHub Actions, Linux, Python 3.12, PostgreSQL 16.

| Workflow | Push | Pull request 16 | Result |
|---|---|---|---|
| `esg-ci` | [51551095087](https://github.com/akramrafid/CarbonOS/actions/runs/51551095087) | [51551104344](https://github.com/akramrafid/CarbonOS/actions/runs/51551104344) | **PASS**, all 14 jobs |
| `demo-rehearsal` | [51551095088](https://github.com/akramrafid/CarbonOS/actions/runs/51551095088) | [51551104253](https://github.com/akramrafid/CarbonOS/actions/runs/51551104253) | **PASS**, all 4 jobs. In the push run one test of P03 passed at the second try, see "Failures on the way" |
| `frontend-quality` | [51551095092](https://github.com/akramrafid/CarbonOS/actions/runs/51551095092) | [51551104354](https://github.com/akramrafid/CarbonOS/actions/runs/51551104354) | **PASS** |

`fc82b18`, the last commit that changes the product, passed all six runs as well ([51547732354](https://github.com/akramrafid/CarbonOS/actions/runs/51547732354), [51547732313](https://github.com/akramrafid/CarbonOS/actions/runs/51547732313), [51547732217](https://github.com/akramrafid/CarbonOS/actions/runs/51547732217), [51547740497](https://github.com/akramrafid/CarbonOS/actions/runs/51547740497), [51547740555](https://github.com/akramrafid/CarbonOS/actions/runs/51547740555), [51547740486](https://github.com/akramrafid/CarbonOS/actions/runs/51547740486)). `ba0ac44` and `810012f` failed, see below.

## Results compared with P05

| Area | P05 (CI) | P06, laptop | P06, CI |
|---|---|---|---|
| Ledger service, SQLite | 772 run, 44 skipped | **873 run, 44 skipped, 0 failed** | **873 run, 45 skipped, 0 failed** |
| Ledger service, PostgreSQL 16 | 772 run, 2 skipped | **873 run, 1 skipped, 0 failed** | **873 run, 2 skipped, 0 failed** |
| JavaScript | 211 | **220 of 220** | **220 of 220** |
| Browser, desktop (Chromium) | 252 passed, 3 skipped | See "Not run" | **262 passed, 3 skipped** |
| Browser, tablet (Chromium) | 242 passed, 13 skipped | See "Not run" | **252 passed, 13 skipped** |
| Browser, phone (Chromium) | 242 passed, 13 skipped | See "Not run" | **252 passed, 13 skipped** |
| Firefox and WebKit | 172 passed, 11 skipped | Not run | Pull request: **199 passed, 11 skipped**. Push: 198 passed, 1 at the second try, 11 skipped |
| P05 and P06 browser files, three sizes | – | **48 of 48** (`fc82b18`) | Contained above |
| Demonstration without a network | 27 of 27 | **14 of 14** | **33 of 33**, eleven in each of three browsers |
| Service image reads 105 drawn pages | 1 of 596 wrong and accepted | – | The same |
| Satellite, grid, Django | 64 (3 skipped), 16, 14 | Not run | The same numbers. **Pass** |
| Orchestrator | 35 | **35** | **35** |
| Lint | 0 errors, 34 warnings | 0 errors, 37 warnings | 0 errors, 37 warnings |
| Types, claims, colours, contrast | Pass | **Pass** | **Pass** |
| Changed copies of six accounting files (mutation) | Pass | Not run | **Pass**. The files of P06 are not part of it; for them stand the planted errors, 14 of 14 |

101 service tests and 9 JavaScript tests are new, and one browser file, `p06-decarbonization`, with nine tests. The three new lint warnings are the style remark that the older text files have too.

On the laptop the service suites ran as one process for each test file, six at a time for SQLite, five at a time for PostgreSQL with a database server each. The tests are the same as in one run; CI runs them in one go.

## Is the accounting still right?

`accounting.py`, `uncertainty.py`, `energy.py`, `base_year.py`, `scope3.py`, `replay.py` and the methodology version have not changed since P05. Neither have `climate_forecast.py` and `climate_anomalies.py`, whose hashes are part of the evaluation of P05.

| Check | Result |
|---|---|
| Demonstration 2025–26 | 3,773.327713878 / 4,208.032 / 4,308.840 t for Scope 1, 2, 3, as before |
| Locked report 2024–25 | 12,447.300250377 t, as before |
| Plan, saving, review | Change no ledger row; tested before and after ([12](12_SECURITY_AND_DATA_GOVERNANCE.md)) |

The Studio shows 8,268.0 t for 2024–25: Scopes 1 and 2. The locked report also contains Scope 3.

## Can the figures be repeated?

| Command | Result |
|---|---|
| `.venv/bin/python docs/carbonos-v4/p06/evidence/reproduce.py` | The stored answer byte for byte; second program agrees |
| `.venv/bin/python tests/validation/decarb_compare.py --cases 2100` | 0 differences, 36 to 60 s |
| `… decarb_compare.py --planted` | 14 of 14 noticed, 27 s |

## Failures on the way

| What failed | Cause | Answer |
|---|---|---|
| First comparison with planted errors: 12 of 14 noticed | One error was planted where it changes nothing. The other showed that the random plans had too few ties and no energy management with meters | Both kinds of plans added; 14 of 14, and the 2,100 plans repeated |
| One planted error counted as noticed only because the program stopped | The comparison ended at the first stop | It now counts each plan. The error changes 1 of 120 plans |
| An energy balance that does not close was measured but stopped nothing | Missing guard | The engine now stops. Its test found that "not a number" slipped through; fixed as well |
| What-if questions slowed everybody | About twenty plans in the web process | A process of their own ([15](15_PERFORMANCE_AND_RESOURCE_USE.md)). A lock was tried first and removed |
| First what-if after 3.1 s | Start of that process | It starts with the page |
| Three JavaScript tests, first run | A missing file ending, a menu icon not generated, two main buttons in one view | Fixed |
| Browser tests of the Studio, first runs | Two regions with one name, a button whose name differed from its text, and wrong expectations in the tests | Page and tests corrected |
| **Full browser run on the laptop, first try: demonstration sessions answered 503** | My own setup: three runs with five browsers each asked one small service for new workspaces, while another project used the computer | Repeated with two services and three browsers each |
| **CI, commit `ba0ac44`: secret scan** | It took the name of an input, `collector_yield_kwh_per_m2`, in the stored demonstration answer for a key. I had scanned only the commits, CI scans every file | One reviewed entry in `.gitleaks.toml` for this name in this file. A made-up key in the same file is still found |
| **CI, commit `ba0ac44`: headings in the drawer of assumptions** | A level was skipped, a real fault for screen readers | Fixed, `6085fb6` |
| **CI, commit `ba0ac44`: two older tests of the menu** | They named the Studio as a section that must not be listed because it did not exist | They now expect the Studio and still refuse an unbuilt section, `810012f` |
| **CI, commit `810012f`: saving a version in WebKit took more than 5 s**, also after two more tries | The service worked out the 21 what-if cases again although the page had just asked for them, and waited behind other questions. The recordings of the browser show saves of 2.6 to 6.6 s | A real weakness of the product. Page and version now share one calculation, `fc82b18` ([15](15_PERFORMANCE_AND_RESOURCE_USE.md)) |
| The same test on the laptop, after that change, once more over 5 s | A second cause: a new demonstration workspace was being filled for another browser, and SQLite has one writer. Measured: 0.7 to 0.8 s instead of 0.1 s on a quiet laptop | Known limit of the demonstration with SQLite, **not removed**. The test now waits for the answer of the service and then gives the page the usual 5 s. The whole test may take longer than 30 s |
| **CI, commit `810012f`: two tests of P05, passed at the second try** | The colour check measured a drawer that was still fading in; a search found the status twice while the drawer was closing | Both tests wait for the drawer, `fc82b18`; 15 of 15 repetitions passed |
| **CI, commit `fc82b18`: "the plan comes from the service" passed at the second try in WebKit** | Two accessibility checks of a large page took about 20 of the 30 s of the whole test. Every figure and text before had been right | This test may take longer in total, `1cc7a12`. Limits of single steps are unchanged |
| **CI, commit `1cc7a12`: "every step opens its page", a test of P03, passed at the second try in WebKit** | The test presses "previous step" and loads the page again 37 ms later, while the step is still loading. WebKit reports "Frame load interrupted" | **Not changed.** A weakness of the test, older than P06; it may appear again |
| **CI, commit `a2ced88`, push run: the sweep between organizations reported "another organisation changed these records"** on PostgreSQL. The same commit passed in the pull request run | Taken as a possible leak first. Every foreign request had been refused. The test compared rows without a fixed order, and PostgreSQL refreshed its table statistics in between. Repeated on three servers: after `ANALYZE` four or five tables come in another order, **with the same rows** | The test reads in the order of the primary key. Afterwards `ANALYZE` changes nothing, and one changed name is still noticed |
| First speed measurement after the change, SQLite | The computer was so busy that the unchanged calculation took three times as long | Thrown away and repeated ([15](15_PERFORMANCE_AND_RESOURCE_USE.md)) |
| Browser tests on the laptop after the change: 7 of 48 failed | Time ran out or the browser lost its connection; no wrong figure or text. The computer had 22 GB of memory moved to disk | Own database servers stopped, two browsers instead of three: 47 of 48, then (after the change to the test above) 48 of 48 |

## Security scans

| Scan | Result |
|---|---|
| Secrets, gitleaks 8.30.1, all P06 commits | Nothing found. **The older history still contains the keys of C-08** |
| Packages | `npm audit`: 0. Python: CI job. No dependency changed. One advisory is ignored by a rule that was there before (`GHSA-rr9w-vmjp-9cg9`) |

## Commands

```bash
python -m unittest discover -s tests -p "test_esg_*.py"
npm run lint && npm run typecheck && npm test && npm run check:claims && npm run check:colors && npm run check:contrast
tests/e2e/serve.sh &  BASE_URL=http://127.0.0.1:3100 npx playwright test
scripts/demo/offline.sh
node scripts/demo/rehearse.mjs --no-network --studio
gitleaks git . --config .gitleaks.toml --redact --log-opts="723255433..HEAD"
```

## Not run or not evaluated

| Item | Why |
|---|---|
| A plan with data of a real factory | No data |
| Outside review of library, model and choice | No reviewer |
| Fluent review of the Bangla texts | No reviewer |
| Real screen reader, iPhone, Android phone, projector | Not available |
| Firefox and the server image on the laptop | They do not start here; CI runs them |
| A real server under load | Nothing is deployed |
| The complete browser tests on the laptop | Stopped so that the demonstration could be shown; before that, disturbed by load. On the laptop only the files of P05, P06 and the workspace ran to the end. CI ran all of them |

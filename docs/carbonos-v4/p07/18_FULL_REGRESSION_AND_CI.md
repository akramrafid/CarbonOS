# 18. Regression and CI

- **Commit tested:** `1792a7492cb15bd0a1e93db96c3ba15ab0b00a80`, which contains every change to the product and the tests. After it come only documents. The runs of the very last commit are listed in the [pull request](https://github.com/akramrafid/CarbonOS/pull/17).
- **CI:** GitHub Actions, Linux, Python 3.12, PostgreSQL 16.

| Workflow | Push | Pull request 17 | Result |
|---|---|---|---|
| `esg-ci` | [51611344197](https://github.com/akramrafid/CarbonOS/actions/runs/51611344197) | [51611351358](https://github.com/akramrafid/CarbonOS/actions/runs/51611351358) | **PASS**, all 14 jobs |
| `demo-rehearsal` | [51611344499](https://github.com/akramrafid/CarbonOS/actions/runs/51611344499) | [51611351390](https://github.com/akramrafid/CarbonOS/actions/runs/51611351390) | **PASS**, all 4 jobs |
| `frontend-quality` | [51611344153](https://github.com/akramrafid/CarbonOS/actions/runs/51611344153) | [51611351483](https://github.com/akramrafid/CarbonOS/actions/runs/51611351483) | **PASS** |

All six runs passed at the first try, and no browser test needed a second one. The counts of the push and of the pull request are the same. The earlier commit `d162b37` passed all six runs as well ([51605847400](https://github.com/akramrafid/CarbonOS/actions/runs/51605847400), [51605847469](https://github.com/akramrafid/CarbonOS/actions/runs/51605847469), [51605847467](https://github.com/akramrafid/CarbonOS/actions/runs/51605847467), [51605854286](https://github.com/akramrafid/CarbonOS/actions/runs/51605854286), [51605854277](https://github.com/akramrafid/CarbonOS/actions/runs/51605854277), [51605854230](https://github.com/akramrafid/CarbonOS/actions/runs/51605854230)). `fceea96` and `a45766b` failed, see "Failures on the way".

## Results compared with P06

| Area | P06 (CI) | P07, laptop | P07, CI |
|---|---|---|---|
| Ledger service, SQLite | 873 run, 45 skipped | **935 run, 48 skipped, 0 failed** ¹ | **936 run, 49 skipped, 0 failed** |
| Ledger service, PostgreSQL 16 | 873 run, 2 skipped | **935 run, 1 skipped, 0 failed** ¹ | **936 run, 2 skipped, 0 failed** |
| JavaScript | 220 | **226 of 226** | **226 of 226** |
| Browser, desktop (Chromium) | 262 passed, 3 skipped | See "Not run" | **271 passed, 3 skipped** |
| Browser, tablet (Chromium) | 252 passed, 13 skipped | See "Not run" | **261 passed, 13 skipped** |
| Browser, phone (Chromium) | 252 passed, 13 skipped | See "Not run" | **260 passed, 14 skipped** |
| Firefox and WebKit | 199 passed, 11 skipped | Not run | **225 passed, 12 skipped** |
| Demonstration without a network | 33 of 33 | **14 of 14** | **39 of 39**, 13 in each of three browsers |
| Service image reads 105 drawn pages | 1 of 596 wrong and accepted | Not run | The same |
| Lint | 0 errors, 37 warnings | 0 errors, 39 warnings | 0 errors, 39 warnings |
| Types, claims, colours, contrast | Pass | **Pass** | **Pass** |
| Orchestrator, satellite, grid, Django, mutation | Pass | Not run | **Pass**: 35; 64 (3 skipped); 16; 14; the six accounting files between 92.78 and 98.98 % (minimum 80 %) |

¹ Complete run on `2b88a38`. Afterwards one test was added and the entry for GRI 305-6 and 305-7 changed; the five affected test files then ran again on both databases, 0 failed. CI ran everything on the commit above.

The four additional skips on SQLite are three tests of row-level rules and the test of migration 0021. They need PostgreSQL and run there. The two skips on PostgreSQL are the same as in P06: the reading of a Bangla image, because this machine has no Tesseract, and the real bills, because there are none.

Of the 27 runs of the P07 page tests in Firefox and WebKit, 26 passed. One is skipped: the arrow keys on a phone.

## Is the accounting still right?

`accounting.py`, `uncertainty.py`, `energy.py`, `base_year.py`, `scope3.py` and `replay.py` are the same byte for byte as in P06. So are `climate_forecast.py` and `climate_anomalies.py`, whose hashes belong to the evaluation of P05, the model, solver and library of P06, the demonstration data and all lists of packages.

| Check | Result |
|---|---|
| Every row of the ledger and the locked report before and after compliance work | Unchanged, `test_no_compliance_work_touches_the_ledger_or_a_locked_report` |
| Main walk of the demonstration with its expected totals | Passed |
| `POST /periods/{id}/export/cbam` | Still 410 |

## Failures on the way

| What failed | Cause | Answer |
|---|---|---|
| Two older tests, one of them run from two files, in the first complete run | They fixed the list of people in the demonstration and the list of modules that may use `climate_series` | Extended by the supplier and by the new modules. Still forbidden and tested: forecasts and flags as an input |
| CBAM shown as "not yet" for the year 2025–26 | The rule looked at the start of the reporting year | It looks at the end; the calculation follows the calendar year |
| 2 of 31 planted errors not noticed | Two missing tests | Added, 31 of 31 |
| GRI 305-6 and 305-7 ended with the rest of GRI 305 | An entry too coarse. **Found while writing document 03**, not by a test | Entry of their own, with a test |
| Rehearsal: no words for a step in the history | Texts were loaded only with the new page | Moved to the shared texts |
| **CI, `fceea96`: backend job** | The image of the PostgreSQL container could not be downloaded; no test had started | Not a fault of the code. Later runs passed this step |
| **CI, `a45766b`: "organization admin completes the Scope 2 journey"**, three screen sizes | The section now opens with the overview; the older test expected the disclosures there | The test opens the disclosures by their address. The disclosures are unchanged |
| **CI, `a45766b`: accessibility after a change to Bangla**, Chromium, Firefox, WebKit | A real fault of P07: keys instead of words after a change of language ([13](13_PREMIUM_FRONTEND_AND_VISUAL_QA.md)) | Fixed in `95e3974`, with two tests. The browser test fails on the build before |
| Browser tests on the laptop, six browsers at once: six tests failed, at other places in each size | "database is locked": SQLite with one writer ([16](16_PERFORMANCE_AND_RELIABILITY.md)) | Repeated one screen size after the other: 0 failed |
| The P07 page tests did not run in Firefox and WebKit up to `d162b37` | The list of files for these browsers named P03 to P06 only. **Found while writing this document**, not by a test | List extended in `e67e547`. They passed at the first try |

## Security scans

| Scan | Result |
|---|---|
| Secrets, gitleaks 8.30.1, all P07 commits and an export of the tree | Nothing found. **The older history still contains the keys of C-08** |
| Packages | `npm audit`: 0. No dependency changed |

## Commands

```bash
python -m unittest discover -s tests -p "test_esg*.py"
python tests/validation/compliance_reference.py && python tests/validation/compliance_planted.py
npm run lint && npm run typecheck && npm test && npm run check:claims && npm run check:colors && npm run check:contrast
tests/e2e/serve.sh &  BASE_URL=http://127.0.0.1:3100 npx playwright test
node scripts/demo/rehearse.mjs --no-network --compliance
python docs/carbonos-v4/p07/evidence/make_evidence.py
```

## Not run or not evaluated

| Item | Why |
|---|---|
| The complete browser tests on the laptop | Started and stopped, because other programs used the computer. The files of P07, the Scope 2 journey, P02 and the language ran there. CI ran all |
| Firefox and WebKit on the laptop | They do not start here; CI runs them |
| Real factory, real supplier, real filing | No data, no permission |
| Lawyer, practitioner, verifier | No reviewer |
| Fluent review of the Bangla texts | No reviewer |
| Real screen reader, iPhone, Android phone, projector | Not available |

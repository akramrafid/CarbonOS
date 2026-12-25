# 13. Regression and CI

- **Commit tested:** `ac9492f103982d28c9964349e2b06df75e2018ca`, the last commit that changes code. Later commits change documents only.
- **CI:** GitHub Actions, Ubuntu 24.04, Node 22, Python 3.12, PostgreSQL 16.

## Runs on this commit

| Workflow | Pull request | Push | Result |
|---|---|---|---|
| `esg-ci` | [51274422347](https://github.com/akramrafid/CarbonOS/actions/runs/51274422347) | [51274410446](https://github.com/akramrafid/CarbonOS/actions/runs/51274410446) | **PASS**, all 13 jobs |
| `demo-rehearsal` | [51274422197](https://github.com/akramrafid/CarbonOS/actions/runs/51274422197) | [51274410573](https://github.com/akramrafid/CarbonOS/actions/runs/51274410573) | **PASS**; one browser test needed a second try in the first run, see below |
| `frontend-quality` | [51274422209](https://github.com/akramrafid/CarbonOS/actions/runs/51274422209) | [51274410635](https://github.com/akramrafid/CarbonOS/actions/runs/51274410635) | **PASS** |

## Results

| Area | P01 | P02 |
|---|---|---|
| Ledger service, SQLite | 455 run, 6 skipped | **619 run, 41 skipped, 0 failed** |
| Ledger service, PostgreSQL | 455 run, 2 skipped | **619 run, 2 skipped, 0 failed** |
| JavaScript | 191 of 191 | **193 of 193** |
| Browser, desktop (Chromium) | 212 passed, 3 skipped | **216 passed, 3 skipped** |
| Browser, tablet (Chromium) | 207 passed, 8 skipped | **206 passed, 13 skipped** |
| Browser, phone (Chromium) | 207 passed, 8 skipped | **206 passed, 13 skipped** |
| Firefox and WebKit | 69 passed, 6 skipped | **75 passed, 1 passed on the second try, 11 skipped**; in the push run 76 passed at once |
| Demonstration without a network | 15 of 15 | **PASS** in three browsers |
| Satellite code | 64 run, 3 skipped | the same |
| Security and science modules | 31 run | the same |
| Grid factor | 16 run | the same |
| Orchestrator | 35 run | the same |
| Django | 14 run | the same |
| Lint | 0 errors, 36 warnings | the same |
| Types, build, claims, colours, contrast, front-end rules | **PASS** | **PASS** |
| Reading scanned bills, document reading, evidence search | **PASS** | **PASS** |
| Migrations match the models | **PASS** | **PASS** |
| Database roles on an empty PostgreSQL (`check_roles.sh`) | – | **PASS**, new |

## Do the tests notice errors?

The mutation test changes the code in small ways and counts how many changes the tests notice. The limit is 80 % for each file.

| File | Noticed |
|---|---|
| `accounting.py` | **93.91 %** (P01: 81.76 %) |
| `uncertainty.py` | **97.84 %** |
| `energy.py` | **97.30 %** |
| `base_year.py` | **98.98 %** |
| `scope3.py` | **92.78 %** |
| `replay.py` | **97.33 %** |

Tests that need a database do not count here. Row-level security and the writes in turn are therefore not covered by this figure. They were tested by removing the protection: without the lock, 9 of the 16 concurrency tests fail.

## Security scans

| Scan | Result |
|---|---|
| Secrets, gitleaks, all P02 commits | Nothing found. **The older history still contains the keys of C-08** |
| Python packages, pip-audit | No known vulnerability, with the exception listed in P01: `GHSA-rr9w-vmjp-9cg9` (Pillow, no fix available, function not used) |
| npm packages | 0 |

## Why tests are skipped

| Where | Number | Reason |
|---|---|---|
| SQLite | 35 new | They test PostgreSQL itself, and run there: 16 for many people at once, 10 for row-level security, 9 for the migration |
| SQLite | 4 from P01 | They need PostgreSQL, and run there |
| Both databases | 1 | No real redacted bill is available |
| Both databases | 1 | Reading scans runs in its own step |
| Satellite code | 3 | They call live services |
| Browser | 3 to 13 for each size | Tests for one screen size. The five P02 journeys set their own sizes and run once |

No test was deleted to make a run pass. One browser failure test from P01 is gone: it tested what happens when one of two requests for the total fails. The total is now one request, and the test for that request remains.

## One unstable browser test

`F-06` reloads the page after choosing Bangla and the dark theme. In WebKit on the desktop it once found the page in English. It passed on the second try, and at once in the push run of the same commit. In the 13 other finished runs of this job since P01 it did not happen.

**The cause is not known.** P02 did not change the code for language, theme or header. Two explanations are possible: a click lost during the theme animation, or a saved choice that had not been written when the page reloaded. It concerns the display language only, not a figure or a record. It is on the list for [P03](15_PHASE_P03_HANDOFF.md).

## Failures on the way

| Commit | Failure | Cause | Fix |
|---|---|---|---|
| `32cc8d4` ([run](https://github.com/akramrafid/CarbonOS/actions/runs/51265039537)) | Mutation score below 80 %: accounting 79.54, base year 78.57, replay 57.29, Scope 3 68.04 | Whole results were not checked, only single figures | `31e1201`: results worked out by hand for each part |
| `32cc8d4` | Backend tests | An import of something that had been removed | `7697804` |
| – (new hand-calculated test) | Electricity marked with a generator counted as its fuel | A real defect | `c14b8e2` |
| – (load test) | Reading a calculation was slow | The answer was converted twice | `7ce8caa` |
| – (large period) | Calculating 10,000 records took 4.3 s | Lines were stored one by one | `f01de3f` |
| – (trying the runbook) | The compose file could not start | Superuser, shared database, missing driver | `ac9492f` |

On the laptop, five browser tests failed in one full run while other programs were using the machine. Each passed alone, and all pass in CI. Firefox and WebKit do not run reliably on that laptop, so their results come from CI only.

## Not evaluated

| | Reason |
|---|---|
| Containers started from the compose file | No Docker server. The same steps were run by script on PostgreSQL |
| Hosted service, real server, real phone | Nothing is deployed |
| Screen reader used by a person | Needs a person |
| Penetration test | Not part of this phase |

## Limits

- The author of the changes wrote the tests.
- Automated tests do not replace review by other people or an assurance engagement.

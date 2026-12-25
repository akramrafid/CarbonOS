# 14. Regression and CI

- **Commit tested:** `85f29c13640cc83c9cbb91de62ac5493edf139f5`, the last commit that changes the product. Later commits change one test (`442f1ae`) and add documents, pictures and the measuring script. The runs of the very last commit are listed in [pull request 13](https://github.com/akramrafid/CarbonOS/pull/13).
- **CI:** GitHub Actions, Ubuntu 24.04, Node 22, Python 3.12, PostgreSQL 16.

| Workflow | Push | Pull request 13 | Result |
|---|---|---|---|
| `esg-ci` | [51337769466](https://github.com/akramrafid/CarbonOS/actions/runs/51337769466) | [51338739732](https://github.com/akramrafid/CarbonOS/actions/runs/51338739732) | **PASS**, all 13 jobs |
| `demo-rehearsal` | [51337769558](https://github.com/akramrafid/CarbonOS/actions/runs/51337769558) | [51338739589](https://github.com/akramrafid/CarbonOS/actions/runs/51338739589) | **PASS**; in the pull-request run one test needed a second try, see below |
| `frontend-quality` | [51337769588](https://github.com/akramrafid/CarbonOS/actions/runs/51337769588) | [51338739635](https://github.com/akramrafid/CarbonOS/actions/runs/51338739635) | **PASS** |

The figures below are from the push run.

## Results compared with P02

| Area | P02 | P03 |
|---|---|---|
| Ledger service, SQLite | 619 run, 41 skipped | **621 run, 41 skipped, 0 failed** |
| Ledger service, PostgreSQL | 619 run, 2 skipped | **621 run, 2 skipped, 0 failed** |
| JavaScript | 193 | **201 of 201** |
| Browser, desktop (Chromium) | 216 passed, 3 skipped | **237 passed, 3 skipped** |
| Browser, tablet (Chromium) | 206 passed, 13 skipped | **227 passed, 13 skipped** |
| Browser, phone (Chromium) | 206 passed, 13 skipped | **227 passed, 13 skipped** |
| Firefox and WebKit | 76 passed, 11 skipped | **130 passed, 11 skipped** |
| Demonstration without a network | 15 of 15 | **15 of 15**, and 10 of 10 on the laptop |
| Satellite, security, grid, orchestrator, Django | Pass | The same numbers: 64 (3 skipped), 31, 16, 35, 14. **Pass** |
| Lint | 0 errors, 36 warnings | 0 errors, 32 warnings |
| Types, claims, contrast, colours, front-end rules | Pass | **Pass** |

## Is the accounting still right?

P03 did not touch a calculating file: `accounting.py`, `uncertainty.py`, `energy.py`, `base_year.py`, `scope3.py`, `replay.py` and the methodology version are the same as in P02.

| Check | Result |
|---|---|
| Totals of the demonstration for 2025–26 | 3,773.327713878 / 4,208.032 / 4,308.840 t for Scope 1, 2, 3, as in P02 |
| Locked report 2024–25 | The same: 12,447.300250377 t |
| Frozen reports of methods 1.3, 1.4 and 1.5 | Recalculated to the same figures |
| Separate calculation, 18 cases | The same |
| Mutation score | The same in all six files: 92.78 to 98.98 %, limit 80 % |

The service changed in five places, all of them for reading: search and order of the ledger, the latest calculation in one answer, codes for disclosure gaps, the method shown with a base-year version, and a demonstration workspace kept ready. Changed service files: `ledger_router.py`, `esg_metrics.py`, `demo.py`, `esg_app.py`.

## Failures on the way

| What failed | Cause | Answer |
|---|---|---|
| Separation of organisations: the new address answered 200 with nothing | Written that way in this phase | Fixed in the service, `bae42c0`. The test was not changed |
| Layout shift on phone and tablet | Three texts without a reserved place | Fixed in the pages |
| Theme and presentation tests on a phone | The tests looked for buttons that a phone shows elsewhere or not at all | Tests follow the path a phone visitor has |
| Bangla pages moved by 0.23, only on Linux | The web font replaced a wider system font | Fixed, `8088350` |
| Links after a language change went back, Firefox and WebKit | Our own second request to the server | Fixed, `eec309f` |
| Order of the ledger on PostgreSQL | The test expected the alphabet of SQLite | The test now checks what matters: units apart, largest first |
| Approval of a metric, now and then on tablet | The test let the second person look before the first had finished sending | The test waits for the confirmation |
| Presentation mode in WebKit | Crash of that test browser, also on a plain page ([12](12_CROSS_BROWSER_VISUAL_QA.md)) | The last reload is left out there; the test checks the stored state instead |
| Many timeouts with two suites at once on the laptop | SQLite lets one process write at a time; new demonstrations waited for more than 30 s | Suites run one after the other. CI has one service for each suite |
| Page for unknown addresses, once on tablet | The footer was drawn before the content | Fixed, `242029b` |
| A reload in the session test hung for 30 s, once on tablet | **Not proven.** Repeated here: 3 of 4,501 reloads hung when the test switched its own interception off during the load, 0 of 4,679 otherwise. This points to the test tool | The test no longer does that. CI now keeps the full record of any test that needs a second try, so a repeat can be explained |
| Long names on a phone in WebKit, once in the pull-request run | The test closed the window while an answer was still on its way. So it sometimes measured before all long names had arrived | The test waits for every answer now, which also makes it stricter. `442f1ae`; 10 of 10 repetitions passed |
| Document evaluation, once | It has a time limit of 50 ms and the laptop was busy | Passes alone and in CI |

## Tests removed

`page_transitions.test.mjs` and `phase7_motion_innovation.test.mjs`. They required the page transition that swallowed clicks, and motion helpers that no page used. New tests forbid that transition. 7 new JavaScript test files and 3 new browser test files were added.

**No browser test needed a second try in the push run.** Skipped tests are the same as in P02 ([reasons](../p02/13_FULL_REGRESSION_AND_CI.md)): PostgreSQL tests on SQLite, tests for one screen size, scans that run in their own step, and live satellite services.

## Security scans

| Scan | Result |
|---|---|
| Secrets, gitleaks, all P03 commits | Nothing found. **The older history still contains the keys of C-08** |
| Packages | npm: 0. Python, pip-audit in CI: none, with the exception known since P01 (`GHSA-rr9w-vmjp-9cg9`, no fix available, function not used) |

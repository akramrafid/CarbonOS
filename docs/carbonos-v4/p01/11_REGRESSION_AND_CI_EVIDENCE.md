# 11. Regression and CI evidence

- **Commit tested:** `d622b27d32f81c7c931ab06838f15bd95e6fada4`, the last commit that changes code. Later commits change documents only.
- **CI:** GitHub Actions, Ubuntu 24.04, Node 22, Python 3.12, PostgreSQL 16.

## Runs on this commit

| Workflow | Run | Result |
|---|---|---|
| `esg-ci` | [51226239949](https://github.com/akramrafid/CarbonOS/actions/runs/51226239949) | **PASS**, all eight jobs |
| `demo-rehearsal` | [51226239881](https://github.com/akramrafid/CarbonOS/actions/runs/51226239881) | **PASS**, all four jobs |
| `frontend-quality` | [51226239930](https://github.com/akramrafid/CarbonOS/actions/runs/51226239930) | **PASS** |

## Results

| Area | Command or job | Result |
|---|---|---|
| Lint | `npm run lint` | **PASS**: 0 errors, 36 warnings (P00: 277) |
| Types | `npm run typecheck` | **PASS**; covers only part of the source |
| JavaScript tests | `npm test` | **PASS**: 191 of 191 |
| Build | `npm run build` | **PASS** |
| Claims | `npm run check:claims` | **PASS**: 8 reviewed exceptions |
| Colours and contrast | `npm run check:colors`, `check:contrast` | **PASS**: 74 pairs |
| Front-end rules | `python -m orchestrator.cli frontend-check --area all` | **PASS** |
| Ledger service, SQLite | `python -m unittest discover -s tests -p "test_esg*.py"` | **PASS**: 455 run, 6 skipped |
| Ledger service, PostgreSQL | the same with `ESG_TEST_DATABASE_URL` | **PASS**: 455 run, 2 skipped |
| Migrations match the models | Alembic `check` | **PASS** |
| Migrations up, down and up on PostgreSQL | local, disposable database | **PASS**. One limit: going back below the first carbon migration leaves 13 tables that the two services share |
| Satellite code | `test_dmrv*.py` | **PASS**: 64 run, 3 skipped |
| Security and science modules | eight modules, one by one | **PASS**: 31 run |
| Grid factor | `test_bd_grid*.py` | **PASS**: 16 run |
| Orchestrator | `tests.test_orchestrator` | **PASS**: 35 run |
| Django | `manage.py test` | **PASS**: 14 run |
| Reading scanned bills (Bangla and English) | OCR smoke test | **PASS** |
| Document reading and evidence search | offline benchmarks | **PASS** |
| Mutation test of `accounting.py` | mutmut in CI | **PASS**: 81.76% found; the limit is 80% |
| Secret scan | gitleaks 8.30.1 | **PASS**: nothing found in the current files. **The old commits still contain keys** (C-08) |
| Python packages | pip-audit | **PASS** with one listed exception, `GHSA-rr9w-vmjp-9cg9` |
| npm packages | `npm audit` | **PASS**: 0 |
| Browser tests, desktop | Chromium, 1440 px | **PASS**: 212 passed, 3 skipped |
| Browser tests, tablet | Chromium | **PASS**: 207 passed, 8 skipped |
| Browser tests, phone | Chromium | **PASS**: 207 passed, 8 skipped |
| Firefox and WebKit | workspace, bills, session and failure tests | **PASS**: 69 passed, 6 skipped |
| Demonstration without a network | 5 runs in each of three browsers | **PASS**: 15 of 15 |
| Docker image of the ledger service | – | **NOT EVALUATED**: no Docker server on this machine |
| Live satellite services | – | **SKIPPED** on purpose; they need the internet |
| Real utility bills | – | **SKIPPED**: no approved, redacted sample exists |
| Hosted service | – | **BLOCKED**: not deployed |

## Why tests are skipped

| Where | Skipped | Reason |
|---|---|---|
| SQLite | 4 | They need PostgreSQL, and run there |
| Both databases | 1 | No real redacted bill is available |
| Both databases | 1 | The OCR test runs in its own step, where a missing OCR program is an error |
| Satellite code | 3 | They call live services |
| Browser tests | 3 to 8 for each size | Tests for one screen size, or for limits that only Chromium can simulate |

## Fewer tests than in P00, and why

Some totals went down. The tests that are gone tested features that P01 removed. No test was deleted to make a run pass.

| Suite | P00 | P01 | Reason |
|---|---|---|---|
| Ledger service | 415 | 455 | 40 more: demonstration dataset, ledger rules, tenants, memory |
| Browser | 450 | 645 | Every route in two languages and themes, keyboard, failures |
| JavaScript | 224 | 191 | Eight files deleted with their features: browser estimator, invented weather, offline queue, sector profiles, badges, direct Copernicus calls, browser bill reader, map display helper |
| Satellite code | 71 | 64 | The audit dossier, credit deductions and permanence buffer were withdrawn |
| Django | 28 | 14 | Registry submission, JCM and BTR output were withdrawn |

## Failures on the way

CI and the rehearsals found real errors in this phase. The important ones:

| Commit | Failure | Cause | Fix |
|---|---|---|---|
| `92c7ea7` | Package audit | The audit on a Mac had skipped the Linux versions without saying so | `172d24c` |
| `92c7ea7` | Mutation score of 79.47% | Ownership tests needed a database and did not count | `74c9d1a` |
| `92c7ea7` | Renewing a session without a token gave 422 | The route checked the form of the request before the token. No data was shown | `74d9cf5` |
| `92c7ea7`, `60dd64a` | Overview layout shift of 0.110 to 0.119 | A line wrapped in the wider Linux font | `73e1a34` |
| `143d058` | Reset showed a 403 error in 1 of 25 rehearsals | A page read the workspace while it was being replaced | `a7261de` |
| `a7261de` | Pilot page blank in a rehearsal | Blank placeholder sent before the page | `d622b27` |

A browser test for a slow network had also accepted "Loading…" as a figure. It was too kind, and was corrected in `73e1a34`.

## Tests that prove they can fail

For these we ran the test on the old code, or on a copy with the protection removed, and saw it fail: the cross-tenant sweep, the SQLite audit chain, the reset, the memory of the Copilot page, the overview totals, and the claims check.

## Limits

- The author of the changes wrote the tests.
- Automated tests do not replace review by other people, a penetration test or an assurance engagement.

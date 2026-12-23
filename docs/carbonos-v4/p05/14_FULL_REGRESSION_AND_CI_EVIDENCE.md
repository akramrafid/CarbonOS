# 14. Regression and CI

- **Commit tested:** `44139e1b00ddd273860a6cba86a84c1d027e152c`, the last commit that changes the product or a test. Only documents follow. The runs of the very last commit are listed in [pull request 15](https://github.com/akramrafid/CarbonOS/pull/15).
- **CI:** GitHub Actions, Linux, Python 3.12, PostgreSQL 16.

| Workflow | Push | Pull request 15 | Result |
|---|---|---|---|
| `esg-ci` | [51457496999](https://github.com/akramrafid/CarbonOS/actions/runs/51457496999) | [51457508765](https://github.com/akramrafid/CarbonOS/actions/runs/51457508765) | **PASS**, all 14 jobs |
| `demo-rehearsal` | [51457496711](https://github.com/akramrafid/CarbonOS/actions/runs/51457496711) | [51457508577](https://github.com/akramrafid/CarbonOS/actions/runs/51457508577) | **PASS**, all 4 jobs |
| `frontend-quality` | [51457496672](https://github.com/akramrafid/CarbonOS/actions/runs/51457496672) | [51457508573](https://github.com/akramrafid/CarbonOS/actions/runs/51457508573) | **PASS** |

Of the earlier pushes, `c61734c`, `ad0d8ce` and `755376c` passed as well. `c676d58` failed in one job and showed a real fault, see "Failures on the way".

## Results compared with P04

| Area | P04, repeated here before P05 | P05, laptop | P05, CI |
|---|---|---|---|
| Ledger service, SQLite | 726 run, 41 skipped | **772 run, 43 skipped, 0 failed** | **772 run, 44 skipped, 0 failed** |
| Ledger service, PostgreSQL 16 | 726 run, 1 skipped | **772 run, 1 skipped**, one failure repaired, see below | **772 run, 2 skipped, 0 failed** |
| JavaScript | 204 | **211 of 211** | **211 of 211** |
| Browser, desktop (Chromium) | 243 passed, 3 skipped (CI) | See below | **252 passed, 3 skipped** |
| Browser, tablet (Chromium) | 233 passed, 13 skipped (CI) | See below | **242 passed, 13 skipped** |
| Browser, phone (Chromium) | 233 passed, 13 skipped (CI) | See below | **242 passed, 13 skipped** |
| Firefox and WebKit | 148 passed, 11 skipped (CI) | Not run | **172 passed, 11 skipped** |
| Demonstration without a network | 21 of 21 (CI) | **16 of 16** | **27 of 27**, nine in each of three browsers |
| Service image reads 105 drawn pages | 1 of 596 wrong and accepted | – | The same |
| Satellite, grid, Django | 64 (3 skipped), 16, 14 (CI) | Not run | The same numbers. **Pass** |
| Orchestrator | 35 | **35** | **35** |
| Lint | 0 errors, 32 warnings | 0 errors, 34 warnings | 0 errors, 34 warnings |
| Types, claims | Pass | **Pass** | **Pass** |

46 service tests and 7 JavaScript tests are new, one browser file, `p05-climate`, and one browser test of the evidence page. The two new lint warnings are the same style remark that the older text files have.

Of the tests skipped on SQLite, 42 run on PostgreSQL. The other one is the real bills, which do not exist. In CI the text recognition test is skipped too; it has a step of its own there and passes.

**Browser tests on the laptop:**

| Run | Result |
|---|---|
| All specs, three sizes, build of `10cc298` | 732 passed, 29 skipped, **1 failed** |
| After the repair `84a334a`: Climate Intelligence, documents, Copilot, phases 04A and 04B, three sizes | **45 of 45** |
| After the last two repairs, `44139e1`: the same with evidence preview, bill intake, long content, journey and demonstration | **111 of 111** |

## Is the accounting still right?

`accounting.py`, `uncertainty.py`, `energy.py`, `base_year.py`, `scope3.py`, `replay.py` and the methodology version `carbonos-ghg-scope12-1.5` have not changed since P04.

| Check | Result |
|---|---|
| Demonstration 2025–26 | 3,773.327713878 / 4,208.032 / 4,308.840 t for Scope 1, 2, 3, as before |
| Locked report 2024–25 | 12,447.300250377 t, as before |
| Mutation score of the six calculating files | 92.78 to 98.98 %, as before; limit 80 % |
| Forecast, check, review of a flag | Change no total; tested before and after ([09](09_SECURITY_AND_TENANT_ISOLATION.md)) |

## Can the scientific results be reproduced?

Both confirmations were run a second time with the stored code and data. Every number is the same as in the stored file; only the stage name and the running time differ.

| Command | Time |
|---|---|
| `.venv/bin/python scripts/climate/evaluate.py repeat` | 69 s |
| `.venv/bin/python scripts/climate/evaluate_anomalies.py repeat` | 2 s |

This shows that the result is stable. It is not a second confirmation, because the data are the same.

## Failures on the way

| What failed | Cause | Answer |
|---|---|---|
| Eleven errors in one PostgreSQL module of P01 | A helper of the tests deletes a finished period. Saved forecasts are now protected in the same way, and the helper did not know | The helper lifts and restores that protection as well, `ad43d4d` |
| **Full browser run: a picture of a bill failed after 32 s** ("database is locked") | A real fault, older than P05: the first upload loaded the search model while it held the write lock | Fixed, `84a334a`, with a test for both halves ([12](12_PERFORMANCE_AND_RESOURCE_COST.md)) |
| The new test for that repair, on PostgreSQL | It listened to the owner's connection; the service uses another one there | Test corrected, `ad0d8ce`. The module then passed on both databases |
| Climate Intelligence on a phone: 4.06 s until the largest content | The note came after the data | Fixed, `b254ed8`: 1.66 s |
| Dialogs stood at the edge of the window | Older fault of a margin | Fixed, `d6b283a` |
| One browser test: a check took 5.95 s, the limit is 5 s | The PostgreSQL suite ran on the laptop at the same time. Alone it passed | No change. The limit was not raised |
| **CI, commit `c676d58`: the documents part in Firefox, in one of two runs** | A real fault, older than P05. "Continue checking this bill" stood below the page picture and the suggestions. When they arrived, it moved by 2,000 to 3,000 pixels under the pointer | Fixed, `bd01a0f`: the link is in the heading. A new test holds the late parts back, presses the link, lets them arrive and releases. It failed in three of three browsers before the repair |
| One browser test on the laptop: first request answered "connection reset" | The web server closed idle connections after 5 s, sometimes just as the client used one again: up to 180 of 600 in a direct test. A proxy in front of a real server could meet the same | Fixed, `44139e1`: 75 s, also in the server image. 0 of 1,800 afterwards |

## Security scans

| Scan | Result |
|---|---|
| Secrets, gitleaks, all P05 commits | Nothing found. **The older history still contains the keys of C-08** |
| Packages | No known vulnerability. One advisory is ignored by a rule that was there before (`GHSA-rr9w-vmjp-9cg9`) |

## Commands

```bash
python -m unittest discover -s tests -p "test_esg_*.py"
npm run lint && npm run typecheck && npm test && npm run check:claims
npx playwright test
scripts/demo/offline.sh
DEMO_API=http://127.0.0.1:8100 node scripts/demo/rehearse.mjs --no-network --climate
gitleaks git . --config .gitleaks.toml --redact --log-opts="9765443..HEAD"
```

## Not run or not evaluated

| Item | Why |
|---|---|
| Accuracy and faults of real factories in Bangladesh | No data |
| Outside evaluation of the forecasts or of the Copilot | No evaluator |
| Fluent review of the Bangla texts | No reviewer |
| Real screen reader, iPhone, Android phone, projector | Not available |
| Firefox and the server image on the laptop | They do not start here; CI runs them |

# 14. Regression and CI

- **Commit tested:** `6d421bb387e9e5cae562c9f2acda97d4dcb82fe6`, the last commit that changes the product or a test. Only documents follow. The runs of the very last commit are listed in [pull request 14](https://github.com/akramrafid/CarbonOS/pull/14).
- **CI:** GitHub Actions, Linux, Python 3.12, PostgreSQL 16.

| Workflow | Push | Pull request 14 | Result |
|---|---|---|---|
| `esg-ci` | [51402451559](https://github.com/akramrafid/CarbonOS/actions/runs/51402451559) | [51402464760](https://github.com/akramrafid/CarbonOS/actions/runs/51402464760) | **PASS**, all 14 jobs |
| `demo-rehearsal` | [51402451641](https://github.com/akramrafid/CarbonOS/actions/runs/51402451641) | [51402464527](https://github.com/akramrafid/CarbonOS/actions/runs/51402464527) | **PASS**, all 4 jobs |
| `frontend-quality` | [51402451551](https://github.com/akramrafid/CarbonOS/actions/runs/51402451551) | [51402464405](https://github.com/akramrafid/CarbonOS/actions/runs/51402464405) | **PASS** |

The first three pushes of this phase failed in CI. What was behind it is listed under "Failures on the way".

## Results compared with P03

| Area | P03 | P04, laptop | P04, CI |
|---|---|---|---|
| Ledger service, SQLite | 621 run, 41 skipped | **726 run, 41 skipped, 0 failed** | **726 run, 42 skipped, 0 failed** |
| Ledger service, PostgreSQL 16 | 621 run, 2 skipped | **726 run, 1 skipped, 0 failed** | **726 run, 2 skipped, 0 failed** |
| JavaScript | 201 | **204 of 204** | **204 of 204** |
| Browser, desktop (Chromium) | 237 passed, 3 skipped | See below | **243 passed, 3 skipped** |
| Browser, tablet (Chromium) | 227 passed, 13 skipped | See below | **233 passed, 13 skipped** |
| Browser, phone (Chromium) | 227 passed, 13 skipped | See below | **233 passed, 13 skipped** |
| Firefox and WebKit | 130 passed, 11 skipped | Not run on this commit | **148 passed, 11 skipped** |
| Demonstration without a network | 15 of 15 in CI, 10 of 10 here | **16 of 16** | **21 of 21**, seven in each of three browsers |
| Satellite, grid, Django | 64 (3 skipped), 16, 14 | Not run on this commit | The same numbers. **Pass** |
| Service image reads 105 drawn pages | – | – | **Pass**: 1 of 596 wrong and accepted, 0 invented |
| Orchestrator | 35 | **35** | **35** |
| Lint | 0 errors, 32 warnings | 0 errors, 32 warnings | 0 errors, 32 warnings |
| Types, claims, front-end rules | Pass | **Pass** | **Pass** |

Of the tests skipped on SQLite, 40 run on PostgreSQL. The other two are the real bills, which do not exist, and in CI the text recognition test, which has a step of its own there and passes. 105 service tests are new, 3 JavaScript tests, and two browser files: `p04-documents` and `p04-copilot`.

**Browser tests on the laptop**, build of `dc933db`. Later commits changed the reader, the wizard and the wording of answers; for those the CI figures above count:

| Specs | Result |
|---|---|
| P04 documents and Copilot, phases 03R, 04A and 04B, accounting, journey, bill intake, keyboard | 54 passed, 12 skipped, 0 failed |
| All routes, language, layout, demonstration, atlas and the rest: desktop | 161 passed, 3 skipped |
| The same: tablet | All 164 done, 0 failed |
| The same: phone | 158 passed, 6 skipped |

## Is the accounting still right?

`accounting.py`, `uncertainty.py`, `energy.py`, `base_year.py`, `scope3.py`, `replay.py` and the methodology version `carbonos-ghg-scope12-1.5` have not changed since P03.

| Check | Result |
|---|---|
| Demonstration 2025–26 | 3,773.327713878 / 4,208.032 / 4,308.840 t for Scope 1, 2, 3, as before |
| Locked report 2024–25 | 12,447.300250377 t, as before |
| Mutation score of the six calculating files | 92.78 to 98.98 %, as before; limit 80 % |
| Approving a document | Changes no total until its activity is posted and approved by two people |

## Failures on the way

| What failed | Cause | Answer |
|---|---|---|
| First and second frozen question set | Real faults of the Copilot | Reported as failures, repaired, a new set each time ([09](09_ABSTENTION_AND_GROUNDING_EVALUATION.md)) |
| One test in the first PostgreSQL run of the registry | The test called an address without a person | Test corrected |
| axe: two parts of a page with the same name | Written that way in P04 | Fixed, `0cb920e` |
| First table question took 7.4 s | A PDF was opened in the web service | Fixed, `5eb6552` |
| Two browser tests: the Team page, and first figures after 11.1 s instead of 8 s | Five browsers at once on one SQLite service. Alone, ten of ten passed; with two at once both passed, first figures after 3.0 s | No change. The limit was not raised |
| **CI, first push:** service, browser and demonstration jobs | OpenCV was missing in the list of required packages; the laptop had it from earlier work | Fixed, `3db0a5a` |
| **CI, first push:** the Copilot quoted a misread bill amount | It used the raw text of the scan, also after a person had corrected it | Fixed, `973931d` |
| **CI, second push:** an amount was misread as 39,700,800,801 BDT (marked as unsure) | Older Tesseract mixed Bangla and Latin digits in one number | Such numbers are refused, `3d2efba`; the image has a newer Tesseract, `c5178f4` |
| **CI, second push:** the page asked twice for the same figure | The figure was listed as unread and as missing | Fixed, `2ab1118` |
| **CI, third push:** "Units consumed" was read as digits | The stems of large letters were erased as table lines. The laptop skipped this test, because it looked for Linux fonts only | Fixed, `e28c8c9`; the test now runs on a Mac too |
| **CI, third push:** demonstration in WebKit | WebKit reports requests that are cancelled when a page is left | The rehearsal ignores this message, only while a page is being left, `6d421bb` |
| A 50 ms limit in the extraction benchmark, twice on the busy laptop | It measured the clock: 11 ms on a quiet machine, 149 ms on a busy one. Processor time was 13 ms both times | Same limit, measured in processor time |

## Security scans

| Scan | Result |
|---|---|
| Secrets, gitleaks, all P04 commits | Nothing found. **The older history still contains the keys of C-08** |
| Packages | No known vulnerability. One advisory is ignored by a rule that was there before (`GHSA-rr9w-vmjp-9cg9`) |

## Not run or not evaluated

| Item | Why |
|---|---|
| Accuracy on real bills | No real bills |
| Independent evaluation of the Copilot | No evaluator |
| Outside language model | Not authorised |
| A real ClamAV | Not available here |
| Real screen reader, iPhone, Android phone, projector | Not available |
| Firefox on the laptop | It does not start here; CI runs it |
| Memory limit of the reading process on macOS | Works only on Linux |

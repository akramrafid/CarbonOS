# 14. Regression and CI

- **Commit tested on the laptop:** `f9f1b97e5a5cc216d7b30ffd9acc7245c81a6a8e`, the last commit that changes the product.
- **CI:** The runs start with the push of this branch. This page is completed when they have finished.

## Results compared with P03

| Area | P03 | P04, laptop | P04, CI |
|---|---|---|---|
| Ledger service, SQLite | 621 run, 41 skipped | **722 run, 42 skipped, 0 failed** | Pending |
| Ledger service, PostgreSQL 16 | 621 run, 2 skipped | **722 run, 2 skipped, 0 failed** | Pending |
| JavaScript | 201 | **204 of 204** | Pending |
| Browser, desktop (Chromium) | 237 passed, 3 skipped | See below | Pending |
| Browser, tablet (Chromium) | 227 passed, 13 skipped | See below | Pending |
| Browser, phone (Chromium) | 227 passed, 13 skipped | See below | Pending |
| Firefox and WebKit | 130 passed, 11 skipped | Not run on this commit | Pending |
| Demonstration without a network | 15 of 15 in CI, 10 of 10 here | **16 of 16** | Pending |
| Orchestrator | 35 | **35** | Pending |
| Lint | 0 errors, 32 warnings | 0 errors, 32 warnings | Pending |
| Types, claims, front-end rules | Pass | **Pass** | Pending |

Of the 42 tests skipped on SQLite, 40 run on PostgreSQL. 101 service tests are new, 3 JavaScript tests, and two browser files: `p04-documents` and `p04-copilot`.

**Browser tests on the laptop**, build of `dc933db` (the later commit changes only texts of the service):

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
| Approving a document | Changes no total until its activity is posted and approved by two people |

## Failures on the way

| What failed | Cause | Answer |
|---|---|---|
| First and second frozen question set | Real faults of the Copilot | Reported as failures, repaired, a new set each time ([09](09_ABSTENTION_AND_GROUNDING_EVALUATION.md)) |
| One test in the first PostgreSQL run of the registry | The test called an address without a person | Test corrected |
| axe: two parts of a page with the same name | Written that way in P04 | Fixed, `0cb920e` |
| First table question took 7.4 s | A PDF was opened in the web service | Fixed, `5eb6552` |
| Two browser tests: the Team page, and first figures after 11.1 s instead of 8 s | Five browsers at once on one SQLite service. Alone, ten of ten passed; with two at once both passed, first figures after 3.0 s | No change. The limit was not raised |

## Security scans

| Scan | Result |
|---|---|
| Secrets, gitleaks, all P04 commits | Nothing found. **The older history still contains the keys of C-08** |
| Packages | Pending |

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

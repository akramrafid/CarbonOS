# 01. Baseline and branch reconciliation

## Starting point

| Item | Value |
|---|---|
| Baseline | `origin/main` at `f88ac45d34230e8a9a778dbf16fd83d9e63aef30` |
| P00 documents | `1bd9beb4aed1e421a4f02a46329e3ea18ae4b286`, PR 10, open and not merged |
| P01 branch | `upgrade/carbonos-v4-p01`, started from the P00 commit |
| Merges into P01 | none |

`main` did not move during P01. PR 10 is the first commit of this branch, so merging the P01 pull request also brings in the P00 documents.

## Architecture kept

| Part | Decision |
|---|---|
| Web app | Next.js 16 and React 19, unchanged |
| Calculation | The Python engine in `inference/esg_rag` is the only one that produces ledger figures |
| Database | PostgreSQL in production; SQLite for the laptop demonstration and tests |
| ESG service | Runs alone (`inference/esg_app.py`), without PyTorch, OCR models or satellite code in memory |
| Heavy AI and satellite service | Stays separate (`inference/main.py`) |
| Django | Kept for farm records and national-list screening |
| New services or languages | none |

## Branches that were looked at

| Branch | Decision | Reason |
|---|---|---|
| `upgrade/carbonos-v3-phase-04b` (recovery work) | Kept apart, not merged | Its retrieval candidate has not passed its own evaluation. It stays disabled |
| `Asif` (PR 2) | Not merged, branch untouched, PR left open | See below |
| Other `v3` branches | Untouched | Already merged into `main` or replaced |

## PR 2: what is in it and what is already here

PR 2 has 36 commits from before the move to Next.js. Git finds none of them on `main` as the same patch, so we compared the content.

| Work in PR 2 | State on this branch |
|---|---|
| Location factor from another region is refused | Present (`SELECTED_FACTOR_OTHER_REGION`) |
| Selected market factor that does not apply is refused | Present (`MARKET_FACTOR_OTHER_MARKET` and related checks) |
| Linked evidence document must belong to the organisation | Present (`_check_source_document`, ledger and metrics) |
| Units of per-facility figures in reports | Present in another form: report schema 3 names them `_tco2e` |
| Document comparison, evidence answers with history, source inspection | Present |
| Ledger filters and pages | Present |
| Removal of an exposed weather key and browser device tokens | Present, and extended in P01 |
| `RouteErrorBoundary.jsx` | Replaced by the error pages of Next.js |
| Contract colour fixes | Replaced by the token system |
| **Pilot planner** (`PilotPlanner.jsx`, `pilotBrief.js`) | **Only in PR 2.** Builds a pilot brief in the browser from four answers. Useful for sales; not needed for P01 |
| **Extra browser tests** (13 files, for the older pages) | **Only in PR 2.** They test pages that no longer exist |
| **Showcase and transformation documents, about 70 screenshots** | **Only in PR 2.** Historical |
| **Two retrieval and report compatibility test files** | **Only in PR 2.** `test_esg_rag_quality.py` may help P04 |

**Recommendation:** keep the branch. Take the pilot planner and `test_esg_rag_quality.py` from it if P03 and P04 want them, then let the owner close PR 2.

## Two notes about commit messages

- `f2867d6` and `4aa8736` use working numbers for some defects that differ from the P00 register. The table in [12](12_P01_ACCEPTANCE_REPORT.md) uses the P00 numbers and is the reference.
- Old one-off scripts (`scripts/take_phase*`, `verify_phase*`, `run_*`) mention pages that were taken down. They are kept as history and nothing runs them.

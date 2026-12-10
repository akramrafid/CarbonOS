# 01 — Baseline and Concurrent Work Verification

## 1. Verified starting point

| Item | Value | Evidence |
| :--- | :--- | :--- |
| Reported commit | `87de42d` → `87de42d2ea8ec846d297d8f707247e27f20a8aa6` | `git rev-parse` after `git fetch --prune` |
| Contains Phase 01C | yes — `e2c6fd0` is an ancestor | `git merge-base --is-ancestor` |
| Contains Phase 02 base | yes — `23a7eb3` is an ancestor | same |
| `origin/main` at start | `e38eda7`, an ancestor of `87de42d` (0 main-only commits) | `git rev-list --left-right --count` |
| CI on `87de42d` | frontend-quality **success** ([48236092539](https://github.com/akramrafid/CarbonOS/actions/runs/48236092539)); esg-ci **success** ([48236092682](https://github.com/akramrafid/CarbonOS/actions/runs/48236092682)) — 374 browser tests passed, 10 skipped | `gh run list/view` |
| Phase 03 branch | `upgrade/carbonos-v3-phase-03` created from `87de42d` | — |

## 2. Reconciliation inventory

| Source | Content | Present in baseline? | Decision |
| :--- | :--- | :--- | :--- |
| Phase 02 (`23a7eb3..87de42d`) | Flagship site, demo, atlas, tour, pilot, SEO, evidence | yes | Keep |
| Owner `3545b3b` | Standalone Copernicus CDSE `/api/carbon/pixel-inspect` route | yes | Keep; honesty fixes in §3.3 |
| Owner `e38eda7` | Sector Reference Profiles (neutralised in Phase 02) | yes | Keep |
| `origin/integration/unify-main` (4 commits, 7–8 Dec) | Unified dMRV engines, Scope 3, dated ownership, CBAM, migration 0012 | content present (engines, tests, migrations; three ESG panels now under `src/views/platform/esg/`) | Do not merge: the only differences are two SQLite WAL files that must never be committed |
| `origin/Asif` (36 commits, 3–5 Nov) | ESG honesty, evidence authorization, factor-region checks, ledger filters | the security and accounting fixes are present (e.g. `_check_source_document` evidence authorization in `ledger.py`, `SELECTED_FACTOR_OTHER_REGION` in `accounting.py`); the branch predates the current structure | Do not merge |
| `latest-ui-haul`, `ui-overhaul`, `esg/bd-scope12-verifier-inventory`, `phase-01c` | — | 0 commits ahead | Nothing to do |

Security-sensitive change found in the inventory: the owner's pixel-inspect route (§3.3), the only new unauthenticated
route since Phase 02.

### Concurrent work during Phase 03

The owner's own tool (an Orca workspace) edited and committed in the shared working folder while Phase 03 ran:

| Commit | Content | Handling |
| :--- | :--- | :--- |
| `d098cba` | lucide → Solar duotone icons (`PremiumIcon`, `@iconify/react`) | Kept at the owner's request; Phase 03 made `nav.config` hold icon *names* so Node tests can import it |
| `7a8fdf1` | Public navbar redesign | Kept |
| `47f0db6` | Phase 03 brief + `src/config/brand.js` (written by Phase 03, committed by the owner's tool) | Kept |
| `a871ff8` | Footer wordmark CARBONZERO | Kept |

At 19:05 the owner's tool checked out `main`, fast-forwarded it to the Phase 03 branch and pushed `origin/main`
(`47f0db6`). A Phase 03 commit (`8611f69`, brand configuration) then landed on local `main` because the branch had
changed under the session; Phase 03 did not push it. With the owner's agreement, Phase 03 continued in a separate
worktree (`E:\cos-phase-03`) on `upgrade/carbonos-v3-phase-03`, fast-forwarded (never rewritten) to `a871ff8`.
Phase 03 never pushed `main`.

## 3. Baseline closure

### 3.1 The six Python failures (Phase 02: 506 passed, 6 failed)

| Test | Classification | Root cause | Resolution |
| :--- | :--- | :--- | :--- |
| `test_esg_bill_value_constraints::Migration0014UpgradeTest::…sqlite` | Test-infrastructure defect (Windows) | Engine disposed by `addCleanup` *after* `TemporaryDirectory` removed the folder; Windows cannot delete an open SQLite file. The assertions passed | Dispose inside `try/finally` (`e497144`); passes |
| `test_dmrv_provenance::test_04…` | Order-dependent (environment leak) | `inference/esg_rag/config.py` loads `inference/.env` on import; with a developer's Copernicus and Earth Engine credentials the router's engine called **live** services instead of the offline path | `tests/_offline_eo.py` hides live EO credentials from the engine under test (`e497144`) |
| `test_dmrv_satellite::test_02`, `test_03` | Order-dependent (same leak) | Expected `simulated` / `stac_live`, got `copernicus_cdse_live` | Same fix |
| `test_esg_eval_harness` ×2 | Order-dependent in the full run | Not reproducible after the fix: the exact Phase 02 prefix (grid, carbon security, all dMRV, ESG a–e) now passes, 261 tests, with production embeddings. The live EO calls were the trigger | Re-confirmed in the full run (doc 19) |

None was a genuine accounting, migration or authorization defect. No assertion was changed. CI was unaffected because
CI has no local `.env`.

### 3.2 The ten browser skips

All ten come from five Phase 02 tests that loop over seven viewports and both themes themselves, and therefore run only
on `desktop-chromium` (`desktopOnly()` in `tests/e2e/phase02-marketing.spec.ts`): internal-link resolution, axe audit,
reduced motion, overflow at seven viewports, robots/sitemap. 5 tests × 2 other projects = 10. None covers security or
accounting. Note: the CI step is named "4 viewports" while `playwright.config.ts` defines three projects.

### 3.3 Pixel inspection

* **Test adjustment (`3298320`)** — narrow: only a 503 from `/api/carbon/pixel-inspect` is excused, in one click-through.
* **Unavailable state** — was *not* truthful: with credentials missing, the map synthesised NDVI, biomass and carbon from a
  sine of the coordinates, blamed an unreachable backend and saved the values to local storage. Fixed in `4da10c3`: an
  explicit unavailable state with the real reason and no values; stored synthetic pixels are dropped.
* **Scientific labelling (`4da10c3`)** — the route reported an invented 75–95 % "confidence", treated missing indices as
  zero, invented a scene count and claimed "IPCC Tier-3 allometry". Now: no confidence value, observed cloud-free
  coverage instead, missing indices null, real catalogue counts, "uncalibrated heuristic, IPCC Tier-1 defaults".
* **Configured-credentials coverage** — `tests/js/copernicusServer.test.mjs` (6 tests, every upstream call mocked, no
  local `.env` read): configured, missing and rejected credentials, a missing index, no cloud-free pixels.
* **Security observation (open)** — the route is unauthenticated and unthrottled and spends the server's Copernicus
  quota. See doc 18.

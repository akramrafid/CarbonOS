# 00 — Phase 03 Executive Summary

**Classification: CONDITIONAL PASS** (doc 20). Branch `upgrade/carbonos-v3-phase-03`; last fully QA-verified code
`39a22a8`, final code commit `fcfd55c`; starting point `87de42d`.

## What Phase 03 delivered

An enterprise workspace with URL-addressable sections, explicit availability states and role-aware navigation; a
Command Center without invented scores; a ledger that shows the server's own calculation lineage; an Evidence Vault
that separates human review from assurance; dual-control factor governance; a Compliance Hub that never implies
verification or compliance; and a read-only Climate Copilot whose boundaries are enforced server-side.

## Scientific-integrity fixes in the completion pass

* **Atlas** now submits the analysis and renders the server's job (`/api/carbon/jobs/{id}`): null, missing, malformed
  and genuine zero are distinct; stale or replaced answers are dropped; failures say so with no figures. The sample
  dashboard (including **228,370 creditable tCO2e**), sample jobs, alerts, signatures and tasks are gone.
* The browser calculation is a separate, explicitly chosen **default-factor estimate**; its "IPCC Tier 1" label was not
  supported and was removed; it can never be exported, signed or summed into totals.
* **GEDI LiDAR**, "IPCC Tier-3", verification and certification claims were removed from the UI, the VM0047 export
  and the JCM form unless the run's provenance supports them.

## Evidence

Remote CI green on `3bc56fb` and `39a22a8` (frontend-quality; esg-ci with 403 E2E passed / 0 failed and mutation
81.93 %; phase03-qa with 0 axe violations and 0 cross-browser failures), doc 19. Local full Python run: 518 passed,
7 explained skips, 1 environment-only load error that passes in a complete environment.

## Open items (why not PASS)

Workspace mobile performance (≈ 6 s LCP) · real EO and licensed-corpus evaluation blocked · no Safari / screen-reader
testing · seven security/scientific test modules not run in CI. External blockers unchanged: hosted backend, malware
scanning, immutable storage, DB role separation, approved grid factor, licensed corpus.

## Phase 03-R (recovery checkpoint, 2026-12-14)

**Classification: CONDITIONAL PASS.** Merged to `main` by the owner as PR #8 (`55f934a`, code head `aa4c799`).

- **Evidence Vault preview:** isolated. Pages are server-rendered PNGs, and the original is a download only. It was
  independently reviewed and the findings were resolved.
- **Seven security / scientific modules:** now required in esg-ci (37 tests).
- **Browser skips:** 35 → 13. The 22 Atlas runs are restored.
- **phase03-qa:** about 25 minutes (the baseline captures had waited out a readiness marker the Phase 02 build never
  renders).
- **Atlas LIVE labels:** now follow verified run data.
- **Final CI on `aa4c799`:**
  - esg-ci 431 passed, 13 skipped, 0 failed; mutation 81.93 %.
  - axe 0 violations in 36 audits.
  - Firefox/WebKit 39 passed.
- **Still open:** mobile workspace performance (LCP ≈ 6.1 s, score 76) needs an owner decision.

## Phase 03-R Final Performance Closure (2026-12-16, commits `90a5780` & `c366d2a`)

**Classification remains CONDITIONAL PASS** on branch `upgrade/carbonos-v3-phase-03` (`main` untouched).
- **Marketplace (`/platform/marketplace`)**: **now passes** mobile 4G budget (CI Perf **99 (99–100)**, LCP **1.36 s**, TBT **105 ms**; desktop **100**).
- **Homepage (`/`) & Climate Atlas (`/carbon-monitoring`)**: pass with wide margin (CI mobile Perf **99–100**, LCP **1.21–1.66 s**; desktop **98–100**).
- **ESG workspace (`/platform/esg`, `?section=ledger`, `?section=evidence`)**: improved by **-2.26 s mobile LCP** (`6.17 → 3.90–3.92 s`), **Perf 76 → 88**, **-381 KB** transfer, **CLS 0**, Desktop **97–98** — still outside the original ≤ 2.5 s / ≥ 90 mobile budget after two bounded optimization iterations; meeting ≤ 2.5 s requires server-aware session streaming and/or root `Providers` decoupling.
- **Exact-SHA CI on `c366d2a`**: `frontend-quality` [49770014931](https://github.com/akramrafid/CarbonOS/actions/runs/49770014931), `esg-ci` [49770014848](https://github.com/akramrafid/CarbonOS/actions/runs/49770014848) (431 E2E pass / 13 skip / 0 fail, mutation 81.93 %, 7/7 security modules 37/37, Django 28, PostgreSQL + SQLite), and `phase03-qa` [49770014873](https://github.com/akramrafid/CarbonOS/actions/runs/49770014873) (36 axe audits 0 violations, 39 Firefox/WebKit pass, 36 Lighthouse runs 0 errors) — all **success**.

See `docs/carbonos-v3/phase-03-recovery/00_RECOVERY_SUMMARY.md` and `docs/carbonos-v3/phase-03-recovery/02_MOBILE_PERFORMANCE.md`.

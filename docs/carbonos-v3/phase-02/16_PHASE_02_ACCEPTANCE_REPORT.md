# 16 — Phase 02 Acceptance Report

| # | Criterion | Evidence | Status |
| :--- | :--- | :--- | :--- |
| 1 | Approved baseline verified | 01: commit, both runs, ancestry; branch from `main` with reason | PASS |
| 2 | Coherent, original visual identity | 02, 05, screenshots/after | PASS |
| 3 | Substantial improvement over the previous layout | 13 before/after; 12 performance | PASS |
| 4 | Interactive bill-to-carbon demonstration works | 06; JS + Python engine tests; E2E | PASS |
| 5 | Product previews reflect implemented functionality | 04 (real screenshots, capture manifest), 07 (claim → code table) | PASS |
| 6 | Demonstration data distinguished from observations | Demo badges, provenance contract, fictional invoice, static-atlas status, neutralised sector profiles | PASS |
| 7 | All primary CTAs work | 14; E2E checks HTTP 200 for every internal link | PASS |
| 8 | Responsive layouts verified in a real browser | 10; 42 captures, 0 px overflow; E2E at 7 viewports | PASS |
| 9 | Reduced-motion support | 09; E2E | PASS |
| 10 | No critical/serious accessibility regression | 11; 20 axe audits, 0 violations | PASS |
| 11 | Mobile LCP within target | 12; 2,262 ms median (≤ 2,500) | PASS |
| 12 | Lighthouse budgets | 12; mobile 96 (≥ 90), desktop 100 (≥ 95) medians | PASS |
| 13 | Scientific and security functionality intact | No backend/accounting/migration changes; Python 506 pass, 6 pre-existing or order-dependent (15); Django 28/28; security review: no critical/high/medium | PASS |
| 14 | Full browser E2E suite passes | Remote CI on `12a7837`: 374 passed, 10 skipped, 0 failed (local full matrix not run: memory) | PASS |
| 15 | All required remote CI jobs pass | frontend-quality and esg-ci (4 jobs) green on `12a7837` | PASS |
| 16 | Implementation and evidence committed and pushed | `origin/upgrade/carbonos-v3-phase-02`; `main` untouched by this work | PASS |

## Classification

**PASS** for Phase 02 acceptance. All sixteen criteria have evidence; every mandatory performance budget is met on the
3-run medians. Not covered and stated as limits: screen-reader walkthroughs, Firefox/Safari, field (real-user) performance.
Production deployment readiness is separate and not assessed. Phase 03 has not started.

## Remote CI on the final SHA

| Workflow | SHA | Result |
| :--- | :--- | :--- |
| frontend-quality | `12a7837` | success — https://github.com/akramrafid/CarbonOS/actions/runs/48234313978 |
| esg-ci (backend, django-backend, mutation, frontend) | `12a7837` | success — https://github.com/akramrafid/CarbonOS/actions/runs/48234314012 |

`12a7837` is the last commit with code or evidence. The commit that adds this table changes only documents 03, 15 and 16;
its own CI result is reported in the delivery report, since a document cannot record the run of the commit that contains it.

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

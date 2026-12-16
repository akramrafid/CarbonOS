# 20 — Phase 03 Acceptance Report

## Classification: **CONDITIONAL PASS**

Phase 03 delivers the enterprise workspace and closes the scientific-integrity defects found in the interim report,
with green remote CI on the final code. It is not a full PASS because required evidence is incomplete or a budget is
missed (below). Nothing regressed in accounting integrity, authorization or tenant isolation, so it is not a FAIL.
Development-phase acceptance is separate from commercial production readiness.

| Criterion | Status |
| :--- | :--- |
| Baseline verified, owner work preserved | Met (doc 01; owner commits kept; `main` never touched) |
| Baseline failures resolved or classified | Met (6/6 environment causes; 10 → 35 skips all explained, doc 19) |
| Coherent shell; improved accounting workspace; functional evidence review | Met (docs 04–07) |
| Ledger preserves authoritative calculation and approval | Met (no recalculation in the browser; server tests green) |
| Reporting represents implemented capability | Met (Compliance five steps, doc 09) |
| Copilot read-only boundaries | Met (server-side read permission, tenant scope, guardrail tests, doc 10) |
| Geospatial interfaces preserve provenance | Met (Atlas consumes the server job; claims follow lineage, doc 11) |
| Demonstration states explicit | Met (status notices, sandbox wording, demo notice in both languages) |
| Auth and tenant isolation do not regress | Met (tests green; CI gap noted in doc 18) |
| No unsupported scientific or commercial claims | Met for everything found (doc 11 §3); see limitations for demo payload key |
| Responsive and accessibility verification | Met for automated checks (axe 0 violations, 7 viewports, no overflow); manual screen-reader and Safari **not performed** |
| Performance within budgets | **Partly**: homepage and desktop met; workspace mobile **not met** (doc 16) |
| Browser workflows, scientific tests, mutation threshold | Met (E2E 403/0 failed; mutation 81.93 %) |
| Remote CI on the exact final commit | See item 23 |
| Everything committed and pushed | Met |

### Why conditional

1. Workspace mobile performance (76–77, LCP ≈ 6 s) misses the ≥ 90 / ≤ 2.5 s target; cause and a proposed
   route budget in doc 16.
2. Real external EO integration and real-corpus Copilot retrieval are BLOCKED / NOT EVALUABLE (credentials, licensed
   corpus).
3. No actual Safari or screen-reader testing (WebKit only); no field performance data.
4. Seven security / scientific test modules pass locally but are not run by CI (doc 18).

## Final delivery report (27 items)

1. **Classification** — CONDITIONAL PASS.
2. **Verified starting commit** — `87de42d2ea8ec846d297d8f707247e27f20a8aa6` (Phase 02, CI green); completion work
   resumed at `6adcbf0`.
3. **Concurrent work decisions** — owner commits `d098cba`, `7a8fdf1`, `47f0db6`, `a871ff8` and the owner's
   `6adcbf0` (NavMatch typing, phase03-qa workflow) kept; Phase 03 worked in worktree `E:\cos-phase-03`; never pushed
   `main`. The owner merged PR #7 (`3bc56fb`) into `main` on 2026-12-10 (`38323ef`) and has since added five commits
   to `main`; the commits after `3bc56fb` on this branch are not in `main` and need the owner's merge.
4. **Final branch and SHA** — `upgrade/carbonos-v3-phase-03`; last fully QA-verified code `39a22a8`; final code commit
   `fcfd55c` (evidence preview hardening) plus the results-docs commit on top (exact head SHA and its CI in the final
   delivery report).
5. **Commit list (completion work)** — `9ca31cd` provenance claims · `d49390e` Atlas server integration · `6f437c8`
   design-contract fix · `1a31053` Atlas review follow-ups · `55afd23` remaining claims · `4b85c7e` axe fixes ·
   `3bc56fb` cross-browser tests · `97c7b24` Atlas captions/badges · `8c5bc58` demo notice i18n, tCO₂e case ·
   `39a22a8` docs · `fcfd55c` evidence preview hardening · results docs (00, 19, 20). Earlier Phase 03 commits: doc 01 and `git log 87de42d..`.
6. **Remote push verification** — local and `origin/upgrade/carbonos-v3-phase-03` equal at each push (`3bc56fb`,
   `39a22a8`, final head), fast-forward only.
7. **Six Python baseline failures** — all environment causes, fixed without weakening assertions (doc 01, doc 19).
8. **Browser skips** — 35 in esg-ci, each explained; 3 in the cross-browser subset (doc 19).
9. **Brand** — CarbonOS product copy, CarbonZero artwork, no parent relationship stated; "Treeconomy" labels removed
   (doc 03).
10. **Shell** — URL sections, availability states, role-aware navigation, review queue, palette, status notices (doc 04).
11. **Command Center** — inventory with provenance, readiness checklist without a score, server-counted queues (doc 05).
12. **Carbon Ledger** — record drawer with server lineage and audit history; no browser recalculation (doc 06).
13. **Evidence Vault** — split-pane review in extractor coordinates; human review separate from assurance (doc 07).
14. **Factor governance** — dual control, synthetic never approvable, grid-factor status card (doc 08).
15. **Compliance Hub** — prepared / evidenced / reviewed internally, with verification and compliance outside CarbonOS
    (doc 09).
16. **Climate Copilot** — read-only, tenant-scoped, citation integrity and injection guardrails verified in code and
    tests (doc 10).
17. **Geospatial / MRV** — Atlas renders the server job with null-vs-zero semantics, drops stale answers, separates a
    method-limited browser estimate, and removes GEDI / Tier-3 / verification claims from UI and exports (doc 11).
18. **Registry and administration** — sandbox purchase no longer retires; exports only from server results; admin
    capabilities limited to implemented APIs, inert controls removed (docs 12, 13).
19. **Before/after screenshots** — 182 + 182 CI captures (artifact), selection and Bangla profiles in `screenshots/`
    (doc 17).
20. **Accessibility and cross-browser** — axe 0 violations in 36 audits; Firefox/WebKit 33/0 failed; no Safari or screen
    reader (docs 15, 19).
21. **Performance** — homepage mobile 95 / LCP 2.42 s, desktop 100; workspace desktop 95–97; workspace mobile 76–77 /
    ≈ 6 s (doc 16).
22. **Scientific and security regression** — doc 18: tenant isolation, RBAC, evidence authorization, locked periods,
    AI safety PASS; mutation 81.93 %; real EO and real-corpus retrieval blocked.
23. **CI run URLs** — `3bc56fb`: frontend-quality 48513277927, esg-ci 48513277936, phase03-qa 48513277913 (all
    success); `39a22a8`: frontend-quality 49092259395, esg-ci 49092259489, phase03-qa 49092259405 (all
    success); final head: see the final delivery report.
24. **Limitations and external blockers** — workspace mobile performance; real EO credentials; licensed corpus; grid
    factor; hosted backend; malware scanning; immutable storage; DB role separation; Safari / screen reader; CI does not
    run seven security/scientific modules; the owner's `/api/carbon/pixel-inspect` route is unauthenticated and
    unthrottled; the server derives RME from an assumed ±15 % band when no interval exists (doc 11 §5); the demo
    payload key `sylvera_rating`; external backlinks to `/editorial.html` not verified; the repository tracks
    `__pycache__/*.pyc` files that test runs rewrite.
25. **Documentation** — `docs/carbonos-v3/phase-03/00`–`21`, `logs/`, `screenshots/`.
26. **Local preview** — `npm ci`; `pip install -r inference/requirements-esg.txt`; start the API from `inference/`
    with `ESG_ACCESS_MODE=isolated_demo ESG_AUTH_JWT_SECRET=<32+ characters> python -m uvicorn main:app --port 8100`
    (`main:app` mounts both the ESG and carbon routers; `esg_app:app`, used by the E2E stack, has ESG only, so the Atlas
    then shows "Analysis server not connected"); then `NEXT_PUBLIC_FASTAPI_API_URL=http://127.0.0.1:8100 npm run dev`
    and open `/platform/esg` (demo workspace) and `/carbon-monitoring` (Atlas).
27. **Phase 04 scope** — doc 21 (model calibration on real plots, uncertainty method decision, credentialed EO tests,
    licensed corpus, grid factor, cited default factors).

Phase 03 stops here: no Phase 04 work, no merge into `main`, no deployment.

## Phase 03-R addendum (2026-12-14)

**Classification remains CONDITIONAL PASS.** Changes against "Why conditional" above:

| Item | Status now |
| :--- | :--- |
| 1. Workspace mobile performance | **Still open**: 76–77 and LCP ≈ 6.0–6.2 s after code-splitting. Owner decision on the route budget or the architectural change |
| 2. Real EO and licensed corpus | Unchanged (BLOCKED / NOT EVALUABLE) |
| 3. Safari and screen reader | Unchanged (NOT EVALUATED). Firefox and WebKit now cover the preview fix |
| 4. CI gap for 7 modules | **Closed**: required in esg-ci, 37 tests green |

**New this checkpoint:**

- The Evidence Vault preview finding was reopened and fixed properly (`57fdfae`).
- 22 skipped Atlas runs restored.
- The Atlas LIVE labels corrected.

**Merge:** the owner merged PR #8 into `main` (`55f934a`) and PR #9 (`e7fd718`).

## Phase 03-R Final Performance Closure addendum (2026-12-16, commits `90a5780` & `c366d2a`)

**Classification remains CONDITIONAL PASS.** All security, scientific, accounting, authorization, RBAC, tenant-isolation, mutation (81.93 %), accessibility (36 axe audits, 0 violations), cross-browser (39 Firefox/WebKit passed), desktop performance (97–100 across all 6 routes), and mobile performance on `/`, `/carbon-monitoring`, and `/platform/marketplace` (Perf 99–100, LCP 1.21–1.66 s) are green on exact code SHA `c366d2addf5a1d4a2c108d43ce8b9855c76ead9d` (`frontend-quality` `49770014931`, `esg-ci` `49770014848`, `phase03-qa` `49770014873`).

| Item | Status now |
| :--- | :--- |
| 1a. Marketplace mobile performance (`/platform/marketplace`) | **Closed**: Perf **89 → 99 (99–100 CI)**, LCP **2.11 → 1.36 s**, TBT **351–757 → 105 ms CI (81 ms local)** |
| 1b. Workspace mobile performance (`/platform/esg*`) | **Substantially improved, original 2.5 s / 90 target still unmet**: Perf **76 → 88**, LCP **6.17 → 3.90–3.92 s** (-2.26 s, -37%), transfer **-381 KB** (-43%), CLS **0**, Desktop **97–98**. Exhausted 2-iteration budget; remaining floor (~322 KB JS + client-only session bootstrap) requires an owner-approved deferral or server-aware session / shell architecture change (`02_MOBILE_PERFORMANCE.md`) |
| 2. Real EO and licensed corpus | Unchanged (BLOCKED / NOT EVALUABLE) |
| 3. Safari, screen reader, real-user field data | Unchanged (NOT EVALUATED) |
| 4. CI gap for 7 security/scientific modules | **Closed** (37/37 green in `esg-ci` `49770014848`) |

Final CI, commits and owner decisions: `docs/carbonos-v3/phase-03-recovery/00_RECOVERY_SUMMARY.md` and `docs/carbonos-v3/phase-03-recovery/02_MOBILE_PERFORMANCE.md`.

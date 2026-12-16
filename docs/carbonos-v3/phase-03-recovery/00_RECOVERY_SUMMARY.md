# 00 — Phase 03-R summary, final CI manifest and acceptance decision

## Classification: **CONDITIONAL PASS**

| Item | Result |
| :--- | :--- |
| B — Evidence Vault preview security (P0) | **PASS**: isolated, independently reviewed, findings resolved; Firefox download step NOT EVALUATED (`01`) |
| C — Enterprise mobile performance (P1) | **PARTIALLY CLOSED / WORKSPACE TARGET NOT MET**: `/platform/marketplace` now passes (Perf 99, LCP 1.36 s, TBT 105 ms); `/` and `/carbon-monitoring` pass at Perf 99–100; `/platform/esg*` improved **6.17 → 3.90 s LCP** (-37%) and **Perf 76 → 88** (+12), **-381 KB** transfer, CLS 0, Desktop 97–98, but remains outside 2.5 s / 90 pending server-aware session / shell architecture (`02`) |
| D — Seven security / scientific modules in CI (P1) | **PASS**: required step, 37 tests, green remotely (`03`) |
| E — Cross-browser QA and skip audit | **PASS** with stated limits: 35 → 13 skips (22 runs restored), Firefox and WebKit green, baseline QA step 53 → 4 min; Safari and screen reader NOT EVALUATED (`04`) |
| F — Phase 03 boundaries | **PASS**: Atlas LIVE labels now follow verified run data (`aa4c799`); other boundaries unchanged and covered by the suites below |

**Why conditional:**

1. Mobile workspace performance misses the 90 / 2.5 s target, and meeting it needs an architectural decision.
2. Actual Safari, real screen readers and real-user performance were not evaluated.
3. The Firefox in-page download could not run under automation.

No security, scientific-integrity, accounting, RBAC or tenant-isolation regression was found.

## Commits (Phase 03-R)

| Commit | Change |
| :--- | :--- |
| `3abb0f0` | merge: owner's `main` (`9c9b5e6`) into the Phase 03 branch |
| `57fdfae` | fix(security): isolate untrusted evidence document previews |
| `603db04` | ci(security): require the seven omitted modules |
| `6cf6e98` | perf(workspace): one chunk per workspace section |
| `533824c` | test(workspace): wiring check accepts code-split mounting |
| `2342004` | fix(types): optional abort signal on `esgDownloadBlob` (typecheck failure on `603db04`) |
| `fff7c01` | test(qa): skip audit, Atlas coverage restored, baseline capture fix, manifest provenance |
| `5fb3dc1` | fix(i18n): workspace header sign-out button |
| `aa4c799` | fix(atlas): LIVE labels follow verified run data |
| `0f0dae5` | docs(phase-03-r): record recovery summary, security review, and CI evidence |
| `90a5780` | perf(frontend): compile single-weight Phosphor icons, subset Bangla toggle font, and trim shell bundle |
| `c366d2a` | perf(esg): parallelize workspace bootstrap, defer offline fixtures and OIDC, and add LHR capture flags |

**Merge history:** the owner merged PR #8 (head `aa4c799`) into `main` on 2026-12-14 (`55f934a`) and PR #9 (`0f0dae5`, `e7fd718`). The Final Performance Closure commits (`90a5780`, `c366d2a`, plus this documentation commit) remain on `upgrade/carbonos-v3-phase-03` only; `main` was not modified.

## Final Performance Closure CI on code commit `c366d2addf5a1d4a2c108d43ce8b9855c76ead9d` (2026-12-16)

| Workflow | Run | Jobs | Result |
| :--- | :--- | :--- | :--- |
| frontend-quality | [49770014931](https://github.com/akramrafid/CarbonOS/actions/runs/49770014931) | `static-and-build` (`153326119270`) | **success** (lint 0 errors, typecheck, `frontend-check --area all`, colors, 74/74 contrast, `env:check`, 0 high/critical vulns, `npm test` 217/217, prod build, smoke/axe) |
| esg-ci | [49770014848](https://github.com/akramrafid/CarbonOS/actions/runs/49770014848) | `backend` (`153326118836`), `django-backend` (`153326118823`), `mutation` (`153326118325`), `frontend` (`153326118819`) | **success**: orchestrator 35 ✓ · ESG SQLite 382 ✓ · OCR 1 ✓ · Grid 16 ✓ · dMRV 71 ✓ · 7/7 security/scientific modules **37/37** ✓ · ESG PostgreSQL + Alembic 382 ✓ · Django 28 ✓ · mutation **81.93 %** (1,938 killed / 428 survived, ≥ 80 %) ✓ · `npm test` 217/217 ✓ · E2E **431 passed, 13 skipped, 0 failed** ✓ |
| phase03-qa | [49770014873](https://github.com/akramrafid/CarbonOS/actions/runs/49770014873) | `qa` (`153326119389`) | **success**: axe **36 audits (26 EN + 10 BN), 0 violations** ✓ · screenshots 182 after + 20 after-bn + 182 before, **0 overflow** ✓ · Firefox/WebKit **39 passed, 3 skipped, 0 failed** ✓ · Lighthouse below (36 runs, 0 errors) |

**Lighthouse, phase03-qa `c366d2a` (3 runs each, GitHub `ubuntu-24.04`; laboratory only)**

| Route | Mobile score (range) | Mobile LCP (range) | Mobile TBT / CLS | Mobile Size | Desktop score / LCP |
| :--- | :--- | :--- | :--- | ---: | :--- |
| `/` | **99** (98–99) | **1,661 ms** (1,661–1,662) | 80 ms / 0.0005 | 862 KB | **100** (100–100) / **413 ms** |
| `/platform/esg` | **88** (88–88) | **3,918 ms** (3,917–3,929) | 61 ms / 0 | 507 KB | **98** (98–98) / **1,048 ms** |
| `/platform/esg?section=ledger` | **88** (88–88) | **3,895 ms** (3,890–3,916) | 32 ms / 0 | 465 KB | **97** (97–97) / **1,263 ms** |
| `/platform/esg?section=evidence` | **88** (87–88) | **3,898 ms** (3,892–4,044) | 35 ms / 0 | 473 KB | **97** (97–97) / **1,278 ms** |
| `/carbon-monitoring` | **100** (100–100) | **1,211 ms** (1,211–1,211) | 40 ms / 0 | 483 KB | **98** (98–98) / **1,157 ms** |
| `/platform/marketplace` | **99** (99–100) | **1,363 ms** (1,362–1,364) | 105 ms / 0.0121 | 452 KB | **100** (100–100) / **330 ms** |

CLS ≤ 0.056 everywhere.

## Historical CI on prior code commit `aa4c799` (identical code to `main` `55f934a`)

| Workflow | Run | Result |
| :--- | :--- | :--- |
| frontend-quality | [49225113788](https://github.com/akramrafid/CarbonOS/actions/runs/49225113788) | success |
| esg-ci | [49225113677](https://github.com/akramrafid/CarbonOS/actions/runs/49225113677) | success: E2E **431 passed, 13 skipped, 0 failed**; mutation **81.93 %**; seven modules 7/7 OK; Django 28; SQLite and PostgreSQL ESG suites; migrations |
| phase03-qa | [49225113703](https://github.com/akramrafid/CarbonOS/actions/runs/49225113703) | success: axe **36 audits, 0 violations**; Firefox/WebKit **39 passed, 3 skipped**; screenshots before (`87de42d`) and after, with commit and browser recorded; Lighthouse below |

Earlier runs on the branch: `603db04` (frontend-quality and esg-ci **failed** on typecheck, fixed in `2342004`; esg-ci
backend 37/37 green). A documentation-only commit after `aa4c799` triggers frontend-quality and esg-ci again, while
phase03-qa ignores `docs/**`. Those later runs are on a docs-only change and are listed in the final report, not
here.

**Lighthouse, phase03-qa `aa4c799` (3 runs each; laboratory only)**

| Route | Mobile score | Mobile LCP | Desktop score |
| :--- | :--- | :--- | :--- |
| `/` | 92–93 | 2.41 s | 100 (LCP 0.53 s) |
| `/platform/esg` | 76 | 6.02–6.24 s | 95–96 |
| `/platform/esg?section=ledger` | 76–77 | 5.95–6.17 s | 95 |
| `/platform/esg?section=evidence` | 76–77 | 5.87–6.02 s | 95–96 |
| `/carbon-monitoring` | 98 | 1.96 s | 96–98 |
| `/platform/marketplace` | 79–89 (TBT 351–757 ms) | 2.11 s | 99 |

CLS ≤ 0.056 everywhere.

## External gates (unchanged; not claimed)

None of these is a Phase 03-R engineering item:

- Hosted backend recovery and cloud credentials.
- Licensed regulatory corpus, and real-document accuracy.
- Authorised live satellite integration (Copernicus / Earth Engine credentials).
- Malware scanning and immutable (WORM) evidence storage.
- Database role separation.
- Official domain, contact and brand decisions.
- Actual Safari and screen-reader verification.
- Real-user performance data.
- The owner's unauthenticated `/api/carbon/pixel-inspect` route.

## Owner decisions needed

1. **Mobile workspace performance:** accept the interim regression-guard route budget (`02`: Perf ≥ 85, LCP ≤ 4.2 s on `/platform/esg*` while keeping strict ≥ 90 / ≤ 2.5 s on `/`, `/carbon-monitoring`, `/platform/marketplace` and ≥ 95 on desktop), or commission the architectural change (server-aware cookie sessions + SSR workspace streaming, and/or decoupling `framer-motion` `domMax` & `i18n` Bengali bundles from root `Providers.jsx`).
2. **`/api/carbon/pixel-inspect`:** whether to require authentication and add throttling.
3. **Phase 04 may begin** once the owner accepts item 1. Nothing in the Phase 04 AI/ML scope depends on it.

# 00 — Phase 03-R summary, final CI manifest and acceptance decision

## Classification: **CONDITIONAL PASS**

| Item | Result |
| :--- | :--- |
| B — Evidence Vault preview security (P0) | **PASS**: isolated, independently reviewed, findings resolved; Firefox download step NOT EVALUATED (`01`) |
| C — Enterprise mobile performance (P1) | **NOT MET**: LCP ≈ 6.5 → ≈ 6.1 s, score 74 → 76; homepage still within budget; route budget proposed for owner approval (`02`) |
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

**Merge:** the owner merged PR #8 (head `aa4c799`) into `main` on 2026-12-14 at 06:31 UTC, as merge commit
`55f934a`. This documentation commit follows on the branch.

## Final CI on the code commit `aa4c799` (identical code to `main` `55f934a`)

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

1. **Mobile workspace performance:** accept the proposed route budget (`02`), or commission the architectural change:
   server-aware sessions, or a smaller shell bundle.
2. **Further byte savings** that touch the design system: the icon registry (~119 KB), the Bengali font on English
   pages (~106 KB), and lossless WebP logo masters (~40 KB).
3. **`/api/carbon/pixel-inspect`:** whether to require authentication and add throttling.
4. **Phase 04 may begin** once the owner accepts item 1. Nothing in the Phase 04 AI/ML scope depends on it.

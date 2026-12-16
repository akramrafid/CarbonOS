# 16 — Performance Report (laboratory only)

**Source:** phase03-qa run [48513277913](https://github.com/akramrafid/CarbonOS/actions/runs/48513277913) on
`3bc56fb`, production build (`npm run build` + `next start`), GitHub `ubuntu-24.04`, Lighthouse 13, **three runs per route
and profile**; raw results in `logs/lighthouse-3bc56fb.json`. Desktop: no throttling beyond Lighthouse's desktop preset
(40 ms RTT, 10 Mbps, CPU ×1). Mobile 4G: simulated 150 ms RTT, 1.6 Mbps, CPU ×4. These are **lab measurements; no
field (real-user) data exists** and none is claimed.

## Metrics (median and range of 3 valid runs; 0 invalid or missing)

| Route | Profile | Performance | LCP ms | CLS | TBT ms |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `/` | desktop | **100** (100–100) | 536 (530–541) | 0.003 | 9 |
| `/` | mobile 4G | **95** (94–95) | **2,415** (2,261–2,415) | 0.003 | 114 |
| `/platform/esg` | desktop | 96 (95–96) | 1,357 (1,285–1,359) | 0.058 | 0 |
| `/platform/esg` | mobile 4G | 76 (76–77) | 6,177 (5,880–6,185) | 0.006 | 63 |
| `/platform/esg?section=ledger` | desktop | 95 (95–96) | 1,412 (1,411–1,419) | 0.055 | 0 |
| `/platform/esg?section=ledger` | mobile 4G | 77 (77–77) | 5,883 (5,806–5,963) | 0.006 | 35 |
| `/platform/esg?section=evidence` | desktop | 96 (96–96) | 1,420 (1,408–1,440) | 0.002 | 0 |
| `/platform/esg?section=evidence` | mobile 4G | 77 (77–77) | 5,937 (5,881–5,956) | 0.006 | 37 |
| `/carbon-monitoring` | desktop | 97 (97–98) | 1,232 (1,188–1,257) | 0.011 | 0 |
| `/carbon-monitoring` | mobile 4G | 98 (98–100) | 1,961 (1,362–1,962) | 0.003 | 27 |
| `/platform/marketplace` | desktop | 100 (99–100) | 492 (492–494) | 0.004 | 60 |
| `/platform/marketplace` | mobile 4G | 87 (77–87) | 2,110 (2,109–2,113) | 0.018 | 426 |

## Review against budgets

| Budget | Target | Result | Verdict |
| :--- | :--- | :--- | :--- |
| Homepage mobile LCP | ≤ 2.5 s | 2,415 ms median (max 2,415) | **PASS** (narrow margin) |
| Homepage mobile performance | ≥ 90 | 95 | **PASS** |
| Homepage desktop performance | ≥ 95 | 100 | **PASS** |
| Homepage CLS | ≤ 0.1 | 0.003 | **PASS** |
| Workspace desktop performance | ≥ 95 | 95–97 on all workspace routes | **PASS** |
| Workspace CLS | ≤ 0.1 | ≤ 0.058 | **PASS** |
| Workspace mobile performance / LCP | ≥ 90 / ≤ 2.5 s | 76–77 / ≈ 5.9–6.2 s on `/platform/esg*` | **FAIL** |
| Atlas mobile | ≥ 90 / ≤ 2.5 s | 98 / 1,961 ms | PASS |
| Marketplace (sandbox) mobile | ≥ 90 | 87 (77–87), TBT 426 ms | FAIL (sandbox route) |

### Why the workspace misses on mobile

The workspace's LCP element appears only after the client opens an isolated demo session and loads reference data
(organisation, periods, facilities, factors, activities: about ten API calls) under 150 ms simulated RTT and a 4× CPU.
Phase 03 deliberately mounts sections only after reference data exists (`7a1ccc2`, a correctness fix). Bringing this
under 2.5 s needs server-rendered first content or a single bootstrap call, an architectural change not attempted in
Phase 03. **Proposed route-specific budget** (for the owner to adopt or reject): desktop ≥ 95 (met); mobile LCP of the
data-bearing view ≤ 4.0 s with a server-rendered shell; until then the mobile figure above stands as a recorded gap.

### Variance observed

The previous QA run (`6adcbf0`, same homepage code) measured homepage mobile performance 89 (87–90) with TBT 281 ms;
this run measured 95 (94–95) with TBT 114 ms. A third run on `39a22a8` measured 95 (93–95), LCP 2,412 ms, workspace mobile 77, marketplace mobile 78 (77–89).
Homepage results therefore vary by a few points between CI runners;
the budget is met on this run but with little headroom. A bundle check found the homepage's largest client chunk
(≈ 51 KB gzip) is the full Solar icon set because `PremiumIcon.jsx` is a `'use client'` module whose exports cannot be
tree-shaken. A per-icon split was built and measured; it did not shrink the chunk for that reason and was **not
committed** (it would also conflict with the owner's newer icon work on `main`). Recorded as a Phase 04/05 item.

### Baselines

* Phase 02 homepage (`87de42d`): mobile 96, LCP 2,262 ms, TBT 83 ms (doc phase-02/12). Phase 03 stays within budget.
* Phase 01A workspace figures (`phase-01a/logs/lighthouse-baseline.json`, single run, different environment, workspace then
  rendered a signed-out page) are **not comparable** and are not used as a regression baseline.

## Decision

Homepage budgets: met. Workspace desktop: met. Workspace mobile and marketplace mobile: **not met**; recorded as open
performance gaps with cause and a proposed route budget. This contributes to the CONDITIONAL classification in doc 20.

## Phase 03-R update

**Optimisation:** each workspace section now loads as its own chunk (`6cf6e98`).

**phase03-qa on `aa4c799`, mobile:**

| Route | Score | LCP |
| :--- | :--- | :--- |
| `/platform/esg` | 76 | 6.02–6.24 s |
| `/platform/esg?section=ledger` | 76–77 | 5.95–6.17 s |
| `/platform/esg?section=evidence` | 76–77 | 5.87–6.02 s |
| Homepage | 92–93 | 2.41 s |

Desktop: workspace 95–96, homepage 100.

**Diagnosis (measured):** the LCP is the demo notice. It waits for about 930 KB of critical-path bytes (JS, fonts,
logo PNGs) before the client session can render, not for the session request itself. Target not met. Proposed route
budget, remaining byte savings and the architectural option are in `docs/carbonos-v3/phase-03-recovery/02_MOBILE_PERFORMANCE.md`.

## Phase 03-R Final Performance Closure update (2026-12-16, commits `90a5780` & `c366d2a`)

**Optimisations applied (2 bounded iterations):** single-weight compiled Phosphor icons with 28-icon synchronous nav subset, 2.0 KB `Noto Sans Bengali Toggle` font subset on English pages, lazy-loaded hidden desktop `BrandLogo` PNGs, lazy `NotFoundClient` / desktop-only slim `Footer` / closed overlays / `oidc-client-ts` / `esgOfflineHandler.js`, deferred post-load viewport prefetching (`routePrefetch.js`, `MobileTabBar`), parallelized ESG bootstrap + CORS-simple demo session + `<link rel="preconnect">`, and marketplace `content-visibility: auto` + dynamic modals.

**Remote CI (`phase03-qa` [49770014873](https://github.com/akramrafid/CarbonOS/actions/runs/49770014873) on `c366d2a`, GitHub `ubuntu-24.04`, 3 runs each, 0 errors; laboratory only):**

| Route | Mobile Perf (median, range) | Mobile LCP (median, range) | Mobile TBT | Mobile CLS | Desktop Perf (median, range) | Budget Verdict |
| :--- | :--- | :--- | ---: | ---: | :--- | :--- |
| `/` | **99** (98–99) | **1,661 ms** (1,661–1,662) | 80 ms | 0.0005 | **100** (100–100) | **PASS** |
| `/carbon-monitoring` | **100** (100–100) | **1,211 ms** (1,211–1,211) | 40 ms | 0 | **98** (98–98) | **PASS** |
| `/platform/marketplace` | **99** (99–100) | **1,363 ms** (1,362–1,364) | 105 ms | 0.0121 | **100** (100–100) | **PASS** (closed!) |
| `/platform/esg` | **88** (88–88) | **3,918 ms** (3,917–3,929) | 61 ms | 0 | **98** (98–98) | **UNMET (mobile)** |
| `/platform/esg?section=ledger` | **88** (88–88) | **3,895 ms** (3,890–3,916) | 32 ms | 0 | **97** (97–97) | **UNMET (mobile)** |
| `/platform/esg?section=evidence` | **88** (87–88) | **3,898 ms** (3,892–4,044) | 35 ms | 0 | **97** (97–97) | **UNMET (mobile)** |

Local frozen Windows 11 comparable measurements (`0f0dae5` baseline vs `c366d2a` final) are saved in `logs/lighthouse-phase03r-baseline-0f0dae5-mobile.json` and `logs/lighthouse-phase03r-closure-c366d2a.json`, and analyzed in `docs/carbonos-v3/phase-03-recovery/02_MOBILE_PERFORMANCE.md`. All desktop budgets and mobile `/`, `/carbon-monitoring`, and `/platform/marketplace` budgets now pass; `/platform/esg*` mobile improved by -2.26 s LCP and +12 score points (76 → 88) and remains open pending a server-aware session / shell architecture decision.

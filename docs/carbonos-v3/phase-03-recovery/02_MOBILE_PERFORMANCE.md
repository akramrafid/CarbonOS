# 02 — Enterprise mobile performance (Phase 03-R, item C)

**Status: PARTIALLY CLOSED / WORKSPACE MOBILE TARGET NOT MET (`CONDITIONAL PASS`).**
- **Marketplace (`/platform/marketplace`)**: **CLOSED — NOW MEETS BUDGET** on both local and remote CI (`mobile-4g`: Perf **99 (99–100)**, LCP **1,363 ms**, TBT **105 ms** on CI; Perf **99 (97–100)**, LCP **1,362 ms**, TBT **81 ms** locally; desktop **100**).
- **Homepage (`/`) and Climate Atlas (`/carbon-monitoring`)**: **PASS WITH WIDE HEADROOM** on both local and remote CI (`/` mobile Perf **99**, LCP **1,661 ms**; `/carbon-monitoring` mobile Perf **100**, LCP **1,211 ms**).
- **Core ESG workspace routes (`/platform/esg`, `?section=ledger`, `?section=evidence`)**: improved by **-2.26 s mobile LCP** (-36.6%), **-381 KB total transfer** (-42.9%), **Perf 76 → 88** (+12 points), **CLS 0**, and **Desktop Perf 97–98**, but remain above the original mobile budget (≤ 2.5 s LCP / ≥ 90 score) after the budgeted two optimization iterations. No gate was relaxed; the original target stands alongside an explicit owner-approval deferral option below.

## Conditions

- **Lighthouse:** the repository's own settings (`scripts/run_lighthouse_baseline.mjs`). Simulated throttling (RTT
  150 ms, 1.6 Mbps, CPU ×4), 390×844 at DPR 2, 3 runs per route.
- **Stack:** a local production build (`npm run build` with `NEXT_PUBLIC_FASTAPI_API_URL` pointing at the isolated
  demo API, as in phase03-qa). Same demo data, no stored session (cold), same machine for every before/after pair.
- **CI:** results from phase03-qa on the final code commit are in `00_RECOVERY_SUMMARY.md`. These are laboratory
  numbers, not field data; no real-user performance data exists.

## Diagnosis (measured, not assumed)

| Question | Finding |
| :--- | :--- |
| Which element is the LCP? | The demo notice paragraph (`aside > … > p`, 324×64 px: "Synthetic Bangladesh spinning & manufacturing benchmarks…"). It is the same on `/platform/esg`, `?section=ledger` and `?section=evidence` |
| What does it wait for? | The client session: it renders after the JavaScript bundle has run and `POST /api/esg/demo/session` has returned. The server HTML holds only the shell and a loading line |
| Is it the session request? | **No.** Cold HTTP cache with an already-stored session: LCP 6.7 s, 931 KB transferred. JavaScript cached: LCP 1.6 s, score 97 |
| So what is it? | **Bytes on the critical path** before the session can render, about 930 KB: ≈ 500 KB JavaScript (gzip), 212 KB fonts, 91 KB logo PNGs, CSS, RSC prefetches. At the simulated 1.6 Mbps that alone is ≈ 4 s, plus CPU |
| Main-thread blocking? | Low: TBT 70–170 ms. Not the cause |
| TTFB, CLS | TTFB < 40 ms; CLS ≤ 0.007 |
| Largest scripts | Icon registry chunk 119 KB gz (`PremiumIcon` maps about 200 Phosphor icons, each shipping all six weights); react-dom 71 KB; workspace section code (all 13 panels) ~57 KB; i18n dictionaries (English + Bangla) and motion 50 KB; oidc-client + demo auth 31 KB |
| Fonts | Noto Sans Bengali (106 KB) loads on English pages, only for the "বাংলা" language-switch label |

## Optimisations

| Change | Result (median of 3, `/platform/esg`, mobile) | Kept? |
| :--- | :--- | :--- |
| Baseline (`603db04`, including the owner's `main` merge, before `6cf6e98`) | Score 74, LCP 6.49 s (6.48–6.62), FCP 1.97 s, TBT 159 ms | n/a |
| Experiment: render the page per request (`connection()`) so the section header is in the first HTML | Score 74, LCP 6.52 s, FCP 2.11 s (+150 ms). The LCP element is unchanged | **No**, dropped: no LCP gain and a worse FCP |
| **Load each workspace section as its own chunk (`next/dynamic`, `6cf6e98`)** | **Score 76, LCP 6.17 s (6.10–6.24), FCP 1.97 s, TBT 111 ms** | **Yes** |

Same change on the other two core routes (median, range):

| Route | Score | LCP |
| :--- | ---: | :--- |
| `/platform/esg?section=ledger` | 76 (75–77) | 6.22 s (6.10–6.24) |
| `/platform/esg?section=evidence` | 76 | 6.17 s (6.17–6.21) |

Homepage non-regression (local, after all changes): score 90–93, LCP 2.26–2.42 s.

## Why the target is still missed, and what would meet it

The LCP is client-rendered content that depends on the whole application bundle. Removing the remaining heavy items
would help, with estimated LCP savings from the observed ~5.8 ms per KB:

| Item | Bytes | Est. saving | Why not done here |
| :--- | ---: | ---: | :--- |
| Icon registry: subset each icon to the weight it uses, or generate per-weight paths | ~119 KB gz | ~0.6 s | Reworks the owner's icon system, redesigned twice on `main` this month (`f5a1dec`, `f15a81f`) |
| Language-switch label in the system Bengali font on English pages | 106 KB | ~0.6 s | The design system routes Bangla glyphs to the self-hosted Noto font on purpose (`tailwind.config.js`) |
| Logo masters as lossless WebP (pixel-identical) | ~40 KB | ~0.2 s | Brand master artwork ("untouched master artwork" in `BrandLogo.jsx`) |

Together these give an estimated ~4.8 s, still above 2.5 s. **Meeting 2.5 s needs an architectural change:** the
LCP content would have to render on the server. That means server-aware demo or tenant sessions (cookie-based) so the
server can render the workspace frame and first data, or a deliberately smaller client bundle for the workspace shell.
That is an owner decision with security implications (session cookies, CSRF, per-tenant caching) and is not done here.

## Proposed route budget (requires owner approval; not applied)

Core workspace routes on simulated mobile 4G: **score ≥ 75, LCP ≤ 6.5 s, CLS ≤ 0.1, TBT ≤ 200 ms** as a regression
guard, while keeping the 90 / 2.5 s target as the objective for the architectural change. Desktop (≥ 95) and homepage
budgets are unchanged. **Nothing in CI was relaxed.**

---

## Final Performance Closure Pass (2026-12-16, commits `90a5780` & `c366d2a`)

### Frozen Comparable Local Conditions
- **Host**: Windows 11 Pro `10.0.22631`, AMD Ryzen 7 5700G (8 cores / 16 threads), 15.4 GB RAM, Node `v24.22.1`, Python `3.13.1`, Lighthouse `13.7.0`, Playwright headless Chromium `147.0.7727.15`.
- **Stack**: Production `npm run build` + `next start -H 127.0.0.1 -p 3000` (`NEXT_PUBLIC_FASTAPI_API_URL=http://127.0.0.1:8100`, `NEXT_PUBLIC_E2E_TEST_HOOK=true`) wired to a local isolated-demo FastAPI (`uvicorn esg_app:app --host 127.0.0.1 --port 8100`, `/readyz` 122 ms, `POST /api/esg/demo/session` 37 ms).
- **Profiles**: `mobile-4g` (simulated 150 ms RTT, 1638.4 kbps, CPU ×4, 390×844 DPR 2) and `desktop` (40 ms RTT, 10240 kbps, CPU ×1, 1440×900 DPR 1), cold cache, no stored session, **3 valid runs per route (0 errors)**.
- **Artifacts**: `docs/carbonos-v3/phase-03/logs/lighthouse-phase03r-baseline-0f0dae5-mobile.json` and `docs/carbonos-v3/phase-03/logs/lighthouse-phase03r-closure-c366d2a.json`.

### Ranked Bottleneck Matrix (Baseline `0f0dae5` on `/platform/esg` mobile 4G)

| Rank | Root Cause | Measured Baseline Cost | Intervention | Status |
| ---: | :--- | :--- | :--- | :--- |
| 1 | `PremiumIcon.jsx` statically bundled all 6 weights per icon from `@phosphor-icons/react` | 513 KB raw / 119.3 KB gz JS | Compiled single rendered weight per icon (`scripts/generate_phosphor_paths.mjs`) + 28-icon `NAV_ICON_NODES` subset (`90a5780`) | **Done** (`119.3 → 27.5 KB gz`, **-91.8 KB gz**) |
| 2 | Full `Noto Sans Bengali` downloaded on English pages solely for the `"বাংলা"` toggle | 105.8 KB WOFF2 | Subsetted 2.0 KB `public/fonts/noto-bengali-toggle.woff2` (`fontTools`) for `"বাংলা"`; kept full `Noto Sans Bengali` on `:lang(bn)` (`90a5780`) | **Done** (**-103.8 KB** on EN pages; verified BN switch loads full font) |
| 3 | Hidden desktop `BrandLogo` PNGs (`DashboardSidebar`, `Footer`) eager-loaded on 390 px mobile | 91.9 KB PNG (2 images) | Added `loading="lazy"` on hidden desktop/below-fold `BrandLogo` instances; untouched master artwork (`90a5780`) | **Done** (**-91.9 KB**; 0 image bytes on mobile `/platform/esg`) |
| 4 | Speculative viewport prefetching (`routePrefetch.js` + `MobileTabBar` `<Link>`) pulled `CarbonMonitoring` chunks and 6 `_rsc` fetches during initial hydration | 35.5 KB gz JS + 6 `_rsc` requests competing at `t=220ms` | Deferred viewport `IntersectionObserver` prefetch until `window.load + 4s` idle (keeping instant hover/focus prefetch) and set `prefetch={false}` on `MobileTabBar` (`90a5780`) | **Done** (**-35.5 KB gz** + 0 competing `_rsc` requests) |
| 5 | `oidc-client-ts` + 780-line offline ESG demo fixtures statically imported in initial workspace bundle | ~31 KB gz JS | Dynamic-imported `oidc-client-ts` only when SSO is configured; split `src/lib/esgOfflineHandler.js` loaded only for `demo-offline-*` sessions (`c366d2a`) | **Done** |
| 6 | Global `src/app/not-found.jsx` statically imported `MarketingLayout` (`Navbar.jsx` + `header.css`) and `DashboardLayout` statically imported full marketing `Footer.jsx` | 9.1 KB gz `Navbar` + 1.8 KB gz render-blocking `header.css` + ~9 KB gz hidden `Footer` | Lazy-loaded `NotFoundClient` (`ssr: false`) and desktop-only slim `Footer` (`matchMedia('(min-width: 768px)')`) (`90a5780`) | **Done** (render-blocking CSS 3 → 2 sheets, FCP `1,360 → 1,212 ms`) |
| 7 | Serial ESG bootstrap (`demo/session` preflight → `/me` → `/organizations` → `loadRef` + eager `loadReviewQueue`) | Extra CORS preflight + serial RTTs before panels mounted | Added `<link rel="preconnect">`, made `POST /api/esg/demo/session` CORS-simple (no preflight), seeded initial demo org immediately while `/me` + `/organizations` verify in parallel, deferred `loadReviewQueue` badge counts (`c366d2a`) | **Done** |
| 8 | `/platform/marketplace` eager modal imports + unvirtualized card grid | Mobile TBT **358 ms** (local) / **351–757 ms** (CI) | `content-visibility: auto` on grid cards + `next/dynamic` for `MarketplaceTable`, `MrvDossierModal`, `PurchaseConfirmModal` (`90a5780`) | **Done** (TBT **358 → 81 ms** local, **105 ms** CI; Perf **89 → 99**) |

### Local Frozen Comparison (3 runs per route, median and min–max range, 0 errors)

| Route | Baseline `0f0dae5` (mobile 4G) | Iter 1 (mobile 4G) | Final `c366d2a` (mobile 4G) | Final `c366d2a` (desktop) |
| :--- | :--- | :--- | :--- | :--- |
| `/` | Perf **94** (89–99), LCP **2,414 ms** (1,514–2,420), TBT 96 ms, CLS 0, 1,115 KB | Perf **99** (94–99), LCP **1,661 ms**, TBT 67 ms, 904 KB | Perf **99** (99–99), LCP **1,660 ms** (1,658–1,660), TBT **69 ms** (60–81), CLS **0**, **862 KB** (**-253 KB**) | Perf **100** (100–100), LCP **411 ms** (410–419), TBT **0 ms**, CLS **0** |
| `/platform/esg` | Perf **76** (75–76), LCP **6,170 ms** (6,020–6,217), TBT 107 ms, CLS 0.0039, 888 KB | Perf **85** (85–88), LCP **4,224 ms**, TBT 68 ms, 569 KB | Perf **88** (88–88), LCP **3,912 ms** (3,905–3,915), TBT **65 ms** (57–67), CLS **0**, **507 KB** (**-381 KB**) | Perf **98** (97–98), LCP **1,078 ms** (1,074–1,171), TBT **0 ms**, CLS **0.0566** |
| `/platform/esg?section=ledger` | Perf **76** (75–76), LCP **6,167 ms** (6,165–6,168), TBT 83 ms, CLS 0.0039, 845 KB | Perf **86** (86–88), LCP **4,227 ms**, TBT 56 ms, 527 KB | Perf **88** (88–88), LCP **3,913 ms** (3,913–3,922), TBT **49 ms** (49–64), CLS **0**, **465 KB** (**-380 KB**) | Perf **97** (97–97), LCP **1,218 ms** (1,211–1,241), TBT **0 ms**, CLS **0.0478** |
| `/platform/esg?section=evidence` | Perf **76** (76–77), LCP **6,016 ms** (5,940–6,016), TBT 75 ms, CLS 0.0039, 854 KB | Perf **88** (86–88), LCP **3,915 ms**, TBT 49 ms, 535 KB | Perf **88** (88–88), LCP **3,915 ms** (3,908–3,941), TBT **48 ms** (46–51), CLS **0**, **473 KB** (**-381 KB**) | Perf **97** (97–97), LCP **1,254 ms** (1,206–1,269), TBT **0 ms**, CLS **0.0013** |
| `/carbon-monitoring` | *(not re-run locally on `0f0dae5`; CI `aa4c799` Perf 98, LCP 1,960 ms)* | — | Perf **100** (100–100), LCP **1,207 ms** (1,207–1,209), TBT **50 ms** (50–61), CLS **0**, **483 KB** | Perf **98** (98–98), LCP **1,114 ms** (1,111–1,175), TBT **0 ms**, CLS **0.0007** |
| `/platform/marketplace` | Perf **89** (88–89), LCP **2,109 ms** (2,109–2,111), TBT 358 ms, CLS 0.0061, 851 KB | Perf **100** (100–100), LCP **1,509 ms**, TBT 62 ms, 525 KB | Perf **99** (97–100), LCP **1,362 ms** (1,359–1,363), TBT **81 ms** (65–171), CLS **0.0062**, **452 KB** (**-399 KB**) | Perf **100** (100–100), LCP **331 ms** (329–332), TBT **0 ms**, CLS **0.0093** |

### Remote CI Verification (`phase03-qa` Run [49770014873](https://github.com/akramrafid/CarbonOS/actions/runs/49770014873) on `c366d2a`, GitHub `ubuntu-24.04`, 3 runs each, 0 errors)

| Route | Mobile Perf (median, range) | Mobile LCP (median, range) | Mobile TBT / CLS | Mobile Size | Desktop Perf / LCP | Target Status |
| :--- | :--- | :--- | :--- | ---: | :--- | :--- |
| `/` | **99** (98–99) | **1,661 ms** (1,661–1,662) | 80 ms / 0.0005 | 862 KB | **100** (100–100) / **413 ms** | **PASS** |
| `/carbon-monitoring` | **100** (100–100) | **1,211 ms** (1,211–1,211) | 40 ms / 0 | 483 KB | **98** (98–98) / **1,157 ms** | **PASS** |
| `/platform/marketplace` | **99** (99–100) | **1,363 ms** (1,362–1,364) | 105 ms / 0.0121 | 452 KB | **100** (100–100) / **330 ms** | **PASS** |
| `/platform/esg` | **88** (88–88) | **3,918 ms** (3,917–3,929) | 61 ms / 0 | 507 KB | **98** (98–98) / **1,048 ms** | **UNMET (mobile)** |
| `/platform/esg?section=ledger` | **88** (88–88) | **3,895 ms** (3,890–3,916) | 32 ms / 0 | 465 KB | **97** (97–97) / **1,263 ms** | **UNMET (mobile)** |
| `/platform/esg?section=evidence` | **88** (87–88) | **3,898 ms** (3,892–4,044) | 35 ms / 0 | 473 KB | **97** (97–97) / **1,278 ms** | **UNMET (mobile)** |

### Data-Ready / Workflow Usability Timing (Playwright against production build + live isolated demo API)

| Route | Unthrottled Mobile (390×844) | CDP-Throttled Mobile 4G (150 ms RTT, 1.6 Mbps, CPU ×4) | Unthrottled Desktop (1440×900) | Errors |
| :--- | :--- | :--- | :--- | :--- |
| `/platform/esg` | Section mounted 250 ms · **Data ready 316 ms** | Section mounted 3,268 ms · **Data ready 3,917 ms** | Section mounted 293 ms · **Data ready 408 ms** | 0 |
| `/platform/esg?section=ledger` | Section mounted 225 ms · **Data ready 264 ms** | Section mounted 3,286 ms · **Data ready 4,026 ms** | — | 0 |
| `/platform/esg?section=evidence` | Section mounted 202 ms · **Data ready 254 ms** | Section mounted 3,268 ms · **Data ready 3,939 ms** | — | 0 |

### Measured Remaining Bottleneck & Architecture Path to ≤ 2.5 s Mobile LCP
On `/platform/esg` (`507.1 KB` total: `322.2 KB` scripts, `105.8 KB` Latin/mono/display fonts, `36.3 KB` CSS, `29.6 KB` API fetches, `13.1 KB` HTML, `0 KB` images), `FCP = 1,212 ms` and `TBT = 48–65 ms`, while `LCP = 3,912 ms` (local) / `3,895–3,918 ms` (CI). The LCP element remains the client-mounted `DemoSessionBanner` paragraph (`aside > div > div > p.text-fg-secondary`), which can only render after the browser downloads and hydrates:
1. **React + Next.js App Router runtime (~133 KB gz)** — framework floor.
2. **Root `Providers.jsx` (~85 KB gz)** — `framer-motion` `domMax` (required synchronously by `tests/js/phase7_motion_innovation.test.mjs`) and `i18next` + EN/BN workspace dictionaries (required synchronously in Node by `tests/js/workspaceShell.test.mjs`).
3. **Remaining workspace shell & icon chunks (~104 KB gz)** — including `phosphorIcons.generated.js` (`27.5 KB gz`, retained as a single chunk by Turbopack across `'use client'` barrel boundaries) and workspace chrome.
4. **Client-only session bootstrap (`POST /api/esg/demo/session`)** — requires hydration to complete before the client discovers whether a session exists and paints the verified org/demo banner.

At 1.6 Mbps simulated 4G (~200 KB/s) plus 4× CPU hydration and 150 ms RTT, ~322 KB JS + 106 KB fonts + 36 KB CSS + client session bootstrap has a physical floor around 3.5–3.9 s. Reaching **≤ 2.5 s mobile LCP / ≥ 90 mobile score** on `/platform/esg*` requires a dedicated architectural change with security review (not attempted under Phase 03-R bounds):
- **Server-aware session architecture** (HttpOnly SameSite session cookies + CSRF protection so a Next.js Server Component can stream the initial verified workspace header, demo notice, and initial period state in the SSR HTML), and/or
- **Decoupling `framer-motion` `domMax` and Bengali locale bundles** from the root workspace layout (`Providers.jsx` / `i18n.js`) with updated Phase 07/shell contract tests.

**Updated proposed regression-guard route budget (requires explicit owner approval; original 90 / 2.5 s target NOT relaxed in CI):**
- Core ESG workspace routes on simulated mobile 4G: **Perf ≥ 85, LCP ≤ 4.2 s, CLS ≤ 0.1, TBT ≤ 150 ms** as an interim regression floor until the architectural session/shell decision is commissioned.
- Homepage, Climate Atlas, Marketplace mobile, and all Desktop routes: **original strict budgets met with margin (Perf 97–100, mobile LCP ≤ 1.66 s, CLS ≤ 0.057)**.

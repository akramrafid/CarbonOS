# 02 — Enterprise mobile performance (Phase 03-R, item C)

**Status: NOT MET.** The core workspace routes improved but remain above the budget (mobile LCP ≤ 2.5 s, score ≥ 90).
The homepage still meets its budget. No gate was changed; a route budget is proposed below for the owner's decision.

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

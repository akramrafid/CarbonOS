# 12 — Performance Budget and Results

## 1. Method

Unchanged Phase 01C runner and profiles (`scripts/run_lighthouse_baseline.mjs`): production build (`next build` +
`next start`), headless Chromium via Playwright, Lighthouse 13. Desktop: 1440×900, 40 ms RTT, 10 Mbps, no CPU
slowdown. Mobile 4G: 390×844 @2x, simulated 150 ms RTT, 1.6 Mbps, 4× CPU slowdown. Three runs per route and profile;
median and range reported. These are **laboratory** results on one Windows machine, not field data.
Logs: `logs/lighthouse-after.json` (+ `.txt`); baselines in `logs/lighthouse-baseline-*.json`.

## 2. Budgets

| Budget | Target | Source |
| :--- | :--- | :--- |
| Mobile LCP | ≤ 2.5 s (stretch ≤ 1.8 s) | Brief (mandatory) |
| CLS | ≤ 0.1 | Brief |
| Mobile performance | ≥ 90 | Brief |
| Desktop performance | ≥ 95 | Brief |
| Homepage document (gzip) | ≤ 30 KB | Set in this phase after finding 79 KB |
| Homepage client JS | no new library; geometry never in JS | Set in this phase |

## 3. Results (final build, `e0dd2ec`)

| Route | Profile | Performance median (range) | LCP median (range) | TBT median | CLS median (range) | Transfer |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `/` | Desktop | **100** (83–100) | **516 ms** (513–921) | 3 ms | 0.0001 (0.0001–0.328) | 1,011 KB |
| `/` | Mobile 4G | **96** (96–96) | **2,262 ms** (2,260–2,263) | 83 ms | 0.0132 | 932 KB |
| `/solutions` | Desktop | 100 | 452 ms | 0 ms | 0.0258 | 997 KB |
| `/solutions` | Mobile 4G | 97 | 2,109 ms | 24 ms | 0 | 966 KB |
| `/pilot` | Desktop | 100 | 451 ms | 0 ms | 0 | 1,007 KB |
| `/pilot` | Mobile 4G | 97 | 2,109 ms | 20 ms | 0.0306 | 987 KB |

The single desktop outlier (score 83, CLS 0.328, LCP 921 ms) was the first run after server start; four further desktop
runs measured CLS 0.0001 each (the only shift: a 0.0001 nudge of the hero caption). It is reported, not removed.
**All mandatory budgets are met on the medians**; the mobile LCP stretch goal (≤ 1.8 s) is not.

### Before and after (homepage)

| | Baseline `23a7eb3` | Phase 01C `e2c6fd0` (re-measured) | Phase 02 `e0dd2ec` |
| :--- | :--- | :--- | :--- |
| Desktop | 83, then `NO_LCP` ×2 | `NO_LCP` ×3 | **100** (LCP 516 ms) |
| Mobile 4G | 89, 86, `NO_LCP` (LCP ≈ 2.8–2.95 s) | 84 once, `NO_LCP` ×2 (LCP 3.1 s) | **96** (LCP 2,262 ms) |
| Transfer (mobile) | 1,208 KB | 1,109 KB | 932 KB |

## 4. What made the difference

1. No preloader and a static, never-animated H1: the LCP paints at first render.
2. Geometry as cached images. The first Phase 02 build rendered the globe and atlas as inline server SVG; App Router
   serialises server output twice (HTML and the RSC flight payload), so the document was **276 KB raw / 79 KB gzip** and
   mobile LCP (= FCP) was **2,561 ms**, over budget. The generator now writes `public/marketing/geo/*.svg`; the globe is
   preloaded (`fetchPriority: high`), the atlas images are lazy. Document: **150 KB raw / 24 KB gzip**; mobile LCP
   **2,262 ms**.
3. CSS-only motion (no GSAP or new libraries on the homepage); MapLibre and Leaflet are not loaded on public pages.
4. Product-tour screenshots are lazy AVIF/WebP with `srcset`; one 55–75 KB image per opened tab.

## 5. Remaining opportunities (Phase 03)

- The shared header loads the owner's master logo PNG (`/logo-light.png`, 64 KB, 921×203) on every page; a resized
  derivative of the same artwork would save ~55 KB on mobile.
- Render-blocking global CSS (≈ 37 KB in three files) is shared with the enterprise app.
- `framer-motion` LazyMotion `domMax` is loaded globally by `Providers` for route transitions.

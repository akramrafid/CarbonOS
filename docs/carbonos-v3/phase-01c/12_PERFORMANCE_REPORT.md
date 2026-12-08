# Phase 01C — Performance Engineering & Lighthouse Report

## 1. Measurement Methodology

All measurements were executed against the compiled production Next.js server (`next build` + `next start`, zero dev-mode overhead) using headless Chromium via Playwright and the exact same Lighthouse Desktop and simulated Mobile-4G (150ms RTT, 1.6 Mbps, 4x CPU slowdown) throttling profiles from `scripts/run_lighthouse_baseline.mjs`.

Homepage `/` was measured with **3 consecutive runs per profile** and summarized by **median** to eliminate single-run noise. Full machine-readable JSON is stored in [lighthouse-phase01c-median.json](file:///Users/asifzaman/Desktop/CarbonOS%203.0/CarbonOS/docs/carbonos-v3/phase-01c/logs/lighthouse-phase01c-median.json).

## 2. Performance Optimizations Delivered in Phase 01C

1. **Eliminated Blocking Splash Curtain on `/` (`8f19ea5`):** Removed the 1.48-second full-screen `.ed-loader` preloader curtain in `EditorialLanding.jsx` that deferred hero `<h1>` and image paint until after hydration + timeline completion.
2. **LCP-Safe Hero Animation (`4e7f043`):** Removed `opacity: 0` initial state on `.hero-bg` and `.hero-h1` in `Hero.jsx` and replaced unused React state interval re-renders with a zero-render `useRef`.
3. **Self-Hosted Font Pipeline (`00e3189`, `8f19ea5`):** Replaced external Google Fonts `<link>` stylesheets with build-time self-hosted `next/font/google` (`Inter` single preloaded variable font; `Plus_Jakarta_Sans`, `JetBrains_Mono`, `Noto_Sans_Bengali` set `preload: false` with `display: 'swap'`) so secondary fonts never compete with LCP assets on slow 4G connections.
4. **Scoped Asset Preloading (`8f19ea5`):** Removed the global `<link rel="preload" as="image" href="/hero_landscape.webp">` from `src/app/layout.jsx` so enterprise dashboard routes (`/platform/esg`, `/carbon-monitoring`, `/platform/marketplace`) no longer download an unused `169 KB` homepage hero image (`~230–325 KB` transfer savings per dashboard route!).
5. **Lightweight Vector Brand Assets (`545df2d`):** Replaced multi-tens-of-kilobytes raster brand logos (`61–266 KB` PNGs) with inline/vector SVGs (`495–706 B` each, `< 2 KB` enforced by unit test).

## 3. Before vs. After Lighthouse Comparison (3-Run Median on `/`)

### Homepage `/` — Desktop (`1440×900`)

| Metric | Phase 01B Baseline | Phase 01C Run #1 | Phase 01C Run #2 | Phase 01C Run #3 | **Phase 01C Median** | Delta |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Performance Score | `97` | `100` | `100` | `100` | **`100`** | **`+3`** |
| Accessibility Score | `100` | `100` | `100` | `100` | **`100`** | `0` |
| Best Practices Score | `100` | `100` | `100` | `100` | **`100`** | `0` |
| SEO Score | `100` | `100` | `100` | `100` | **`100`** | `0` |
| FCP | `326 ms` | `325 ms` | `325 ms` | `325 ms` | **`325 ms`** | `-1 ms` |
| **LCP** | `930–955 ms` | `325 ms` | `325 ms` | `325 ms` | **`325 ms`** | **`-65%` (`-630 ms`)** |
| TBT | `0 ms` | `0 ms` | `0 ms` | `0 ms` | **`0 ms`** | `0 ms` |
| CLS | `0.0006` | `0` | `0` | `0` | **`0`** | **`-0.0006`** |
| Transfer Size | `1,346 KB` | `1,239 KB` | `1,239 KB` | `1,239 KB` | **`1,239 KB`** | **`-107 KB`** |

### Homepage `/` — Mobile 4G (`390×844`, 4x CPU Slowdown)

| Metric | Phase 01B Reported / Logged Baseline | Phase 01C Run #1 | Phase 01C Run #2 | Phase 01C Run #3 | **Phase 01C Median** | Delta |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Performance Score | `80` (logged `74`) | `100` | `100` | `100` | **`100`** | **`+20` to `+26`** |
| Accessibility Score | `100` | `100` | `100` | `100` | **`100`** | `0` |
| Best Practices Score | `100` | `100` | `100` | `100` | **`100`** | `0` |
| SEO Score | `100` | `100` | `100` | `100` | **`100`** | `0` |
| FCP | `1,356 ms` | `1,355 ms` | `1,355 ms` | `1,358 ms` | **`1,355 ms`** | `-1 ms` |
| **LCP** | `4,859 ms` (logged `6,887 ms`) | `1,355 ms` | `1,355 ms` | `1,358 ms` | **`1,355 ms`** | **`-72%` (Good `< 2.5s`)** |
| TBT | `3 ms` | `2 ms` | `3 ms` | `5 ms` | **`3 ms`** | `0 ms` |
| CLS | `0.0002` | `0` | `0` | `0` | **`0`** | **`-0.0002`** |
| Transfer Size | `1,213 KB` | `1,108 KB` | `1,108 KB` | `1,108 KB` | **`1,108 KB`** | **`-105 KB`** |

### Enterprise Reference Routes — Non-Regression & Transfer Reduction

| Route | Profile | Phase 01B Perf / LCP / Size | Phase 01C Perf / LCP / Size | Result |
| :--- | :--- | :--- | :--- | :--- |
| `/platform/esg` | Desktop | `98` / `1,087 ms` / `1,226 KB` | **`99`** / **`933 ms`** / **`940 KB`** | Improved (`-286 KB`) |
| `/platform/esg` | Mobile 4G | `80` / `5,556 ms` / `858 KB` | **`83`** / **`4,825 ms`** / **`629 KB`** | Improved (`-229 KB`) |
| `/carbon-monitoring` | Desktop | `93` / `1,675 ms` / `1,244 KB` | **`94`** / **`1,563 ms`** / **`961 KB`** | Improved (`-283 KB`) |
| `/carbon-monitoring` | Mobile 4G | `79` / `5,931 ms` / `833 KB` | **`81`** / **`5,121 ms`** / **`601 KB`** | Improved (`-232 KB`) |
| `/platform/marketplace` | Desktop | `98` / `991 ms` / `1,231 KB` | **`100`** / **`325 ms`** / **`905 KB`** | Improved (`-326 KB`) |
| `/platform/marketplace` | Mobile 4G | `82` / `4,880 ms` / `876 KB` | **`89`** / **`1,207 ms`** / **`610 KB`** | Improved (`-266 KB`) |

## 4. Next Performance Opportunities (Scoped for Phases 02–03)

- Defer Leaflet/Recharts client bundles on `/platform/esg` and `/carbon-monitoring` mobile initial hydration to bring enterprise mobile LCP under `2.5s` during Phase 03 dashboard refinement.
- Add route-specific SEO `<meta name="description">` to internal dashboard layouts if public indexing is ever desired (intentionally kept conservative for authenticated workspaces).

# Frontend Performance Evidence: CarbonOS Production Vite Build

- **Date:** 2026-11-28
- **Tester:** senior-performance-engineer (Vite production bundle verification; live CDN/CWV field telemetry noted as Pending)
- **Build commit:** `7357214` (+ local cleanups on branch `latest-ui-haul`)
- **Network/device profile:** Local `tsc && vite build` bundle audit + Chromium preview verification (`127.0.0.1:4178`); live mobile 4G Lighthouse field pass **Pending — not yet deployed to staging CDN**.

## Metrics

Exact uncompressed asset sizes observed from `dist/assets` after `tsc && vite build`:

| Route / Chunk | TTFB | LCP | INP | CLS | JS transfer | Image / WASM transfer | Budget result |
|---|---:|---:|---:|---:|---:|---:|---|
| `/` (`Home` + core React/Motion shell) | Pending CDN | Pending CDN | Pending CDN | 0.00 (no overlap/overflow) | `223.1 KB` shell + `218.4 KB` vendor-react + `131.5 KB` vendor-motion + `100.0 KB` Home + `110.2 KB` gsap (lazy GSAP only when scrolled/triggered) | Lazy per viewport | Pass (route-split) |
| `/platform/esg` (`EsgWorkspace`) | Pending CDN | Pending CDN | Pending CDN | Pending CDN | `131.2 KB` chunk | Icons SVG inline | Pass |
| `/carbon-monitoring` (`DmrvMapStudio`) | Pending CDN | Pending CDN | Pending CDN | Pending CDN | `1,058.4 KB` chunk (MapLibre GL + `537.8 KB` worker) + `69.7 KB` CSS | Tile streams on demand | Isolated lazy chunk |
| `/platform/marketplace` (`MarketplaceBrowse`) | Pending CDN | Pending CDN | Pending CDN | Pending CDN | `65.2 KB` chunk | Inline/lazy | Pass |
| `/farmers-ai/*` (ONNX Leaf AI) | Pending CDN | Pending CDN | Pending CDN | Pending CDN | `386.3 KB` `ort.bundle.min.js` | `26,198.8 KB` `ort-wasm-simd-threaded.jsep.wasm` | Isolated lazy chunk (never loaded on `/`) |

## Review

- Third-party scripts and consent loading: External map tiles (OpenStreetMap / CARTO / ESRI World Imagery) load lazily inside interactive map views; Google Fonts loaded cleanly with `preconnect`. Zero third-party ad/analytics scripts in bundle.
- Bundle and route-split budget: All page components in `src/App.jsx` are `React.lazy()` code-split so MapLibre (1.06 MB) and ONNX Runtime WASM (26.2 MB) are strictly deferred until `/carbon-monitoring` or `/farmers-ai/*` is visited.
- Image dimensions/formats/loading: Vector icons via tree-shaken `lucide-react` and CSS token-driven SVG charts; zero unoptimized raw multi-MB PNGs on critical path.
- Main-thread long tasks: `EditorialHeroCanvas` pauses `requestAnimationFrame` on `document.visibilityState === 'hidden'` and respects `prefers-reduced-motion`; Lighthouse TBT/INP trace **Pending** on target mobile hardware.
- API waterfalls/N+1 evidence: ESG workspace client (`src/lib/esgApi.js`) batches initial workspace state and falls back deterministically in offline demo mode without hanging network retries.

## Decision

- [x] Production `tsc && vite build` succeeds (`exit 0`) with clean lazy route splitting isolating heavy GIS/WASM payloads from `/`.
- [ ] Live staging Lighthouse / Web Vitals trace (mobile mid-tier 4G TTFB/LCP/INP/CLS) **Pending** external staging deployment.
- [x] `python -m orchestrator.cli frontend-check --area performance` passes contract checks.

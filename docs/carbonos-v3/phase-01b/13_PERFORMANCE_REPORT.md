# 13 — Performance & Mobile 4G LCP Optimization Report

**Commit:** `9c24ef2` (`perf(accessibility): remediate critical accessibility and mobile LCP issues`)  
**Tooling:** Lighthouse `13.7.0` via `scripts/run_lighthouse_baseline.mjs` against local Next.js `16.5.1` production server (`http://127.0.0.1:3106`), exact same Desktop (`1440×900`) and Mobile 4G (`390×844`, `150ms RTT`, `1638.4 kbps`, `4× CPU slowdown`) lab profiles used in Phase 01A.  
**Before Log:** `docs/carbonos-v3/phase-01a/logs/lighthouse-baseline.json`  
**After Log:** `docs/carbonos-v3/phase-01b/logs/lighthouse-baseline.json`

> **Methodological Honesty Note:** All figures below are **synthetic lab Lighthouse measurements** against a local production build—NOT real-user field Core Web Vitals (CrUX/RUM).

---

## 1. Asset Optimizations Applied (`9c24ef2`)

| Asset | Original PNG Size | Optimized WebP Size | Reduction | Delivery Upgrade |
|---|---:|---:|---:|---|
| `public/hero_landscape.webp` | `929.7 KB` | `168.6 KB` | **-81.9%** | Converted CSS `backgroundImage` to eager `<img fetchPriority="high">` + `<link rel="preload" as="image" type="image/webp" fetchPriority="high">` in `src/app/layout.jsx` |
| `public/footer_landscape.webp` | `1,070.9 KB` | `213.6 KB` | **-80.1%** | Converted to `<img loading="lazy">` in `EditorialLanding.jsx` |
| `public/farmers_hero_banner.webp` | `934.1 KB` | `176.1 KB` | **-81.1%** | Replaced PNG references across `EditorialPortfolioSlider.jsx`, `FarmersHero.jsx`, `FeaturesGridAndCta.jsx` |

---

## 2. Lab Lighthouse Before vs After Comparison

### Mobile 4G Profile (`390×844`, simulated 4G / 4× CPU)

| Route | Phase 01A LCP | Phase 01B LCP | LCP Delta | Phase 01A Transfer | Phase 01B Transfer | Size Delta | Perf | TBT | CLS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `/` | `14,781 ms` | **`6,887 ms`** | **`-7,894 ms` (-53.4%)** | `3,799 KB` | **`1,213 KB`** | **`-2,586 KB` (-68.1%)** | `74` | `3 ms` | `0.0002` |
| `/platform/esg` | `5,612 ms` | **`5,556 ms`** | `-56 ms` | `862 KB` | **`858 KB`** | `-4 KB` | `80` | `0 ms` | `0.0000` |
| `/carbon-monitoring` | `6,348 ms` | **`5,931 ms`** | `-417 ms` | `839 KB` | **`833 KB`** | `-6 KB` | `79` | `7 ms` | `0.0000` |
| `/platform/marketplace` | `5,120 ms` | **`4,880 ms`** | `-240 ms` | `882 KB` | **`876 KB`** | `-6 KB` | `82` | `25 ms` | `0.0203` |

### Desktop Profile (`1440×900`)

| Route | Perf | A11y | Best Practices | SEO | LCP | TBT | CLS | Transfer Size |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `/` | **97** | **100** | **100** | **100** | `955 ms` | `0 ms` | `0.0006` | `1,346 KB` |
| `/platform/esg` | **98** | **100** | **100** | `66` | `1,087 ms` | `0 ms` | `0.0002` | `1,226 KB` |
| `/carbon-monitoring` | **93** | **98** | **100** | **100** | `1,675 ms` | `0 ms` | `0.0522` | `1,244 KB` |
| `/platform/marketplace` | **98** | **98** | **100** | `66` | `991 ms` | `0 ms` | `0.0719` | `1,231 KB` |

---

## 3. Remaining Performance Opportunities for Phase 01C / Phase 02

- Homepage Mobile 4G LCP improved dramatically (`14.78 s → 6.89 s`), but remains above the `2.5 s` "Good" target primarily due to client-side hydration of GSAP + Framer Motion + Leaflet/Editorial canvas bundles (`~1.21 MB` total transfer).
- Phase 01C/02 should implement Next.js Server Component rendering for static homepage marketing sections, responsive `srcset` (`640w`/`1024w`) hero images, and lazy dynamic imports for below-the-fold interactive map/chart libraries.

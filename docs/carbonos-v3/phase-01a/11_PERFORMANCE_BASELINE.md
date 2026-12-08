# 11 — Reproducible Lighthouse Performance Baseline

- **Execution Date:** 2026-12-08
- **Runner Script:** `scripts/run_lighthouse_baseline.mjs` (`npm run qa:lighthouse`) using `lighthouse` + headless Playwright Chromium against local production Next.js 16.5.1 build (`http://127.0.0.1:3105`).
- **Raw Machine Log:** `docs/carbonos-v3/phase-01a/logs/lighthouse-baseline.json`

---

## 1. Documented Device & Network Profiles

1. **Desktop Profile (`desktop`):** `1440 × 900`, DPR `1`, RTT `40 ms`, throughput `10,240 kbps`, CPU slowdown `1×`.
2. **Mobile 4G Profile (`mobile-4g`):** `390 × 844`, DPR `2`, simulated throttling (`RTT 150 ms`, `throughput 1,638.4 kbps`, `CPU slowdown 4×`).

*Note: All numbers below are **reproducible laboratory measurements** on local `next start`, distinct from real-user field telemetry (CrUX/RUM INP, which remains unmeasured).*

---

## 2. Measured Lighthouse Baseline Matrix (4 Core Routes × 2 Profiles)

| Profile | Route | Perf | A11y | Best Practices | SEO | FCP | LCP | TBT | CLS | Speed Index | Total Weight |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Desktop** | `/` | 87 | 97 | 100 | 100 | — | **2,248 ms** | `0 ms` | `0.0009` | — | **3,932 KB** |
| **Desktop** | `/platform/esg` | 99 | 96 | 100 | 66 | — | 834 ms | `0 ms` | `0.0002` | — | 1,050 KB |
| **Desktop** | `/carbon-monitoring` | 93 | 95 | 96 | 100 | — | 1,667 ms | `0 ms` | `0.0522` | — | 1,040 KB |
| **Desktop** | `/platform/marketplace` | 98 | 89 | 100 | 66 | — | 874 ms | `0 ms` | `0.0717` | — | 1,054 KB |
| **Mobile 4G** | `/` | **72** | 97 | 100 | 100 | — | **14,781 ms** | `0 ms` | `0.0002` | — | **3,799 KB** |
| **Mobile 4G** | `/platform/esg` | 89 | 100 | 100 | 63 | — | **3,848 ms** | `4 ms` | `0.0034` | — | 686 KB |
| **Mobile 4G** | `/carbon-monitoring` | 81 | 98 | 96 | 100 | — | **5,080 ms** | `6 ms` | `0.0000` | — | 658 KB |
| **Mobile 4G** | `/platform/marketplace` | 88 | 88 | 100 | 63 | — | **3,916 ms** | `38 ms` | `0.0203` | — | 702 KB |

*(Full FCP & Speed Index fields are preserved verbatim in `docs/carbonos-v3/phase-01a/logs/lighthouse-baseline.json`.)*

---

## 3. Key Quantitative Findings for Phase 01B / Phase 2 Optimization

1. **Homepage Mobile 4G LCP is `14.78 seconds` (5.9× over the `2.5 s` target):** Directly caused by `3,799–3,932 KB` total page weight (primarily `images: { unoptimized: true }` serving raw multi-megabyte `Hero.png` / `hero_landscape.png` / `footer_landscape.png`).
2. **All 4 Routes Breach `LCP <= 2.5 s` on Mobile 4G:** Even lightweight dashboard routes hit `3.85 s`–`5.08 s` Mobile 4G LCP due to `658–702 KB` JS/asset transfer.
3. **Desktop TBT (`0 ms`) & CLS (`<= 0.0717`) Are Healthy Starting Points:** Main-thread blocking is low, confirming that **asset weight & image optimization** (not runtime JS CPU loops) is the #1 performance bottleneck to eliminate in Phase 01C / Phase 2.
4. **Marketplace Accessibility Score (`89` Desktop / `88` Mobile):** Confirms the axe-core findings (`3` critical unlabeled `<select>` controls + `72` color-contrast nodes).

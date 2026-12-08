# 12 — Targeted Accessibility Remediation Report (WCAG 2.2 AA)

**Commit:** `9c24ef2` (`perf(accessibility): remediate critical accessibility and mobile LCP issues`)  
**Tooling:** `@axe-core/playwright` (`wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa`) against local Next.js production server (`http://127.0.0.1:3106`)  
**Before Log:** `docs/carbonos-v3/phase-01a/logs/axe-baseline.json`  
**After Log:** `docs/carbonos-v3/phase-01b/logs/axe-baseline.json`

---

## 1. Before vs After Axe-Core Summary (All 8 Audited Routes)

| Route | Phase 01A Violations (Nodes) | Phase 01B Violations (Nodes) | Critical Violations (Before → After) | Remediated Rules |
|---|---:|---:|---:|---|
| `/` | 1 serious (`4` nodes) | **0 (`0` nodes)** | `0 → 0` | Fixed `aria-command-name` on all 4 Leaflet markers (`EditorialStationMap.jsx`) |
| `/platform/esg` | 2 serious (`4` nodes) | **0 (`0` nodes)** | `0 → 0` | Fixed `color-contrast` (`DashboardSidebar.jsx`) & `label-content-name-mismatch` (`TopBar.jsx`) |
| `/carbon-monitoring` | 2 serious (`4` nodes) | **0 (`0` nodes)** | `0 → 0` | Fixed `color-contrast` (`DashboardSidebar.jsx`) & `label-content-name-mismatch` (`TopBar.jsx`) |
| `/platform/carbon-registry` | 2 serious (`4` nodes) | **0 (`0` nodes)** | `0 → 0` | Fixed `color-contrast` (`DashboardSidebar.jsx`, `Badge.jsx`) & `label-content-name-mismatch` (`TopBar.jsx`) |
| `/platform/marketplace` | **1 critical (`3` nodes)** + 3 serious (`76` nodes) | **0 (`0` nodes)** | **`1 (3 nodes) → 0`** | Fixed critical `select-name` (`MarketplaceFilterBar.jsx`), `scrollable-region-focusable` (`MarketplaceHero.jsx`), 72 `color-contrast` nodes (`MarketplaceGrid.jsx`), and `label-content-name-mismatch` (`TopBar.jsx`) |
| `/forbidden` | 1 serious (`2` nodes) | **0 (`0` nodes)** | `0 → 0` | Fixed `label-content-name-mismatch` (`Navbar.jsx`, `Footer.jsx`) |
| `/nonexistent-phase01a-404` | 1 serious (`2` nodes) | **0 (`0` nodes)** | `0 → 0` | Fixed `label-content-name-mismatch` (`Navbar.jsx`, `Footer.jsx`) |
| `/platform/mrv-dashboard` | 2 serious (`15` nodes) | **1 serious (`12` nodes)** | `0 → 0` | Fixed 3 `label-content-name-mismatch` nodes (`TopBar.jsx`); 12 low-contrast `.text-mist/50` / `.text-mist/60` micro-labels inside `IotStationCard.jsx` remain tracked for Phase 01C design-system token cleanup. |
| **TOTAL** | **12 rules (`114` failing nodes; `1` critical)** | **1 rule (`12` failing nodes; `0` critical)** | **`1 → 0` (-100%)** | **-89.5% total failing nodes; 7 of 8 routes at 0 axe-core violations!** |

---

## 2. Lighthouse Accessibility Scores (Desktop & Mobile 4G)

- `/` — **100 / 100** (Desktop & Mobile)
- `/platform/esg` — **100 / 100** (Desktop & Mobile)
- `/carbon-monitoring` — **98 / 100** (Desktop & Mobile)
- `/platform/marketplace` — **98 / 100** (Desktop & Mobile)
- `npm run check:contrast` — **74/74 token pairs PASS (`>= 4.5:1`)** across Dark and Light themes.

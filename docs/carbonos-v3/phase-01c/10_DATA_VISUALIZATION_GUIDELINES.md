# Phase 01C — Data Visualization & Climate Formatting Guidelines

## 1. Scientific Integrity & Quantitative Honesty Rules

Climate intelligence dashboards directly inform regulatory disclosures, capital allocation, and audit reviews. Every CarbonOS visualization and metric card enforces six mandatory rules:

1. **Missing values NEVER render as `0`:** `null`, `undefined`, `NaN`, or empty string observations render explicitly as `—` (with accessible screen-reader text `"Data unavailable"`) in `src/lib/climateFormat.js` and as **broken line segments** in `EmissionsTrendChart`.
2. **Explicit units on every metric:** No bare numbers. Always qualify values (`tCO₂e`, `kgCO₂e`, `MWh`, `kWh`, `m³`, `BDT`, `USD`, `ppm`, `°C`, `%`).
3. **Tabular numerals everywhere:** All numerical readouts, chart axes, and table columns apply `font-mono tabular-nums`.
4. **Uncertainty is explicit and never invented:** When an uncertainty bound (`plusMinusPct`) exists, render `±X.X%` and vertical SVG error whiskers; when absent, label explicitly as `"Uncertainty not quantified"` rather than fabricating a margin.
5. **Mandatory provenance & assurance pairing:** Every chart and KPI card displays a `DataProvenanceBadge` (`LIVE`, `MODELED`, `DEMO`, `SYNTHETIC`, `ESTIMATED`, `UNVERIFIED`) so demo fixtures and draft models can never be mistaken for externally verified observations.
6. **Accessible non-visual fallback:** Every SVG chart (`ScopeBreakdownBar`, `EmissionsTrendChart`) pairs `role="img"` + `aria-label` with a visually hidden semantic `<table>` (`sr-only`) so screen-reader users can inspect exact data points and uncertainty ranges.

## 2. Deterministic Formatting Utilities (`src/lib/climateFormat.js`)

| Helper | Behavior | Null / Invalid Handling |
| :--- | :--- | :--- |
| `formatEmissions(val, opts)` | Fixed-precision `tCO₂e` / `kgCO₂e` with locale thousands grouping | Returns `{ missing: true, text: '—', accessibleLabel: 'Data unavailable' }` |
| `formatEnergy(val, opts)` | `kWh` / `MWh` / `GJ` formatting | Never coerces missing to `0` |
| `formatWater(val, opts)` | `m³` / `L` formatting | Never coerces missing to `0` |
| `formatCurrency(val, opts)` | `BDT` / `USD` / `EUR` deterministic display | Explicit currency code, never coerces missing to `0` |
| `formatPercent(val, opts)` | Fixed-decimal percentage | Explicit missing state |
| `formatUncertaintyRange(val, pct, unit)` | Computes exact `[low, high]` bounds only when both `val` and `pct` are finite | Returns unavailable state when either is absent |
| `formatIsoDate(input)` | Standardized `YYYY-MM-DD` / UTC timestamp formatting | Returns `'—'` on invalid/missing dates |

## 3. Color-Blind-Safe Semantic Visualization Palette

Defined in `src/styles/tokens.css` and never relying on hue alone (always paired with text labels, stroke styles, or marker shapes):

| Series / Scope | Obsidian Forest (Dark) | Editorial Ivory (Light) | Semantic Role |
| :--- | :--- | :--- | :--- |
| `--color-scope-1` / Series 1 | `#A4E66E` | `#2E6B3E` | Scope 1 Direct Emissions |
| `--color-scope-2` / Series 2 | `#56C6AD` | `#256D67` | Scope 2 Purchased Energy |
| `--color-scope-3` / Series 3 | `#F2C96B` | `#9A6700` | Scope 3 Value Chain |
| `--color-scope-removals` / Series 4 | `#7DD3FC` | `#0369A1` | Verified Removals / Sequestration |
| Series 5 | `#C4B5FD` | `#6D28D9` | Benchmark / Baseline Reference |
| Series 6 | `#FDA4AF` | `#BE123C` | Threshold / Anomaly Cap |

## 4. Standardized Visualization Primitives (`src/components/ui/ClimateCharts.jsx`)

- **`ScopeBreakdownBar`:** Stacked proportional horizontal bar for Scope 1 / 2 / 3 with tabular legend percentages, missing-data guard, provenance badge, and `sr-only` data table.
- **`EmissionsTrendChart`:** Responsive SVG trend chart supporting broken paths across `null` gaps, vertical uncertainty whiskers (`±%`), dotted horizontal gridlines using `--color-border-subtle`, explicit units, provenance tag, and `sr-only` accessible table.

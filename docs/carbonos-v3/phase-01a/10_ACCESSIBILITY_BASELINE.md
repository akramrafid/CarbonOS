# 10 — Accessibility Baseline (`@axe-core/playwright` WCAG 2.2 AA)

- **Execution Date:** 2026-12-08
- **Engine:** `@axe-core/playwright` running WCAG tags `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa` against local production Next.js build (`http://127.0.0.1:3105`) at `1440 × 900`.
- **Raw Machine Log:** `docs/carbonos-v3/phase-01a/logs/axe-baseline.json`
- **Transparency Policy:** **Zero violations were suppressed.** Every recorded violation is preserved below as the Phase 01B/01C remediation backlog.

---

## 1. Per-Route WCAG 2.2 AA Violation Summary (Actual Measured Baseline)

| Route | Total Violation Rules | Critical | Serious | Total Affected Nodes | Axe Passed Rules | Lighthouse A11y Score (Desktop / Mobile) |
|---|---:|---:|---:|---:|---:|---:|
| `/` | 1 | 0 | 1 | 4 | 29 | 97 / 97 |
| `/platform/esg` | 2 | 0 | 2 | 4 | 24 | 96 / 100 |
| `/carbon-monitoring` | 2 | 0 | 2 | 4 | 26 | 95 / 98 |
| `/platform/carbon-registry` | 2 | 0 | 2 | 4 | 27 | — |
| `/platform/mrv-dashboard` | 2 | 0 | 2 | 15 | 26 | — |
| `/platform/marketplace` | **4** | **1** | **3** | **79** | 26 | **89 / 88** |
| `/forbidden` | 1 | 0 | 1 | 2 | 26 | — |
| `/nonexistent-phase01a-404` | 1 | 0 | 1 | 2 | 26 | — |

---

## 2. Exact Violation Breakdown (Backlog for Phase 01B / 01C)

| Impact | Axe Rule ID | Affected Routes | Node Count | Root Cause / Required Remediation |
|---|---|---|---:|---|
| **CRITICAL** | `select-name` | `/platform/marketplace` | **3 nodes** | Three `<select>` filter dropdowns (`All Standards`, `All Divisions`, `Featured Offsets`) lack `<label>` or `aria-label`. Fix via shared labeled `ui/Select` in Phase 01C. |
| **SERIOUS** | `color-contrast` | `/platform/marketplace` (72), `/platform/mrv-dashboard` (12), `/platform/esg` (1), `/carbon-monitoring` (1), `/platform/carbon-registry` (1) | **87 nodes** | Computed foreground/background contrast falls below 4.5:1 on badge pills, muted telemetry labels, and marketplace card metadata (confirming static `check_contrast.mjs` missed runtime component combinations!). Fixed by Phase 01C **Obsidian Forest + Corrected Editorial Ivory** tokens. |
| **SERIOUS** | `label-content-name-mismatch` | All 5 dashboard routes (3 nodes each) + `/forbidden` & `404` (2 nodes each) | **19 nodes** | Visible button/link text (e.g., `TopBar` / `Navbar` controls) does not match its `aria-label` prefix (WCAG 2.5.3). Align `aria-label` to begin with visible text in Phase 01C. |
| **SERIOUS** | `aria-command-name` | `/` (Homepage) | **4 nodes** | Interactive ARIA command controls in `EditorialLanding` lack accessible names. Fix in Phase 2 homepage rebuild. |
| **SERIOUS** | `scrollable-region-focusable` | `/platform/marketplace` | **1 node** | Horizontally scrollable spot ticker container lacks `tabIndex={0}` for keyboard scrolling. Fix in Phase 01C/3. |

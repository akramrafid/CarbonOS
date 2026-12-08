# Phase 01C — Design Token Specification

## 1. Architecture Overview

All visual design decisions flow from a single 8-layer CSS custom property specification in `src/styles/tokens.css`, mapped cleanly into Tailwind CSS utilities in `tailwind.config.js`. Raw hex utility classes (`bg-[#...]`, `text-[#...]`) are banned and enforced automatically by `npm run check:colors` and `python3 -m orchestrator.cli frontend-check --area all`.

The 8 token layers are:
1. **Surface & Canvas Elevation** (`--color-bg-canvas`, `--color-bg-surface`, `--color-bg-muted`, `--color-bg-elevated`)
2. **Foreground & Ink Hierarchy** (`--color-fg-primary`, `--color-fg-secondary`, `--color-fg-muted`, `--color-fg-inverse`)
3. **Brand Accent & Interactive Controls** (`--color-accent-primary`, `--color-accent-hover`, `--color-accent-secondary`, `--color-border-subtle`, `--color-border-strong`, `--color-focus-ring`)
4. **Semantic Status & Severity** (`--color-semantic-success`, `--color-semantic-warning`, `--color-semantic-danger`, `--color-semantic-info`, `--color-severity-low..critical`)
5. **Provenance & Scientific Honesty** (`--color-prov-live`, `--color-prov-verified`, `--color-prov-modeled`, `--color-prov-demo`, `--color-prov-unverified`)
6. **Data Visualization & GHG Scopes** (`--color-viz-series-1..6`, `--color-scope-1`, `--color-scope-2`, `--color-scope-3`, `--color-scope-removals`)
7. **Typography, Spacing & Radius** (`--font-sans`, `--font-display`, `--font-mono`, `--radius-xs..full`)
8. **Motion, Shadows, Opacity & Z-Index** (`--motion-micro..cinematic`, `--ease-standard`, `--ease-decelerate`, `--z-base..modal`)

## 2. Dual-Theme Palette & Verified WCAG AA Contrast Ratios

Every core text/background pair is mathematically verified by `npm run check:contrast` (`74/74` pairs PASS `>= 4.5:1`).

### Direction A — Obsidian Forest (Dark Theme: `:root`, `[data-theme="dark"]`, `.dark`)

| Token | Hex Value | Role | Contrast vs Canvas (`#091612`) | Contrast vs Surface (`#11231D`) |
| :--- | :--- | :--- | :--- | :--- |
| `--color-bg-canvas` | `#091612` | Primary application canvas | — | — |
| `--color-bg-surface` | `#11231D` | Card, sidebar, header surface | `1.19:1` (elevation) | — |
| `--color-bg-muted` | `#0C1B16` | Nested inset panels, table headers | `1.07:1` | — |
| `--color-bg-elevated` | `#172F27` | Hover states, popovers, dialogs | `1.39:1` | — |
| `--color-fg-primary` | `#EAF3EC` | Primary headings & body ink | **`16.18:1`** (AAA) | **`13.57:1`** (AAA) |
| `--color-fg-secondary` | `#C0D3C8` | Secondary descriptions & labels | **`11.88:1`** (AAA) | **`9.96:1`** (AAA) |
| `--color-fg-muted` | `#95B0A4` | Metadata, captions, axis ticks | **`8.32:1`** (AAA) | **`6.98:1`** (AA+) |
| `--color-accent-primary` | `#A4E66E` | Primary CTA fill, active indicators | **`12.44:1`** (AAA) | **`10.44:1`** (AAA) |
| `--color-fg-inverse` | `#091612` | Text inside primary accent fill | **`12.44:1`** on `#A4E66E` | — |
| `--color-accent-secondary` | `#56C6AD` | Geospatial / sensor secondary accent | **`9.32:1`** (AAA) | **`7.82:1`** (AAA) |
| `--color-border-strong` | `#4F786A` | Interactive control outlines | **`3.88:1`** (AA UI `>=3:1`) | **`3.26:1`** (AA UI `>=3:1`) |

### Direction B — Editorial Ivory (Light Theme: `[data-theme="light"]`, `.light`)

> **Accessibility Calibration Note:** During Phase 01C token verification, the initial starting primary accent `#397A48` yielded `4.43:1` against the `#ECEEE6` muted surface (0.07 short of WCAG AA `4.5:1` for normal text). It was calibrated to **`#2E6B3E`** (`5.45:1` on `#ECEEE6`, `5.82:1` on `#F4F5EF`, `6.39:1` on `#FFFFFF`, and `6.39:1` with `#FFFFFF` inverse button text), retaining `#397A48` for hover fill.

| Token | Hex Value | Role | Contrast vs Canvas (`#F4F5EF`) | Contrast vs Surface (`#FFFFFF`) |
| :--- | :--- | :--- | :--- | :--- |
| `--color-bg-canvas` | `#F4F5EF` | Archival warm ivory canvas | — | — |
| `--color-bg-surface` | `#FFFFFF` | Elevated cards, sidebar, modals | — | — |
| `--color-bg-muted` | `#ECEEE6` | Inset panels, subtle chips, table headers | — | — |
| `--color-bg-elevated` | `#FAFAF7` | Hover highlights, segmented pills | — | — |
| `--color-fg-primary` | `#142C24` | Primary headings & body ink | **`13.21:1`** (AAA) | **`14.51:1`** (AAA) |
| `--color-fg-secondary` | `#324A41` | Secondary descriptions & labels | **`8.55:1`** (AAA) | **`9.39:1`** (AAA) |
| `--color-fg-muted` | `#52645B` | Metadata, captions, axis ticks | **`5.86:1`** (AA+) | **`6.44:1`** (AA+) |
| `--color-accent-primary` | `#2E6B3E` | Primary CTA fill, active indicators | **`5.82:1`** (AA+) | **`6.39:1`** (AA+) |
| `--color-fg-inverse` | `#FFFFFF` | Text inside primary accent fill | **`6.39:1`** on `#2E6B3E` | — |
| `--color-accent-secondary` | `#256D67` | Geospatial / sensor secondary accent | **`5.53:1`** (AA+) | **`6.08:1`** (AA+) |
| `--color-border-strong` | `#788B81` | Interactive control outlines | **`3.29:1`** (AA UI `>=3:1`) | **`3.62:1`** (AA UI `>=3:1`) |

## 3. Theme Switching, FOUC Prevention & System Sync

- `public/theme-init.js` executes via `<Script strategy="beforeInteractive" />` in `src/app/layout.jsx`, reading `localStorage['carbonos-theme']` (`light | dark | system`) before first paint so zero theme flash occurs.
- `src/context/ThemeContext.jsx` synchronizes `data-theme`, `.dark`/`.light` classes, `document.documentElement.style.colorScheme`, `matchMedia('(prefers-color-scheme: dark)')`, and cross-tab `storage` events, scoping a 200ms crossfade exclusively to `html.theme-transitioning`.

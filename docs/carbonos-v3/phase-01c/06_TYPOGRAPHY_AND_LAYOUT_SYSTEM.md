# Phase 01C — Typography & Layout System

## 1. Self-Hosted Typography Architecture

All fonts are self-hosted at build time via `next/font/google` in `src/app/layout.jsx` with `display: 'swap'`, eliminating render-blocking third-party Google Fonts stylesheets and preserving `CLS = 0`.

| Role | Font Family | CSS Variable | Preload Policy | Usage |
| :--- | :--- | :--- | :--- | :--- |
| Primary UI & Body | `Inter` (variable) | `--font-inter` | `preload: true` | Body prose, navigation, tables, controls, forms |
| Display & Headings | `Plus Jakarta Sans` (`600, 700, 800`) | `--font-display-face` | `preload: false` (non-blocking) | `h1`–`h3`, editorial display headlines, wordmark |
| Quantitative & Code | `JetBrains Mono` (`400, 500, 600, 700`) | `--font-mono-face` | `preload: false` (non-blocking) | Emissions (`tCO2e`), hashes, timestamps, breadcrumbs, telemetry |
| Bengali Script | `Noto Sans Bengali` (`400, 500, 600, 700`) | `--font-bengali` | `preload: false` (loaded on Bengali glyphs) | First-class Bengali (`বাংলা`) headings, UI labels, and guidance |

### Numeric Precision Rule
All KPI figures, Scope 1–3 emissions totals, uncertainty percentages (`±%`), timestamps, and table columns MUST apply `font-mono tabular-nums` (`font-variant-numeric: tabular-nums`) so vertical alignment never shifts when values update.

### Bilingual (`EN` / `বাংলা`) Legibility Rule
- Bengali text inherits `--font-bengali` in both `--font-sans` and `--font-display` stacks (`src/styles/tokens.css` + `tailwind.config.js`).
- Line height for Bengali body copy stays `>= 1.55` to prevent vowel-sign (`কার`) clipping across headings and dense cards.

## 2. Fluid Modular Type Scale

| Level | Class / Token | Size (`clamp`) | Line Height | Tracking |
| :--- | :--- | :--- | :--- | :--- |
| Display Hero | `h1` (marketing) | `clamp(2rem, 4.5vw, 4.25rem)` | `1.08` | `-0.03em` |
| Page Title | `PageHeader h1` | `clamp(1.5rem, 2.2vw, 2rem)` | `1.2` | `-0.02em` |
| Section Heading | `h2` | `clamp(1.25rem, 1.8vw, 1.5rem)` | `1.25` | `-0.015em` |
| Card Title | `h3` | `1.0625rem` (`17px`) | `1.35` | `-0.01em` |
| Body Standard | `text-sm` / `text-base` | `14px`–`16px` | `1.55`–`1.65` | `0` |
| Technical Label | `font-mono text-xs` | `11px`–`12px` | `1.4` | `+0.04em` |

## 3. Spacing, Grid & Container Discipline

- **Base Rhythm:** Strict `4px` (`0.25rem`) spatial scale (`p-4`, `p-6`, `p-8`, `gap-4`, `gap-6`, `space-y-6`). Arbitrary spacing literals (`p-[...]`, `gap-[...]`) are rejected by `tests/js/design_system_enforcement.test.mjs`.
- **Inter-Module Vertical Spacing:** Capped at `py-16` (`64px` desktop) / `py-10` (`40px` mobile) to preserve editorial density.
- **Container Bounds:**
  - Public Marketing Header & Editorial Sections: `max-w-7xl` (`1280px`) centered, preventing ultra-wide `1920px+` line-length blowout.
  - Enterprise Workspace Main Area: `max-w-[1600px]` fluid with responsive `256px` / `64px` sidebar rail.
  - Prose reading columns: `max-w-[65ch]` (`~620px`) for long-form documentation and trust statements.
- **Horizontal Overflow Guard:** Persistent layout wrappers apply `min-w-0 overflow-x-clip`; wide tables use horizontal `touch-pan-x` scroll wrappers with sticky primary columns (`DataTable`).

## 4. Breakpoints & Viewport Coverage

| Breakpoint | Width | Primary Layout Adaptation |
| :--- | :--- | :--- |
| Ultra-narrow Mobile | `320px`–`360px` | Single-column cards, 44px minimum touch targets, drawer navigation |
| Standard Mobile | `390px` | Bottom 5-item `MobileTabBar` in app shell, slide-over drawer on marketing |
| Tablet Portrait | `768px` | Collapsible desktop sidebar appears (`md:flex`), 2-column metric grids |
| Tablet Landscape / Compact Laptop | `1024px` | Collapsed `64px` icon rail by default (`<1280px`), sticky 6-link top header |
| Standard Laptop | `1280px` | Expanded `256px` sidebar, full topbar breadcrumbs + search + `Request Pilot` CTA |
| Desktop / Ultra-wide | `1440px` / `1920px` | `max-w-7xl` / `max-w-[1600px]` bounded grids with generous whitespace |

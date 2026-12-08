# Phase 01C — Brand Identity Guidelines

## 1. Unified Brand Positioning

| Attribute | Official CarbonOS 3.0 Specification |
| :--- | :--- |
| Primary Brand Name | **CarbonOS** |
| Descriptor | **The Climate Intelligence Operating System** |
| Tagline | **Measure. Verify. Transform.** |
| Visual Concept | Precision orbital aperture + dual-control verification node (representing continuous Earth observation converging on a verified deterministic ledger core) |
| Legacy Nomenclature Status | Retired `CarbonZero` and `Carbon Zero BD` from primary headers, footers, wordmarks, favicons, ARIA labels, and page titles. Retained historical references only inside archival docs or domain-specific contractual templates where explicitly required. |

## 2. Logo Symbol Architecture & Asset Inventory

All primary brand marks are original, handcrafted, minimal vector SVGs stored under `public/` and rendered natively by `src/components/BrandLogo.jsx`. Every asset is strictly under `2 KB` (verified by automated unit test in `tests/js/climateFormatAndDesignSystem.test.mjs`).

| Asset Path | Role | Size | Usage Context |
| :--- | :--- | :--- | :--- |
| `public/favicon.svg` | Browser Favicon | `640 B` | Browser tabs, bookmarks, root metadata |
| `public/brand/carbonos-app-icon.svg` | App Tile / Apple Touch Icon | `640 B` | PWA / OS shortcut icon (`rx="10"` dark obsidian frame) |
| `public/brand/carbonos-mark-dark.svg` | Standalone Mark (Dark Surface) | `495 B` | Collapsed sidebar rail, compact headers on Obsidian Forest |
| `public/brand/carbonos-mark-light.svg` | Standalone Mark (Light Surface) | `495 B` | Collapsed sidebar rail, light editorial headers on Editorial Ivory |
| `public/brand/carbonos-mark-mono.svg` | Monochrome Mark | `548 B` | Single-ink legal documents, assurance prints, stamps |
| `public/brand/carbonos-wordmark-dark.svg` | Full Lockup (Dark Surface) | `689 B` | Marketing header/footer & documentation on dark backgrounds |
| `public/brand/carbonos-wordmark-light.svg` | Full Lockup (Light Surface) | `689 B` | Marketing header/footer & documentation on light backgrounds |
| `public/brand/carbonos-wordmark-mono.svg` | Monochrome Lockup | `706 B` | Monochrome reports, watermarked exports |

## 3. Component API (`src/components/BrandLogo.jsx`)

`BrandLogo` supports theme-adaptive rendering using semantic tokens (`text-fg-primary`, `text-accent`, `text-secondary-accent`) so it adapts seamlessly to Obsidian Forest and Editorial Ivory without raw hex utility classes:

- `variant`: `'auto'` (default full lockup), `'dark'`, `'light'`, `'mono'`, `'mark'`, `'mark-dark'`, `'mark-light'`, `'mark-mono'`
- `heightClass`: Tailwind height scale (default `'h-8'`)
- `showTagline`: optional subtitle (`Measure. Verify. Transform.`) for spacious hero/footer contexts
- `alt`: defaults to `'CarbonOS'`

## 4. Usage Rules, Clear Space & Minimum Sizes

- **Clear space:** Maintain a minimum clear-space buffer equal to `0.5 × mark height` (e.g., `16px` around a `32px` lockup) on all four sides.
- **Minimum rendered sizes:**
  - Full horizontal lockup (`CarbonOS`): minimum width **`120px`** (`min-w-[120px]`), minimum height `24px`.
  - Standalone orbital mark: minimum **`24px × 24px`** (`min-w-[24px] min-h-[24px]`).
- **Accessible naming (WCAG 2.5.3 Label in Name):** Any `<Link>` wrapping `<BrandLogo>` MUST include `"CarbonOS"` in its `aria-label` (e.g., `aria-label="CarbonOS Home"`) so visible text and accessible name match.
- **Forbidden treatments:**
  - Do not substitute generic leaf, globe, or sparkle clip-art for the orbital aperture mark.
  - Do not apply neon drop-shadows, purple/blue gradients, or unapproved color fills to the lockup.
  - Do not stretch, rotate, or crowd the wordmark against neighboring badges.
  - Do not combine the brand mark with unverified third-party certification seals (e.g., ISO/Verra/SOC 2 badges unless legally verified).

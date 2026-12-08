# Phase 01C — Accessibility Report (WCAG 2.2 AA)

## 1. Executive Accessibility Verdict

**PASS — Zero (`0`) automated axe-core WCAG 2.2 AA violations (`0` critical, `0` serious) across ALL 8 reference production routes AND the development-only showcase in BOTH Obsidian Forest (Dark) and Editorial Ivory (Light) themes (18/18 route×theme runs clean).**

All **12 serious contrast nodes** reported on `/platform/mrv-dashboard` in the Phase 01B baseline were eliminated completely, along with 18 dark-mode contrast nodes identified on `/platform/marketplace` and 3 `label-content-name-mismatch` (`WCAG 2.5.3`) issues discovered during Phase 01C dual-theme inspection.

## 2. Token-Level WCAG AA Contrast Audit (`npm run check:contrast`)

- **Command:** `npm run check:contrast` (`scripts/check_contrast.mjs`)
- **Result:** **`74 / 74` token pairs PASSED (`>= 4.5:1`)** across Obsidian Forest (Dark) and Editorial Ivory (Light).
- **Light Accent Calibration:** Adjusted Editorial Ivory primary accent from starting `#397A48` (`4.43:1` on `#ECEEE6`, below AA) to **`#2E6B3E`** (`5.45:1` on `#ECEEE6`, `5.82:1` on `#F4F5EF`, `6.39:1` on `#FFFFFF`).

## 3. Dual-Theme Axe-Core WCAG 2.2 AA Matrix

Executed against the production Next.js build (`next start`) using `@axe-core/playwright` with tags `wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa`. Full machine-readable evidence saved in [axe-dual-theme-results.json](file:///Users/asifzaman/Desktop/CarbonOS%203.0/CarbonOS/docs/carbonos-v3/phase-01c/logs/axe-dual-theme-results.json).

| Route | HTTP Status | Dark Theme (`Obsidian Forest`) | Light Theme (`Editorial Ivory`) | Overflow (`1440px`) | Visible `<h1>` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `/` | `200` | `0` violations (`0` crit, `0` serious) | `0` violations (`0` crit, `0` serious) | `0 px` | `1` |
| `/platform/esg` | `200` | `0` violations (`0` crit, `0` serious) | `0` violations (`0` crit, `0` serious) | `0 px` | `1` |
| `/carbon-monitoring` | `200` | `0` violations (`0` crit, `0` serious) | `0` violations (`0` crit, `0` serious) | `0 px` | `1` |
| `/platform/carbon-registry` | `200` | `0` violations (`0` crit, `0` serious) | `0` violations (`0` crit, `0` serious) | `0 px` | `1` |
| `/platform/mrv-dashboard` | `200` | **`0` violations** (was `12` serious nodes) | **`0` violations** (was `12` serious nodes) | `0 px` | `1` |
| `/platform/marketplace` | `200` | **`0` violations** (fixed `18` dark-mode nodes) | `0` violations (`0` crit, `0` serious) | `0 px` | `1` |
| `/forbidden` | `200` | `0` violations (`0` crit, `0` serious) | `0` violations (`0` crit, `0` serious) | `0 px` | `1` |
| `/nonexistent-phase01c-404` | `404` | `0` violations (`0` crit, `0` serious) | `0` violations (`0` crit, `0` serious) | `0 px` | `1` |
| `/dev/design-system` (dev-only) | `200` dev / `404` prod | `0` violations (`0` crit, `0` serious) | `0` violations (`0` crit, `0` serious) | `0 px` | `1` |

## 4. Specific Accessibility Defects Remediated

1. **MRV Dashboard 12+ Contrast Violations (`a505a9c`):** Replaced all low-opacity `text-mist/30..70`, light-failing `text-cyan-400`/`text-rose-400`/`text-amber-400`, and `text-white`/`text-gray-400` in `MRVDashboard.jsx`, `IotStationCard.jsx`, `SystemTelemetryCard.jsx`, `AssetHealthAlertsCard.jsx`, and `TelemetryChart.jsx` with dual-theme semantic tokens (`text-fg-primary`, `text-fg-secondary`, `text-fg-muted`, `text-secondary-accent`, `text-status-danger`, `text-status-warning`, `text-accent`).
2. **Marketplace Dark-Mode Contrast (`c28b993`):** Replaced `text-slate-500` (`3.88:1` on `#091612`) and `text-slate-400` across `MarketplaceGrid.jsx`, `MarketplaceTable.jsx`, `MrvDossierModal.jsx`, and `MarketplaceFilterBar.jsx` with `text-fg-muted` (`8.32:1` dark / `5.86:1` light).
3. **WCAG 2.5.3 Label in Name (`8f19ea5`):** Updated legacy `aria-label="CarbonZero Home"` on links wrapping `<BrandLogo>` in `Footer.jsx`, `EditorialLanding.jsx`, `Navbar.jsx`, `DashboardSidebar.jsx`, and `MobileDrawer.jsx` to `aria-label="CarbonOS Home"`.
4. **Public Mobile Drawer Light-Mode Contrast (`27aca8f`):** Replaced dark-only `text-white/90` and `border-white/10` in `Navbar.jsx` mobile drawer with `bg-bg-surface`, `text-fg-primary`, and `border-border-subtle`.
5. **Keyboard, Focus, Skip Links & Reduced Motion:** Verified skip-to-main-content links in both `MarketingLayout` and `DashboardLayout`, visible `:focus-visible` outlines (`focus-ring-standard`), `44px` touch targets, `Escape`/Tab focus traps in `Modal`/`ConfirmDialog`/`MobileDrawer`/`Navbar`, `sr-only` chart tables, and `<MotionConfig reducedMotion="user">`.

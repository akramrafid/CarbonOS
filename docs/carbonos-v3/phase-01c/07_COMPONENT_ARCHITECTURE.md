# Phase 01C — Component Architecture

## 1. Layered Primitive Architecture

All CarbonOS UI primitives live under `src/components/ui/` and are re-exported cleanly from the unified barrel `src/components/ui/index.js`. Every interactive control enforces:
- Minimum `44px` mobile touch target (`min-h-[44px]`, `min-w-[44px]` for icon buttons).
- Semantic token styling only (`bg-bg-surface`, `text-fg-primary`, `border-border-strong`, `focus-ring-standard`).
- Keyboard operability (`Tab`, `Enter`, `Space`, `Escape`, arrow keys where applicable) and WAI-ARIA landmarks/roles.
- Explicit single-primary-CTA governance (`at most ONE variant="primary" Button per view/panel`, enforced in unit and E2E tests).

## 2. Core Enterprise Primitives

| Module | Exported Components | Key Accessibility & Contract Guarantees |
| :--- | :--- | :--- |
| `Button.jsx`, `IconButton.jsx` | `Button`, `IconButton` | `data-variant` attribute, `min-h-[44px]`, loading spinner, required `aria-label` on icon buttons |
| `Input.jsx`, `FormControls.jsx` | `Input`, `Textarea`, `Select`, `Checkbox`, `RadioGroup`, `Switch`, `Slider`, `SearchInput` | Associated `<label htmlFor>`, `aria-invalid`, `aria-describedby` for errors/hints, `role="switch"`, `role="radiogroup"`, clear button in `SearchInput` |
| `FeedbackPrimitives.jsx` | `Alert`, `Accordion`, `ConfirmDialog`, `ErrorState`, `OfflineState`, `FilterChips`, `Pagination`, `AuditTimeline` | `role="alert"` / `status`, `aria-expanded` accordion, focus-trapped `Modal`-based `ConfirmDialog`, semantic `<nav aria-label="Pagination">`, `<ol>` chronological `AuditTimeline` |
| `Card.jsx`, `DataTable.jsx`, `Tabs.jsx`, `Modal.jsx`, `Drawer.jsx`, `Dropdown.jsx`, `Tooltip.jsx`, `Toast.jsx`, `Skeleton.jsx`, `EmptyState.jsx`, `PageHeader.jsx`, `StatCard.jsx`, `Badge.jsx`, `ThemeToggle.jsx` | Core layout, data, and overlay primitives | Single `<h1>` inside `PageHeader`, `touch-pan-x` responsive `DataTable`, portaled `Tooltip`, `aria-live` `Toast`, segmented `radiogroup` `ThemeToggle` |

## 3. Domain-Specific Climate & Provenance Primitives (`ClimatePrimitives.jsx`)

Designed specifically for financial-grade carbon accounting and scientific MRV so UI surfaces never overstate confidence or misrepresent missing data:

| Component | Responsibility | Scientific Integrity Safeguard |
| :--- | :--- | :--- |
| `EmissionsMetric` | Primary GHG KPI card (`tCO2e`, `kgCO2e`, etc.) | Renders explicit `—` (never `0`) when value is `null`/`undefined`/`NaN`; displays `ScopeIndicator`, `UncertaintyIndicator`, `DataProvenanceBadge`, `MethodologyReference` |
| `ScopeIndicator` | Scope 1, Scope 2 (Location/Market), Scope 3, Removals tag | Uses color-blind-safe `--color-scope-*` tokens plus explicit text label (never color alone) |
| `UncertaintyIndicator` | Displays `±X.X%` uncertainty or explicit unquantified status | Never invents an uncertainty percentage when omitted |
| `EvidenceStatus` | `verified_internal`, `pending`, `unverified`, `rejected` | Distinguishes internal dual-control approval from external third-party assurance |
| `ModelReadinessBadge` | `prototype`, `calibrated`, `research`, `deprecated` | Prevents research ML/dMRV modules from appearing as certified production instruments |
| `AssuranceBoundary` | Explicit assurance disclaimer block | Renders `"Not Externally Assured or Verified"` unless both `assured` and `verifierRef` are explicitly supplied |
| `ConnectivityStatus` | `CONNECTED`, `DEGRADED`, `OFFLINE`, `DEMO_ISOLATED` | Case-insensitive, custom `label` support, never implies live telemetry when disconnected or in demo sandbox |
| `FreshnessIndicator` | ISO timestamp freshness readout | Explicitly displays `"Timestamp unavailable"` when timestamp is missing/invalid |
| `MethodologyReference` | Standard + version + optional SHA-256 digest tag | Links calculations to GHG Protocol, ISO 14064-1, IPCC 2006, Verra VM0047/VM0033/VM0044 |

## 4. Development-Only Showcase & Representative Reference Implementations

- **Dev-Only Showcase:** `src/app/dev/design-system/page.jsx` renders `src/views/dev/DesignSystemShowcase.jsx` ONLY when `process.env.NODE_ENV !== 'production'`. In production builds (`export const dynamic = 'force-dynamic'`), it executes `notFound()` before any client layout streams, returning a genuine **HTTP `404`** (verified by live HTTP check and unit test).
- **Representative Production Implementations Live Across CarbonOS:**
  1. Unified public navigation header & footer (`src/components/Navbar.jsx`, `src/components/Footer.jsx`)
  2. Responsive enterprise application shell (`DashboardLayout.jsx`, `DashboardSidebar.jsx`, `TopBar.jsx`, `MobileDrawer.jsx`)
  3. MRV sensor status, freshness & dual-theme telemetry panel (`src/views/platform/mrv/IotStationCard.jsx`, `SystemTelemetryCard.jsx`, `AssetHealthAlertsCard.jsx`)
  4. Marketplace dual-theme listing grid/table (`src/components/marketplace/MarketplaceGrid.jsx`, `MarketplaceTable.jsx`)
  5. Climate accounting & visualization primitives (`ClimatePrimitives.jsx`, `ClimateCharts.jsx`, `FeedbackPrimitives.jsx`)

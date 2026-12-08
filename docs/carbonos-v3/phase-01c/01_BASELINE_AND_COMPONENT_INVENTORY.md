# Phase 01C — Baseline Verification & Component Inventory

## 1. Preceding Approved Baseline Verification

| Verification Check | Verified Value |
| :--- | :--- |
| Repository | `https://github.com/akramrafid/CarbonOS` |
| Approved Preceding Branch | `upgrade/carbonos-v3-phase-01b` |
| Approved Baseline Commit SHA | `c5873267eae5e1b78cf79056ca27f6e17409fc80` |
| Phase 01C Implementation Branch | `upgrade/carbonos-v3-phase-01c` (branched cleanly from `c5873267eae5e1b78cf79056ca27f6e17409fc80`) |
| Preceding Remote CI (`frontend-quality`) | Run `48074875822` — `completed / success` |
| Preceding Remote CI (`esg-ci`) | Run `48074875570` — `completed / success` (`django-backend`, `backend`, `frontend`, `mutation`) |
| Hosted Production Reference | `https://carbon-os-beta.vercel.app/` (hosted inference recovery remains separately blocked; untouched in Phase 01C) |

## 2. Route Inventory & 44-vs-43 Discrepancy Reconciliation

Earlier Phase 00 documentation (`docs/carbonos-v3/phase-00/02_ROUTE_AND_FEATURE_INVENTORY.md`) reported 44 routes while Phase 01A/01B production Next.js builds reported 43 compiled routes. Direct filesystem and build-manifest audit resolves the discrepancy completely:

- **Static & dynamic page files in `src/app/` at baseline (`c587326`):** `42` `page.jsx` files (`18` public/marketing + `24` dashboard/application) plus `1` custom `src/app/not-found.jsx` (`/_not-found`) = **`43` compiled routes** (`42` static `○` + `1` dynamic `ƒ` `/harvestguard/risk-analysis/[batchId]`).
- **Root cause of the "44" figure:** Phase 00's inventory table contained `24` dashboard route rows but mislabeled its section header as `26 Routes` (`18 + 26 = 44`). Zero routes were removed or dropped during Phases 01A, 01B, or 01C.
- **Phase 01C addition:** Added `1` development-only route (`src/app/dev/design-system/page.jsx`, compiled as `ƒ /dev/design-system`, strictly gated via `process.env.NODE_ENV === 'production'` -> `notFound()` returning HTTP `404` in production builds). Total Next.js App Router entries: `45` (`43` static `○` + `2` dynamic `ƒ`), of which `43` are production-accessible.

## 3. Layout Shells & Navigation Inventory

| Shell / Component | Path | Baseline State (`c587326`) | Phase 01C Upgrade |
| :--- | :--- | :--- | :--- |
| Root Layout & Fonts | `src/app/layout.jsx` | External Google Fonts `<link>` + global `/hero_landscape.webp` preload | Self-hosted `next/font/google` (`Inter`, `Plus_Jakarta_Sans`, `JetBrains_Mono`, `Noto_Sans_Bengali`), single-font preload, CarbonOS metadata & `/favicon.svg` |
| Marketing Shell | `src/components/layout/MarketingLayout.jsx` | Persistent `<Navbar />` + `<main>` + `<Footer />` | Added accessible `Skip to main content` link |
| Public Header | `src/components/Navbar.jsx` | `fixed bottom-3 sm:bottom-6` floating pill + dark-only `text-white/90` mobile drawer | Replaced with authoritative `sticky top-0` top header, clean 6 top-level links, `EN / বাংলা`, theme toggle, `Sign In`, `Request Pilot`, dual-theme focus-trapped mobile drawer |
| Enterprise Shell | `src/components/layout/DashboardLayout.jsx` | Persistent sidebar + topbar + mobile drawer + mobile tab bar + `⌘K` palette | Unified brand labels (`CarbonOS`), module suite switcher (`All / Core OS / Field`), semantic `ConnectivityStatus` pill in topbar |
| Footer | `src/components/Footer.jsx`, `src/config/footer.config.js` | Mixed `CarbonZero` / `Carbon Zero BD` labels | Unified `CarbonOS` brand lockup, tagline `Measure. Verify. Transform.`, WCAG 2.5.3 matching `aria-label="CarbonOS Home"` |

## 4. UI Component & Token Inventory

### Preserved Baseline Primitives (`src/components/ui/`)
`Badge`, `Button`, `Card`, `DataProvenanceBadge`, `DataTable`, `DevGridOverlay`, `Drawer`, `Dropdown`, `EmptyState`, `Grid`, `IconButton`, `Input`, `KpiTicker`, `Modal`, `PageHeader`, `PageSkeleton`, `Section`, `Skeleton`, `StatCard`, `Tabs`, `ThemeToggle`, `Toast`, `Tooltip`, `TopProgressBar`.

### Added Phase 01C Primitives (`src/components/ui/` & `src/lib/`)
- **Form Controls (`FormControls.jsx`):** `Textarea`, `Select`, `Checkbox`, `RadioGroup`, `Switch`, `Slider`, `SearchInput`
- **Feedback & Enterprise Patterns (`FeedbackPrimitives.jsx`):** `Alert`, `Accordion`, `ConfirmDialog`, `ErrorState`, `OfflineState`, `FilterChips`, `Pagination`, `AuditTimeline`
- **Climate Intelligence & Provenance (`ClimatePrimitives.jsx`):** `EmissionsMetric`, `ScopeIndicator`, `UncertaintyIndicator`, `EvidenceStatus`, `ModelReadinessBadge`, `AssuranceBoundary`, `ConnectivityStatus`, `FreshnessIndicator`, `MethodologyReference`
- **Data Visualization & Formatting (`ClimateCharts.jsx`, `src/lib/climateFormat.js`):** `ScopeBreakdownBar`, `EmissionsTrendChart`, `formatEmissions`, `formatEnergy`, `formatWater`, `formatCurrency`, `formatPercent`, `formatUncertaintyRange`, `formatIsoDate`, `SCOPE_SERIES_SPEC`
- **Motion Primitives (`MotionPrimitives.jsx`, `src/lib/motion.js`):** `MOTION_SCALE`, 13 `MOTION_PRESETS`, `createMotionPreset`, `MotionSurface`, `MotionStaggerGroup`, `MotionStaggerItem`, `MotionDisclosure`
- **Barrel Export:** `src/components/ui/index.js`

## 5. Known Baseline Defects Addressed in Phase 01C

1. **MRV Dashboard 12 serious contrast nodes:** Eliminated across `MRVDashboard.jsx`, `IotStationCard.jsx`, `SystemTelemetryCard.jsx`, `AssetHealthAlertsCard.jsx`, and `TelemetryChart.jsx` (verified `0` axe violations in Dark & Light themes).
2. **Marketplace dark-mode `text-slate-500` contrast failures:** Eliminated across `MarketplaceGrid.jsx`, `MarketplaceTable.jsx`, `MrvDossierModal.jsx`, and `MarketplaceFilterBar.jsx` (`0` violations in both themes).
3. **Brand fragmentation (`CarbonZero` / `Carbon Zero BD` / `CarbonOS`):** Unified primary brand identity, favicon, SVGs, wordmarks, ARIA labels, and page titles to `CarbonOS`.
4. **Mobile LCP bottleneck (`4,859 ms` reported / `6,887 ms` measured):** Eliminated blocking 1.48s full-screen splash curtain and font/asset preload contention; 3-run median mobile LCP reduced to **`1,355 ms`** (`100` Lighthouse Performance).

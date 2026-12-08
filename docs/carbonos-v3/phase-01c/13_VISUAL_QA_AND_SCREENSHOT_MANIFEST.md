# Phase 01C — Visual QA & Screenshot Manifest

## 1. Visual Inspection Summary

Real headless Chromium screenshots were captured across **all 7 required viewports** (`1920×1080`, `1440×900`, `1280×800`, `1024×768`, `768×1024`, `390×844`, `360×800`), **both themes** (`Obsidian Forest` Dark and `Editorial Ivory` Light), **bilingual English + Bangla (`বাংলা`) rendering**, **11 production routes**, and the **development-only `/dev/design-system` showcase**.

Every single capture reported **`0 px` horizontal overflow** (`scrollWidth <= innerWidth`) and clean single `<h1>` visual hierarchy.

### Visual Defects Caught & Resolved During Screenshot Review
1. **TopBar Connectivity Pill Mismatch:** Initial review of `mrv-dashboard-light-1440x900.png` and `dev-design-system-dark-1440x900.png` showed `Offline / Unreachable` in the topbar because `ConnectivityStatus` expected uppercase `status` while `TopBar.jsx` passed lowercase `state="demo"` + `label="Preview Mode"`. Fixed in `ClimatePrimitives.jsx` (`8f19ea5`) and verified visually (`Preview Mode` in calm amber pill, `DISCONNECTED` on offline IoT card).
2. **Bracketed Header CTA Text:** Initial review of `technology-dark-1440x900.png` showed `[Request Demo] ↗` pulled from legacy `i18n.js` brackets. Fixed in `Navbar.jsx` (`8f19ea5`) and re-verified cleanly as `Request Pilot ↗`.
3. **Dark-Mode Theme Sync in Automated Captures:** Initial review revealed `mrv-dashboard-dark-1440x900.png` had rendered in light mode until `StorageEvent` synchronization fired `ThemeContext`. Fixed and re-verified genuine Obsidian Forest (`#091612`) rendering across all dark screenshots.

## 2. Complete Screenshot Manifest (`32` Unique Verified Captures)

Full machine-readable manifest: [visual-qa-manifest.json](file:///Users/asifzaman/Desktop/CarbonOS%203.0/CarbonOS/docs/carbonos-v3/phase-01c/logs/visual-qa-manifest.json).

| File (`docs/carbonos-v3/phase-01c/...`) | Route | Theme | Viewport | Language | Overflow |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `screenshots/home-dark-1920x1080.png` | `/` | Dark (Obsidian Forest) | `1920×1080` | `en` | `0 px` |
| `screenshots/home-dark-1440x900.png` | `/` | Dark (Obsidian Forest) | `1440×900` | `en` | `0 px` |
| `screenshots/home-light-1440x900.png` | `/` | Light (Editorial Ivory) | `1440×900` | `en` | `0 px` |
| `screenshots/home-dark-1280x800.png` | `/` | Dark (Obsidian Forest) | `1280×800` | `en` | `0 px` |
| `screenshots/home-dark-1024x768.png` | `/` | Dark (Obsidian Forest) | `1024×768` | `en` | `0 px` |
| `screenshots/home-dark-768x1024.png` | `/` | Dark (Obsidian Forest) | `768×1024` | `en` | `0 px` |
| `screenshots/home-dark-390x844.png` | `/` | Dark (Obsidian Forest) | `390×844` | `en` | `0 px` |
| `screenshots/home-dark-360x800.png` | `/` | Dark (Obsidian Forest) | `360×800` | `en` | `0 px` |
| `screenshots/home-bn-dark-1440x900.png` | `/` | Dark (Obsidian Forest) | `1440×900` | `bn` | `0 px` |
| `screenshots/technology-dark-1440x900.png` | `/technology` | Dark (Obsidian Forest) | `1440×900` | `en` | `0 px` |
| `screenshots/how-it-works-dark-1440x900.png` | `/how-it-works` | Dark (Obsidian Forest) | `1440×900` | `en` | `0 px` |
| `screenshots/platform-esg-dark-1440x900.png` | `/platform/esg` | Dark (Obsidian Forest) | `1440×900` | `en` | `0 px` |
| `screenshots/platform-esg-light-1440x900.png` | `/platform/esg` | Light (Editorial Ivory) | `1440×900` | `en` | `0 px` |
| `screenshots/platform-esg-bn-dark-1440x900.png` | `/platform/esg` | Dark (Obsidian Forest) | `1440×900` | `bn` | `0 px` |
| `screenshots/saas-dashboard-dark-1440x900.png` | `/platform/saas-dashboard` | Dark (Obsidian Forest) | `1440×900` | `en` | `0 px` |
| `screenshots/carbon-monitoring-dark-1440x900.png` | `/carbon-monitoring` | Dark (Obsidian Forest) | `1440×900` | `en` | `0 px` |
| `screenshots/carbon-monitoring-light-1440x900.png` | `/carbon-monitoring` | Light (Editorial Ivory) | `1440×900` | `en` | `0 px` |
| `screenshots/carbon-registry-dark-1440x900.png` | `/platform/carbon-registry` | Dark (Obsidian Forest) | `1440×900` | `en` | `0 px` |
| `screenshots/carbon-registry-light-1440x900.png` | `/platform/carbon-registry` | Light (Editorial Ivory) | `1440×900` | `en` | `0 px` |
| `screenshots/mrv-dashboard-dark-1440x900.png` | `/platform/mrv-dashboard` | Dark (Obsidian Forest) | `1440×900` | `en` | `0 px` |
| `screenshots/mrv-dashboard-light-1440x900.png` | `/platform/mrv-dashboard` | Light (Editorial Ivory) | `1440×900` | `en` | `0 px` |
| `screenshots/mrv-dashboard-light-1024x768.png` | `/platform/mrv-dashboard` | Light (Editorial Ivory) | `1024×768` | `en` | `0 px` |
| `screenshots/mrv-dashboard-light-768x1024.png` | `/platform/mrv-dashboard` | Light (Editorial Ivory) | `768×1024` | `en` | `0 px` |
| `screenshots/mrv-dashboard-light-390x844.png` | `/platform/mrv-dashboard` | Light (Editorial Ivory) | `390×844` | `en` | `0 px` |
| `screenshots/marketplace-dark-1440x900.png` | `/platform/marketplace` | Dark (Obsidian Forest) | `1440×900` | `en` | `0 px` |
| `screenshots/marketplace-light-1440x900.png` | `/platform/marketplace` | Light (Editorial Ivory) | `1440×900` | `en` | `0 px` |
| `screenshots/forbidden-dark-1440x900.png` | `/forbidden` | Dark (Obsidian Forest) | `1440×900` | `en` | `0 px` |
| `screenshots/forbidden-light-1440x900.png` | `/forbidden` | Light (Editorial Ivory) | `1440×900` | `en` | `0 px` |
| `screenshots/not-found-404-dark-1440x900.png` | `/nonexistent-phase01c-404` | Dark (Obsidian Forest) | `1440×900` | `en` | `0 px` |
| `screenshots/not-found-404-light-1440x900.png` | `/nonexistent-phase01c-404` | Light (Editorial Ivory) | `1440×900` | `en` | `0 px` |
| `screenshots/dev-design-system-dark-1440x900.png` | `/dev/design-system` (dev-only) | Dark (Obsidian Forest) | `1440×900` | `en` | `0 px` |
| `screenshots/dev-design-system-light-1440x900.png` | `/dev/design-system` (dev-only) | Light (Editorial Ivory) | `1440×900` | `en` | `0 px` |

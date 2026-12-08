# Phase 01C — Application Shell Specification

## 1. Public Marketing Shell (`MarketingLayout.jsx` + `Navbar.jsx` + `Footer.jsx`)

### Upgrade Summary
- **Replaced legacy floating bottom pill (`fixed bottom-3 sm:bottom-6`)** with an authoritative **sticky top navigation bar** (`sticky top-0 z-50 border-b border-border-subtle bg-bg-canvas/90 backdrop-blur-md`, elevating to `bg-bg-surface/95 shadow-sm` on scroll).
- **Skip Link:** Added accessible `<a href="#main-content" className="sr-only focus:not-sr-only ...">Skip to main content</a>` inside `MarketingLayout.jsx`.
- **Container Discipline:** Bounded by `max-w-7xl` (`1280px`) with `h-16` (`64px`) height, eliminating 1920px+ blowout and guaranteeing `0px` horizontal overflow from `320px` to `1920px`.
- **Working Top-Level Destinations (Zero Dead Links):**
  - `Platform` -> `/platform/saas-dashboard`
  - `MRV` -> `/carbon-monitoring`
  - `ESG` -> `/platform/esg`
  - `Solutions` -> `/#sectors`
  - `Trust` -> `/company/trust`
  - `Pricing` -> `/#pricing`
- **Right Utility Controls:** Bilingual `EN / বাংলা` toggle (`min-h-[44px]`), Obsidian Forest / Editorial Ivory theme toggle (`#theme-toggle-btn`, `44×44px`), `Sign In` (`/platform/esg`), and `Request Pilot` (opens `RequestDemoModal`, intentionally omitting `data-variant="primary"` so marketing heroes preserve the sole primary CTA).
- **Mobile Navigation Drawer (`#mobile-menu-drawer`):** Rebuilt with semantic tokens (`bg-bg-surface`, `text-fg-primary`, `border-border-subtle`) so it renders at full AA contrast in both Dark and Light themes (fixing the legacy dark-only `text-white/90` defect), complete with body scroll-lock, `Escape` dismissal, and `Tab`/`Shift+Tab` focus trapping.

## 2. Enterprise Application Shell (`DashboardLayout.jsx`)

| Sub-System | Component | Specification |
| :--- | :--- | :--- |
| Desktop & Tablet Sidebar | `DashboardSidebar.jsx` | Sticky `h-screen` rail: `256px` (`w-64`) expanded, `64px` (`w-16`) icon rail with portaled tooltips; auto-collapses on `<1280px`; global `Ctrl/Cmd+B` shortcut; independent scroll with top/bottom gradient fade masks; active item auto-scroll (`scrollIntoView`) and Framer Motion shared-element `layoutId` pill. |
| Workspace Module Switcher | `DashboardSidebar.jsx` | Subtle 3-way segmented filter (`All` / `Core OS` / `Field`) distinguishing Core CarbonOS enterprise modules (`National MRV & Satellite` + `Enterprise & ESG`) from the agricultural `Farmer's AI & Field` (`HarvestGuard`) suite while defaulting to `All` so every route remains immediately discoverable. |
| Enterprise TopBar | `TopBar.jsx` | Sticky `h-16` header featuring mobile drawer trigger (`<768px`), config-driven auto-breadcrumbs (`getBreadcrumbs`), semantic `ConnectivityStatus` badge (`Preview Mode` / `Sandbox Mode` / `Authenticated`), `⌘K` Command Palette trigger, sample telemetry notifications popover, `EN / বাংলা` toggle, theme toggle, and session account menu with full storage + OIDC/demo sign-out. |
| Command Palette | `CommandPalette.jsx` | Global `Ctrl/Cmd+K` search across all 16 workspace routes and 9 marketing/documentation routes (`getAllSearchableItems`). |
| Mobile Navigation | `MobileDrawer.jsx` + `MobileTabBar.jsx` | Slide-over drawer with focus trap + persistent `<768px` 5-action bottom tab bar (`ESG`, `MRV`, `GIS Map`, `Crops`, `More`) with `48px` touch targets and `env(safe-area-inset-bottom)` safe-area padding. |
| Workspace Footer | `Footer.jsx` (`variant="slim"`) | Compact product footer on `md+` screens with unified `CarbonOS` mark and working legal/trust links. |

## 3. Navigation & Brand Consistency

- All `CarbonZero Home` ARIA labels across `Navbar.jsx`, `DashboardSidebar.jsx`, `MobileDrawer.jsx`, `Footer.jsx`, and `EditorialLanding.jsx` were unified to `CarbonOS Home` to satisfy WCAG 2.5.3 Label in Name alongside the `<BrandLogo>` text.
- `RouteTransitionOutlet.jsx` now sets `document.title = \`${pageTitle} | CarbonOS\``.

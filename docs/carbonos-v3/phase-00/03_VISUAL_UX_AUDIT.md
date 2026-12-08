# 03 — Full Browser & Visual UX Audit

- **Audit Date:** 2026-12-08
- **Audited Production URL:** `https://carbon-os-beta.vercel.app/`
- **Tooling Used:** Automated Playwright Chromium (`chromium_headless_shell-1248`) across all **7 required viewports** (`1920x1080`, `1440x900`, `1280x800`, `1024x768`, `768x1024`, `390x844`, `360x800`) and **23 live routes** (desktop `1440x900`) + **7 live routes** (mobile `390x844`), backed by 27 captured PNG screenshots in `docs/carbonos-v3/phase-00/screenshots/` and full JSON telemetry in `docs/carbonos-v3/phase-00/logs/live-browser-audit.json` & `live-cwv-metrics.json`.
- **Visual Inspection Method:** Direct pixel-level visual inspection of captured PNG screenshots via multimodal image reading.

---

## 1. Multi-Viewport Matrix (Homepage `/`)

| Viewport | HTTP | Horizontal Overflow | `<h1>` Count | FCP (Lab) | Load (Lab) | Console Errors | Failed Requests | Visual Assessment |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `1920 × 1080` | 200 | 0 px | 1 | 932 ms | 1,070 ms | 0 | 0 | Clean wide editorial grid, zero overflow; cold transfer **3,637 KB** (`3,061 KB` images). |
| `1440 × 900` | 200 | 0 px | 1 | 144 ms (cached) | 124 ms | 0 | 0 | Strong above-the-fold composition, but displays `CarbonZero` brand mismatch, `97% DIRECT PAYOUT`, `1M+ smallholder rural farmers`, and 3 competing hero CTAs. |
| `1280 × 800` | 200 | 0 px | 1 | 152 ms (cached) | 138 ms | 0 | 0 | Hero fits well above fold; right-hand pipeline card readable. |
| `1024 × 768` | 200 | 0 px | 1 | 160 ms (cached) | 146 ms | 0 | 0 | Responsive split holds without clipping. |
| `768 × 1024` | 200 | 0 px | 1 | 372 ms (cached) | 113 ms | 0 | 0 | Stacks vertically cleanly; hero + interactive widget both visible (`live-home-768x1024.png`). |
| `390 × 844` | 200 | 0 px | 1 | 152 ms (cached) | 139 ms | 0 | 0 | Clean typography, zero overflow, 3 CTA buttons wrap onto 2 rows, interactive card peeks below fold (`live-home-390x844.png`). |
| `360 × 800` | 200 | 0 px | 1 | 124 ms (cached) | 113 ms | 0 | 0 | Readable at narrow Android width without horizontal scroll. |

---

## 2. Enterprise Credibility & First-Impression Evaluation

- **What Works Well:** The homepage (`EditorialLanding`) light-mode paper canvas (`#F2F3EE`), crisp dark-green accent, monospaced telemetry metadata, and zero horizontal overflow across all 7 viewports look markedly more refined than a generic dark-neon AI template.
- **What Breaks Enterprise Credibility Immediately:**
  1. **Brand Identity Confusion:** Header shows `CarbonZero`, headings show `CarbonOS ESG`, footer shows `Carbon Zero BD (CarbonOS)`, sidebar footer shows crypto-style `Protocol Node Mainnet v2.4`, and `/farmers-ai` launches `Enter HarvestGuard`. An enterprise CFO/sustainability buyer cannot tell what company or product they are evaluating.
  2. **Broken Primary Application on Live Site:** Clicking into `/platform/esg` hits a dead-end `ESG Workspace Offline` error blaming `https://carbonos-inference.onrender.com`, with no working button to launch a demo session.
  3. **Self-Contradicting Integrity Claims:** Showing `AUDITED`, `Scope 1–3 Assured`, `Live Active`, `Live STAC / GEE`, `12,408 ACTIVE IOT NODES`, and `PEOPLE'S REPUBLIC OF BANGLADESH · DOE Article 6 DNA` alongside `DEMO DASHBOARD` and `DISCONNECTED / OFFLINE` destroys institutional trust with auditors and enterprise buyers.

---

## 3. Itemized Visual & UX Issue Register (All Evidence-Backed)

### Issue UX-01 — Floating Bottom Navbar Overlaps Content & Footer on All Sub-Marketing Pages
- **Severity:** **Critical (P0)**
- **Affected Routes:** `/how-it-works`, `/technology`, `/company/about`, `/company/careers`, `/company/api-docs`, `/company/trust`, `/sectors/*`, `404`
- **Screenshot Reference:** `docs/carbonos-v3/phase-00/screenshots/live-company-careers-1440x900.png`, `live-how-it-works-1440x900.png`, `live-nonexistent-audit-404-1440x900.png`
- **Responsible Component:** `src/components/Navbar.jsx:129` (`className="fixed bottom-3 sm:bottom-6 ..."`), `src/components/layout/MarketingLayout.jsx`
- **Observed Defect:** Unlike `/` (which renders a top sticky navbar), every other marketing page pins a wide pill navbar at the **bottom** of the viewport, physically obscuring the footer headline (`"Ready to Scale Bangladesh's..."`) and displaying literal brackets on `[Request Demo]`.
- **Recommended Correction:** Unify all public/marketing routes under a single sticky top navigation bar (consistent with Linear/Stripe/Watershed), removing the bottom floating dock and removing square brackets from CTA copy.
- **Acceptance Criteria:** 100% of marketing routes share one sticky top header; zero viewport-fixed element overlaps page content or footer at any of the 7 viewports.

### Issue UX-02 — Primary ESG Workspace Completely Offline on Live Deployment With Missing Demo CTA
- **Severity:** **Critical (P0)**
- **Affected Routes:** `/platform/esg`, `/esg`
- **Screenshot Reference:** `live-platform-esg-1440x900.png`, `live-platform-esg-390x844.png`
- **Responsible Component:** `src/views/platform/esg/EsgWorkspace.jsx`, `src/lib/esgApi.js`
- **Observed Defect:** Live page renders `ESG Workspace Offline — The remote API server (https://carbonos-inference.onrender.com) is signed out, cold-starting, or unreachable.` Copy says *"Start a new isolated demo session or sign in with SSO"*, yet only a single `Retry remote connection` button is rendered. Top-right avatar simultaneously claims `MR Workspace Session Tenant Operator` while signed out.
- **Recommended Correction:** Deploy an always-warm API backend (or configure explicit interactive sandbox mode with clear `Launch Sandbox Session` + `Sign in with SSO` CTAs) and render an honest `Signed Out / Guest` account state when unauthenticated.
- **Acceptance Criteria:** Live `/platform/esg` either connects to a healthy API (`HTTP 200 /api/esg/health`) or offers a single-click isolated demo launcher with accurate auth badge state.

### Issue UX-03 — Truncated KPI Values & Labels on Carbon Registry & Sidebar at 1440px Desktop
- **Severity:** **High (P1)**
- **Affected Routes:** `/platform/carbon-registry`, all `(dashboard)` routes
- **Screenshot Reference:** `live-platform-carbon-registry-1440x900.png`, `live-platform-esg-1440x900.png`
- **Responsible Component:** `src/views/platform/registry/RegistryOverviewTab.jsx`, `src/components/layout/DashboardSidebar.jsx`
- **Observed Defect:** At `1440×900` desktop, the 5-column KPI row on `/platform/carbon-registry` cuts off primary metric values mid-word: **`100% Eligi`** and **`Merkle C...`**, plus card titles (`Bangladesh NDC Retent...`, `DOE Positive List ...`, `Cryptographic Pr...`). Left sidebar truncates **`GIS Biomass Heat...`** even at 1440px.
- **Recommended Correction:** Cap dashboard KPI rows to 3–4 columns on desktop with fluid typography (`clamp()`), concise labels, and `260px` sidebar width (or shorter domain labels like `Climate Atlas`).
- **Acceptance Criteria:** Zero `text-overflow: ellipsis` truncation on any KPI value, card header, or primary desktop sidebar label at `1280px` and `1440px`.

### Issue UX-04 — Brand Split & Competing Product Identities Across Every Route
- **Severity:** **High (P1)**
- **Affected Routes:** All 44 routes (`/`, `/platform/*`, `/farmers-ai`, `/company/*`)
- **Screenshot Reference:** `live-home-1440x900.png`, `live-platform-esg-1440x900.png`, `live-farmers-ai-1440x900.png`
- **Responsible Component:** `src/app/layout.jsx`, `src/components/BrandLogo.jsx`, `src/config/footer.config.js`, `src/components/editorial/EditorialLanding.jsx`, `src/views/farmers-ai/FarmersAILanding.jsx`
- **Observed Defect:** `/` mentions `CarbonZero` 8 times and `CarbonOS` 14 times. Dashboard top-left displays `CarbonZero`, page titles display `CarbonOS ESG`, sidebar bottom displays `Protocol Node Mainnet v2.4`, and `/farmers-ai` renders an entire `Enter HarvestGuard` landing page inside the enterprise dashboard shell.
- **Recommended Correction:** Standardize 100% on **CarbonOS** (logo, wordmark, metadata, copy, footer), remove `Protocol Node Mainnet v2.4`, and separate AgroCarbon/HarvestGuard into a clearly scoped product module or standalone portal.
- **Acceptance Criteria:** Zero unintended occurrences of `CarbonZero` or `Mainnet v2.4` in rendered UI; consistent product taxonomy across marketing and app shells.

### Issue UX-05 — Self-Contradicting Demo vs "Audited / Live / Nominal" Status Badges
- **Severity:** **Critical (P0 — Commercial & Compliance Trust)**
- **Affected Routes:** `/platform/saas-dashboard`, `/carbon-monitoring`, `/platform/mrv-dashboard`, `/platform/carbon-registry`
- **Screenshot Reference:** `live-platform-saas-dashboard-1440x900.png`, `live-carbon-monitoring-1440x900.png`, `live-platform-mrv-dashboard-1440x900.png`, `live-platform-carbon-registry-1440x900.png`
- **Responsible Component:** `src/features/saas/components/ExecutiveOverviewPanel.jsx`, `src/views/platform/CarbonMonitoring.jsx`, `src/views/platform/mrv/SystemTelemetryCard.jsx`, `src/views/platform/registry/RegistryHeader.jsx`
- **Observed Defect:**
  - `/platform/saas-dashboard`: Displays `DEMO DASHBOARD` banner while simultaneously showing `• Live Active`, `AUDITED`, and `Scope 1–3 Assured` next to a real university's name (`East Delta University`).
  - `/platform/mrv-dashboard`: Shows `SYSTEM: NOMINAL` + `12,408 ACTIVE IOT NODES` + `450.2000 tCO2e MITIGATED TODAY` directly above `DISCONNECTED` / `OFFLINE` IoT sensor cards.
  - `/carbon-monitoring`: Shows `• Live STAC / GEE` and `450,000 tCO2e` with zero Demo banner even while the remote backend is offline.
  - `/platform/carbon-registry`: Displays `PEOPLE'S REPUBLIC OF BANGLADESH · DOE Article 6 DNA · World Bank PMI Workstream B` and `SHA-256 Root Hash Verified` on static seed data.
- **Recommended Correction:** Enforce a single centralized provenance badge component (`MEASURED` | `ESTIMATED` | `SANDBOX DEMO` | `OFFLINE`) wired to actual API response metadata; remove all hardcoded `AUDITED`, `NOMINAL`, `Live`, and sovereign endorsement badges.
- **Acceptance Criteria:** Zero demo/offline screens display `Live`, `Nominal`, `Audited`, `Verified`, or sovereign agency headers; real third-party organization names are never paired with fabricated metrics.

### Issue UX-06 — Nested Double-Tab Navigation Overload & Below-Fold Content Push on Mobile
- **Severity:** **High (P1)**
- **Affected Routes:** `/platform/saas-dashboard`, `/carbon-monitoring`
- **Screenshot Reference:** `live-platform-saas-dashboard-1440x900.png`, `live-platform-saas-dashboard-390x844.png`, `live-carbon-monitoring-390x844.png`
- **Responsible Component:** `src/views/platform/SaaSDashboard.jsx`, `src/views/platform/CarbonMonitoring.jsx`
- **Observed Defect:** Both pages stack a 3-tab primary bar on top of a 4-to-8-tab secondary bar inside a 15-item sidebar shell. On `390×844` mobile (`live-platform-saas-dashboard-390x844.png`), the header + demo banner + two wrapped tab groups consume 100% of the viewport height, pushing the actual dashboard content below the fold.
- **Recommended Correction:** Flatten navigation so top-level modules live in the sidebar (grouped into 4–5 clean sections) and each workspace uses at most ONE single-line horizontal tab bar (scrollable on mobile).
- **Acceptance Criteria:** No page renders nested tab bars; primary KPI/workspace content is visible above the fold at `390×844`.

### Issue UX-07 — Visual Monotony, Clipped Badges, Chart Missing Units & Ticker Overflow
- **Severity:** **Medium (P2)**
- **Affected Routes:** `/carbon-monitoring`, `/platform/saas-dashboard`, `/platform/marketplace`
- **Screenshot Reference:** `live-carbon-monitoring-1440x900.png`, `live-platform-saas-dashboard-1440x900.png`, `live-platform-marketplace-1440x900.png`
- **Responsible Component:** `src/views/platform/CarbonMonitoring.jsx`, `src/components/marketplace/MarketplaceHero.jsx`, `src/features/saas/components/ExecutiveOverviewPanel.jsx`
- **Observed Defect:**
  - `/carbon-monitoring`: 8 uniform green-outlined cards (`border-emerald`) create visual noise; sub-card badges clip (`Abadie et`, `VM0047 Sec`).
  - `/platform/marketplace`: Live spot ticker clips `BD-COOKSTOVE (demo): ৳980/t ▼-0.4` mid-number at the right edge.
  - `/platform/saas-dashboard`: Emissions Trend Y-axis (`56, 45, 34, 22`) has no unit label; `Excellence Tier (A+)` wraps awkwardly across 2 lines inside a pill.
- **Recommended Correction:** Replace bright green card borders with subtle neutral borders (`1px`), reserve accent color for active states and primary data series, add explicit chart axis units (`tCO2e`), and make tickers horizontally scrollable or cleanly paginated.
- **Acceptance Criteria:** Zero clipped ticker values or pill badges at `1024px`–`1920px`; every chart declares axis units and data provenance.

### Issue UX-08 — Broken/Dead Interactive Controls, Duplicate Language Toggle & Console Error on `/farmers-ai`
- **Severity:** **High (P1)**
- **Affected Routes:** `/company/careers`, `/farmers-ai`, `/platform/project-onboarding`
- **Screenshot Reference:** `live-company-careers-1440x900.png`, `live-farmers-ai-1440x900.png`
- **Responsible Component:** `src/views/company/Careers.jsx`, `src/views/farmers-ai/FarmersAILanding.jsx`
- **Observed Defect:**
  - `/company/careers`: Both `Apply` buttons are completely non-functional dead elements.
  - `/farmers-ai`: Renders a second `English | বাংলা` pill toggle right below the `TopBar`'s `বাংলা` toggle, AND fires a runtime console error (`Camera access error: NotSupportedError: Not supported`) merely from loading the landing page.
- **Recommended Correction:** Merge honest Careers state (already authored on `origin/integration/unify-main`), remove duplicate page-level language switchers, and request camera permissions strictly on user click inside `/farmers-ai/camera` rather than on mount.
- **Acceptance Criteria:** Zero dead buttons across all routes; single global language toggle; zero console errors on route load.

### Issue UX-09 — Form Accessibility Gaps (25 Unlabeled Form Controls Across 4 App Routes)
- **Severity:** **High (P1 — WCAG 2.2 AA)**
- **Affected Routes:** `/platform/saas-dashboard` (12 unlabeled inputs), `/farmers-ai` (5), `/platform/marketplace` (4), `/harvestguard/dashboard` (4)
- **Evidence Reference:** `docs/carbonos-v3/phase-00/logs/live-browser-audit.json`
- **Recommended Correction:** Bind every `<input>`, `<select>`, and `<textarea>` to an explicit `<label htmlFor>` or `aria-label` via the shared `ui/Input` and `ui/Select` primitives.
- **Acceptance Criteria:** Automated Playwright/axe audit reports `0` unlabeled form controls across all 44 routes.

### Issue UX-10 — Incomplete Bangla Localization (3.5% Coverage)
- **Severity:** **Medium (P2 — Enterprise & Bangladesh Market)**
- **Affected Routes:** Virtually all dashboard and editorial pages
- **Evidence Reference:** Only `11 / 318` `.jsx` files import `useTranslation`; `src/i18n.js` is 283 lines.
- **Recommended Correction:** Establish namespace-based JSON translation catalogs (`common`, `nav`, `ledger`, `evidence`, `mrv`, `compliance`, `agro`) with CI key-parity enforcement between `en` and `bn`.
- **Acceptance Criteria:** Toggling `বাংলা` translates 100% of navigation, marketing, bill-intake wizard, and core ledger UI without mixed-language fallback regressions.

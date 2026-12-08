# 05 — Brand Identity & Design System Proposal

- **Audit Date:** 2026-12-08
- **Proposed Positioning:** **CarbonOS — The Climate Intelligence Operating System** (`Measure. Verify. Transform.`)
- **Primary Decision:** Retire all conflicting `CarbonZero` / `Carbon Zero BD` / `Protocol Node Mainnet v2.4` labels in UI/metadata and establish **CarbonOS** as a unified institutional climate brand.

---

## 1. Visual Direction Evaluation & Mathematical WCAG 2.2 Contrast Audit

All three proposed directions were mathematically validated using WCAG 2.1/2.2 relative luminance equations (`(L1 + 0.05) / (L2 + 0.05)`):

### 1.1 Starting Palette Contrast Audit (Measured)

| Direction | Primary Text / Bg | Primary Text / Surface | Muted Text / Bg | Muted Text / Surface | Accent / Bg | Accent2 / Bg | Border / Surface | Button Ink on Accent | Verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **A — Obsidian Forest** (`#091612` / `#11231D`) | `16.32:1` (AAA) | `14.45:1` (AAA) | `7.95:1` (AAA) | `7.04:1` (AAA) | `#A4E66E`: `12.44:1` (AAA) | `#56C6AD`: `8.88:1` (AAA) | `#284139`: `1.49:1` (hairline only) | `#091612` = `12.44:1` (**Never white** `1.49:1`) | **PASS** (add stronger `3.30:1` control border `#4F786A` for WCAG 1.4.11) |
| **B — Editorial Ivory** (`#F4F5EF` / `#FFFFFF`) | `13.53:1` (AAA) | `14.84:1` (AAA) | `#64776D`: **`4.35:1` (FAIL AA)** | `4.77:1` (AA) | `#397A48`: `4.73:1` (AA) | `#6BA6A0`: **`2.52:1` (FAIL AA & 1.4.11)** | `#DCE2D7`: `1.32:1` (hairline only) | `#FFFFFF` = `5.18:1` (AA) | **REQUIRES CORRECTION** (`muted` → `#52645B`, `accent2` → `#256D67`, control border → `#788B81`) |
| **C — Atlas Midnight** (`#0A111F` / `#111D2D`) | `16.59:1` (AAA) | `14.92:1` (AAA) | `7.56:1` (AAA) | `6.80:1` (AA+) | `#53D6B0`: `10.44:1` (AAA) | `#779DF1`: `7.08:1` (AAA) | `#293B4F`: `1.48:1` (hairline only) | `#0A111F` = `10.44:1` (**Never white** `1.81:1`) | **PASS** (strong geospatial feel, but navy-cyan palette overlaps with generic enterprise/dev SaaS) |

### 1.2 Recommended Final Visual Direction: **Dual-Mode "Obsidian Forest + Corrected Editorial Ivory"**

**Recommendation:** Adopt **Obsidian Forest (Direction A)** as CarbonOS's signature dark identity (cinematic public homepage hero, Climate Atlas geospatial workspace, dark-mode app) paired seamlessly with **WCAG-Corrected Editorial Ivory (Direction B)** as the default light enterprise accounting workspace (Carbon Ledger, Evidence Vault, Compliance Hub, Auditor views).

**Rationale:**
1. **Category Distinctiveness:** Deep botanical obsidian (`#091612`) + chlorophyll lime (`#A4E66E`) + delta teal (`#56C6AD`) evokes Bangladesh's Sundarbans, riverine delta, and orbital remote sensing without generic neon-cyberpunk or generic navy-blue SaaS clichés.
2. **Financial-Grade Readability:** CFOs, sustainability accountants, and ISO 14064 verifiers working in multi-column emission ledgers and PDF bill reviews perform best in calm, high-contrast **Editorial Ivory (`#F4F5EF` / `#FFFFFF`)** during daytime office use, with instant 1-click switch to **Obsidian Forest** for geospatial/dark environments.
3. **Atlas Midnight (`Direction C`) Role:** Reserve deep slate-blue tones strictly for ocean/hydrology basemap tiles and marine/satellite data layers rather than primary brand chrome.

---

## 2. Final WCAG 2.2 AA/AAA Validated Semantic Token System

| Semantic Token | Obsidian Forest (Dark) | Contrast (on Surface) | Editorial Ivory (Light — Corrected) | Contrast (on Surface) | Usage |
|---|---|---:|---|---:|---|
| `--bg-canvas` | `#091612` | — | `#F4F5EF` | — | Application & page canvas |
| `--bg-surface` | `#11231D` | — | `#FFFFFF` | — | Primary cards, sidebars, panels |
| `--bg-elevated` | `#172F27` | — | `#FAFAF7` | — | Popovers, drawers, hover surfaces |
| `--bg-inset` | `#0C1A15` | — | `#ECEEE6` | — | Table headers, code blocks, metric wells |
| `--border-hairline` | `#284139` | `1.49:1` (decorative) | `#DCE2D7` | `1.32:1` (decorative) | 1px card/table dividers only |
| `--border-control` | `#4F786A` | `3.30:1` (WCAG 1.4.11) | `#788B81` | `3.62:1` (WCAG 1.4.11) | Inputs, checkboxes, toggles, focusable boxes |
| `--fg-primary` | `#EAF3EC` | `14.45:1` (AAA) | `#142C24` | `14.84:1` (AAA) | Headings, primary copy, KPI values |
| `--fg-muted` | `#95B0A4` | `7.04:1` (AAA) | `#52645B` *(adjusted)* | `6.30:1` (AA+) | Metadata, captions, secondary labels (`5.75:1` on canvas) |
| `--accent-primary` | `#A4E66E` | `11.02:1` (AAA) | `#397A48` | `5.18:1` (AA) | Primary CTAs, active nav indicator, key highlight |
| `--accent-primary-fg` | `#091612` | `12.44:1` on accent | `#FFFFFF` | `5.18:1` on accent | Text/icon inside primary accent button |
| `--accent-secondary` | `#56C6AD` | `7.86:1` (AAA) | `#256D67` *(adjusted)* | `6.07:1` (AA+) | Geospatial layers, verified citations, secondary charts (`5.53:1` on canvas) |
| `--status-verified` | `#34D399` | `8.72:1` | `#1F7A52` | `5.34:1` | Externally assured / approved factors |
| `--status-warning` | `#FBBF24` | `9.81:1` | `#9A5800` | `5.57:1` | Provisional/estimated data, sandbox demo banner |
| `--status-danger` | `#F87171` | `5.92:1` | `#B91C1C` | `6.47:1` | Blocking calculation exceptions, failed gates |
| `--status-info` | `#779DF1` | `6.10:1` | `#1D4ED8` | `6.70:1` | Informational notices, telemetry sync |

---

## 3. Logo, Typography, Spacing, Grid & Component Specifications

### 3.1 Logo & Brand Mark Direction
- **Logomark:** Minimal geometric orbital/contour mark — two interlocking arcs forming a subtle `C` + delta meridian contour (works cleanly at `16px` favicon, `24px` sidebar mark, monochrome embossing on audit PDFs, and dark/light surfaces). Eliminate raster `266 KB` `logo-green.png` in favor of inline crisp `<svg>` (`< 2 KB`).
- **Wordmark:** `CarbonOS` in tight-tracked geometric grotesk (`Carbon` weight 600, `OS` weight 700 or mono badge). Never mix `CarbonZero`.

### 3.2 Typography Scale (Bilingual English + Bangla Parity)
- **Display / Headings:** `Plus Jakarta Sans` or `Instrument Sans` (fallback `Montserrat` already loaded) — crisp geometric precision; `-0.025em` tracking on `H1–H2`.
- **UI Body:** `Inter` or `Noto Sans` (clean multi-script neutrality).
- **Bangla Script (`lang="bn"`):** `Hind Siliguri` (400/500/600/700) with `line-height: 1.55` to prevent ascender/vowel-mark clipping.
- **Quantitative Telemetry & Serials:** `JetBrains Mono` with mandatory `font-variant-numeric: tabular-nums` on every emission total, factor, kWh, BDT/USD figure, and SHA-256 hash.

| Token | Clamp / Size | Line Height | Weight | Usage |
|---|---|---|---|---|
| `display-xl` | `clamp(2.5rem, 5vw, 4.25rem)` | `1.06` | 700 | Marketing Hero `H1` |
| `heading-lg` | `clamp(1.75rem, 2.5vw, 2.25rem)` | `1.18` | 700 | Section `H2` |
| `heading-md` | `1.25rem` (20px) | `1.3` | 600 | Workspace Page `H1` (`PageHeader`) |
| `heading-sm` | `1.0rem` (16px) | `1.4` | 600 | Card / Panel `H2` |
| `body-md` | `0.875rem` (14px) | `1.5` | 400 | Dense enterprise tables, forms, body |
| `body-sm` | `0.8125rem` (13px) | `1.45` | 400 | Descriptions, helper text |
| `mono-kpi` | `clamp(1.375rem, 2vw, 1.875rem)` | `1.15` | 700 | Primary KPI numbers (`tabular-nums`) |
| `mono-label` | `0.6875rem` (11px) | `1.3` | 500 | Uppercase tracked (`0.06em`) metadata, provenance badges |

### 3.3 Spacing, Grid, Radii, Elevation & Chart Palettes
- **Base Rhythm:** `4px` grid (`4, 8, 12, 16, 20, 24, 32, 48, 64, 96px`).
- **Grid System:** 12-column desktop (`max-w-[1440px]`, `24px` gutters); marketing prose capped at `68ch`; dashboard sidebar fixed `248px` (collapsible to `64px` icon rail) — zero label truncation.
- **Border Radii:** Sharp institutional restraint — `6px` inputs/buttons, `8px` panels/cards, `12px` modals/dialogs, `9999px` status badges only (no cartoonish `rounded-[2rem]` bubble cards).
- **Elevation / Shadows:** Prefer `1px solid var(--border-hairline)` + subtle surface stepping (`canvas → surface → elevated`). Drop shadows restricted strictly to floating menus, tooltips, and dialogs (`0 12px 32px rgba(9,22,18,0.18)`). Zero glowing neon shadows or ambient blur blobs.
- **Colorblind-Safe Chart Palette (Okabe-Ito-informed, 6 series):**
  1. Scope 1 (Direct Fuel): `#D97706` (light) / `#FBBF24` (dark)
  2. Scope 2 (Grid Electricity): `#256D67` (light) / `#56C6AD` (dark)
  3. Scope 3 (Value Chain): `#3B6FD8` (light) / `#779DF1` (dark)
  4. Removals / Sequestration: `#397A48` (light) / `#A4E66E` (dark)
  5. Baseline / Reference: `#64748B` (light) / `#94A3B8` (dark)
  6. Anomaly / Threshold: `#B91C1C` (light) / `#F87171` (dark)

### 3.4 Core Component Contracts
- **Iconography:** `lucide-react` exclusively (`1.5px` stroke, `16px` inline, `20px` nav) — zero emojis, zero mixed icon libraries.
- **Buttons:** 4 heights (`32px` compact table action, `36px` standard form/toolbar, `40px` marketing CTA, `44px` minimum mobile touch target). Strict rule: **at most ONE primary accent CTA per viewport/panel**.
- **Inputs & Forms:** Explicit `<label htmlFor>` required on 100% of controls; `1px solid var(--border-control)` (`>= 3.3:1` contrast); `2px` offset focus ring; inline unit suffix (`kWh`, `m³`, `L`, `BDT`) in `JetBrains Mono`.
- **Tables (Enterprise Carbon Ledger):** Sticky header + sticky first column, `40px` compact row height, right-aligned `tabular-nums`, inline provenance badge (`MEASURED` / `ESTIMATED` / `UNVERIFIED`), server-side pagination + CSV/JSON export.
- **Navigation, Dialogs, Tooltips & Map Controls:** Single unified sticky top nav on all marketing routes (no bottom dock); single-row tab bar max inside dashboard views; portaled focus-trapped modals (`Escape` closes); floating MapLibre controls grouped top-right with `1px` surface container + scale bar + coordinate readout + layer opacity slider.
- **Responsive Breakpoints:** `sm: 640px`, `md: 768px`, `lg: 1024px`, `xl: 1280px`, `2xl: 1536px` — verified across all 7 audit viewports (`360px` to `1920px`).

---

## 4. Proposed Homepage & Enterprise Dashboard Information Architecture

### 4.1 Proposed Homepage IA (`/` — Obsidian Forest Hero → Alternating Ivory/Obsidian Narrative)
1. **Unified Sticky Top Navigation:** `CarbonOS` logo | `Platform` (dropdown: Ledger, Evidence Vault, Climate Atlas, Compliance Hub) | `Solutions` (RMG & Textiles, Industrial, Carbon Projects) | `Methodology & Trust` | `Pricing` | `EN / বাংলা` | `Theme` | `Sign In` | Primary CTA: `Request Pilot` (1 primary button only).
2. **Hero (Obsidian Forest):** Positioning headline *"Measure. Verify. Transform."* + subheadline tailored to auditable GHG accounting & digital MRV for South Asian industry + **1 Primary CTA (`Book Enterprise Pilot`) + 1 Secondary CTA (`Explore Live Sandbox`)** + right/backdrop interactive **Earth-to-Bangladesh Climate Intelligence Canvas** (with honest methodology badges: `GHG Protocol Scope 1–2`, `Dual-Control Governance`, `SHA-256 Evidence Chain`).
3. **Interactive Bill-to-Carbon Walkthrough (Stripe-style):** Live step-through showing a DESCO/Titas bill → OCR bounding-box extraction → Human confirmation → Dual-control factor multiplication → Immutable calculation line & CBAM/ISO 14064 export.
4. **Core Platform Capabilities (4-pillar bento, no card monotony):** Carbon Ledger, Evidence Vault, Climate Atlas (dMRV), Compliance Hub.
5. **Scientific Rigor & Assurance Architecture:** Explicit separation of deterministic calculations from AI assistance, factor provenance lifecycle, and transparent scope disclosures (zero fake SLA or fabricated scale claims).
6. **Priority Industry Solutions:** RMG & Textile Exporters (primary beachhead), Manufacturing & Energy, Nature-Based Carbon Developers.
7. **Enterprise Security, Multi-Tenancy & API Preview:** Accurate, auto-verified OpenAPI snippets.
8. **Clean Unified Footer:** 4 structured columns, truthful contact/status links, language & theme controls.

### 4.2 Proposed Enterprise Dashboard Structure (`/app/*` or consolidated `/platform/*`)
Eliminate the 15-item cluttered sidebar and duplicate ESG dashboards (`SaaSDashboard` vs `EsgWorkspace`). Consolidate into **4 clear navigation domains**:
1. **Accounting & Governance:** `Overview` | `Carbon Ledger` (unified Scope 1–3) | `Evidence Vault` (Bill Intake + Documents) | `Emission Factors` (Dual-Control Registry) | `Compliance Hub` (CBAM, IFRS S2, ISO 14064, GRI).
2. **Intelligence & Planning:** `Climate Copilot` (Evidence-grounded RAG) | `Decarbonization Studio` | `Supply Chain` (Phase 7).
3. **Geospatial & dMRV:** `Climate Atlas` (unified MapLibre studio + satellite layers) | `Digital MRV` (Ground Truth, Uncertainty, Dossiers) | `Registry Bridge` (Article 6 / JCM / Verra export adapters — clearly labeled Sandbox until authorized).
4. **Administration:** `Organization & Facilities` | `Team & RBAC` | `Audit Trail` | `Settings`.
*(Move `AgroCarbon / HarvestGuard / Farmer AI` to an explicit App Switcher workspace so RMG CFOs and sustainability auditors are not shown crop-storage batch registration alongside corporate GHG ledgers.)*

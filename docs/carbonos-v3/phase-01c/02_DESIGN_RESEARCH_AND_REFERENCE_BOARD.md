# Phase 01C — Design Research & Reference Board

## 1. Benchmark Categories & Synthesis

CarbonOS 3.0 bridges two demanding visual disciplines: **financial-grade enterprise carbon accounting** and **scientific geospatial / digital MRV intelligence**. Phase 01C synthesized architectural patterns from ten category benchmarks without copying any protected assets, brand marks, or proprietary code.

### A. Enterprise Climate & Carbon Platforms

| Benchmark | Primary Craft Strengths | Pattern Adapted for CarbonOS 3.0 | Anti-Pattern Avoided |
| :--- | :--- | :--- | :--- |
| **Watershed** | High-authority editorial light surfaces, crisp Scope 1–3 tables, unmistakable regulatory seriousness | Editorial Ivory light theme (`#F4F5EF` / `#FFFFFF`), audit-grade tabular numerals, clear methodology citations | Copying Watershed's proprietary illustration style or blue-dominant brand system |
| **Persefoni** | Financial-ledger precision, dual-control workflow clarity, explicit PCAF / GHG Protocol methodology references | Explicit `AssuranceBoundary`, `EvidenceStatus`, `AuditTimeline`, and fixed-point `Decimal` formatting | Cluttered multi-row enterprise ribbons on smaller viewports |
| **Sweep** | Clear Scope 3 supply-chain modularity, structured data-intake steps, approachable enterprise navigation | Module suite switcher (`All / Core OS / Field`) separating corporate ESG from field agronomy | Over-saturated marketing badges inside dense data tables |
| **Climate TRACE** | Scientific transparency, source-level emissions attribution, unambiguous uncertainty/confidence labeling | `UncertaintyIndicator` (`±%`), broken-segment trend charts for missing observations, explicit provenance badges | Presenting unverified estimates without provenance or confidence tags |

### B. Developer-Grade Product & Interface Craft

| Benchmark | Primary Craft Strengths | Pattern Adapted for CarbonOS 3.0 | Anti-Pattern Avoided |
| :--- | :--- | :--- | :--- |
| **Linear** | Sub-second keyboard workflows (`⌘K`, `Ctrl+B`), calm dark-mode elevation hierarchy, zero visual noise, crisp 1px hairline borders | Obsidian Forest dark elevation ladder (`#091612` -> `#11231D` -> `#172F27`), restrained 120–240ms interaction motion | Low-contrast dark gray text (`< 4.5:1`) common in generic dark UIs |
| **Stripe** | Authoritative typographic contrast, clear visual hierarchy, clean sticky top navigation, trustworthy institutional polish | Sticky `max-w-7xl` top navigation bar, clear typography pairing (`Plus Jakarta Sans` + `Inter` + `JetBrains Mono`) | Heavy multi-layered decorative WebGL shaders that degrade mobile LCP |
| **Vercel** | Strict semantic token architecture, high-contrast dual theming, zero layout shift, self-hosted variable fonts | 8-layer CSS custom property token system (`src/styles/tokens.css`), `next/font/google`, `CLS = 0` | Monochrome-only dashboards lacking domain-specific climate semantics |
| **Notion** | Modular workspace framing, collapsible left sidebar with smooth scroll affordances, crisp document/evidence readability | Collapsible 256px/64px `DashboardSidebar` with auto-scroll active item and portaled tooltips | Ambiguous empty states without actionable guidance |

### C. Geospatial & Scientific Telemetry Interfaces

| Benchmark | Primary Craft Strengths | Pattern Adapted for CarbonOS 3.0 | Anti-Pattern Avoided |
| :--- | :--- | :--- | :--- |
| **Mapbox** | High-contrast map overlays, restrained chrome letting geospatial canvas dominate, clear layer toggles | Clean dark/light map chrome compatibility, restrained HUD tokens, 360ms crossfade map layer preset | Unreadable translucent overlays over bright satellite imagery |
| **ArcGIS** | Multi-scale legend precision, unit discipline, explicit sensor/satellite metadata and freshness timestamps | `FreshnessIndicator`, `ConnectivityStatus`, `ModelReadinessBadge`, color-blind-safe 6-series data palette | Dense legacy GIS toolbars that collapse poorly on 768px/390px viewports |

## 2. Strategic Design Direction for CarbonOS 3.0

1. **Visual Archetype:** *Institutional Climate Observatory* — deep forest obsidian in Dark Mode (evoking radar imagery, mangroves, and scientific precision instruments) paired with warm archival ivory in Light Mode (evoking audited financial disclosures and printed assurance statements).
2. **Original Differentiator:** Unlike generic green SaaS templates (`#00FF00` neon glow + leaf icons + buzzword cards), CarbonOS pairs **high-contrast botanical-mineral neutrals** with **strict scientific honesty primitives** (provenance, uncertainty, missing-value gaps, and explicit non-assurance boundaries).
3. **Bilingual First-Class Craft:** Dedicated `Noto Sans Bengali` fallback stack ensures Bengali (`বাংলা`) industrial, government, and agricultural users experience identical legibility and line-height rhythm alongside English.

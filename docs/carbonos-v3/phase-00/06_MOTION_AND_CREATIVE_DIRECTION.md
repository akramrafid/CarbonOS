# 06 — Motion & Creative Direction

- **Audit Date:** 2026-12-08
- **Existing Motion/Visual Stack Verified in `package.json`:** `framer-motion` (`^12.40.0`), `gsap` (`^3.15.0`), `maplibre-gl` (`^6.19.0`), `leaflet` (`^1.9.4`), `react-leaflet` (`^5.0.0`), `react-countup` (`^6.5.3`), `lucide-react` (`^1.16.0`).

---

## 1. Core Philosophy: Precision Telemetry Motion, Not Marketing Spectacle

Enterprise climate buyers (sustainability directors, factory CFOs, third-party VVB auditors) equate excessive bouncing, glowing particles, and 3D gimmicks with student prototypes. Motion in CarbonOS 3.0 must obey three strict rules:
1. **Clarify Causality:** Motion shows how a utility bill becomes a SHA-256 ledger line, or how an orbital Sentinel-2 pass bounds a Sundarbans polygon.
2. **Respect Hardware & Bandwidth:** Primary users in Dhaka/Gazipur/Chattogram frequently work on mid-tier laptops and 4G mobile networks. Initial `/` load must stay **< 1.2 MB total** (down from today's **3.64 MB**).
3. **Zero Blocking & Reduced-Motion First:** Every sequence honors `prefers-reduced-motion: reduce`, pauses when `document.visibilityState === 'hidden'`, and animates exclusively GPU-composited properties (`transform`, `opacity`, `clip-path`).

---

## 2. Evaluation of Visual & Motion Libraries Against Current Stack

| Library | Already Installed? | Bundle Cost (Measured / Est.) | Recommendation | Specific Scope |
|---|---|---|---|---|
| **Motion (`framer-motion` v12)** | **Yes** (`LazyMotion` + `m`) | ~35–50 KB gz (`domAnimation`) | **KEEP (Primary UI Motion)** | Route enter/exit (`120ms/220ms`), panel transitions, drawers, tooltips, Bill-to-Carbon step transitions, shared `layoutId` tab indicators. |
| **GSAP v3 + ScrollTrigger** | **Yes** (`^3.15.0`) | ~45 KB gz (lazy-loaded on `/` only) | **KEEP (Marketing Scroll Only)** | Strictly confined to lazy-loaded marketing storytelling sections on `/` and `/how-it-works` (always cleaned up via `gsap.context().revert()`). Never import inside dashboard routes. |
| **MapLibre GL** | **Yes** (`^6.19.0`) | ~1.1 MB JS + 550 KB worker (**Note:** fix Turbopack bundling of 3.8 MB dev files!) | **KEEP (Single Map Engine)** | **Primary & ONLY geospatial engine** for Climate Atlas, 3D terrain/extrusion, Earth-to-Bangladesh camera fly-in (MapLibre v5+ supports native Globe projection!). |
| **Leaflet / `react-leaflet`** | **Yes** (`^1.9.4`) | ~150 KB JS + CSS | **DEPRECATE & REMOVE (Phase 6)** | Duplicated alongside MapLibre GL; consolidating onto MapLibre removes duplicate CSS/JS and inconsistent map controls. |
| **deck.gl** | No | ~350–600 KB gz | **DEFER until Phase 6+** | Only introduce as a lazy overlay on MapLibre when rendering >50,000 facility/sensor points or multi-temporal raster heatmaps that exceed native MapLibre vector layer capacity. |
| **Apache ECharts** | No | ~140–220 KB gz (tree-shaken) | **ADOPT (Phase 3 — Tree-Shaken)** | Replace ad-hoc hand-coded SVG charts (like the unitless Emissions Trend line in `SaaSDashboard`) with tree-shaken ECharts (`LineChart`, `BarChart`, `SankeyChart` for Scope 1–3 flows, `HeatmapChart`, `CustomChart` for MACC abatement curves) with crisp canvas rendering, responsive tooltips, and accessible ARIA descriptions (`echarts` built-in `aria: { enabled: true }`). |
| **React Three Fiber (Three.js)** | No | ~180–250 KB gz + WebGL context | **REJECT for Hero / Core App** | Installing Three.js + R3F alongside MapLibre GL creates two competing WebGL contexts (~2 MB+ combined), kills mobile battery, and breaks mid-tier laptops. MapLibre GL's native **Globe Projection** + crisp SVG/Canvas overlays deliver an authentic Earth-to-Bangladesh geospatial experience with **zero extra 3D engine**. |
| **Handcrafted SVG + CSS** | Native | `< 15 KB` | **EXPAND** | Bill-to-Carbon evidence pipeline diagram, Industrial Digital Twin schematic, contour topographies, and mobile fallback visuals. |
| **`react-countup`** | **Yes** | ~8 KB | **REPLACE / REMOVE** | Replace with a lightweight accessible `KpiTicker` (`prefers-reduced-motion` safe + `sr-only` final value, zero extra dependency). |

---

## 3. Original Creative & Motion Concepts

### 3.1 Cinematic Earth-to-Bangladesh Hero Sequence
- **Desktop (`>= 1024px`, motion allowed):** Begins with a refined dark **Obsidian Forest** orbital vector view (MapLibre native Globe or lightweight TopoJSON Canvas projection — `< 60 KB` initial payload, NO heavy 2.1 MB PNG!) framing the Bay of Bengal and Bangladesh delta contours. Smooth 1.6s eased camera settle (`cubic-bezier(0.22, 1, 0.36, 1)`) highlights three quiet pulse anchors (Dhaka/Savar Industrial Belt, Sundarbans Mangrove Block, Sylhet/Chattogram Corridor) — each clickable to preview a clearly labeled sample telemetry card.
- **Mobile (`< 768px`) & `prefers-reduced-motion` Fallback:** Instant static vector contour SVG of Bangladesh (`< 12 KB`) with crisp typography above the fold — zero WebGL initialization on mobile homepage.

### 3.2 Bill-to-Carbon Evidence Pipeline (Interactive Product Demo)
- **Visual Concept:** A clean 4-stage horizontal conduit (desktop) / vertical stepper (mobile) inspired by Stripe's interactive flow diagrams:
  1. **Source Document:** Sample DESCO/Titas PDF preview with SVG bounding-box highlight sweeping smoothly over `14,400 kWh` and billing period dates.
  2. **Human Verification:** Interactive confirm/correct pill showing `Preparer ≠ Approver` dual-control gate.
  3. **Deterministic Engine:** Crisp monospace formula reveal (`14,400 kWh × EF_approved = tCO2e ± U%`) locked to a SHA-256 digest.
  4. **Assurance Pack:** Instant preview of generated EU CBAM XML / ISO 14064-1 summary line.
- **Why Motion Helps:** Visually proves CarbonOS's core differentiator (traceable, non-black-box accounting) in 8 seconds without reading a whitepaper.

### 3.3 Satellite Imagery Storytelling & Animated Geospatial Layers (Climate Atlas)
- **Visual Concept:** Inside `/platform/atlas`, provide an interactive **Before/After Swipe Curtain** + **Temporal NDVI/SAR Scrubber** with smooth opacity crossfade (`250ms`) between True Color, NDVI canopy vigor, and SAR backscatter layers. Draw AOI boundary polygons with a crisp `stroke-dashoffset` trace (`600ms`) and immediately display honest provenance tags (`STAC Sentinel-2 L2A` vs `Offline Fallback Estimate`).

### 3.4 Industrial Digital Twin & Carbon Reduction Simulator
- **Industrial Digital Twin (Phase 7):** Interactive SVG schematic of a Bangladesh RMG factory (Grid Sub-Station → Captive Gas/Diesel Generator → Steam Boiler → Dyeing/ETP → Rooftop Solar). Hovering/clicking any node highlights its Scope 1/2 contribution and links directly to its Evidence Vault records.
- **Decarbonization Simulator (Phase 7):** Real-time interactive sliders (e.g., *Rooftop Solar %*, *Boiler Efficiency %*, *I-REC Procurement %*) driving an animated ECharts MACC (Marginal Abatement Cost Curve) and multi-year emission trajectory vs SBTi pathway (`200ms` spring interpolation).

### 3.5 Page Transitions & Microinteractions
- **Standardized Motion Tokens:**
  - `duration-micro`: `120ms` (hover, focus ring, button press `scale(0.98)`)
  - `duration-panel`: `200ms` (tabs, dropdowns, theme crossfade)
  - `duration-route`: `220ms` enter / `120ms` exit (`opacity` + `6px` Y-translate)
  - `ease-standard`: `cubic-bezier(0.22, 1, 0.36, 1)`
- **Where Motion Is Banned:** Never animate tabular data rows during scroll, never use continuous infinite spinning/pulsing loaders on idle cards, never run parallax scrolling inside data-entry workspaces (`Ledger`, `Bill Intake`, `Audit Trail`).

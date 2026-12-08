# Phase 01C — Creative & Technical Handoff to Phase 02

## 1. Readiness Verdict for Phase 02

Phase 01C establishes a complete, verified brand identity, dual-theme semantic token system, accessible component architecture, unified responsive shells, motion language, and quantitative visualization foundation. **Phase 02 (Public Marketing Experience & Flagship Homepage Redesign)** can now proceed immediately without re-solving tokens, brand assets, typography, accessibility contrast, or LCP plumbing.

## 2. Ready-to-Use Foundation Available to Phase 02

| Capability | Canonical Source | Contract / Guardrail |
| :--- | :--- | :--- |
| Brand Identity & SVGs | `src/components/BrandLogo.jsx`, `public/brand/*.svg`, `public/favicon.svg` | Use `<BrandLogo>` exclusively; always include `"CarbonOS"` in link `aria-label` |
| Dual-Theme Semantic Tokens | `src/styles/tokens.css`, `tailwind.config.js` | Obsidian Forest (`#091612` / `#A4E66E` / `#56C6AD`) & Editorial Ivory (`#F4F5EF` / `#2E6B3E` / `#256D67`); zero raw hex classes |
| Self-Hosted Bilingual Typography | `src/app/layout.jsx` (`Inter`, `Plus_Jakarta_Sans`, `JetBrains_Mono`, `Noto_Sans_Bengali`) | Apply `font-display` on hero headlines, `font-mono tabular-nums` on every quantitative figure |
| Public Sticky Header & Footer | `src/components/Navbar.jsx`, `src/components/Footer.jsx`, `src/config/footer.config.js` | Sticky top header (`max-w-7xl`), skip link, working links only, zero floating bottom bar |
| Reusable UI & Climate Primitives | `src/components/ui/index.js` | Single `variant="primary"` button per route; `min-h-[44px]` touch targets; explicit provenance badges on every demo metric |
| Motion System | `src/lib/motion.js`, `src/components/ui/MotionPrimitives.jsx` | 120–720ms scale; **never hide LCP hero text/images at `opacity: 0` or behind splash preloaders** |
| Dev Reference Gallery | `/dev/design-system` (dev-only; HTTP `404` in production) | Run `npm run dev` and open `/dev/design-system` to preview all tokens, controls, charts, and Bangla typography live |

## 3. Recommended Phase 02 Priorities

1. **Unified Flagship Homepage Architecture (`/`):** Replace the legacy `EditorialLanding.jsx` custom CSS tokens (`--ed-*` / bright `#00C853` overrides) with the canonical Phase 01C `Obsidian Forest` & `Editorial Ivory` semantic tokens, unified `<Navbar />` (removing the duplicate `.ed-nav` header so `/` shares the exact sticky public header as `/technology`, `/how-it-works`, and `/company/*`), and crisp institutional storytelling around **CarbonOS — Measure. Verify. Transform.**
2. **Evidence-Driven Interactive Product Previews:** Showcase genuine deterministic Scope 1–3 bill extraction, dual-control verification lineage, and Bangladesh geospatial dMRV modules using `EmissionsMetric`, `ScopeBreakdownBar`, `EmissionsTrendChart`, and explicit `DataProvenanceBadge` tags (zero fabricated customer logos, certifications, or live uptime claims).
3. **Preserve Core Web Vitals Budget:** Keep Desktop & Mobile 4G Lighthouse Performance `>= 95` (Phase 01C achieved `100` Desktop / `100` Mobile 4G with `325 ms` Desktop LCP and `1,355 ms` Mobile LCP) and `CLS = 0`.
4. **Preserve Zero Accessibility Regressions:** Maintain `0` axe-core WCAG 2.2 AA violations across both Dark and Light themes and `0 px` horizontal overflow from `320px` to `1920px`.
5. **Phase 03 Preview (Separate Scope):** Full enterprise workspace visual modernization across `/platform/esg`, `/platform/saas-dashboard`, `/carbon-monitoring`, `/platform/carbon-registry`, and `/platform/marketplace` — plus client bundle deferral for Leaflet/Recharts to bring enterprise mobile LCP under `2.5s`.

## 4. Explicitly Out of Scope / Unchanged External Dependencies

- **Hosted Render Inference Backend:** Remains separately blocked from Phase 01B; Phase 02 must not claim live hosted inference or deploy to production without explicit authorization.
- **Deterministic Carbon Accounting & Security:** Backend `Decimal` calculations, Alembic migration `0014`, RBAC/JWT enforcement, and the `>= 80%` accounting mutation threshold remain untouched and fully protected by CI.

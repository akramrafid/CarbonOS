# Technical SEO Contract

## Public Route Matrix

| Route | Search intent | Title | Description | H1 | Canonical | Index/follow | Structured data | Conversion goal |
|---|---|---|---|---|---|---|---|---|
| `/` | National Bangladesh MRV, ESG SaaS, and carbon registry overview | Carbon Zero BD — Calibration to Zero | Digital MRV and ESG compliance infrastructure for Bangladesh | Brand display hero (`Calibration to Zero`) | `https://carbonzerobd.com/` | `index,follow` | `Organization`, `SoftwareApplication` *(Pending deployment)* | Enter ESG Workspace or dMRV Studio |
| `/how-it-works` | Understand credit lifecycle from satellite/IoT to farmer settlement | How It Works — Carbon Zero BD | 5-stage pipeline from telemetry ingestion to 97% direct settlement | PageHeader H1 (`Lifecycle of a Verified Credit`) | `https://carbonzerobd.com/how-it-works` | `index,follow` | `HowTo` *(Pending)* | Open Marketplace or SaaS Demo |
| `/technology` | Inspect GEE, Sentinel-2, ONNX, and dual-control architecture | Technology Stack — Carbon Zero BD | Satellite remote sensing, edge crop AI, and deterministic carbon accounting | PageHeader H1 (`Architecture & Verification`) | `https://carbonzerobd.com/technology` | `index,follow` | `TechArticle` *(Pending)* | Explore Carbon Monitoring |
| `/sectors/*` (6 routes) | Evaluate solar irrigation, AWD rice, cookstoves, waste-to-energy, mangrove, brick kiln MRV | Sector Profiles — Carbon Zero BD | Bangladesh sector-specific carbon methodologies and reference telemetry | Single PageHeader H1 per sector route | `https://carbonzerobd.com/sectors/<slug>` | `index,follow` | `Dataset` / `WebPage` *(Pending)* | Launch sector onboarding |
| `/company/*` (about, trust, framework-docs, api-docs, privacy, terms, careers) | Audit governance, API contracts, privacy, and team | Company & Governance — Carbon Zero BD | Regulatory alignment, API docs, trust disclosures, and compliance policies | Single PageHeader H1 per page | `https://carbonzerobd.com/company/<slug>` | `index,follow` | `WebPage` *(Pending)* | Review trust / framework documentation |
| `/platform/*`, `/esg`, `/carbon-monitoring`, `/carbon-registry`, `/farmers-ai/*`, `/harvestguard/*`, `/dashboard/*` | Authenticated tenant dashboards & operational tools | CarbonOS Workspace | Private tenant operational dashboards | Single PageHeader H1 per workspace | N/A | `noindex,nofollow` | None | Internal workflow execution |

## Rendering & Crawlability

- Rendering strategy: Client-side React 18 SPA (`vite build` outputting `dist/index.html` with code-split lazy routes). Pre-rendering / SSR for marketing routes is **Pending** for production launch.
- Meaningful content without client JavaScript: Currently minimal `<div id="root"></div>` shell with `<title>` and `<meta name="description">` in `index.html`; static pre-rendering (`vite-ssg` or reverse-proxy SSR) scheduled before public SEO launch.
- Sitemap URL and generation: `https://carbonzerobd.com/sitemap.xml` covering public routes (`/`, `/how-it-works`, `/technology`, 6 `/sectors/*`, 7 `/company/*`) — build-time generation Pending production domain setup.
- Robots policy: Public marketing/docs routes indexable; private/authenticated workspace routes (`/platform/*`, `/esg`, `/carbon-monitoring`, `/farmers-ai/*`, `/harvestguard/*`, `/dashboard/*`, `/forbidden`, `/unauthorized`) enforced `noindex,nofollow`.
- 404/410/redirect rules: Unknown client routes fall through to dedicated `NotFound.jsx`; `/forbidden` and `/unauthorized` render `Forbidden.jsx`.
- Query parameter and duplicate URL policy: Legacy alias routes (`/platform/saas`, `/carbon-registry`, `/esg`, `/demo-showcase`) canonicalize to primary `/platform/saas-dashboard`, `/platform/carbon-registry`, `/platform/esg`.

## Metadata & Social

- Unique title and description per public route: Base meta tags defined in `index.html`; per-route dynamic document title/meta helper Pending React Helmet / React 19 metadata integration.
- Canonical host/protocol/trailing-slash policy: HTTPS apex domain without trailing slash (`https://carbonzerobd.com/<path>`).
- Open Graph/Twitter image dimensions and asset path: Standard `1200x630` PNG social card asset **Pending** creative export before launch.
- One truthful H1 and sequential headings: Enforced automatically on every commit via `tests/js/design_system_enforcement.test.mjs` (`no raw <h1> outside PageHeader`) and verified (`88/88` passing).
- JSON-LD types and validation evidence: Schema markup (`Organization`, `SoftwareApplication`) specified above; Schema.org Validator run **Pending** pre-launch SSR/metadata wiring.

## Internationalization

- Locales: `en` (English — primary institutional/technical) and `bn` (Bengali — Farmers AI, HarvestGuard, and ESG billing labels via `i18next`).
- `hreflang`/canonical strategy: Client-side language switcher (`bn`/`en`) currently shares URLs; URL-prefixed `hreflang="en"` / `hreflang="bn-BD"` deferred to multi-locale SSR phase.
- RTL behavior: Not required (`en` and `bn` are both left-to-right scripts; Bengali line-height `1.65` and `letter-spacing: normal` enforced in `src/styles/tokens.css`).
- Translated metadata ownership: Product UI translations stored under `src/i18n/` and owned by `content-designer` + `senior-frontend-engineer`.

## Performance & Trust

- TTFB/LCP budget: Target LCP <= 2.5s on mobile mid-tier 4G; lazy-loaded route splitting ensures heavy modules (26.2 MB ONNX WASM for Farmers AI, 1.06 MB MapLibre studio for dMRV) are NOT downloaded on the landing route (`Home` chunk = 100.0 KB uncompressed).
- Image dimensions, format, and loading policy: Responsive imagery and inline vectors with explicit aspect containers and `loading="lazy"` below the fold.
- Claims requiring editorial/legal verification: All Bangladesh regulatory rules cite primary sources (ECR 2023 S.R.O. No. 53, Updated NDC 2021, GHG Protocol, ISO 14064-1); synthetic demo values are explicitly labeled as Pilot/Demo data with zero unverified endorsement claims.

## Acceptance Evidence

- [x] Single-H1 and semantic heading hierarchy verified via `tests/js/design_system_enforcement.test.mjs`.
- [x] Route inventory mapped from `src/App.jsx` covering public vs. `noindex` private workspaces.
- [ ] Per-route dynamic `<title>` / `<meta>` + `sitemap.xml` + `robots.txt` deployed (`Pending — pre-launch DevOps`).
- [ ] JSON-LD validated against visible content (`Pending — post-SSR/meta integration`).
- [ ] Live Search Console / Rich Results validation on staging domain (`Pending`).
- [x] `python -m orchestrator.cli frontend-check --area growth` passes contract checks.

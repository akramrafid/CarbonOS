# 03 — Homepage Information Architecture

## 1. Route and shell

| Item | Before (main `23a7eb3`) | After (Phase 02) |
| :--- | :--- | :--- |
| Route file | `src/app/page.jsx` → `views/Home.jsx` → `editorial/EditorialLanding.jsx` (client, 1,447 lines + 84 KB CSS) | `src/app/(marketing)/page.jsx` → `components/marketing/home/FlagshipHome.jsx` (server composition) |
| Header / footer | Own `.ed-nav` header and footer inside the landing | Shared public `Navbar` and `Footer` (same as /technology, /company/*) via `MarketingLayout` |
| Loader | Full-screen calibration loader (GSAP) | None |

## 2. Sections in order

| # | Anchor | Component | Theme band | Purpose | Actions (all real destinations) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 0 | — | `HomeHero` + server `PlanetGlobe` | Obsidian Forest (pinned) | "Measure. Verify. Transform." / The Climate Intelligence Operating System; scale rail planet → ledger line | **Explore CarbonOS** → `#demo`; **Request a Pilot** → `/pilot` |
| 1 | `#problem` | `AccountabilityGap` | Follows theme (Ivory in light) | Six problems, each paired with what CarbonOS does; why evidence-linked accounting matters. No statistics | — |
| 2 | `#demo` | `BillToCarbonDemo` | Follows theme | Nine-stage interactive pipeline over a fictional invoice | Try the real intake → `/platform/esg` |
| 3 | `#platform` | `PlatformPillars` | Follows theme | Carbon Ledger, Evidence Vault, Climate Atlas, Compliance Hub with per-capability status | `/platform/esg`, `/carbon-monitoring` |
| 4 | `#atlas` | `AtlasPreview` + server `AtlasMap` | Obsidian Forest (pinned) | Static Bangladesh geography preview with focus areas, layers and honest status | Open the live Climate Atlas → `/carbon-monitoring` |
| 5 | `#product` | `ProductTour` | Follows theme | Six real screenshots in demo mode | Open in the workspace → the captured route |
| 6 | `#industries` | `IndustryStrip` | Follows theme | RMG and textiles, manufacturing, project developers, agriculture | `/solutions#rmg` … `#agriculture` |
| 6b | `#sector-profiles` | `SectorReferenceProfiles` (restored by the owner in `e38eda7`, neutralised in `56732c9`) | Follows theme | Seven illustrative sector archetypes with modelled scope splits; no real organisations, people, logos or links; English-only | Open the demo dashboard → `/platform/saas-dashboard` |
| 7 | `#methodology` | `MethodologySection` | Follows theme | Data classes, scientific pipeline, role of AI, uncertainty and verification boundary | `/company/framework-docs`, `/company/trust`, `/how-it-works`, `/technology` |
| 8 | `#pilot-cta` | `ConversionBand` | Obsidian Forest (pinned) | Pilot offer | **Request a Pilot** → `/pilot`; **Explore the Platform** → `/platform/esg`; methodology, demo, contact (`/pilot#contact`), sign in |

The shared footer's own CTA block is hidden on `/` only, because section 8 already ends the page.

## 3. New public routes

| Route | Component | Content |
| :--- | :--- | :--- |
| `/solutions` | `SolutionsView` | Four workflows with numbered steps, support status (available / needs configuration / planned) and a working route each |
| `/pilot` | `PilotRequest` | Pilot scope, what a pilot is not, a validated brief form that prepares text locally (copy / download; mailto only if `NEXT_PUBLIC_PILOT_CONTACT_EMAIL` is set), contact status, links to explore |
| `/sitemap.xml`, `/robots.txt` | `app/sitemap.js`, `app/robots.js` | Generated from `PUBLIC_ROUTES` and `SITE_URL` (`src/lib/site.js`) |

## 4. Navigation changes (shared Navbar)

| Before | After | Reason |
| :--- | :--- | :--- |
| Platform → `/platform/saas-dashboard`, MRV, ESG | Platform → `/#platform`, Demo → `/#demo` | Marketing nav explains first; app routes stay in the drawer and behind "Sign In" |
| Solutions → `/#sectors` (anchor no longer existed) | Solutions → `/solutions` | Dead anchor removed |
| Pricing → `/#pricing` | removed | No real pricing exists; the old page showed invented prices |
| — | Methodology → `/#methodology` | Trust story is a first-class destination |
| Request Pilot → modal that reported success and drafted mail to an unconfirmed address | Request a Pilot → `/pilot` | No fake submission confirmations |
| Hash links always scrolled smoothly | `auto` scroll under reduced motion | Motion preference respected |

Labels are translated (`nav.demo`, `nav.solutions`, `nav.methodology`, `nav.trust`, `nav.requestPilot`, … in `src/i18n.js`).

## 5. Removed from the public homepage

The EditorialLanding stack and everything that depended on it: calibration loader, GSAP ScrollTrigger scenes, custom
cursor, duplicate header and footer, and copy that the code does not support, including "1M+ smallholder farmers",
"97% direct settlement to mobile wallets", node-licence prices, hash-chained registry serial claims and three
different unconfirmed `@carbonzerobd.com` contact addresses. `RequestDemoModal.jsx` was deleted (its only remaining
caller was the Navbar). `public/editorial.html`, a separate legacy static mock, was **not** removed and is flagged in
17_PHASE_03_HANDOFF.

## 6. Heading hierarchy

One `h1` per route (enforced by `tests/e2e/page-hierarchy.spec.ts`, now including `/solutions` and `/pilot`); every
section opens with an `h2` referenced by `aria-labelledby`; stage, pillar, region and card titles are `h3`.

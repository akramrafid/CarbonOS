# 02 — Creative Research and Art Direction

## 1. How the research was done (and its limits)

The reference set named in the brief (Linear, Stripe, Vercel, Apple, Watershed, Persefoni, Sweep, Climate TRACE,
Mapbox, ArcGIS, NASA Earth Observatory, plus Awwwards / Behance / Pinterest environmental and scientific work) was
reviewed for **transferable principles only**, from the design team's working knowledge of those sites. No layouts,
logos, imagery, copy or code were copied, and nothing from those sites is shipped.

**Limitation, stated plainly:** no live browsing or screenshot capture of the external reference sites was performed
in this phase (the repository owner's tooling routes browsing through gstack `/browse`, which was not run). The
principles below are therefore design judgement, not a dated audit of those sites as they look today.

## 2. Transferable principles

| Reference family | Principle taken | Where it shows up in CarbonOS |
| :--- | :--- | :--- |
| Linear, Vercel | One message per viewport; monochrome restraint with a single accent doing the work | Hero: three-word H1, one accent line ("Transform."), no gradient blobs |
| Stripe | Product explained by a working, inspectable interaction rather than a claim | Bill-to-carbon demo with the engine's own formula and numbers |
| Apple | Typographic scale contrast; illustration given room | 100 px display H1 against 14–17 px body; globe bleeding off the grid |
| Watershed, Persefoni, Sweep | Enterprise carbon software sells trust: methodology, audit trail, reviewer workflow | Methodology & trust section; data-class legend; verification boundary in every story |
| Climate TRACE, NASA Earth Observatory | Every map and image carries its source and nature (observed vs modelled) | Globe caption "Illustration… not satellite imagery"; atlas status rows and attribution |
| Mapbox, ArcGIS | Maps are interfaces: switchable layers, legends, coordinates | Atlas preview: layer checkboxes, focus areas, 1° graticule with lat/long labels |
| Award-winning environmental sites | Cinematic dark bands alternating with calm reading surfaces; motion that reveals structure | Obsidian Forest bands for hero/atlas/conversion; Editorial Ivory for explanation; orbit line-draw, scan line |

## 3. Three internal concepts

**A — Planetary Instrument** (planetary intelligence meets editorial enterprise precision). Obsidian Forest cinematic
bands with a scientifically drawn Earth (real orthographic projection of public-domain outlines, graticule, terminator
shading, orbital tracks) that narrows to Bangladesh; Editorial Ivory reading sections set like a methods paper:
hairline rules, mono labels, numbered rows, provenance chips. Signature motif: the *scale rail* — planet → delta →
facility → document → ledger line.

**B — Delta Field Notebook.** Warm paper, naturalist line drawings of rivers and mangroves, handwritten annotations.
Distinctive and local, but reads as NGO/editorial rather than enterprise software, and needs a large bespoke
illustration set with no licensed source available in this phase.

**C — Ledger Brutalism.** Swiss grid, huge numerals, table-first pages. Credible for finance teams, but cold for
environmental storytelling and tempts the page into big unsourced numbers — exactly what the brief forbids.

## 4. Evaluation

Scores 1–5 (5 best). Implementation complexity and licensing are scored so that 5 = least risk.

| Criterion | A Planetary Instrument | B Field Notebook | C Ledger Brutalism |
| :--- | :---: | :---: | :---: |
| Brand distinctiveness | 5 | 5 | 3 |
| Scientific credibility | 5 | 3 | 4 |
| Enterprise relevance | 5 | 2 | 5 |
| Mobile usability | 4 | 3 | 4 |
| Accessibility | 4 | 3 | 5 |
| Performance | 5 (SVG, CSS) | 2 (large raster art) | 5 |
| Implementation complexity | 4 | 2 | 4 |
| Asset licensing | 5 (Natural Earth, public domain) | 1 (no licensed source) | 5 |
| Long-term maintainability | 4 | 2 | 4 |
| **Total** | **41** | **23** | **39** |

## 5. Selected direction and why

**Concept A — Planetary Instrument**, i.e. the brief's recommended "planetary intelligence meets editorial enterprise
precision". It is the only concept that is distinctive, honest about data (the art itself is a projection of real,
cited geography), cheap to render (vector, server-rendered, no WebGL) and fully licensable.

Theme rule: cinematic bands (hero, atlas, conversion) are pinned to **Obsidian Forest** in both themes through a scoped
`data-theme="dark"`; explanation sections follow the visitor's theme, so in light mode they render in **Editorial
Ivory** and the page alternates dark storytelling with ivory explanation. Tokens, typography and contrast come
unchanged from Phase 01C.

Avoided on purpose: glassmorphism, gradient blobs, decorative bento grids, rounded cards everywhere, glowing lines
without meaning, continuously moving backgrounds.

## 6. External skills and dependencies (Task C)

Licences re-checked through the GitHub API on 2026-12-09 (repository-level SPDX identifier and head commit):

| Repository | Licence (repo level) | Head commit | Decision |
| :--- | :--- | :--- | :--- |
| anthropics/skills | none declared at repo level | c82f95bc9d46711013adb11f692bcd915f559ce0 | Reading reference only; nothing installed |
| vercel-labs/agent-skills | none declared | 5a37a6329fbad3666c3207392a6a7c0110e92efb | Reading reference only |
| addyosmani/web-quality-skills | MIT | afa8da942115f2961fdbfa80807ea0b232ff6c00 | Principles only (performance and a11y checklists) |
| nextlevelbuilder/ui-ux-pro-max-skill | MIT | dcb7d30481a199b2c34d8b55316a2e5b44c6fcc7 | Not needed |
| remotion-dev/skills | none declared (Remotion has commercial terms) | 95b307d6c8b2de01548b5c8f8a1e396c18c83bbd | **Still rejected** (unchanged from Phase 01C) |

No installation scripts were executed. **No new runtime dependency was added.** Motion is native CSS (keyframes, SVG
stroke drawing, CSS motion path, scroll-driven `animation-timeline: view()` behind `@supports`); the existing
`framer-motion` LazyMotion setup stays for the shared route transitions. GSAP is no longer loaded on the homepage (it
was used only by the removed EditorialLanding); MapLibre and Leaflet are not loaded on the homepage at all.

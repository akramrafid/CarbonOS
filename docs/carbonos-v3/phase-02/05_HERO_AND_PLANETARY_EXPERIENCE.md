# 05 — Hero and Planetary Experience

## 1. What renders

- Eyebrow "CarbonOS — Climate Intelligence Operating System".
- **H1 "Measure. / Verify. / Transform."** — Plus Jakarta Sans 800, `clamp(3.25rem, 7.4vw, 6.25rem)`, last line in the
  accent colour.
- Positioning line **"The Climate Intelligence Operating System"** and a lead paragraph (extraction with evidence,
  human review, deterministic calculation, traceability).
- CTAs: **Explore CarbonOS** → `#demo` (primary) and **Request a Pilot** → `/pilot` (secondary); both tested.
- Proof points: deterministic arithmetic (AI never calculates); every extracted value confirmed by a person before it
  reaches the ledger (enforced by `bill_service.post_bill`); demonstration data always labelled.
- Planetary visual: orthographic Earth centred on 90.3°E 23.7°N, 20° graticule, Natural Earth land, Bangladesh in the
  accent colour, Dhaka marker, day/night shading, atmospheric halo, two orbital tracks and one satellite marker.
- Caption "Illustration · Illustration rendered from Natural Earth outlines (public domain). Not satellite imagery."
  The SVG is `aria-hidden`; the `<figure>` caption names it for screen readers.
- **Scale rail**: Planet → Delta (Bangladesh) → Facility (spinning unit · sample) → Document (electricity bill ·
  fictional) → Ledger line (20.605 tCO₂e · demo) — the Earth-to-enterprise transition, ending on the exact number the
  interactive demo produces.

## 2. Rendering decisions

| Requirement | How it is met |
| :--- | :--- |
| Initial viewport renders immediately | Static prerender; H1, lead and CTAs are in the HTML |
| No blocking preloader | None (the calibration loader was removed) |
| LCP not hidden behind animation | H1 and lead are never animated; only CTA row, proof points and rail rise |
| No WebGL required | No WebGL anywhere; the globe is server-rendered SVG |
| 3D lazy-loading | Not applicable: no 3D globe was built. The vector globe is already the mobile / reduced-motion / low-capability rendering |
| No random markers or fabricated measurements | One marker (Dhaka at its gazetteer coordinate), no values attached |
| Path data cost | ~40 KB of path data in server HTML (gzip-compressible), none in client bundles |

## 3. Layout

- ≥1024 px: copy in 7 of 12 columns; globe absolutely positioned at `min(46rem, 52vw)`, bleeding past the right edge
  (the band clips it; no horizontal overflow).
- <1024 px: single column, copy first, globe below (22–28 rem), CTAs full width on phones.
- Rail: two columns on phones (last item spans both), five from 640 px.

## 4. Theme

Pinned to Obsidian Forest in both themes (`PinnedDark`: `data-theme="dark"` + `.dark` + `.ed-inverted`). `.ed-inverted`
is the legacy opt-out from the light-theme heading override in `index.css` and has no styles of its own. `.keep-white`
was rejected after visual QA showed it forces every descendant to white (the primary CTA text had turned white on lime).

## 5. Motion

Orbits draw once (2.4 s), the satellite travels once, the Dhaka ping runs three times, the CTA row, proof points and
rail rise once; all off under `prefers-reduced-motion`. Details in 09_MOTION_AND_INTERACTION_REPORT.

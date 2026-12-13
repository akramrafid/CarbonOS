# 03 — Brand and Product Architecture

## Decision (owner-approved identity preserved)

| Element | Value | Source |
| :--- | :--- | :--- |
| Product name in copy, metadata, titles | **CarbonOS** | `src/config/brand.js` (`8611f69`) |
| Logo artwork | **CarbonZero** (owner's artwork, unchanged); its alt text says what it reads | `public/brand/*`, `brand.js` |
| Footer watermark | CARBONZERO (owner commit `a871ff8`, kept) | owner decision |
| Parent / corporate relationship | **None stated** — no document establishes one | — |

`tests/js/brandConfig.test.mjs` fails if a component hard-codes the product names again.

## Real organisations named in product copy

Phase 03 removed implied relationships with real organisations in the Atlas tiered-verification views
("Treeconomy Adaptive Resolution Protocol", "Treeconomy Tier-3 Recalibration" → generic labels, `55afd23`).
Methodologies and standards (Verra VM0047/VM0048, Gold Standard, Plan Vivo, IPCC) are named as references only; demo
studios say explicitly that nothing is verified, certified or rated by them (`9ca31cd`).

Known remaining item for the owner: the demo-only `/api/esg/satellite-insets` payload keys a sample grade as
`sylvera_rating`. It is demo-gated sample data and not shown as a Sylvera rating in the UI (the studio shows
"Sample grade"), but the key name should be renamed when that payload is next touched (doc 20, limitations).

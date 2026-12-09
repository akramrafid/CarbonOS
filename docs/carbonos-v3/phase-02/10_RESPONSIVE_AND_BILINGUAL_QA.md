# 10 — Responsive and Bilingual QA

## Viewports (production build `e0dd2ec`)

`scripts/capture_phase02_screens.mjs` captured `/`, `/solutions` and `/pilot` at 1920×1080, 1440×900, 1280×800,
1024×768, 768×1024, 390×844 and 360×800 in dark and light (42 captures, `screenshots/after/manifest.json`):
**0 px horizontal overflow, one `h1`, no console errors** on every capture. The E2E test "no horizontal overflow on
public pages at the seven required viewports" asserts the same.

| Check | Result |
| :--- | :--- |
| Navigation | Desktop links from 1024 px; drawer below (focus-trapped dialog, Escape closes); Request a Pilot is a link in both |
| Hero | Copy first and globe below on phones; globe bleeds right on desktop without overflow |
| Demo | Stage track scrolls horizontally below 1024 px; invoice stacks above the stage panel; tables scroll inside their frame |
| Charts and maps | Atlas keeps its aspect ratio (max 34 rem); labels flip side near the east edge |
| Touch targets | CTAs 48 px; tabs 48–56 px; radios and checkboxes in 44–48 px labels; nav controls 44 px |
| Hover-only controls | None; every hover state has a focus-visible equivalent |
| Headings | `text-balance`; no clipping at 360 px (checked in the captures) |

## Bangla

- `<html lang>` follows the language toggle (`src/i18n.js`), so screen readers switch voice.
- Self-hosted Noto Sans Bengali sits after each Latin face in the Tailwind stacks: Bangla glyphs render in Noto, Latin in
  Inter / Plus Jakarta; the Bengali subset only downloads when Bangla text appears.
- All Phase 02 copy has a Bangla version with the same structure (`src/content/marketing/bn.js`, parity-tested); data
  values, ids and framework references stay in Latin script so they match the ledger.
- E2E: switching to বাংলা sets `lang="bn"`, the H1 reads "পরিমাপ করুন।", the demo title is translated and nothing
  overflows.
- Known gap: the owner-restored Sector Reference Profiles section is English-only.

## Theme

Both themes captured; no hydration flicker (theme is set by `theme-init.js` before paint). Cinematic bands stay Obsidian
Forest in light mode by design; explanation sections switch to Editorial Ivory.

# 13 — Visual QA and Comparison Manifest

## Captures

| Set | Folder | Content |
| :--- | :--- | :--- |
| Before | `screenshots/before/` | Old homepage, 7 viewports × 2 themes (main `23a7eb3`) |
| Before, full page | `screenshots/before-fullpage/` | 1440 and 390, both themes (13,138 px tall at 1440) |
| After | `screenshots/after/` | `/`, `/solutions`, `/pilot`, 7 viewports × 2 themes (`e0dd2ec`) |
| After, full page | `screenshots/after-fullpage/` | `/` at 1440 and 390, both themes |
| Product tour sources | `public/marketing/tour/` | Real screenshots, see 04 |

Each folder has `manifest.json` (route, viewport, theme, status, overflow, H1 text, console errors). All captures were
opened and inspected during this phase.

## Review passes and what changed

| Pass | Findings | Action |
| :--- | :--- | :--- |
| 1 Composition | Hierarchy, type scale and band rhythm read as intended; the global section padding cap (`py-16`) forced tighter rhythm than first designed | Rhythm carried by rules, scale and dark/ivory alternation |
| 1 Composition | Footer CTA block repeated the conversion band on `/` | Hidden on `/` only |
| 2 Interaction | Rows below the fold looked faded in screenshots (scroll reveal started at 35 % opacity) — also a contrast risk | Reveal made transform-only |
| 2 Interaction | Tests clicked before hydration on the dev server | Hydration wait in the spec; no product change |
| 3 Craftsmanship | In light mode the pinned dark bands rendered all text white, incl. the primary CTA on lime | `keep-white` replaced by the style-free `ed-inverted` opt-out |
| 3 Craftsmanship | Reporting tour shot showed team members, not reporting | Re-captured on the Disclosures screen |
| 3 Craftsmanship | Restored Sector Reference Profiles named real companies and people | Neutralised to archetypes (owner decision) |
| 3 Craftsmanship | Green focus box on the H1 in dev screenshots | Dev-only (StrictMode); absent in production captures |

## Limits

Visual review was done on Chromium only; Firefox and Safari were not checked in this phase.

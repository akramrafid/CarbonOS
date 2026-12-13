# 17 — Visual QA and Screenshot Manifest

## Automated captures (CI)

phase03-qa run [48513277913](https://github.com/akramrafid/CarbonOS/actions/runs/48513277913), artifact `phase03-qa`
(retention 14 days), production builds:

| Set | Build | Routes | Viewports | Themes | Captures | Not ready | Overflow | Non-200 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| after | `3bc56fb` | 10 enterprise + 3 public | 1920×1080, 1440×900, 1280×800, 1024×768, 768×1024, 390×844, 360×800 | light, dark | 182 | 0 | 0 | 0 |
| after-bn | `3bc56fb` | `/`, `/platform/esg` + evidence, compliance, copilot | 1440×900, 390×844 | light, dark | 20 | 0 | 0 | 0 |
| before | Phase 02 `87de42d` | same 13 | same 7 | light, dark | 182 | 98 (expected) | 0 | 0 |

"Not ready" in *before* is expected: the Phase 02 build has no `?section=` workspace sections, so the readiness marker
never appears and those URLs show the old single workspace. Captures are viewport-sized (not full page). Console errors
are equal before and after (112 each): 404/503 from `/api/carbon/*` in the QA stack, which runs the ESG API only and has
no Copernicus credentials, and one 404 on the compliance section whose URL the capture script does not record.

## Reviewed by eye (selection in `screenshots/`)

| File | What it shows | Finding |
| :--- | :--- | :--- |
| `ci-before-carbon-monitoring-1440x900-light.png` | Phase 02 Atlas | Sample figures as a live run: 112.5 tC/ha, 450,000 tCO₂e, 3,800.5 ha, 91 % "confidence", "±4.2 % uncertainty", LIVE badges |
| `ci-after-carbon-monitoring-1440x900-light.png` | Phase 03 Atlas at `3bc56fb` | Figures "Not available" — but captions still asserted "±4.2 % uncertainty", "Photosynthetic canopy active", "Sentinel-2 10 m calibrated index", and tabs read "LIVE · UNVERIFIED" with no carbon backend. **Defect found here, fixed after this run** |
| `atlas-1440-light.png` | Atlas after the fix (local production build) | Header "Analysis server not connected", tabs "NOT CONNECTED", captions follow server data ("No uncertainty reported", "not a credit or a reduction") |
| `ci-before-platform-esg-1440x900-dark.png` / `ci-after-platform-esg-1440x900-dark.png` | Workspace before / after | Old single workspace vs. Command Center with section rail and status chips |
| `ci-after-platform-esg-section-evidence-1440x900-dark.png` | Evidence Vault | Register, filters, honest empty state, demo notice |
| `ci-after-carbon-monitoring-390x844-dark.png` | Atlas on phone | Status notice wraps cleanly; bottom tab bar; no overflow |
| `esg-390-light-bn.png` | Bangla Command Center on phone | Demo notice was English in Bangla mode at `3bc56fb`; **translated after this run** (now fully Bangla). Remaining English: account labels ("Sign out", "Demo Manager (Owner)") and sample organisation names |

## Bangla Sector Reference Profiles (homepage)

Captured separately because the CI captures are viewport-only and the section sits below the fold: local production
build of the final code, section element screenshots, Bangla via the visible toggle, `<html lang="bn">` confirmed.

| Viewport | Light | Dark | Horizontal overflow | Clipped text | Font |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1440×900 | `sector-profiles-1440x900-light-bn.png` | `…-dark-bn.png` | 0 | 0 | Noto Sans Bengali via `var(--font-bengali)` fallback after the Latin faces |
| 390×844 | `sector-profiles-390x844-light-bn.png` | `…-dark-bn.png` | 0 | 0 | same |
| 360×800 | `sector-profiles-360x800-light-bn.png` | `…-dark-bn.png` | 0 | 0 | same |

Conjuncts and vowel signs render correctly; titles wrap at word boundaries; filter chips wrap on phones. One defect
found and fixed: the footer unit rendered "TCO₂E" because of an uppercase transform, which misreads the tonne unit;
it now stays "tCO₂e". (The horizontal band across the middle of the element screenshots is the fixed site header
captured while Playwright stitches the element; it is not part of the layout.)

## Not performed

Pixel-diff comparison (before/after differ by design); full-page captures in CI; real-device and actual Safari review.

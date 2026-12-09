# 11 — Accessibility Report

## Automated

axe-core 4 with WCAG 2.0/2.1/2.2 A+AA tags (`scripts/audit_phase02_axe.mjs`), production build `e0dd2ec`, 1440×900,
dark and light: `/`, `/solutions`, `/pilot`, `/how-it-works`, `/technology`, `/company/about`, `/company/framework-docs`,
`/company/trust`, `/sectors/rice-methane`, `/forbidden` — **20 audits, 0 violations, 0 critical, 0 serious**
(`logs/axe-after.json`; baseline `logs/axe-baseline.json` was also 0). Lighthouse accessibility: 100 on every measured
run. The E2E spec repeats the axe check for `/`, `/solutions` and `/pilot` in both themes.

## Manual and scripted checks

| Area | How it is met | Verified by |
| :--- | :--- | :--- |
| Keyboard | Skip link; WAI-ARIA tabs (demo horizontal, tour both axes) with roving tabindex, Home/End; native radios/checkboxes; Prev/Next buttons | E2E (End, ArrowRight wrap, focus) |
| Focus visibility | `focus-ring-standard` on every link and control; focus moved to error summary, result heading and back to the form heading | E2E (`toBeFocused`) |
| Names and landmarks | Each section is a `section`/`nav` with `aria-labelledby`; one `h1` per route; ordered `h2`/`h3` | `page-hierarchy.spec.ts` |
| Forms | Visible labels with required/optional text, `aria-invalid`, `aria-describedby` to each error, error summary with links | E2E |
| Live updates | Polite regions for demo stage, atlas region, copy feedback | code review |
| Reduced motion | All Phase 02 motion inside `prefers-reduced-motion: no-preference`; reveal never hides content | E2E |
| Contrast | Phase 01C token pairs (74/74 ≥ 4.5:1, `npm run check:contrast`); a light-theme override that turned the CTA text white was found and fixed | axe, visual QA |
| Charts and maps | Map is a named `role="img"` with a full text summary; demo values are in real tables; decorative SVG is `aria-hidden` with captions | code review |
| Dialogs | Mobile nav drawer unchanged (focus trap, Escape) | existing tests |

## Decision

No critical or serious regression. Residual risk: screen-reader walkthroughs (NVDA/VoiceOver) were not performed in this
phase; recommended before launch.

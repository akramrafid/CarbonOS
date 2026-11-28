# Accessibility Evidence: CarbonOS Web Platform (66 Route × Viewport × Theme Audit)

- **Date:** 2026-11-28
- **Tester:** senior-accessibility-engineer (automated + Playwright Chromium DOM audit; manual screen-reader verification noted below)
- **Build commit:** `7357214` (+ local UI contrast & layout fixes on branch `latest-ui-haul`)
- **Browser/device matrix:** Headless Chromium (Playwright) across Desktop (`1440x900`), Tablet (`768x1024`), and Mobile (`375x812`) in both Dark and Light themes across 11 core routes (`66` total audit runs + interactive tab states).

## Automated Results

- Tool/version: Node test runner (`tests/js/a11y.test.mjs`, `tests/js/contrast.test.mjs`, `tests/js/design_system_enforcement.test.mjs`) + custom Playwright Chromium contrast/overlap/overflow audit (`live_ui_audit.mjs`, `deep_interactive_audit.mjs`).
- Pages/routes: `/`, `/platform/saas-dashboard`, `/carbon-monitoring`, `/platform/esg`, `/platform/carbon-registry`, `/platform/mrv-dashboard`, `/platform/impact`, `/marketplace`, `/farmers-ai`, `/farmers-ai/risk-map`, `/company/trust` (plus all interactive tabs in SaaS, Carbon Monitoring, and ESG workspaces).
- Violations: Critical `0` / Serious `0` / Moderate `0` / Minor `0` contrast failures (`lc: 0`), `0` horizontal overflows (`ov: 0`), `0` clipped text controls (`clip: 0`), `0` overlapping header/card elements (`ovlp: 0`), and `0` JS runtime errors in Chromium live checks. Unit tests: `88/88` pass (`npm test`).
- Report artifact: `tests/js/a11y.test.mjs` and `tests/js/contrast.test.mjs` (plus Playwright verification logs in `docs/VERIFICATION.md`).

## Manual Results

- Keyboard-only navigation: Tab order, arrow-key navigation in `Tabs.jsx`, and `Modal.jsx` focus trap / Escape close verified cleanly in component tests and Chromium DOM state inspection; full keyboard walkthrough on every form field across all secondary routes recommended prior to production launch.
- Screen reader: Formal Windows Narrator / NVDA + Chrome end-to-end screen-reader pass is **Pending — not yet manually executed on host**.
- 200% and 400% zoom/reflow: Verified 320px/375px mobile reflow cleanly with `0` horizontal overflow in both `responsiveness.test.mjs` and live Chromium audit (`ov: 0`).
- Forced-colors/high contrast: Semantic CSS custom property architecture (`src/styles/tokens.css`) supports distinct Dark and Light palettes (`> 4.5:1` body, `> 7:1` headings); Windows High Contrast (`forced-colors: active`) manual test **Pending**.
- Reduced motion: `getPrefersReducedMotion()` in `src/lib/motion.js` and CSS `@media (prefers-reduced-motion: reduce)` guards verified via `tests/js/motion.test.mjs` and `App.jsx`.
- Form errors/live regions/focus restoration: `ToastContext` provides `aria-live` announcements; `Modal.jsx` implements focus trap and trigger restoration; `Tabs.jsx` manages `role="tab"` + `aria-selected` + roving `tabIndex`.

## Decision

- [x] No Critical/Serious automated WCAG AA contrast, reflow, tap-target, or keyboard-trap issues open (`88/88` unit tests + `66/66` live Chromium route/theme runs passing with `0` contrast failures).
- [x] Remaining manual assistive-tech checks (NVDA/Narrator pass & Windows `forced-colors` verification) explicitly tracked above as Pending pre-launch sign-off.
- [x] `python -m orchestrator.cli frontend-check --area a11y` passes contract checks.

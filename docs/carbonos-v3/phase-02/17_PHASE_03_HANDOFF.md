# 17 — Phase 03 Handoff

Phase 03 (enterprise dashboard transformation) has **not** started. Inputs from Phase 02:

## Owner decisions needed

1. Public contact address → `NEXT_PUBLIC_PILOT_CONTACT_EMAIL` and `footer.config.js`.
2. Canonical production domain → `NEXT_PUBLIC_SITE_URL`.
3. Brand naming: logos say CarbonZero, product copy says CarbonOS.
4. Approved Bangladesh grid-average factor: the derivation in `factors/bd_grid` is `BLOCKED` until source documents
   are supplied and a second person approves; the demo and tour use a labelled placeholder.
5. Remove the legacy static page `public/editorial.html` (still served, contains pre-Phase 02 claims).

## Engineering items

- `/api/carbon/pixel-inspect` returns 503 when unconfigured; the carbon-monitoring page calls it automatically. Consider
  a capability check before calling, so the page does not log a failed request in unconfigured deployments.
- Shared header logo PNG is 64 KB on every page; ship a resized derivative.
- Footer `contact.email` / `social.href` are not scheme-validated (empty today; security review LOW).
- `framer-motion` `domMax` and ~37 KB of global CSS are loaded on every route.
- Translate the Sector Reference Profiles section; run NVDA/VoiceOver walkthroughs; check Firefox and Safari.
- Full local Playwright runs: use `--workers=4`; the dev server saturates at 8.
- Re-capture tour screenshots (`scripts/capture_product_tour.mjs`) whenever dashboard routes change in Phase 03.

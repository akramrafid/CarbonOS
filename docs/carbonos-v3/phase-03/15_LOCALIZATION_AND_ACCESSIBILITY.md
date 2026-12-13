# 15 — Localization, Route Hygiene and Accessibility

## Bangla

* Workspace shell, sections and status notices: English and Bangla (`workspaceI18n.js`), `<html lang>` follows the
  toggle.
* Homepage Sector Reference Profiles translated (`19efd79`); a test keeps the copy files structurally identical,
  checks each profile is translated, facilities line up, reviewers stay roles, and translation never changes figures.
* Bangla visual review of the profiles at desktop and phone sizes, both themes: see doc 17 (screenshots from the
  phase03-qa run).
* Review-queue accessible name in Bangla carries the visible count as its own word (`4b85c7e`).
* The workspace demo notice (title, explanation, persona switch, reset and its confirmation) was English in Bangla
  mode; it now uses `workspace.demoBanner.*` in both languages (found in the QA screenshots). Remaining English in
  Bangla mode: account labels ("Sign out", persona names in the account menu) and sample organisation names.
* Sector profile footers keep the unit as "tCO₂e" (an uppercase transform had rendered "TCO₂E").

## Legacy `/editorial.html` (approved as reversible)

| Check | Result |
| :--- | :--- |
| Redirect | `next.config.mjs` → `/` with `permanent: false` (HTTP 307 temporary) |
| Loop | none: `/` is not redirected |
| Internal references | none in `src/`, sitemap or robots (checked in `dcc35b0`; `tests/js/legacyEditorial.test.mjs` keeps it out of `public/`) |
| Historical copy | `docs/design-history/editorial.html`, unchanged owner file |
| External backlinks | **Not verified** (no access to search-engine or analytics data) — external limitation |

The archive is excluded from the component colour scan (`6f437c8`) because it is not built or served; the same markup
anywhere else is still a finding (`tests/test_orchestrator.py`).

## Accessibility

Automated axe (WCAG 2.0/2.1/2.2 A+AA tags) on enterprise and public routes, both themes, English and representative
Bangla routes: results in doc 17 and doc 19. The previous QA run's two serious rules (contrast of the demo notice in the
light theme; Bangla label-in-name) were fixed in `4b85c7e`.

Not performed and not claimed: real screen-reader testing, testing on actual Safari (WebKit only).

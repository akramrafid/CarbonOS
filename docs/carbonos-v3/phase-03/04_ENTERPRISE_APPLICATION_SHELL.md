# 04 — Enterprise Application Shell

Commits: `1906953` (IA, top bar, palette, settings), `7a1ccc2` (mount order, rail names), `f0f7924` (status
notices), `6adcbf0` (NavMatch status typing).

## Information architecture

* Sections are URL-addressable: `/platform/esg?section=<id>`; `/esg` still works.
* Groups: Accounting & governance · Intelligence & planning · Geospatial & monitoring · Administration ·
  Demonstrations; a Field application sits behind an app switcher (`group "Application"`).
* Every item states availability: available, needs setup, experimental, sandbox, demo, planned. Planned items are
  listed but are not links; the palette marks them `aria-disabled`.
* Items a role cannot open are hidden; a direct link explains why instead of rendering the panel. **The API still
  enforces every permission** (UI visibility is not authorization; doc 18).

## Organisation / facility / period context

Sections mount only after reference data (periods, facilities) is loaded, and switching organisation clears it, so
a panel never starts with another organisation's periods (`7a1ccc2`; root cause of an esg-journey CI failure).

## Top bar

* Review queue with server counts; an unknown count is shown as unknown, never undercounted. Accessible name carries
  the visible count as its own word in both languages (`4b85c7e`, axe `label-content-name-mismatch`).
* Breadcrumbs follow the section; language toggle sets `<html lang>`; theme toggle.

## Command palette (`Ctrl/⌘+K`)

Navigation and real actions only. It states that cross-record search does not exist yet. Keyboard navigation and
the planned-module refusal are covered by `tests/e2e/phase03-workspace.spec.ts`.

## Status notices

One notice above any page whose item is sandbox, demo, experimental or needs setup; pages outside the navigation
inherit the status of the view they render. `tests/js/workspaceShell.test.mjs` walks every dashboard page.
Status reflects the module's capability state, not a cosmetic label: e.g. the Atlas is "needs setup" because server
analysis requires a configured backend, and its page now says when that backend is missing (doc 11).

## Typing

`NavMatch.status` is typed as the union of real status values (`6adcbf0`), not widened to `any`; `npm run typecheck`
passes.

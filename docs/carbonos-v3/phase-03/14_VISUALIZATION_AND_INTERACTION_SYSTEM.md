# 14 — Visualization and Interaction System

* **Provenance on charts** — `ScopeBreakdownBar` and `EmissionsTrendChart` passed provenance as `provenance` while the
  badge reads `contract`, so real data fell back to "SIMULATED"; fixed in `137962a`.
* **Missing vs zero** — Atlas cards render `null` as "Not available" and a genuine `0` as `0`
  (`displayValue.js`, `analysisContract.js`); pool totals are unknown when a pool is missing (`1a31053`).
* **Status semantics** — one notice per non-available page; sandbox, demo, experimental and needs-setup wording
  in English and Bangla (`f0f7924`).
* **Motion** — existing motion system unchanged; reduced-motion respected (`tests/js/motion.test.mjs`).
* **Icons** — owner's Solar duotone icon set (`d098cba`); navigation config holds icon names so Node tests can import it.
* **Notifications** — the Atlas page now renders its toast (`role="status"`, `aria-live` assertive for errors);
  previously its messages, including "not a measurement", were never shown. A persistent `role="alert"` line keeps the
  last server-analysis failure visible after the toast fades (`d49390e`).

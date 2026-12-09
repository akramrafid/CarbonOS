# 01 — Baseline Verification

## 1. Repository and CI

| Check | Result |
| :--- | :--- |
| Approved Phase 01C commit | `e2c6fd0107a7c3d6caa4c8443a9e512bd5cde09a` = head of `origin/upgrade/carbonos-v3-phase-01c` ✔ |
| Reported run 48110218332 (frontend-quality) | branch `upgrade/carbonos-v3-phase-01c`, SHA `e2c6fd0`, job `static-and-build`: **success** ✔ |
| Reported run 48110218489 (esg-ci) | same SHA; jobs `frontend`, `backend`, `django-backend`, `mutation`: all **success** ✔ (5 jobs across both runs) |
| Is `e2c6fd0` an ancestor of `origin/main`? | Yes (`git merge-base --is-ancestor` exit 0) |
| Commits on `main` after 01C | `9074ead` (keyless Esri basemaps, MapLibre), `d012e96` (live Copernicus CDSE pixel inspector), `2a123f1` (CarbonZero master logos), `23a7eb3` (merge of the Phase 00 audit branch) — all by the repository owner |
| CI on `main` after those commits | `frontend-quality` **failing** since `2a123f1`: the frontend design contract rejected hex colours quoted in a `BrandLogo.jsx` doc comment. Fixed in Phase 02 commit `2781831` |

### Branch decision

`upgrade/carbonos-v3-phase-02` was created from **`origin/main` (`23a7eb3`)**, not from the bare 01C branch. `main`
contains the approved `e2c6fd0` plus the owner's four later commits, which touch the files Phase 02 rewrites
(`BrandLogo.jsx`, `Navbar.jsx`, `Footer.jsx`, `EditorialLanding.jsx`, layout). Branching from 01C would have dropped or
conflicted with the owner's work ("preserve contributor work").

## 2. Homepage implementation inspected

`src/app/page.jsx` → `views/Home.jsx` → `components/editorial/EditorialLanding.jsx` (1,447-line client component) +
`editorial.css` (84 KB) + seven sub-components; GSAP ScrollTrigger scenes, a calibration loader, a custom cursor and its
own header and footer (not the shared Phase 01C Navbar/Footer). Content included unsupported claims ("1M+ smallholder
farmers", "97% direct settlement", node-licence prices, hash-chained registry serials) and three unconfirmed contact
addresses. Motion primitives, tokens, climate primitives and the provenance contract were reviewed and reused.

## 3. Performance claims: not reproducible

Same Phase 01C runner and profiles (`scripts/run_lighthouse_baseline.mjs`; it gained only optional route / run-count /
output parameters and per-run error capture), production build, three runs per profile:

| Build | Profile | Run 1 | Run 2 | Run 3 |
| :--- | :--- | :--- | :--- | :--- |
| `e2c6fd0` (Phase 01C itself; separate worktree, `npm ci`) | Desktop | `NO_LCP` | `NO_LCP` | `NO_LCP` |
| | Mobile 4G | `NO_LCP` | **84**, LCP 3,097 ms, TBT 182 ms | `NO_LCP` |
| `23a7eb3` (branch base) | Desktop | **83**, LCP 2,479 ms, CLS 0.016 | `NO_LCP` | `NO_LCP` |
| | Mobile 4G | **89**, LCP 2,809 ms, TBT 87 ms | **86**, LCP 2,951 ms, TBT 146 ms | `NO_LCP` |

`NO_LCP`: Chrome recorded no Largest Contentful Paint (Lighthouse then scores performance 0) — the old hero painted its
headline clipped or transparent and revealed it by animation. Control routes on the same server measured normally
(`/how-it-works` desktop 100 / mobile 97; `/company/about` 100 / 99), so the environment is not the cause; transfer
sizes match the 01C report (1,241 vs 1,239 KB desktop; 1,109 vs 1,108 KB mobile), so it is the same page.

**Conclusion:** the reported Phase 01C homepage figures (100 / 100; LCP 325 ms and 1,355 ms, exactly equal to FCP) could
not be reproduced. Logs: `logs/lighthouse-baseline-01c-e2c6fd0-home.json`, `logs/lighthouse-baseline-home.json`,
`logs/lighthouse-env-control-01c.json`.

## 4. Baseline accessibility and screenshots

- axe-core (WCAG 2.0/2.1/2.2 A+AA) on `/`, `/how-it-works`, `/technology`, `/company/about`, `/company/framework-docs`,
  `/company/trust`, `/sectors/rice-methane` in dark and light: **0 violations** (`logs/axe-baseline.json`).
- Screenshots: `screenshots/before/` (7 viewports × 2 themes, 0 px overflow), `screenshots/before-fullpage/` (1440 and
  390, both themes; page height 13,138 px at 1440).

## 5. The "failed once, passed on rerun" E2E test

Phase 01C's local run failed `regression-decomposition.spec.ts › SaaSDashboard` once (344/345) and passed on rerun.

| Run | Configuration | Result |
| :--- | :--- | :--- |
| Repeat ×10 | desktop, 4 workers, `next dev` + ESG API | 10/10 passed — a clean rerun hides the problem |
| Stress ×15 × 2 projects | 8 workers (Playwright's default here, i.e. the 01C local setting) | **16/60 failed** |
| Trace of a failure | — | `page.goto` took 25.4 s on a cold route under load, leaving ~5 s of the default 30 s budget for ~6 s of fixed sleeps; the reported "Cancel" timeout was where the budget ran out |

Fix (`a6e630f`): explicit 120 s budget for the two long click-throughs, waits on the tab list and on dialogs opening
and closing; no assertion removed. Afterwards: **59/60** at 4 workers (the one failure: dev-server
`ERR_CONNECTION_FAILED` during a Turbopack cache flush) and **52/60** at 8 workers (all remaining failures are
`page.goto` over 60 s — dev-server capacity, not test logic). Recommendation: run the full local suite at
`--workers=4`; CI already retries twice.

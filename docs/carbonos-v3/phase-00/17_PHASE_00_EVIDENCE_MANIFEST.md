# 17 — Phase 0 Evidence Manifest

- **Audit Date:** 2026-12-08
- **Repository:** `https://github.com/akramrafid/CarbonOS`
- **Baseline Branch & Commit:** `main` @ `0e8a59abe6dbe27f65021d0379e2330be50c9e60` (`Merge branch 'latest-ui-haul' into main`)
- **Audit Branch:** `audit/carbonos-v3-phase-00`
- **Production URL Audited:** `https://carbon-os-beta.vercel.app/`
- **Phase 0 Classification:** **CONDITIONAL PASS**

---

## 1. Deliverables Produced (18 / 18 Complete)

All documents live under `docs/carbonos-v3/phase-00/`:
1. `docs/carbonos-v3/phase-00/00_EXECUTIVE_SUMMARY.md`
2. `docs/carbonos-v3/phase-00/01_REPOSITORY_ARCHITECTURE_AUDIT.md`
3. `docs/carbonos-v3/phase-00/02_ROUTE_AND_FEATURE_INVENTORY.md`
4. `docs/carbonos-v3/phase-00/03_VISUAL_UX_AUDIT.md`
5. `docs/carbonos-v3/phase-00/04_COMPETITOR_BENCHMARK.md`
6. `docs/carbonos-v3/phase-00/05_BRAND_AND_DESIGN_SYSTEM_PROPOSAL.md`
7. `docs/carbonos-v3/phase-00/06_MOTION_AND_CREATIVE_DIRECTION.md`
8. `docs/carbonos-v3/phase-00/07_CARBON_ACCOUNTING_AND_MRV_AUDIT.md`
9. `docs/carbonos-v3/phase-00/08_AI_ML_ENGINE_AUDIT.md`
10. `docs/carbonos-v3/phase-00/09_DATA_PROVENANCE_AUDIT.md`
11. `docs/carbonos-v3/phase-00/10_SECURITY_AND_PRIVACY_AUDIT.md`
12. `docs/carbonos-v3/phase-00/11_PERFORMANCE_ACCESSIBILITY_QA.md`
13. `docs/carbonos-v3/phase-00/12_ENTERPRISE_ARCHITECTURE_PROPOSAL.md`
14. `docs/carbonos-v3/phase-00/13_FEATURE_GAP_MATRIX.md`
15. `docs/carbonos-v3/phase-00/14_COMMERCIAL_PRODUCT_STRATEGY.md`
16. `docs/carbonos-v3/phase-00/15_MASTER_IMPLEMENTATION_ROADMAP.md`
17. `docs/carbonos-v3/phase-00/16_PHASE_01_ACCEPTANCE_CRITERIA.md`
18. `docs/carbonos-v3/phase-00/17_PHASE_00_EVIDENCE_MANIFEST.md`

---

## 2. Captured Supporting Logs & Screenshots

### 2.1 Machine-Generated Audit Logs (`docs/carbonos-v3/phase-00/logs/`)
- `docs/carbonos-v3/phase-00/logs/live-browser-audit.json` — Playwright Chromium multi-viewport & 23-route desktop + 7-route mobile DOM, HTTP, console error, failed request, brand count, overflow, and accessibility audit of `https://carbon-os-beta.vercel.app/`.
- `docs/carbonos-v3/phase-00/logs/live-cwv-metrics.json` — Live lab PerformanceObserver measurements (TTFB, FCP, LCP, CLS, TBT proxy, transfer KB) across 5 key routes.
- `docs/carbonos-v3/phase-00/logs/npm-audit.json` — Raw `npm audit --json` vulnerability scan output (`11` total: `7 High`, `4 Moderate`, `0 Critical`).

### 2.2 Live Production Screenshots (`docs/carbonos-v3/phase-00/screenshots/` — 27 PNGs)
- **Homepage across all 7 required viewports:** `live-home-1920x1080.png`, `live-home-1440x900.png`, `live-home-1280x800.png`, `live-home-1024x768.png`, `live-home-768x1024.png`, `live-home-390x844.png`, `live-home-360x800.png`
- **Desktop key routes (`1440×900`):** `live-how-it-works-1440x900.png`, `live-technology-1440x900.png`, `live-platform-esg-1440x900.png`, `live-platform-saas-dashboard-1440x900.png`, `live-carbon-monitoring-1440x900.png`, `live-platform-carbon-registry-1440x900.png`, `live-platform-marketplace-1440x900.png`, `live-platform-mrv-dashboard-1440x900.png`, `live-farmers-ai-1440x900.png`, `live-harvestguard-dashboard-1440x900.png`, `live-company-careers-1440x900.png`, `live-company-api-docs-1440x900.png`, `live-nonexistent-audit-404-1440x900.png`
- **Mobile key routes (`390×844`):** `live-platform-esg-390x844.png`, `live-platform-saas-dashboard-390x844.png`, `live-carbon-monitoring-390x844.png`, `live-platform-carbon-registry-390x844.png`, `live-platform-marketplace-390x844.png`, `live-farmers-ai-390x844.png`, `live-how-it-works-390x844.png`

---

## 3. Exact Verification Commands Executed & Observed Outcomes

| Command | Exit | Key Observed Outcome |
|---|---:|---|
| `git ls-remote origin` | 0 | Verified 7 remote branches + 2 PR refs; confirmed **`upgrade/carbonos-v2` does not exist** |
| `git rev-list --left-right --count main...origin/<branch>` | 0 | Confirmed `origin/integration/unify-main` is 4 commits ahead of `main`; `origin/Asif` is 36 commits ahead |
| `npm ci --no-audit --no-fund` | 0 | Installed 198 locked packages cleanly into gitignored `node_modules` (0 tracked file diffs) |
| `npm test` (`node --test tests/js/*.test.mjs`) | 0 | **88 / 88 PASS** (`304.3 ms`) |
| `node scripts/check_colors.mjs` | 0 | **PASS** (0 raw hex class literals in `src/`) |
| `node scripts/check_contrast.mjs` | 0 | **PASS** (`74` token pairs >= 4.5:1) |
| `npm run lint` (`tsc --noEmit`) | 0 | 0 errors (confirmed `tsconfig.json` `strict: false`, no `checkJs`, `0` `.ts`/`.tsx` files in `src/`) |
| `npm run build` (`next build`) | 0 | **PASS** (`15s`, `43` static + `1` dynamic = `44` routes; `.next/static` = `38 MB`) |
| `npm audit --json` | 1 | **11 vulnerabilities** (`7 High`, `4 Moderate`, `0 Critical`) |
| `python3 -m orchestrator doctor` | 0 | All checks `[OK]`, `lint: 0 issue(s)` |
| `python3 -m unittest tests/test_orchestrator.py -v` | 0 | **35 / 35 PASS** (`0.588s`) |
| `python3 -m unittest tests/test_bd_grid.py` | 0 | **13 / 13 PASS** |
| `python3 -m unittest tests/test_dmrv_allometry.py tests/test_dmrv_uncertainty.py` | 1 | Blocked locally (`ModuleNotFoundError: No module named 'sqlalchemy'`) |
| Playwright Live Audit (`phase0_browser_audit.mjs` + CWV script) | 0 | Audited 7 viewports + 23 desktop routes + 7 mobile routes on `https://carbon-os-beta.vercel.app/` |
| WCAG 2.2 Relative Luminance Script (Node) | 0 | Mathematically validated Obsidian Forest, Editorial Ivory, Atlas Midnight & corrected tokens |

---

## 4. Explicit Register of Blockers & Unverified Findings

Per mandatory truthfulness rules, the following items were **NOT verified in this audit** and are explicitly excluded from any pass claim (driving the `CONDITIONAL PASS` classification):

1. **Full Python ESG / dMRV / Django Test Suites (`tests/test_esg_*.py`, `tests/test_dmrv_*.py`, `backend/*/tests.py`):** Could not be executed locally because `sqlalchemy`, `django`, `pytest`, `chromadb`, `pytesseract`, and `hypothesis` are not installed in the host Python 3.12 environment (no project `.venv` present). Prior evaluation outcomes were read directly from committed `tests/eval_results.json`.
2. **Lighthouse CLI & Mobile-Throttled 4G Lab Audits:** `lighthouse` CLI is not installed locally (`which lighthouse` → not found). Unthrottled desktop Chromium lab CWV metrics were captured via Playwright `PerformanceObserver` instead.
3. **Real User Monitoring / Field Core Web Vitals (CrUX / INP):** No field telemetry exists for `https://carbon-os-beta.vercel.app/`; `INP <= 200ms` and mobile field `LCP <= 2.5s` remain unmeasured.
4. **Automated Axe-Core Full DOM Scan:** `@axe-core/playwright` is not installed in `package.json`; custom Playwright DOM checks captured heading hierarchy, image alt text, broken images, unlabeled buttons, and 25 unlabeled form controls, while full WCAG ARIA/color-contrast computed-style DOM scanning via `axe-core` remains pending Phase 1 installation.
5. **Authenticated Live Backend & Production Infrastructure Inspection:** The live FastAPI deployment (`https://carbonos-inference.onrender.com`) was unreachable/signed-out during live browser inspection; production Postgres, Render/Vercel environment variables, and live Django endpoints were not probed or modified per non-destructive audit rules.
6. **Provenance of Bundled ONNX Crop Models (`public/models/*_head_int8.onnx`):** Training datasets, accuracy benchmarks, and real field validation reports for these 8 binary model files do not exist in the repository and remain **Unverified / Unknown Provenance**.

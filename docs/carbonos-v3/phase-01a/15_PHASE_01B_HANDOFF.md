# 15 — Phase 01B Handoff & Recommended Scope

- **Prerequisite:** Project owner review and approval of Phase 01A (`origin/upgrade/carbonos-v3-phase-01a`).
- **Branch Strategy:** Branch `upgrade/carbonos-v3-phase-01b` from approved `upgrade/carbonos-v3-phase-01a` (or `main` after PR merge).

---

## 1. Recommended Phase 01B Scope (Truthfulness, Backend Stability & Security Hygiene)

Execute Phase 01B **before** Phase 01C (Design System rollout) and Phase 2 (Public Website) so every visual redesign rests on truthful data and healthy backend connectivity:

1. **P0 UI Truthfulness & Provenance Cleanup:**
   - Scrub all remaining contradictory badges across live routes: remove `AUDITED`, `Scope 1–3 Assured`, `Live Active` on demo screens; replace `East Delta University` / `TechCorp Global` / `EcoBrands Ltd` with fictional `[SANDBOX]` entities; remove unverified `PEOPLE'S REPUBLIC OF BANGLADESH · DOE Article 6 DNA · World Bank PMI Workstream B` crest; remove `12,408 ACTIVE IOT NODES` / `SYSTEM: NOMINAL` fake header; remove `99.98% financial SLA` and `1M+ smallholder rural farmers` / `97% DIRECT PAYOUT` claims; replace `/company/api-docs` with accurate implemented ESG/dMRV endpoints (no fake `/api/v1/mrv/telemetry`).
   - Remove `random_trigger_fire_alert` (`inference/carbon_monitoring/router.py`) and misleading `"DuckDB-Vectorized-OLAP"` string (`inference/esg_rag/router.py` & `calculation_engine.py`).
2. **Backend Hosting, Proxy & Offline State Reliability:**
   - Fix `/platform/esg` offline UX: add an explicit one-click `Start Isolated Sandbox Session` + `Sign in with SSO` action on the offline screen and ensure `TopBar` shows `Signed Out / Guest` instead of `MR Workspace Session Tenant Operator` when unauthenticated.
   - Fix `/carbon-monitoring` attempting unguarded fetches to `:8000` when backend is absent (eliminating the `6` `ERR_CONNECTION_REFUSED` console errors recorded in `09_BROWSER_QA_BASELINE.md`).
   - Enforce router-level `Depends(require("admin"))` / `platform_operator` on `inference/esg_rag/bill_router.py` mutating routes and remove `localhost`/`127.0.0.1` from production CSP in `vercel.json`.
   - Split `tests/test_dmrv_satellite.py` into offline mocked unit tests vs opt-in `@pytest.mark.integration` live STAC test.
3. **Prepare Phase 01C Design System Handoff:**
   - Burn down the `46` React 19 Compiler hook warnings (`set-state-in-effect`, `immutability`, `refs`, `purity`) in core shared shells (`ToastContext`, `Tooltip`, `OverviewCharts`, `useCarbonMonitoringState`).
   - Remediate the `1` critical `select-name` violation and `87` `color-contrast` violations captured in `10_ACCESSIBILITY_BASELINE.md` alongside the **Obsidian Forest + Corrected Editorial Ivory** unified CarbonOS token system in Phase 01C.

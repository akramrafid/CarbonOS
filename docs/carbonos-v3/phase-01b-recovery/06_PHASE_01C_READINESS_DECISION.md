# 06 — Phase 01C Design-Readiness Decision & Gate Checklist

**Date:** 2026-12-08  
**Branch:** `upgrade/carbonos-v3-phase-01b`  
**Decision:** **READY FOR PHASE 01C (Design System Token Consolidation & Pre-Redesign Engineering Prep)**  
**Production Launch Gate:** **SEPARATELY GATED ON OPERATOR INFRASTRUCTURE PREREQUISITES (NOT YET PRODUCTION-DEPLOYABLE)**

---

## 1. Phase 01B-R Exit Criteria Verification

| Exit Criterion | Status | Evidence |
|---|:---:|---|
| **P0 PostgreSQL `ck_esg_bill_value_status` & schema drift reconciled via forward-only Alembic `0014`** | **PASS** | `01_POSTGRESQL_MIGRATION_RECOVERY.md`, commit `69e8927`, `368/368` PostgreSQL CI tests + `alembic.command.check` green (`48071312514`) |
| **All 13 Playwright E2E failures/flakes resolved without weakening assertions** | **PASS** | `02_E2E_FAILURE_RESOLUTION_MATRIX.md`, commit `df9ebb6`, `345/345` remote CI Playwright tests green (`48071312514`) |
| **Mutation testing (`mutmut==3.8.0`) & Hypothesis compatibility restored at `>= 80%` threshold** | **PASS** | `03_MUTATION_TESTING_RECOVERY.md`, commits `28c837a` & `abb1bf5`, `81.93%` mutation score (`0` `no_tests`, `48071312514`) |
| **All 10 Phase 01B security, provenance, scientific integrity & DB ownership boundaries verified** | **PASS** | `04_SECURITY_AND_PROVENANCE_REGRESSION.md` (`44/44` targeted security suite + `28/28` Django + `farmers_ai.E001` + architectural copilot audit) |
| **Local / staging standalone backend recovery validated end-to-end against PostgreSQL 16** | **PASS** | `logs/local-backend-recovery.log` (`/healthz` `200`, `/readyz` `200`, `X-Request-Id`, fail-closed `401`, isolated demo session `200`) |
| **Accessibility & Mobile 4G LCP non-regression verified on production build** | **PASS** | `0` critical axe violations, `7/8` routes `0` violations, `/platform/mrv-dashboard` `12` serious nodes, Mobile 4G `/` LCP `4,859 ms` |
| **All remote GitHub Actions workflows completed green on verified branch commits** | **PASS** | `frontend-quality` (`48071312629`) & `esg-ci` (`48071312514`) 100% green |

---

## 2. Explicit Scope & Prerequisite Handover for Phase 01C

### Authorized to Begin in Phase 01C (Design-System & UX Polish)
1. Consolidate design system tokens across dark and light themes while keeping `orchestrator.cli frontend-check --area all`, `check:colors`, and `check:contrast` green.
2. Remediate the remaining `12` serious contrast nodes in `src/views/platform/mrv/IotStationCard.jsx` (replacing legacy `.text-mist/50` and `.text-mist/60` micro-labels with semantic `text-fg-secondary` / `text-fg-muted`) to reach **8/8 routes at `0` axe-core violations**.
3. Further reduce Mobile 4G Homepage LCP (`4,859 ms` → `< 2,500 ms`) via Server Component extraction, responsive hero `srcset`, and lazy hydration of below-the-fold map/chart widgets.
4. Preserve the 5-dimension provenance contract (`src/lib/provenance.js`, `DataProvenanceBadge.jsx`) across every redesigned component.

### Operator & Cloud Prerequisites (Tracked Separately — Do Not Conflate with Code Readiness)
1. **Production Inference Deployment (`PRODUCTION RECOVERY BLOCKED — OWNER AUTHORIZATION REQUIRED`):** Redeploy `inference/esg_app.py` / `inference/main.py` on Render (or non-sleeping container host) with managed PostgreSQL 16 (`alembic upgrade head` to `0014`), OIDC JWKS/issuer/audience, `ALLOWED_ORIGINS`, and synced Vercel `NEXT_PUBLIC_FASTAPI_API_URL`; verify live `GET /readyz == 200`.
2. **Production Document Storage Hardening:** Provision ClamAV malware scanning and S3 Object Lock (WORM) backing storage with managed `ESG_STORAGE_ENCRYPTION_KEY` before retaining regulated customer documents in production.
3. **Database Engine Privilege Separation:** Provision separate PostgreSQL roles so the Django DB user lacks DDL permissions on the 6 FastAPI-owned `farmers_ai_*` carbon tables.
4. **Official Primary Corpus & Field Calibration:** Ingest operator-licensed verbatim Bangladesh DoE / GHG Protocol PDFs (currently only 2 IPCC 2006 PDFs are indexed; full official corpus retrieval is `NOT EVALUABLE`) and collect `>= 150` calibrated Bangladesh field/LiDAR ground plots before any biomass model can move beyond `vvb_eligible: false`.

# 08 — Backend, Migration Consistency & Table-Ownership Decision Report

- **Verification Date:** 2026-12-08
- **Scope:** Alembic migrations (`inference/esg_migrations`, `inference/carbon_migrations`), Django migrations (`backend/farmers_ai`, `backend/national_registry_bridge`), and shared Postgres schema ownership audit.

---

## 1. Migration Consistency Verification (Executed)

| Migration Engine | Revisions Verified | Command Executed | Outcome |
|---|---|---|---|
| **ESG Ledger Alembic** (`inference/esg_migrations`) | `0001` → `0013` (includes reconciled `0012_scope3_and_dated_ownership` & `0013_period_restatement_requests`) | `alembic.command.upgrade(alembic_config(tmp_sqlite), "head")` | **PASS** (26 `esg_*` tables created cleanly) |
| **Carbon Monitoring dMRV Alembic** (`inference/carbon_migrations`) | `0001` → `0006` (includes reconciled `0003_universal_dmrv_spine`, `0004_biochar_cht_schema`, `0005_forestry_vm0047_vm0033`, `0006_grouped_solar_schema`) | `alembic.command.upgrade(cfg, "head")` | **PASS** (all dMRV tables created cleanly) |
| **Django Backend Migrations** (`farmers_ai` `0001`–`0007`, `national_registry_bridge` `0001`–`0003`) | All 10 local app migrations + Django contrib | `backend/manage.py test farmers_ai national_registry_bridge` | **PASS** (28/28 tests pass, 0 system check issues) |

---

## 2. Confirmed Dual-ORM Table-Ownership Conflict (Forensic Evidence)

Direct metadata inspection of SQLAlchemy `CarbonBase.metadata.tables` vs Django `apps.get_app_config('farmers_ai').get_models()` **CONFIRMED** that both ORMs declare ownership of **6 identical table names** in the same shared PostgreSQL database (`carbonos_db` in `docker-compose.yml`):

| Colliding Table Name | SQLAlchemy Owner (`inference/carbon_monitoring/`) | Django Owner (`backend/farmers_ai/`) | Production Failure Mode |
|---|---|---|---|
| `farmers_ai_analysisjob` | `models.py` + `carbon_migrations/0001–0002` | `models.py` + `migrations/0007_*` | `DuplicateTable` or divergent column constraints when both `alembic upgrade head` and `manage.py migrate` run against `carbonos_db`. |
| `farmers_ai_carbonalert` | `models.py` + `carbon_migrations/0001–0002` | `models.py` + `migrations/0007_*` | Column drift between SQLAlchemy tenant/chain fields and Django `0007`. |
| `farmers_ai_carbonreport` | `models.py` + `carbon_migrations/0001` | `models.py` + `migrations/0007_*` | Competing DDL ownership. |
| `farmers_ai_carbonresult` | `models.py` + `carbon_migrations/0001–0002` | `models.py` + `migrations/0007_*` | Competing DDL ownership on multi-pool & provenance columns. |
| `farmers_ai_satellitelayer` | `models.py` + `carbon_migrations/0001` | `models.py` + `migrations/0007_*` | Competing DDL ownership. |
| `farmers_ai_uploadedboundary` | `models.py` + `carbon_migrations/0001–0002` | `models.py` + `migrations/0007_*` | Competing DDL ownership on organization scoping. |

**Zero Collision Verified On:**
- All **26 `esg_*` tables** (`inference/esg_migrations`, Alembic-only)
- All **26 new `carbon_mrv_*`, `dmrv_*`, `biochar_*`, `forestry_*`, `solar_*` tables** (`inference/carbon_migrations`, Alembic-only)
- All **5 `national_registry_bridge_*` tables** (Django-only)
- The remaining **6 `farmers_ai_*` crop/weather tables** (`diagnosis`, `cropimage`, `agronomistreview`, `treatmentrecommendation`, `weatherrisksnapshot`, `carbontelemetry` — Django-only)

---

## 3. Formal Migration-Ownership Decision (Non-Destructive Policy)

*No speculative destructive schema changes were performed in Phase 01A.* The binding ownership decision for CarbonOS 3.0 is:

1. **Single Owner per Table (Mandatory Rule):**
   - **FastAPI / Alembic (`inference/esg_migrations`)** exclusively owns all `esg_*` tables (schema `esg` in Phase 4+).
   - **FastAPI / Alembic (`inference/carbon_migrations`)** exclusively owns all dMRV tables, **including** the 6 legacy `farmers_ai_{analysisjob,carbonalert,carbonreport,carbonresult,satellitelayer,uploadedboundary}` tables (which are actively written by `inference/carbon_monitoring/`).
   - **Django (`backend/farmers_ai` & `backend/national_registry_bridge`)** exclusively owns crop-pathology/farmer auth (`diagnosis`, `cropimage`, `agronomistreview`, `treatmentrecommendation`, `weatherrisksnapshot`, `carbontelemetry`) and `national_registry_bridge_*`.
2. **Non-Destructive Resolution Path (Scheduled for Phase 4/6):**
   - Mark the 6 colliding Django mirror models in `backend/farmers_ai/models.py` with `Meta.managed = False` via a non-destructive Django state-only migration (`SeparateDatabaseAndState`) so Django stops attempting DDL on FastAPI-owned tables while preserving 100% read/query compatibility and zero data loss.
   - Until then, keep `inference` and `backend` pointed at distinct Postgres schemas (`search_path`) or separate databases in staging/production deployments.

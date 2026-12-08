# 10 — Database Ownership Enforcement Report

**Commit:** `99dce45` (`fix(security): harden authorization, tenant boundaries, and database ownership`)

---

## 1. Six Colliding `farmers_ai_*` Table Ownership Matrix

Phase 0 and Phase 01A identified six database tables declared in both `inference/carbon_monitoring/models.py` (Alembic `inference/carbon_migrations/versions/0001..0006`) and `backend/farmers_ai/models.py` (Django `0007_analysisjob_carbonalert_uploadedboundary_and_more.py`).

| Table Name | Authoritative Schema Owner | Migration Tool | Django Model Status | Required FastAPI/Alembic Columns Verified |
|---|---|---|---|---|
| `farmers_ai_analysisjob` | **FastAPI (`inference/carbon_monitoring`)** | Alembic (`carbon_migrations`) | Frozen compatibility mirror (`0007` baseline; FK target for `national_registry_bridge`) | `id`, `organization_id`, `status`, `polygon_geojson`, `analysis_type` |
| `farmers_ai_carbonresult` | **FastAPI (`inference/carbon_monitoring`)** | Alembic (`carbon_migrations`) | Frozen compatibility mirror (`0007` baseline) | `id`, `job_id`, `estimated_biomass`, `estimated_carbon`, `tonnes_co2e` |
| `farmers_ai_satellitelayer` | **FastAPI (`inference/carbon_monitoring`)** | Alembic (`carbon_migrations`) | Frozen compatibility mirror (`0007` baseline) | `id`, `job_id`, `layer_type`, `layer_url` |
| `farmers_ai_uploadedboundary` | **FastAPI (`inference/carbon_monitoring`)** | Alembic (`carbon_migrations`) | Frozen compatibility mirror (`0007` baseline) | `id`, `organization_id`, `name`, `file_type`, `boundary_data` |
| `farmers_ai_carbonreport` | **FastAPI (`inference/carbon_monitoring`)** | Alembic (`carbon_migrations`) | Frozen compatibility mirror (`0007` baseline) | `id`, `job_id`, `project_name`, `report_type`, `file_path` |
| `farmers_ai_carbonalert` | **FastAPI (`inference/carbon_monitoring`)** | Alembic (`carbon_migrations`) | Frozen compatibility mirror (`0007` baseline) | `id`, `organization_id`, `alert_type`, `severity`, `is_resolved` |

All other `farmers_ai_*` tables (`diagnosis`, `weatherrisksnapshot`, `cropimage`, `treatmentrecommendation`, `agronomistreview`, `carbontelemetry`) remain authoritatively owned by Django (`backend/farmers_ai`).

---

## 2. Technically Enforced Safeguards vs Policy Boundaries

### Technically Enforced in Code & CI (Non-Destructive)
1. **Canonical Ownership Registry & Schema Validator (`inference/carbon_monitoring/table_ownership.py`):**
   - Declares `FASTAPI_OWNED_LEGACY_TABLES` (all 6 tables + required Alembic columns) and `DJANGO_OWNED_TABLES`.
   - `verify_fastapi_owned_schema(engine)` inspects live SQLAlchemy metadata and flags missing tables or column drift.
2. **Active Django System Check (`backend/farmers_ai/checks.py`, registered in `backend/farmers_ai/apps.py`):**
   - Runs automatically on every `manage.py check`, `manage.py migrate`, and `manage.py test`.
   - Parses AST of every Django migration after `0007_*` under `backend/farmers_ai/migrations/` and emits critical check error **`farmers_ai.E001`** if any DDL operation (`CreateModel`, `AlterField`, `AddField`, `RemoveField`, `DeleteModel`, `AddIndex`, `AddConstraint`, etc.) targets any of the 6 FastAPI-owned models.
3. **CI Regression Tests (`tests/test_db_ownership_enforcement.py` — 4/4 PASS):**
   - Confirms exact 1:1 coverage between `CarbonBase.metadata` `farmers_ai_*` tables and `FASTAPI_OWNED_LEGACY_TABLES`.
   - Confirms zero forbidden Django migrations exist after `0007_*`.
   - Proves the guard actively flags a simulated rogue `0008_unauthorized_alter_analysisjob.py` migration.
   - Upgrades `inference/carbon_migrations` from scratch to `head` and passes `verify_fastapi_owned_schema(engine)`.
   - Verified `backend/manage.py check` (`0 issues`) and `backend/manage.py test farmers_ai national_registry_bridge` (**28/28 PASS**) with zero breakage to Django FK relations.

### Policy / Operational Boundaries (Not Yet Enforced at PostgreSQL Role Level)
- Separate PostgreSQL database roles/schemas (e.g., revoking `CREATE`/`ALTER` privileges for the Django DB user on the 6 FastAPI-owned tables or splitting into separate schemas `carbon_dmrv` vs `farmers_ai`) require production DBA/infrastructure access and are deferred to staging/production deployment provisioning.

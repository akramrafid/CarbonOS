"""
Canonical Database Table Ownership Registry & Compatibility Validator.

Authoritative schema ownership for the 6 legacy `farmers_ai_*` tables shared between
FastAPI (`inference/carbon_monitoring` + `inference/carbon_migrations`) and Django
(`backend/farmers_ai` compatibility mirrors).

FastAPI / Alembic (`inference/carbon_migrations`) is the SINGLE authoritative schema
owner for these 6 tables. Django migrations after `0007_*` are technically blocked
from emitting DDL on them by `backend/farmers_ai/checks.py` (`farmers_ai.E001`).
"""
from typing import Dict, List, Set

from sqlalchemy import inspect as sa_inspect

FASTAPI_OWNED_LEGACY_TABLES: Dict[str, Dict[str, object]] = {
    "farmers_ai_analysisjob": {
        "owner": "fastapi_alembic_carbon_migrations",
        "django_model": "AnalysisJob",
        "django_status": "frozen_compatibility_mirror",
        "required_columns": {"id", "organization_id", "status", "polygon_geojson", "analysis_type"},
    },
    "farmers_ai_carbonresult": {
        "owner": "fastapi_alembic_carbon_migrations",
        "django_model": "CarbonResult",
        "django_status": "frozen_compatibility_mirror",
        "required_columns": {"id", "job_id", "estimated_biomass", "estimated_carbon", "tonnes_co2e"},
    },
    "farmers_ai_satellitelayer": {
        "owner": "fastapi_alembic_carbon_migrations",
        "django_model": "SatelliteLayer",
        "django_status": "frozen_compatibility_mirror",
        "required_columns": {"id", "job_id", "layer_type", "layer_url"},
    },
    "farmers_ai_uploadedboundary": {
        "owner": "fastapi_alembic_carbon_migrations",
        "django_model": "UploadedBoundary",
        "django_status": "frozen_compatibility_mirror",
        "required_columns": {"id", "organization_id", "name", "file_type", "boundary_data"},
    },
    "farmers_ai_carbonreport": {
        "owner": "fastapi_alembic_carbon_migrations",
        "django_model": "CarbonReport",
        "django_status": "frozen_compatibility_mirror",
        "required_columns": {"id", "job_id", "project_name", "report_type", "file_path"},
    },
    "farmers_ai_carbonalert": {
        "owner": "fastapi_alembic_carbon_migrations",
        "django_model": "CarbonAlert",
        "django_status": "frozen_compatibility_mirror",
        "required_columns": {"id", "organization_id", "alert_type", "severity", "is_resolved"},
    },
}

DJANGO_OWNED_TABLES: Set[str] = {
    "farmers_ai_diagnosis",
    "farmers_ai_weatherrisksnapshot",
    "farmers_ai_cropimage",
    "farmers_ai_treatmentrecommendation",
    "farmers_ai_agronomistreview",
    "farmers_ai_carbontelemetry",
    "farmers_ai_rejectedtelemetry",
}


def verify_fastapi_owned_schema(engine) -> List[str]:
    """Verify every FastAPI-owned legacy table exists with required Alembic columns.

    Returns a list of violation messages (empty list == compliant).
    """
    inspector = sa_inspect(engine)
    existing_tables = set(inspector.get_table_names())
    violations: List[str] = []

    for table_name, spec in FASTAPI_OWNED_LEGACY_TABLES.items():
        if table_name not in existing_tables:
            violations.append(f"Missing FastAPI-owned table: {table_name}")
            continue
        actual_cols = {c["name"] for c in inspector.get_columns(table_name)}
        required_cols: Set[str] = set(spec["required_columns"])  # type: ignore[arg-type]
        missing = sorted(required_cols - actual_cols)
        if missing:
            violations.append(
                f"Table {table_name} missing required FastAPI/Alembic columns: {', '.join(missing)}"
            )
    return violations

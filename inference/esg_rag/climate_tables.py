"""
Two tables of the Climate Intelligence engine (migration 0019). Neither is part of the ledger, and nothing in the ledger
reads them.

ClimateForecast is append-only by trigger: what was predicted stays as it was said, so it can be compared with what came.
ClimateAlert holds the current state of a flag; its history is in the audit trail, which is append-only and hash-chained.
"""
from sqlalchemy import (JSON, Boolean, CheckConstraint, Column, Date, DateTime, Float, ForeignKeyConstraint, Index, Integer,
                        String, Text, UniqueConstraint, event, DDL)

from .audit_chain import append_only_ddl
from .database import EsgBase
from .ledger_models import _id, _in, _now, _org_fk

ALERT_STATUSES = ("DETECTED", "OPEN", "INVESTIGATING", "RESOLVED", "DISMISSED")
ALERT_CATEGORIES = ("data_quality", "operational", "statistical", "reporting")
ALERT_SEVERITIES = ("high", "medium", "low")
DATA_ORIGINS = ("APPROVED_RECORDS", "FICTIONAL_DEMONSTRATION")
CLOSED = ("RESOLVED", "DISMISSED")


class ClimateForecast(EsgBase):
    """One saved forecast with everything it was based on. `content` is the full answer as the reader saw it."""
    __tablename__ = "esg_climate_forecast"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_climate_forecast_org_id"),
        UniqueConstraint("organization_id", "request_sha256", name="uq_esg_climate_forecast_request"),
        ForeignKeyConstraint(["organization_id", "facility_id"], ["esg_facility.organization_id", "esg_facility.id"],
                             name="fk_esg_climate_forecast_facility"),
        CheckConstraint("horizon IN (1, 3, 6, 12)", name="ck_esg_climate_forecast_horizon"),
        CheckConstraint(_in("data_origin", DATA_ORIGINS), name="ck_esg_climate_forecast_origin"),
        Index("ix_esg_climate_forecast_created", "organization_id", "created_at"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    facility_id = Column(String(36))  # NULL = the whole organization
    target = Column(String(60), nullable=False)
    horizon = Column(Integer, nullable=False)
    last_month = Column(Date, nullable=False)  # first day of the newest month the forecast used
    model_id = Column(String(60), nullable=False)
    model_version = Column(String(80), nullable=False)
    data_sha256 = Column(String(64), nullable=False)
    data_origin = Column(String(30), nullable=False)
    request_sha256 = Column(String(64), nullable=False)  # target, place, horizon, data and versions: one row for each
    content = Column(JSON, nullable=False)
    content_sha256 = Column(String(64), nullable=False)
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)


class ClimateAlert(EsgBase):
    """A month or record worth a look. Never proof of an error or of fraud, and never a change to a record."""
    __tablename__ = "esg_climate_alert"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_climate_alert_org_id"),
        UniqueConstraint("organization_id", "fingerprint", name="uq_esg_climate_alert_fingerprint"),
        ForeignKeyConstraint(["organization_id", "facility_id"], ["esg_facility.organization_id", "esg_facility.id"],
                             name="fk_esg_climate_alert_facility"),
        CheckConstraint(_in("status", ALERT_STATUSES), name="ck_esg_climate_alert_status"),
        CheckConstraint(_in("category", ALERT_CATEGORIES), name="ck_esg_climate_alert_category"),
        CheckConstraint(_in("severity", ALERT_SEVERITIES), name="ck_esg_climate_alert_severity"),
        CheckConstraint(_in("data_origin", DATA_ORIGINS), name="ck_esg_climate_alert_origin"),
        CheckConstraint("status NOT IN ('RESOLVED','DISMISSED') OR (closed_by IS NOT NULL AND close_reason IS NOT NULL)",
                        name="ck_esg_climate_alert_closed"),
        Index("ix_esg_climate_alert_worklist", "organization_id", "status", "severity"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    facility_id = Column(String(36), nullable=False)
    fingerprint = Column(String(64), nullable=False)  # rule, place, series, month and observed value
    rule = Column(String(40), nullable=False)
    rules_version = Column(String(80), nullable=False)
    category = Column(String(15), nullable=False)
    severity = Column(String(8), nullable=False)
    activity_type = Column(String(40), nullable=False)
    scope = Column(String(1))  # NULL for memo items, which are outside the scopes
    month = Column(Date, nullable=False)
    unit = Column(String(10), nullable=False)
    observed = Column(Float)  # NULL = nothing recorded, which is not zero
    expected = Column(Float)
    expected_low = Column(Float)
    expected_high = Column(Float)
    details = Column(JSON, nullable=False)
    record_ids = Column(JSON, nullable=False)
    data_sha256 = Column(String(64), nullable=False)
    data_origin = Column(String(30), nullable=False)
    status = Column(String(15), nullable=False, default="DETECTED")
    present = Column(Boolean, nullable=False, default=True)  # did the newest check still find it?
    assigned_to = Column(String(255))
    acknowledged_by = Column(String(255))
    acknowledged_at = Column(DateTime(timezone=True))
    closed_by = Column(String(255))
    closed_at = Column(DateTime(timezone=True))
    close_reason = Column(Text)
    detected_by = Column(String(255), nullable=False)
    detected_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    last_seen_at = Column(DateTime(timezone=True), default=_now, nullable=False)


@event.listens_for(ClimateForecast.__table__, "after_create")
def _protect(table, connection, **_):
    """Databases built with create_all (tests) get the same trigger as migrated ones."""
    for sql in append_only_ddl(connection.dialect.name, table.name):
        connection.execute(DDL(sql.replace("%", "%%")))

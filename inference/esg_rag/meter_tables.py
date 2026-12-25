"""
Tables of meters and their readings (migration 0024).

Two rules are held by the database itself, whatever the service does: a point, its device and every reading have ONE origin, PHYSICAL
or SIMULATED, that nobody can change; and no record of the ledger can come from a point that is not PHYSICAL. Everything except the
state of a device, a key and an incident is append-only.
"""
from sqlalchemy import JSON, CheckConstraint, Column, Date, DateTime, ForeignKey, ForeignKeyConstraint, Index, Integer, Numeric, PrimaryKeyConstraint, String, Text, UniqueConstraint, event, text

from .compliance_tables import _own, _protect, _when
from .database import EsgBase
from .ledger_models import ActivityRecord, _id, _in, _org_fk
from .meter_signature import SIGNED, SIMULATED as GRADE_SIMULATED, UNSIGNED

PHYSICAL, SIMULATED = ORIGINS = ("PHYSICAL", "SIMULATED")
ROLES = ("GATEWAY", "METER")
DEVICE_STATES = ("REGISTERED", "IN_SERVICE", "PAUSED", "REMOVED")
SUBJECTS = ("POINT", "SETTING", "DEVICE", "KEY", "CALIBRATION", "BATCH", "INCIDENT")
DECISIONS = ("APPROVED", "REJECTED")
INCIDENT_STATES = ("DETECTED", "OPEN", "INVESTIGATING", "RESOLVED", "DISMISSED")
INCIDENT_CLOSED = ("RESOLVED", "DISMISSED")
OUTCOMES = ("DEFECT_CONFIRMED", "DATA_FAULT", "EXPECTED", "NOT_EXPLAINED")
STILL_OPEN = "state NOT IN ('RESOLVED','DISMISSED')"
DECIDED = "action IN ('APPROVED','REJECTED')"
TABLES = ("esg_device", "esg_meter_point", "esg_meter_setting", "esg_meter_event", "esg_device_key", "esg_calibration", "esg_reading_batch",
          "esg_reading", "esg_incident")
APPEND_ONLY = ("esg_meter_point", "esg_meter_setting", "esg_meter_event", "esg_calibration", "esg_reading_batch", "esg_reading")
DEVICE_FIXED = ("id", "organization_id", "facility_id", "origin", "role", "gateway_id", "maker", "model", "serial", "created_by", "created_at")


def _same_origin(name, column, table, short):
    return ForeignKeyConstraint(["organization_id", column, "origin"], [f"{table}.organization_id", f"{table}.id", f"{table}.origin"], name=f"fk_{name}_{short}")


def _text(n, null=False):
    return Column(String(n), nullable=null)


class Device(EsgBase):
    """A gateway, or a meter behind one. What it is never changes; its state does."""
    __tablename__ = "esg_device"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_device_org_id"),
        UniqueConstraint("organization_id", "id", "origin", name="uq_esg_device_origin"),
        UniqueConstraint("organization_id", "maker", "serial", name="uq_esg_device_serial"),
        _own("esg_device", "facility_id", "esg_facility", "facility"), _same_origin("esg_device", "gateway_id", "esg_device", "gateway"),
        CheckConstraint(_in("origin", ORIGINS), name="ck_esg_device_origin"), CheckConstraint(_in("role", ROLES), name="ck_esg_device_role"),
        CheckConstraint(_in("state", DEVICE_STATES), name="ck_esg_device_state"),
        CheckConstraint("role = 'METER' OR gateway_id IS NULL", name="ck_esg_device_gateway"),
        CheckConstraint("state <> 'IN_SERVICE' OR state_by <> created_by", name="ck_esg_device_two_people"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    facility_id = _text(36)
    origin = _text(10)
    role = _text(10)
    gateway_id = _text(36, null=True)
    name = _text(120)
    maker = _text(120)
    model = _text(120)
    serial = _text(120)
    firmware = _text(60, null=True)
    state = Column(String(12), nullable=False, default="REGISTERED")
    state_by = _text(255, null=True)
    state_at = _when(null=True)
    created_by = _text(255)
    created_at = _when()


class MeterPoint(EsgBase):
    """What is measured, and where. The gateway names it by its code."""
    __tablename__ = "esg_meter_point"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_meter_point_org_id"),
        UniqueConstraint("organization_id", "id", "origin", name="uq_esg_meter_point_origin"),
        UniqueConstraint("organization_id", "code", name="uq_esg_meter_point_code"),
        _own("esg_meter_point", "facility_id", "esg_facility", "facility"),
        CheckConstraint(_in("origin", ORIGINS), name="ck_esg_meter_point_origin"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    facility_id = _text(36)
    code = _text(60)
    name = _text(200)
    kind = _text(30)  # meter_energy.KINDS
    unit = _text(10)
    origin = _text(10)
    created_by = _text(255)
    created_at = _when()


class MeterSetting(EsgBase):
    """How a point is wired and judged, from a moment on: the point it lies behind, its device, transformer ratio, limits. It counts
    only after another person approved it (an event). A change is a new version; figures of the time before keep the old one."""
    __tablename__ = "esg_meter_setting"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_meter_setting_org_id"),
        UniqueConstraint("organization_id", "point_id", "version", name="uq_esg_meter_setting_version"),
        _same_origin("esg_meter_setting", "point_id", "esg_meter_point", "point"), _same_origin("esg_meter_setting", "device_id", "esg_device", "device"),
        _own("esg_meter_setting", "parent_id", "esg_meter_point", "parent"),
        CheckConstraint("parent_id IS NULL OR parent_id <> point_id", name="ck_esg_meter_setting_parent"),
        CheckConstraint("version >= 1", name="ck_esg_meter_setting_version"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    point_id = _text(36)
    origin = _text(10)
    version = Column(Integer, nullable=False)
    valid_from = Column(DateTime(timezone=True), nullable=False)
    parent_id = _text(36, null=True)
    device_id = _text(36)
    content = Column(JSON, nullable=False)
    reason = Column(Text, nullable=False)
    created_by = _text(255)
    created_at = _when()


class MeterEvent(EsgBase):
    """What people and the service did, in order. A decision needs somebody who did not prepare it."""
    __tablename__ = "esg_meter_event"
    __table_args__ = (
        CheckConstraint(_in("subject", SUBJECTS), name="ck_esg_meter_event_subject"),
        CheckConstraint(f"NOT ({DECIDED}) OR (prepared_by IS NOT NULL AND prepared_by <> person)", name="ck_esg_meter_event_two_people"),
        Index("ix_esg_meter_event_subject", "organization_id", "subject_id", "at"),
        Index("uq_esg_meter_event_decision", "organization_id", "subject_id", unique=True, postgresql_where=text(DECIDED), sqlite_where=text(DECIDED)),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    subject = _text(12)
    subject_id = _text(36)
    action = _text(30)
    prepared_by = _text(255, null=True)
    person = _text(255)
    reason = Column(Text)
    data = Column(JSON)
    at = _when()


class DeviceKey(EsgBase):
    """The key of a gateway: only its hash. It is shown once, when it is made."""
    __tablename__ = "esg_device_key"
    __table_args__ = (
        UniqueConstraint("key_sha256", name="uq_esg_device_key_hash"),
        _own("esg_device_key", "device_id", "esg_device", "device"),
        CheckConstraint("(revoked_at IS NULL) = (revoked_by IS NULL)", name="ck_esg_device_key_revoked"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    device_id = _text(36)
    key_sha256 = _text(64)
    last4 = _text(4)
    public_key = _text(64, null=True)  # Ed25519, hexadecimal: then every batch must be signed
    created_by = _text(255)
    created_at = _when()
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = _when(null=True)
    revoked_by = _text(255, null=True)


class Calibration(EsgBase):
    """A certificate about a real device. A simulated device cannot have one: the origin is part of the key it points to."""
    __tablename__ = "esg_calibration"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_calibration_org_id"),
        _same_origin("esg_calibration", "device_id", "esg_device", "device"), _own("esg_calibration", "evidence_id", "esg_evidence_document", "evidence"),
        CheckConstraint("origin = 'PHYSICAL'", name="ck_esg_calibration_origin"), CheckConstraint("valid_until >= calibrated_on", name="ck_esg_calibration_dates"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    device_id = _text(36)
    origin = _text(10)
    calibrated_on = Column(Date, nullable=False)
    valid_until = Column(Date, nullable=False)
    laboratory = _text(200)
    certificate_no = _text(100)
    evidence_id = _text(36)
    points = Column(JSON, nullable=False)  # [{"reference": "10", "shown": "10.02"}]
    uncertainty_pct = Column(Numeric(12, 6))  # as printed; NULL = not stated, never 0
    created_by = _text(255)
    created_at = _when()


class ReadingBatch(EsgBase):
    """One message of a gateway and what became of it."""
    __tablename__ = "esg_reading_batch"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_reading_batch_org_id"),
        UniqueConstraint("organization_id", "device_id", "batch", name="uq_esg_reading_batch_number"),
        UniqueConstraint("signature_sha256", name="uq_esg_reading_batch_signature"),
        _same_origin("esg_reading_batch", "device_id", "esg_device", "device"),
        CheckConstraint(_in("grade", (UNSIGNED, SIGNED, GRADE_SIMULATED)), name="ck_esg_reading_batch_grade"),
        CheckConstraint("(origin = 'SIMULATED') = (grade = 'SIMULATED')", name="ck_esg_reading_batch_origin"),
        CheckConstraint("stored + repeated + refused = received", name="ck_esg_reading_batch_sum"),
        Index("ix_esg_reading_batch_time", "organization_id", "device_id", "received_at"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    device_id = _text(36)
    origin = _text(10)
    batch = _text(64)
    grade = _text(30)
    content_sha256 = _text(64)
    signature_sha256 = _text(64, null=True)
    sent_at = Column(DateTime(timezone=True), nullable=False)
    received_at = Column(DateTime(timezone=True), nullable=False)
    received = Column(Integer, nullable=False)
    stored = Column(Integer, nullable=False)
    repeated = Column(Integer, nullable=False)
    refused = Column(Integer, nullable=False)
    refusals = Column(JSON, nullable=False)  # [{"n": 3, "code": "OUT_OF_RANGE", "point": "MAIN-1", "at": "..."}]


class Reading(EsgBase):
    """One value as it was sent. The key makes a second value for the same instant impossible."""
    __tablename__ = "esg_reading"
    __table_args__ = (
        _same_origin("esg_reading", "point_id", "esg_meter_point", "point"), _own("esg_reading", "batch_id", "esg_reading_batch", "batch"),
        # On PostgreSQL the key also carries what a load curve needs, so that a month is read without a visit to the table.
        PrimaryKeyConstraint("point_id", "at", name="pk_esg_reading", postgresql_include=["organization_id", "value", "received_at"]),
        Index("ix_esg_reading_batch", "organization_id", "batch_id"),  # which readings a message brought; also asked when a message or an organization is removed
    )
    point_id = _text(36)
    at = Column(DateTime(timezone=True), nullable=False)  # UTC
    organization_id = Column(String(36), ForeignKey("esg_organization.id", ondelete="CASCADE"), nullable=False)
    value = _text(32)  # the digits as sent, in the unit of the point
    origin = _text(10)
    batch_id = _text(36)
    received_at = Column(DateTime(timezone=True), nullable=False)


class Incident(EsgBase):
    """A case for a person. It says "abnormal reading"; only a person can say "defect"."""
    __tablename__ = "esg_incident"
    __table_args__ = (
        _own("esg_incident", "facility_id", "esg_facility", "facility"),
        CheckConstraint(_in("state", INCIDENT_STATES), name="ck_esg_incident_state"), CheckConstraint(_in("origin", ORIGINS), name="ck_esg_incident_origin"),
        CheckConstraint(_in("severity", ("high", "medium", "low")), name="ck_esg_incident_severity"),
        CheckConstraint("subject IN ('POINT','DEVICE')", name="ck_esg_incident_subject"),
        CheckConstraint(f"({STILL_OPEN}) = (closed_by IS NULL)", name="ck_esg_incident_closed"),
        CheckConstraint("closed_by IS NULL OR (outcome IS NOT NULL AND close_reason IS NOT NULL)", name="ck_esg_incident_reason"),
        CheckConstraint("outcome IS NULL OR " + _in("outcome", OUTCOMES), name="ck_esg_incident_outcome"),
        Index("uq_esg_incident_open", "organization_id", "subject_id", "rule", unique=True, postgresql_where=text(STILL_OPEN), sqlite_where=text(STILL_OPEN)),
        Index("ix_esg_incident_time", "organization_id", "first_at"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    facility_id = _text(36)
    subject = _text(12)
    subject_id = _text(36)
    origin = _text(10)
    rule = _text(40)
    rules_version = _text(40)
    severity = _text(6)
    state = Column(String(14), nullable=False, default="DETECTED")
    first_at = Column(DateTime(timezone=True), nullable=False)  # of the readings
    last_at = Column(DateTime(timezone=True), nullable=False)
    findings = Column(Integer, nullable=False)
    details = Column(JSON, nullable=False)
    detected_at = _when()
    acknowledged_by = _text(255, null=True)
    acknowledged_at = _when(null=True)
    assigned_to = _text(255, null=True)
    closed_by = _text(255, null=True)
    closed_at = _when(null=True)
    outcome = _text(20, null=True)
    close_reason = Column(Text)


def rule_ddl(dialect: str):
    """The two rules of this module that no key can express. Used by migration 0024 and by create_all."""
    foreign = ("NEW.meter_point_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM esg_meter_point p WHERE p.id = NEW.meter_point_id "
               "AND p.organization_id = NEW.organization_id AND p.facility_id = NEW.facility_id AND p.origin = 'PHYSICAL')")
    no_entry, fixed_text = "only a physical meter point of the same facility can stand behind a ledger record", "what a device is cannot be changed"
    if dialect == "sqlite":
        changed = " OR ".join(f"NEW.{c} IS NOT OLD.{c}" for c in DEVICE_FIXED)
        return [f"CREATE TRIGGER trg_esg_activity_meter_{e.lower()} BEFORE {e} ON esg_activity_record WHEN {foreign} BEGIN SELECT RAISE(ABORT, '{no_entry}'); END"
                for e in ("INSERT", "UPDATE")] + [
            f"CREATE TRIGGER trg_esg_device_fixed BEFORE UPDATE ON esg_device WHEN {changed} OR OLD.state = 'REMOVED' BEGIN SELECT RAISE(ABORT, '{fixed_text}'); END"]
    changed = " OR ".join(f"NEW.{c} IS DISTINCT FROM OLD.{c}" for c in DEVICE_FIXED)

    def trigger(name, table, when, rule, message):
        return [f"CREATE FUNCTION {name}() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF {rule} THEN RAISE EXCEPTION '{message}' "
                "USING ERRCODE = 'restrict_violation'; END IF; RETURN NEW; END $$",
                f"CREATE TRIGGER trg_{name} BEFORE {when} ON {table} FOR EACH ROW EXECUTE FUNCTION {name}()"]
    return trigger("esg_activity_meter", "esg_activity_record", "INSERT OR UPDATE", foreign, no_entry) + trigger(
        "esg_device_fixed", "esg_device", "UPDATE", f"{changed} OR OLD.state = 'REMOVED'", fixed_text)


for _model in (MeterPoint, MeterSetting, MeterEvent, Calibration, ReadingBatch, Reading):
    event.listen(_model.__table__, "after_create", _protect)


@event.listens_for(EsgBase.metadata, "after_create")
def _install_rules(_target, connection, tables=None, **_):
    if tables and {Device.__table__, ActivityRecord.__table__, MeterPoint.__table__} <= set(tables):
        for sql in rule_ddl(connection.dialect.name):
            connection.exec_driver_sql(sql)

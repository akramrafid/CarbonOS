"""
Carbon projects and units recorded from a registry (migration 0027). The greenhouse-gas ledger reads none of these tables.

CarbonOS is no registry. No table has a status "issued", and nothing here creates a serial number: a person types what stands on the
registry's document, and a second person confirms it. The rules that must not depend on the service are triggers:

* An example workspace holds simulated units only, a real one recorded units only. The number of a simulated unit starts with SIM-.
* The same number cannot be recorded twice, and one unit cannot be used twice. Ranges are compared, not text.
* Nobody decides about an own entry.
* The opinion of an outside reviewer comes from another organization, about the file that was given to it.
"""
from sqlalchemy import DDL, JSON, BigInteger, CheckConstraint, Column, Date, DateTime, ForeignKeyConstraint, Index, Integer, String, Text, UniqueConstraint, event, text

from .climate_tables import DATA_ORIGINS
from .compliance_tables import _own, _protect, _when
from .database import EsgBase
from .ledger_models import _id, _in, _org_fk

CATEGORIES = ("AFFORESTATION", "MANGROVE", "AGRICULTURE", "BIOCHAR", "RENEWABLE_ENERGY", "ENERGY_EFFICIENCY", "METHANE", "OTHER")
KINDS = ("PROJECT", "PERIOD", "METHOD", "BASELINE", "ADDITIONALITY", "RISK", "EVIDENCE", "REPORT", "ACTION", "ANSWER", "STATEMENT", "REFERENCE", "SCENARIO", "PRICE", "DOSSIER")
STAGES = ("DRAFT", "IN_PREPARATION", "UNDER_INTERNAL_REVIEW", "INTERNALLY_REVIEWED", "WITH_OUTSIDE_REVIEWER", "MONITORING", "SUSPENDED", "WITHDRAWN", "CLOSED")
SUBJECTS = ("PROJECT", "RECORD", "LOT", "ENTRY")
CODES = tuple(f"TO_{s}" for s in STAGES) + ("ACCEPTED", "RETURNED", "VOID_PROPOSED", "VOIDED", "ASSIGNED", "INTEREST_DECLARED", "COMMENT")
ENTRY_KINDS = ("RETIRED", "CANCELLED", "TRANSFERRED", "REVERSED")
GRANT_STATES = ("INVITED", "ACTIVE", "DECLINED", "ENDED")
CONCLUSIONS = ("FINDINGS_OPEN", "COMMENTS_ONLY", "NO_FURTHER_COMMENTS")
APPEND_ONLY = ("esg_carbon_project", "esg_carbon_record", "esg_carbon_event", "esg_carbon_lot", "esg_carbon_entry", "esg_carbon_opinion")
_SIMULATED = "FICTIONAL_DEMONSTRATION"


def _project():
    return Column(String(36), nullable=False)


class CarbonProject(EsgBase):
    """What never changes about a project. Everything else is a record with versions."""
    __tablename__ = "esg_carbon_project"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_carbon_project_org_id"),
        UniqueConstraint("organization_id", "client_key", name="uq_esg_carbon_project_client_key"),
        _own("esg_carbon_project", "facility_id", "esg_facility", "facility"),
        CheckConstraint(_in("category", CATEGORIES), name="ck_esg_carbon_project_category"),
        CheckConstraint(_in("data_origin", DATA_ORIGINS), name="ck_esg_carbon_project_origin"),
        Index("ix_esg_carbon_project_facility", "organization_id", "facility_id"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    facility_id = Column(String(36))
    category = Column(String(20), nullable=False)
    data_origin = Column(String(30), nullable=False)
    client_key = Column(String(64))
    created_by = Column(String(255), nullable=False)
    created_at = _when()


class CarbonRecord(EsgBase):
    """One version of one record. A change is a new version; the earlier one stays readable as it was."""
    __tablename__ = "esg_carbon_record"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_carbon_record_org_id"),
        UniqueConstraint("organization_id", "kind", "record_key", "version", name="uq_esg_carbon_record_version"),
        UniqueConstraint("organization_id", "client_key", name="uq_esg_carbon_record_client_key"),
        _own("esg_carbon_record", "project_id", "esg_carbon_project", "project"),
        CheckConstraint(_in("kind", KINDS), name="ck_esg_carbon_record_kind"),
        CheckConstraint(_in("data_origin", DATA_ORIGINS), name="ck_esg_carbon_record_origin"),
        CheckConstraint("version >= 1", name="ck_esg_carbon_record_version"),
        CheckConstraint("project_id IS NOT NULL OR kind = 'PRICE'", name="ck_esg_carbon_record_project"),
        Index("ix_esg_carbon_record_project", "organization_id", "project_id", "kind"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    project_id = Column(String(36))
    kind = Column(String(14), nullable=False)
    record_key = Column(String(120), nullable=False)  # the same for all versions
    version = Column(Integer, nullable=False)
    title = Column(String(200), nullable=False)
    data_origin = Column(String(30), nullable=False)
    content = Column(JSON, nullable=False)
    content_sha256 = Column(String(64), nullable=False)
    client_key = Column(String(64))
    created_by = Column(String(255), nullable=False)
    created_at = _when()


class CarbonEvent(EsgBase):
    """A step of a project, a decision, a comment. The number `seq` makes two steps at the same moment impossible."""
    __tablename__ = "esg_carbon_event"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_carbon_event_org_id"),
        UniqueConstraint("organization_id", "project_id", "seq", name="uq_esg_carbon_event_seq"),
        _own("esg_carbon_event", "project_id", "esg_carbon_project", "project"),
        _own("esg_carbon_event", "evidence_id", "esg_evidence_document", "evidence"),
        CheckConstraint(_in("subject", SUBJECTS), name="ck_esg_carbon_event_subject"),
        CheckConstraint(_in("code", CODES), name="ck_esg_carbon_event_code"),
        Index("uq_esg_carbon_event_decision", "organization_id", "subject_id", unique=True, postgresql_where=text("code IN ('ACCEPTED','RETURNED')"), sqlite_where=text("code IN ('ACCEPTED','RETURNED')")),
        Index("uq_esg_carbon_event_void", "organization_id", "subject_id", "code", unique=True, postgresql_where=text("code IN ('VOID_PROPOSED','VOIDED')"), sqlite_where=text("code IN ('VOID_PROPOSED','VOIDED')")),
        Index("ix_esg_carbon_event_subject", "organization_id", "subject_id"),
        Index("ix_esg_carbon_event_evidence", "organization_id", "evidence_id"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    project_id = Column(String(36))
    seq = Column(Integer)
    subject = Column(String(8), nullable=False)
    subject_id = Column(String(36), nullable=False)
    code = Column(String(26), nullable=False)
    content = Column(JSON, nullable=False)
    evidence_id = Column(String(36))
    actor = Column(String(255), nullable=False)
    created_at = _when()


class CarbonLot(EsgBase):
    """A block of units as it stands on the document of a registry, or simulated units of an example."""
    __tablename__ = "esg_carbon_lot"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_carbon_lot_org_id"),
        UniqueConstraint("organization_id", "client_key", name="uq_esg_carbon_lot_client_key"),
        _own("esg_carbon_lot", "project_id", "esg_carbon_project", "project"),
        _own("esg_carbon_lot", "evidence_id", "esg_evidence_document", "evidence"),
        CheckConstraint(_in("data_origin", DATA_ORIGINS), name="ck_esg_carbon_lot_origin"),
        CheckConstraint(f"(data_origin = '{_SIMULATED}') = (substr(prefix, 1, 4) = 'SIM-')", name="ck_esg_carbon_lot_marked"),
        CheckConstraint(f"data_origin = '{_SIMULATED}' OR evidence_id IS NOT NULL", name="ck_esg_carbon_lot_proof"),
        CheckConstraint("first_no >= 0 AND last_no >= first_no AND last_no < 1000000000000000 AND quantity = last_no - first_no + 1", name="ck_esg_carbon_lot_range"),
        CheckConstraint("vintage_end >= vintage_start", name="ck_esg_carbon_lot_vintage"),
        CheckConstraint("unit = 'tCO2e'", name="ck_esg_carbon_lot_unit"),
        Index("ix_esg_carbon_lot_series", "organization_id", "series"),
        Index("ix_esg_carbon_lot_project", "organization_id", "project_id"),
        Index("ix_esg_carbon_lot_evidence", "organization_id", "evidence_id"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    project_id = _project()
    data_origin = Column(String(30), nullable=False)
    programme = Column(String(80), nullable=False)
    registry_reference = Column(String(120), nullable=False)
    issuance_reference = Column(String(120), nullable=False)
    prefix = Column(String(80), nullable=False)
    suffix = Column(String(120), nullable=False)
    series = Column(String(300), nullable=False)  # carbon_integrity.series: programme, prefix and suffix in one spelling
    first_no = Column(BigInteger, nullable=False)
    last_no = Column(BigInteger, nullable=False)
    quantity = Column(BigInteger, nullable=False)
    unit = Column(String(10), nullable=False, default="tCO2e")
    vintage_start = Column(Date, nullable=False)
    vintage_end = Column(Date, nullable=False)
    holder = Column(String(200), nullable=False)
    evidence_id = Column(String(36))
    client_key = Column(String(64), nullable=False)
    created_by = Column(String(255), nullable=False)
    created_at = _when()


class CarbonEntry(EsgBase):
    """What the registry did with part of a block. RETIRED, CANCELLED and TRANSFERRED take units away for good. REVERSED marks a loss of the
    stored carbon behind them."""
    __tablename__ = "esg_carbon_entry"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_carbon_entry_org_id"),
        UniqueConstraint("organization_id", "client_key", name="uq_esg_carbon_entry_client_key"),
        _own("esg_carbon_entry", "project_id", "esg_carbon_project", "project"),
        _own("esg_carbon_entry", "lot_id", "esg_carbon_lot", "lot"),
        _own("esg_carbon_entry", "evidence_id", "esg_evidence_document", "evidence"),
        CheckConstraint(_in("kind", ENTRY_KINDS), name="ck_esg_carbon_entry_kind"),
        CheckConstraint("first_no >= 0 AND last_no >= first_no", name="ck_esg_carbon_entry_range"),
        CheckConstraint("kind <> 'TRANSFERRED' OR counterpart IS NOT NULL", name="ck_esg_carbon_entry_counterpart"),
        Index("ix_esg_carbon_entry_lot", "organization_id", "lot_id"),
        Index("ix_esg_carbon_entry_project", "organization_id", "project_id"),
        Index("ix_esg_carbon_entry_evidence", "organization_id", "evidence_id"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    project_id = _project()
    lot_id = Column(String(36), nullable=False)
    kind = Column(String(12), nullable=False)
    first_no = Column(BigInteger, nullable=False)
    last_no = Column(BigInteger, nullable=False)
    effective_on = Column(Date, nullable=False)
    counterpart = Column(String(200))  # the new holder, or for whom the units were retired
    reason = Column(Text, nullable=False)
    registry_reference = Column(String(120), nullable=False)
    evidence_id = Column(String(36))
    client_key = Column(String(64), nullable=False)
    created_by = Column(String(255), nullable=False)
    created_at = _when()


class CarbonGrant(EsgBase):
    """An invitation to a reviewer outside the organization: one frozen file, for a limited time."""
    __tablename__ = "esg_carbon_grant"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_carbon_grant_org_id"),
        UniqueConstraint("token_sha256", name="uq_esg_carbon_grant_token"),
        _own("esg_carbon_grant", "project_id", "esg_carbon_project", "project"),
        _own("esg_carbon_grant", "dossier_id", "esg_carbon_record", "dossier"),
        CheckConstraint(_in("status", GRANT_STATES), name="ck_esg_carbon_grant_status"),
        CheckConstraint("status <> 'ACTIVE' OR (reviewer_organization_id IS NOT NULL AND accepted_by IS NOT NULL)", name="ck_esg_carbon_grant_accepted"),
        CheckConstraint("reviewer_organization_id IS NULL OR reviewer_organization_id <> organization_id", name="ck_esg_carbon_grant_outside"),
        Index("ix_esg_carbon_grant_project", "organization_id", "project_id"),
        Index("ix_esg_carbon_grant_dossier", "organization_id", "dossier_id"),
        Index("ix_esg_carbon_grant_reviewer", "reviewer_organization_id"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    project_id = _project()
    dossier_id = Column(String(36), nullable=False)
    dossier_sha256 = Column(String(64), nullable=False)
    owner_name = Column(String(200), nullable=False)
    title = Column(String(200), nullable=False)
    reviewer_name = Column(String(200), nullable=False)
    reviewer_email = Column(String(320), nullable=False)
    reviewer_organization_id = Column(String(36))  # no foreign key across organizations
    data_origin = Column(String(30), nullable=False)
    status = Column(String(10), nullable=False, default="INVITED")
    token_sha256 = Column(String(64), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    invited_by = Column(String(255), nullable=False)
    invited_at = _when()
    accepted_by = Column(String(255))
    accepted_at = _when(True)
    ended_by = Column(String(255))
    ended_at = _when(True)


class CarbonOpinion(EsgBase):
    """What the outside reviewer wrote. The row belongs to the reviewer's organization (organization_id); the owner of the project reads it."""
    __tablename__ = "esg_carbon_opinion"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_carbon_opinion_org_id"),
        UniqueConstraint("organization_id", "grant_id", "version", name="uq_esg_carbon_opinion_version"),
        CheckConstraint(_in("conclusion", CONCLUSIONS), name="ck_esg_carbon_opinion_conclusion"),
        CheckConstraint("organization_id <> owner_organization_id", name="ck_esg_carbon_opinion_outside"),
        Index("ix_esg_carbon_opinion_owner", "owner_organization_id", "grant_id"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    owner_organization_id = Column(String(36), nullable=False)
    project_id = _project()  # of the owner; it keeps the opinion inside the facility border there
    grant_id = Column(String(36), nullable=False)
    dossier_id = Column(String(36), nullable=False)
    dossier_sha256 = Column(String(64), nullable=False)
    version = Column(Integer, nullable=False)
    conclusion = Column(String(20), nullable=False)
    content = Column(JSON, nullable=False)  # {comment, findings, interest}
    content_sha256 = Column(String(64), nullable=False)
    reviewer_name = Column(String(200), nullable=False)
    created_by = Column(String(255), nullable=False)
    created_at = _when()


# --- rules inside the database ----------------------------------------------------------------------------------------

def _gone(row):  # an entry or block that was returned or taken back does not count
    return f"EXISTS (SELECT 1 FROM esg_carbon_event v WHERE v.organization_id = {row}.organization_id AND v.subject_id = {row}.id AND v.code IN ('RETURNED','VOIDED'))"


_MADE_BY = " UNION ALL ".join(f"SELECT t.created_by FROM {t} t WHERE t.organization_id = NEW.organization_id AND t.id = NEW.subject_id AND NEW.subject = '{s}'"
                              for s, t in (("PROJECT", "esg_carbon_project"), ("RECORD", "esg_carbon_record"), ("LOT", "esg_carbon_lot"), ("ENTRY", "esg_carbon_entry")))
_ORIGIN = f"NEW.data_origin <> coalesce((SELECT CASE WHEN o.is_demo THEN '{_SIMULATED}' ELSE 'APPROVED_RECORDS' END FROM esg_organization o WHERE o.id = NEW.organization_id), '')"  # an organization nobody can see refuses too
_CLASH = f"""EXISTS (SELECT 1 FROM esg_carbon_entry x WHERE x.organization_id = NEW.organization_id AND x.lot_id = NEW.lot_id
  AND (x.kind = 'REVERSED') = (NEW.kind = 'REVERSED') AND x.first_no <= NEW.last_no AND x.last_no >= NEW.first_no AND NOT {_gone('x')})"""
RULES = {  # table: [(message, condition that refuses the new row)]
    "esg_carbon_project": [("the origin of a carbon project follows its organization", _ORIGIN)],
    "esg_carbon_record": [("the origin of a carbon record follows its organization", _ORIGIN)],
    "esg_carbon_lot": [
        ("the origin of units follows their organization", _ORIGIN),
        ("these serial numbers are recorded already", f"""EXISTS (SELECT 1 FROM esg_carbon_lot x WHERE x.organization_id = NEW.organization_id AND x.series = NEW.series
  AND x.first_no <= NEW.last_no AND x.last_no >= NEW.first_no AND NOT {_gone('x')})""")],
    "esg_carbon_entry": [
        ("the units are not in a confirmed block", f"""NOT EXISTS (SELECT 1 FROM esg_carbon_lot x JOIN esg_carbon_event a ON a.organization_id = x.organization_id AND a.subject_id = x.id AND a.code = 'ACCEPTED'
  WHERE x.organization_id = NEW.organization_id AND x.id = NEW.lot_id AND x.project_id = NEW.project_id AND x.first_no <= NEW.first_no AND x.last_no >= NEW.last_no AND NOT {_gone('x')}
  AND (x.data_origin = '{_SIMULATED}' OR NEW.evidence_id IS NOT NULL))"""),
        ("these units were used already", _CLASH)],
    "esg_carbon_event": [
        ("the subject of a decision does not exist", f"NEW.code IN ('ACCEPTED','RETURNED','VOID_PROPOSED','VOIDED') AND NOT EXISTS ({_MADE_BY})"),
        ("nobody decides about an own entry", f"NEW.code IN ('ACCEPTED','RETURNED','TO_INTERNALLY_REVIEWED') AND NEW.actor IN ({_MADE_BY})"),
        ("taking back needs two people", """NEW.code = 'VOIDED' AND NOT EXISTS (SELECT 1 FROM esg_carbon_event p WHERE p.organization_id = NEW.organization_id
  AND p.subject_id = NEW.subject_id AND p.code = 'VOID_PROPOSED' AND p.actor <> NEW.actor)"""),
        ("a block with used units is not taken back", f"""NEW.code = 'VOIDED' AND NEW.subject = 'LOT' AND EXISTS (SELECT 1 FROM esg_carbon_entry x
  WHERE x.organization_id = NEW.organization_id AND x.lot_id = NEW.subject_id AND NOT {_gone('x')})""")],
    "esg_carbon_opinion": [
        ("an opinion needs an open invitation from another organization", """NOT EXISTS (SELECT 1 FROM esg_carbon_grant g WHERE g.id = NEW.grant_id AND g.status = 'ACTIVE' AND g.reviewer_organization_id = NEW.organization_id
  AND g.organization_id = NEW.owner_organization_id AND g.project_id = NEW.project_id AND g.dossier_id = NEW.dossier_id AND g.dossier_sha256 = NEW.dossier_sha256)"""),
        ("a member of the owner gives no outside opinion", "EXISTS (SELECT 1 FROM esg_membership m WHERE m.organization_id = NEW.owner_organization_id AND m.user_sub = NEW.created_by)")],
}
_LOCK = {"esg_carbon_lot": "NEW.organization_id || NEW.series", "esg_carbon_entry": "NEW.organization_id || NEW.lot_id",  # one after another, so that each sees the one before
         "esg_carbon_event": "NEW.organization_id || NEW.subject_id"}


def rule_ddl(dialect: str, table: str) -> list:
    """The triggers that check a new row. Used by migration 0027 and by create_all in tests."""
    rules = RULES.get(table, [])
    if not rules:
        return []
    if dialect == "sqlite":
        return [f"CREATE TRIGGER trg_{table}_rule_{n} BEFORE INSERT ON {table} WHEN {condition} BEGIN SELECT RAISE(ABORT, '{message}'); END" for n, (message, condition) in enumerate(rules)]
    lock = f"  PERFORM pg_advisory_xact_lock(hashtextextended({_LOCK[table]}, 27));\n" if table in _LOCK else ""
    checks = "".join(f"  IF {condition} THEN RAISE EXCEPTION '{message}' USING ERRCODE = 'restrict_violation'; END IF;\n" for message, condition in rules)
    return [f"CREATE OR REPLACE FUNCTION {table}_rules() RETURNS trigger LANGUAGE plpgsql AS $$\nBEGIN\n{lock}{checks}  RETURN NEW;\nEND $$",
            f"CREATE TRIGGER trg_{table}_rules BEFORE INSERT ON {table} FOR EACH ROW EXECUTE FUNCTION {table}_rules()"]


def _install(table, connection, **_):
    for sql in rule_ddl(connection.dialect.name, table.name):
        connection.execute(DDL(sql.replace("%", "%%")))


MODELS = (CarbonProject, CarbonRecord, CarbonEvent, CarbonLot, CarbonEntry, CarbonGrant, CarbonOpinion)
for _model in MODELS:
    if _model.__tablename__ in APPEND_ONLY:
        event.listen(_model.__table__, "after_create", _protect)
    event.listen(_model.__table__, "after_create", _install)

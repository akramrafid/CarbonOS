"""
Tables of compliance work and of the supplier network (migration 0021). The ledger reads none of them.

A buyer and a supplier are two organizations. Every row belongs to one of them; the other sees a row only through the narrow
policies in tenancy.py, and only while the relationship is active. Everything except the relationship itself and a document
grant is append-only by trigger.
"""
from sqlalchemy import (JSON, Boolean, CheckConstraint, Column, Date, DateTime, ForeignKey, ForeignKeyConstraint, Index, Integer, String, Text,
                        UniqueConstraint, event, text, DDL)

from .audit_chain import append_only_ddl
from .climate_tables import DATA_ORIGINS
from .database import EsgBase
from .ledger_models import _id, _in, _now, _org_fk

RECORD_KINDS = ("PROFILE", "ANSWER", "SOURCE", "CBAM", "FOOTPRINT", "PACKAGE", "SUPPLIER_DRAFT")
REVIEW_DECISIONS = ("REVIEWED", "RETURNED", "METHODOLOGY_REVIEWED", "APPROVED", "ACTIVE", "SUPERSEDED", "WITHDRAWN")
LINK_STATUSES = ("INVITED", "ACTIVE", "DECLINED", "REVOKED")
LINK_LEVELS = ("NOT_CHECKED", "IDENTITY_CHECKED", "EVIDENCE_CHECKED")
SUPPLIER_DECISIONS = ("ACCEPTED", "MORE_EVIDENCE", "INCOMPLETE", "REJECTED")
APPEND_ONLY = ("esg_compliance_record", "esg_compliance_review", "esg_supplier_request", "esg_supplier_submission", "esg_supplier_decision", "esg_supplier_proposal")


def _when(null=False):
    return Column(DateTime(timezone=True), default=None if null else _now, nullable=null)


def _own(name, column, table, short):
    return ForeignKeyConstraint(["organization_id", column], [f"{table}.organization_id", f"{table}.id"], name=f"fk_{name}_{short}")


class ComplianceRecord(EsgBase):
    """One version of something a person stated or prepared. A change is a new version; the earlier one stays."""
    __tablename__ = "esg_compliance_record"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_compliance_record_org_id"),
        UniqueConstraint("organization_id", "kind", "record_key", "version", name="uq_esg_compliance_record_version"),
        _own("esg_compliance_record", "period_id", "esg_reporting_period", "period"),
        CheckConstraint(_in("kind", RECORD_KINDS), name="ck_esg_compliance_record_kind"),
        CheckConstraint(_in("data_origin", DATA_ORIGINS), name="ck_esg_compliance_record_origin"),
        CheckConstraint("version >= 1", name="ck_esg_compliance_record_version"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    kind = Column(String(16), nullable=False)
    record_key = Column(String(120), nullable=False)  # the same for all versions
    version = Column(Integer, nullable=False)
    title = Column(String(200), nullable=False)
    period_id = Column(String(36))
    data_origin = Column(String(30), nullable=False)
    content = Column(JSON, nullable=False)
    content_sha256 = Column(String(64), nullable=False)
    created_by = Column(String(255), nullable=False)
    created_at = _when()


class ComplianceReview(EsgBase):
    """A second person looked at one version. It is an internal check, not assurance and not a legal opinion."""
    __tablename__ = "esg_compliance_review"
    __table_args__ = (
        UniqueConstraint("organization_id", "record_id", "decision", name="uq_esg_compliance_review_decision"),
        _own("esg_compliance_review", "record_id", "esg_compliance_record", "record"),
        CheckConstraint(_in("decision", REVIEW_DECISIONS), name="ck_esg_compliance_review_decision"),
        CheckConstraint("reviewed_by <> prepared_by", name="ck_esg_compliance_review_two_people"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    record_id = Column(String(36), nullable=False)
    decision = Column(String(20), nullable=False)
    comment = Column(Text, nullable=False)
    prepared_by = Column(String(255), nullable=False)
    reviewed_by = Column(String(255), nullable=False)
    reviewed_at = _when()


class SupplierLink(EsgBase):
    """The relationship between a buyer (organization_id) and a supplier. The supplier side is empty until it accepts."""
    __tablename__ = "esg_supplier_link"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_supplier_link_org_id"),
        UniqueConstraint("token_sha256", name="uq_esg_supplier_link_token"),
        CheckConstraint(_in("status", LINK_STATUSES), name="ck_esg_supplier_link_status"),
        CheckConstraint(_in("verification", LINK_LEVELS), name="ck_esg_supplier_link_verification"),
        CheckConstraint("status <> 'ACTIVE' OR (supplier_organization_id IS NOT NULL AND accepted_by IS NOT NULL)", name="ck_esg_supplier_link_accepted"),
        CheckConstraint("supplier_organization_id IS NULL OR supplier_organization_id <> organization_id", name="ck_esg_supplier_link_two"),
        Index("uq_esg_supplier_link_pair", "organization_id", "supplier_organization_id", unique=True,
              postgresql_where=text("status = 'ACTIVE'"), sqlite_where=text("status = 'ACTIVE'")),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    supplier_organization_id = Column(String(36), index=True)  # no foreign key across organizations, here and below
    buyer_name = Column(String(200), nullable=False)  # what the supplier sees of the buyer
    supplier_name = Column(String(200), nullable=False)
    supplier_email = Column(String(320), nullable=False)
    status = Column(String(10), nullable=False, default="INVITED")
    verification = Column(String(20), nullable=False, default="NOT_CHECKED")
    verification_note = Column(Text)
    verified_by = Column(String(255))
    token_sha256 = Column(String(64), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    consent_version = Column(String(20))
    invited_by = Column(String(255), nullable=False)
    invited_at = _when()
    accepted_by = Column(String(255))
    accepted_at = _when(True)
    ended_by = Column(String(255))
    ended_at = _when(True)
    ended_reason = Column(Text)


class SupplierRequest(EsgBase):
    """What the buyer asks for. A changed request is a new one."""
    __tablename__ = "esg_supplier_request"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_supplier_request_org_id"),
        _own("esg_supplier_request", "link_id", "esg_supplier_link", "link"),
        _own("esg_supplier_request", "period_id", "esg_reporting_period", "period"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    link_id = Column(String(36), nullable=False, index=True)
    period_id = Column(String(36), nullable=False)
    title = Column(String(200), nullable=False)
    due_date = Column(Date)
    content = Column(JSON, nullable=False)  # {period_start, period_end, boundary, message, items}
    data_origin = Column(String(30), nullable=False)
    created_by = Column(String(255), nullable=False)
    created_at = _when()


class SupplierSubmission(EsgBase):
    """One version of the supplier's answer. It belongs to the supplier (organization_id)."""
    __tablename__ = "esg_supplier_submission"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_supplier_submission_org_id"),
        UniqueConstraint("organization_id", "request_id", "version", name="uq_esg_supplier_submission_version"),
        UniqueConstraint("organization_id", "request_id", "idempotency_key", name="uq_esg_supplier_submission_key"),
        CheckConstraint("version >= 1", name="ck_esg_supplier_submission_version"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    buyer_organization_id = Column(String(36), nullable=False, index=True)
    link_id = Column(String(36), nullable=False)
    request_id = Column(String(36), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    idempotency_key = Column(String(64), nullable=False)
    confidential = Column(Boolean, nullable=False, default=False)
    content = Column(JSON, nullable=False)  # {lines, note}
    content_sha256 = Column(String(64), nullable=False)
    data_origin = Column(String(30), nullable=False)
    created_by = Column(String(255), nullable=False)
    created_at = _when()


class SupplierDecision(EsgBase):
    """The buyer's decision about one version, with a copy of what was accepted. One decision for each version."""
    __tablename__ = "esg_supplier_decision"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_supplier_decision_org_id"),
        UniqueConstraint("organization_id", "submission_id", name="uq_esg_supplier_decision_submission"),
        _own("esg_supplier_decision", "request_id", "esg_supplier_request", "request"),
        CheckConstraint(_in("decision", SUPPLIER_DECISIONS), name="ck_esg_supplier_decision_decision"),
        CheckConstraint("decided_by <> requested_by", name="ck_esg_supplier_decision_two_people"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    link_id = Column(String(36), nullable=False)
    request_id = Column(String(36), nullable=False, index=True)
    submission_id = Column(String(36), nullable=False)  # the supplier's row; no foreign key, the decision outlives the relationship
    submission_version = Column(Integer, nullable=False)
    submission_sha256 = Column(String(64), nullable=False)
    decision = Column(String(16), nullable=False)
    comment = Column(Text, nullable=False)
    findings = Column(JSON, nullable=False)
    accepted = Column(JSON)  # the accepted lines; nothing for any other decision
    confidential = Column(Boolean, nullable=False, default=False)
    requested_by = Column(String(255), nullable=False)
    decided_by = Column(String(255), nullable=False)
    decided_at = _when()


class SupplierShare(EsgBase):
    """The supplier's permission for one buyer to read one document. It belongs to the supplier and can be taken back."""
    __tablename__ = "esg_supplier_share"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_supplier_share_org_id"),
        _own("esg_supplier_share", "document_id", "esg_evidence_document", "document"),
        Index("uq_esg_supplier_share_open", "organization_id", "link_id", "document_id", unique=True,
              postgresql_where=text("revoked_at IS NULL"), sqlite_where=text("revoked_at IS NULL")),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    buyer_organization_id = Column(String(36), nullable=False, index=True)
    link_id = Column(String(36), nullable=False)
    document_id = Column(String(36), nullable=False)
    filename = Column(String(255), nullable=False)
    document_type = Column(String(30), nullable=False)
    media_type = Column(String(40))
    size_bytes = Column(Integer)
    sha256 = Column(String(64), nullable=False)
    scan_status = Column(String(12), nullable=False)
    period_start = Column(Date)
    period_end = Column(Date)
    confidential = Column(Boolean, nullable=False, default=False)
    granted_by = Column(String(255), nullable=False)
    granted_at = _when()
    revoked_by = Column(String(255))
    revoked_at = _when(True)


class SupplierProposal(EsgBase):
    """An accepted line that became a Scope 3 draft. The draft then goes through submission and review like any other."""
    __tablename__ = "esg_supplier_proposal"
    __table_args__ = (
        UniqueConstraint("organization_id", "decision_id", "line_no", name="uq_esg_supplier_proposal_line"),
        _own("esg_supplier_proposal", "decision_id", "esg_supplier_decision", "decision"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    decision_id = Column(String(36), nullable=False)
    line_no = Column(Integer, nullable=False)
    scope3_record_id = Column(String(36), ForeignKey("esg_scope3_record.id"), nullable=False)
    created_by = Column(String(255), nullable=False)
    created_at = _when()


def _protect(table, connection, **_):
    """Databases built with create_all (tests) get the same triggers as migrated ones."""
    for sql in append_only_ddl(connection.dialect.name, table.name):
        connection.execute(DDL(sql.replace("%", "%%")))


for _model in (ComplianceRecord, ComplianceReview, SupplierRequest, SupplierSubmission, SupplierDecision, SupplierProposal):
    event.listen(_model.__table__, "after_create", _protect)

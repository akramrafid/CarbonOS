"""
Phase P2.0 — Shared Universal dMRV Spine Models.
Provides the unified Project -> Methodology Profile -> Monitoring Period ->
Immutable Evidence Vault -> QA Finding -> Read-Only VVB Access Grant backbone
shared across ARR (VM0047), Mangrove (VM0033), Biochar (VM0044/Puro), and
Grouped Factory Solar (AMS-I.D/ACM0002).
"""
import datetime
import uuid
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from .database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class DmrvMethodologyProfile(Base):
    __tablename__ = "dmrv_methodology_profile"

    id = Column(String(36), primary_key=True, default=_uuid)
    methodology_code = Column(String(64), nullable=False, unique=True, index=True)
    project_type = Column(String(32), nullable=False, index=True)  # ARR | MANGROVE | BIOCHAR | GROUPED_SOLAR
    version = Column(String(32), nullable=False)
    standard_body = Column(String(64), nullable=False)  # Verra | Puro.earth | UNFCCC
    title = Column(String(255), nullable=False)
    parameters_json = Column(Text, nullable=False)  # pools, equations, QA gates, required artifacts
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)


class DmrvProject(Base):
    __tablename__ = "dmrv_project"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    created_by = Column(String(128), nullable=False)
    project_code = Column(String(64), nullable=False)
    project_name = Column(String(255), nullable=False)
    project_type = Column(String(32), nullable=False, index=True)  # ARR | MANGROVE | BIOCHAR | GROUPED_SOLAR
    methodology_code = Column(String(64), nullable=False, index=True)
    methodology_profile_id = Column(String(36), ForeignKey("dmrv_methodology_profile.id"), nullable=True)
    registry_target = Column(String(64), nullable=False, default="Verra VCS")
    country = Column(String(8), nullable=False, default="BD")
    division_district = Column(String(128), nullable=True)
    aoi_geojson = Column(Text, nullable=True)
    crediting_start_date = Column(Date, nullable=True)
    crediting_end_date = Column(Date, nullable=True)
    status = Column(String(32), nullable=False, default="DESIGN")  # DESIGN | ACTIVE | SUSPENDED | CLOSED
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("organization_id", "project_code", name="uq_dmrv_project_org_code"),
    )

    methodology_profile = relationship("DmrvMethodologyProfile")
    periods = relationship("DmrvMonitoringPeriod", back_populates="project", cascade="all, delete-orphan")
    evidence_artifacts = relationship("DmrvEvidenceArtifact", back_populates="project", cascade="all, delete-orphan")
    vvb_grants = relationship("DmrvVvbAccessGrant", back_populates="project", cascade="all, delete-orphan")


class DmrvMonitoringPeriod(Base):
    __tablename__ = "dmrv_monitoring_period"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("dmrv_project.id", ondelete="CASCADE"), nullable=False, index=True)
    period_index = Column(Integer, nullable=False)
    revision_number = Column(Integer, nullable=False, default=1)
    parent_period_id = Column(String(36), ForeignKey("dmrv_monitoring_period.id"), nullable=True)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    # DRAFT | SUBMITTED_QA | APPROVED_INTERNAL | VVB_IN_REVIEW | VERIFIED | RESTATED
    state = Column(String(32), nullable=False, default="DRAFT", index=True)
    prepared_by = Column(String(128), nullable=True)
    submitted_at = Column(DateTime, nullable=True)
    approved_by = Column(String(128), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    approval_note = Column(Text, nullable=True)
    restatement_reason = Column(Text, nullable=True)
    quantification_json = Column(Text, nullable=True)  # deterministic methodology output + source_refs
    locked_sha256 = Column(String(64), nullable=True)  # canonical hash computed on APPROVED_INTERNAL lock
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("project_id", "period_index", "revision_number", name="uq_dmrv_period_proj_idx_rev"),
    )

    project = relationship("DmrvProject", back_populates="periods")
    evidence_artifacts = relationship("DmrvEvidenceArtifact", back_populates="period")
    qa_findings = relationship("DmrvQaFinding", back_populates="period", cascade="all, delete-orphan")
    vvb_comments = relationship("DmrvVvbReviewComment", back_populates="period", cascade="all, delete-orphan")


class DmrvEvidenceArtifact(Base):
    """
    Append-only, SHA-256 content-addressed evidence record.
    Never updated or deleted once stored; any file tampering is caught via sha256 verification.
    """
    __tablename__ = "dmrv_evidence_artifact"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("dmrv_project.id", ondelete="CASCADE"), nullable=False, index=True)
    period_id = Column(String(36), ForeignKey("dmrv_monitoring_period.id", ondelete="SET NULL"), nullable=True, index=True)
    # PHOTO | GPS_TRACK | LAB_CERT | MOU_PDF | METER_CSV | DRONE_COG | LAND_RECORD | FIELD_SHEET
    artifact_type = Column(String(32), nullable=False, index=True)
    file_name = Column(String(255), nullable=False)
    content_type = Column(String(128), nullable=False, default="application/octet-stream")
    byte_size = Column(Integer, nullable=False, default=0)
    storage_uri = Column(Text, nullable=False)
    sha256 = Column(String(64), nullable=False, index=True)
    captured_at = Column(DateTime, nullable=True)
    gps_lat = Column(Float, nullable=True)
    gps_lng = Column(Float, nullable=True)
    device_id = Column(String(128), nullable=True)
    metadata_json = Column(Text, nullable=True)
    uploaded_by = Column(String(128), nullable=False)
    immutable = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)

    project = relationship("DmrvProject", back_populates="evidence_artifacts")
    period = relationship("DmrvMonitoringPeriod", back_populates="evidence_artifacts")


class DmrvQaFinding(Base):
    __tablename__ = "dmrv_qa_finding"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    period_id = Column(String(36), ForeignKey("dmrv_monitoring_period.id", ondelete="CASCADE"), nullable=False, index=True)
    rule_code = Column(String(64), nullable=False, index=True)
    severity = Column(String(16), nullable=False)  # BLOCKER | WARNING | INFO
    field_ref = Column(String(255), nullable=True)
    message = Column(Text, nullable=False)
    status = Column(String(16), nullable=False, default="OPEN")  # OPEN | RESOLVED | WAIVED
    raised_by = Column(String(128), nullable=False)
    resolver_sub = Column(String(128), nullable=True)
    resolution_note = Column(Text, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)

    period = relationship("DmrvMonitoringPeriod", back_populates="qa_findings")


class DmrvVvbAccessGrant(Base):
    """
    Time-boxed, strictly read-only token grant for third-party accredited VVBs.
    Stores ONLY the SHA-256 digest of the opaque access token (never plaintext).
    """
    __tablename__ = "dmrv_vvb_access_grant"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("dmrv_project.id", ondelete="CASCADE"), nullable=False, index=True)
    period_id = Column(String(36), ForeignKey("dmrv_monitoring_period.id", ondelete="SET NULL"), nullable=True)
    vvb_organization = Column(String(255), nullable=False)
    vvb_reviewer_email = Column(String(255), nullable=False)
    accreditation_ref = Column(String(128), nullable=True)
    token_sha256 = Column(String(64), nullable=False, unique=True, index=True)
    issued_by = Column(String(128), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    is_revoked = Column(Boolean, nullable=False, default=False)
    revoked_at = Column(DateTime, nullable=True)
    revoked_by = Column(String(128), nullable=True)
    access_count = Column(Integer, nullable=False, default=0)
    last_accessed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)

    project = relationship("DmrvProject", back_populates="vvb_grants")
    comments = relationship("DmrvVvbReviewComment", back_populates="grant")


class DmrvVvbReviewComment(Base):
    """
    Append-only audit observations logged by an authenticated VVB reviewer.
    VVBs can never edit project/period/evidence records; they only append findings/comments here.
    """
    __tablename__ = "dmrv_vvb_review_comment"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("dmrv_project.id", ondelete="CASCADE"), nullable=False, index=True)
    period_id = Column(String(36), ForeignKey("dmrv_monitoring_period.id", ondelete="CASCADE"), nullable=False, index=True)
    grant_id = Column(String(36), ForeignKey("dmrv_vvb_access_grant.id", ondelete="SET NULL"), nullable=True)
    vvb_organization = Column(String(255), nullable=False)
    reviewer_email = Column(String(255), nullable=False)
    comment_type = Column(String(32), nullable=False, default="CAR")  # CAR | CL | FAR | OBSERVATION
    finding_ref = Column(String(128), nullable=True)
    body = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)

    period = relationship("DmrvMonitoringPeriod", back_populates="vvb_comments")
    grant = relationship("DmrvVvbAccessGrant", back_populates="comments")

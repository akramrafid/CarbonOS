from sqlalchemy import Column, String, Float, Boolean, DateTime, Integer, Text, ForeignKey, ForeignKeyConstraint, JSON, UniqueConstraint, CheckConstraint, Index
from sqlalchemy.orm import relationship
from carbon_monitoring.database import Base
from .database import EsgBase
import datetime
import uuid

def generate_uuid():
    return str(uuid.uuid4())

ESG_ROLES = (
    "org_owner", "esg_admin", "data_contributor", "facility_manager",
    "auditor", "sustainability_controller", "external_reviewer",
    "executive_viewer", "supplier_collaborator", "facility_operator",
)
FACILITY_ROLES = ("facility_manager", "facility_operator")  # these people work at named facilities unless an administrator says "all"
EVERYWHERE_ROLES = ("org_owner", "esg_admin")               # and these always see everything: they decide who sees what
ALL, ASSIGNED = FACILITY_ACCESS = ("ALL", "ASSIGNED")


def usual_access(role: str) -> str:
    return ASSIGNED if role in FACILITY_ROLES else ALL


class ESGOrganization(EsgBase):
    """A tenant. Its id is the tenant_id stored on every tenant-owned ESG row."""
    __tablename__ = 'esg_organization'

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(200), nullable=False)
    # Demo workspaces may show sample data; production orgs never do.
    is_demo = Column(Boolean, nullable=False, default=False)
    created_by_sub = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    archived_at = Column(DateTime, nullable=True)


class ESGMembership(EsgBase):
    __tablename__ = 'esg_membership'
    __table_args__ = (
        UniqueConstraint('organization_id', 'user_sub', name='uq_esg_membership_org_user'),
        CheckConstraint("role IN ('" + "','".join(ESG_ROLES) + "')", name='ck_esg_membership_role'),
        CheckConstraint("facility_access IN ('ALL','ASSIGNED')", name='ck_esg_membership_access'),
        CheckConstraint("role NOT IN ('org_owner','esg_admin') OR facility_access = 'ALL'", name='ck_esg_membership_everywhere'),
        Index('ix_esg_membership_org_invited_by', 'organization_id', 'invited_by_sub'),
        Index('ix_esg_membership_org_canonical_email', 'organization_id', 'canonical_email'),
    )

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey('esg_organization.id', ondelete='CASCADE'), nullable=False, index=True)
    user_sub = Column(String(255), nullable=False, index=True)
    role = Column(String(40), nullable=False)
    # ALL, or ASSIGNED: only the facilities of esg_facility_assignment. A writer that says nothing gives no access.
    facility_access = Column(String(10), nullable=False, default=lambda c: usual_access(c.get_current_parameters()["role"]), server_default=ASSIGNED)
    invited_by_sub = Column(String(255), nullable=True)
    verified_email = Column(String(320), nullable=True)
    canonical_email = Column(String(320), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)


class FacilityAssignment(EsgBase):
    """One person may work at one facility. It ends when the row is removed; who gave and took it stands in the audit chain."""
    __tablename__ = 'esg_facility_assignment'
    __table_args__ = (
        UniqueConstraint('organization_id', 'user_sub', 'facility_id', name='uq_esg_facility_assignment'),
        ForeignKeyConstraint(['organization_id', 'user_sub'], ['esg_membership.organization_id', 'esg_membership.user_sub'], ondelete='CASCADE', name='fk_esg_facility_assignment_member'),
        ForeignKeyConstraint(['organization_id', 'facility_id'], ['esg_facility.organization_id', 'esg_facility.id'], name='fk_esg_facility_assignment_facility'),
        Index('ix_esg_facility_assignment_facility', 'organization_id', 'facility_id'),
    )
    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey('esg_organization.id', ondelete='CASCADE'), nullable=False, index=True)
    user_sub = Column(String(255), nullable=False)
    facility_id = Column(String(36), nullable=False)
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False)


class ESGDocument(Base):
    __tablename__ = 'esg_rag_document'

    id = Column(String(36), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(100), nullable=False, default="default_tenant", index=True)
    corpus = Column(String(50), nullable=False, index=True) # regulatory, emission_factors, tenant_docs
    filename = Column(String(255), nullable=False)
    file_type = Column(String(50), default="text")
    file_size = Column(Integer, default=0)
    checksum = Column(String(64), nullable=True) # SHA-256
    chunk_count = Column(Integer, default=0)
    meta_info = Column(JSON, nullable=True) # author, jurisdiction, year, etc.
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    chunks = relationship("ESGChunk", back_populates="document", cascade="all, delete-orphan")


class ESGChunk(Base):
    __tablename__ = 'esg_rag_chunk'

    id = Column(String(36), primary_key=True, default=generate_uuid)
    document_id = Column(String(36), ForeignKey('esg_rag_document.id', ondelete='CASCADE'), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    token_count = Column(Integer, default=0)
    page_number = Column(Integer, nullable=True)
    section_title = Column(String(255), nullable=True)
    vector_id = Column(String(100), nullable=True) # ChromaDB ID reference
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    document = relationship("ESGDocument", back_populates="chunks")


class ESGQueryLog(Base):
    __tablename__ = 'esg_rag_querylog'

    id = Column(String(36), primary_key=True, default=generate_uuid)
    tenant_id = Column(String(100), nullable=False, default="default_tenant", index=True)
    corpus = Column(String(50), nullable=False)
    query_text = Column(Text, nullable=False)
    answer_text = Column(Text, nullable=True)
    confidence = Column(Float, default=0.0)
    citations = Column(JSON, nullable=True)
    retrieved_chunk_ids = Column(JSON, nullable=True)
    latency_ms = Column(Float, default=0.0)
    llm_model = Column(String(50), default="gemini-2.5-flash")
    # Software never verifies an answer; only a recorded human/auditor review may set this.
    verified_by_audit = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class EmissionFactorRecord(Base):
    __tablename__ = 'esg_emission_factors'

    id = Column(String(36), primary_key=True, default=generate_uuid)
    category = Column(String(50), nullable=False) # scope1, scope2, scope3
    fuel_or_activity = Column(String(100), nullable=False, index=True)
    region = Column(String(100), default="Bangladesh")
    factor_value = Column(Float, nullable=False)
    unit = Column(String(50), nullable=False) # kg CO2e / Liter, kg CO2e / kWh, etc.
    source_citation = Column(String(255), nullable=False) # e.g. DoE Bangladesh Grid EF 2023, IPCC AR6
    year = Column(Integer, default=2024)
    confidence_rating = Column(String(20), default="Tier 2 - National")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    # Lifecycle (migration 0005). NULL = active. A withdrawn row is RETIRED with a reason, never deleted or
    # overwritten: see esg_rag/data_migrations/retire_withdrawn_grid_factor.py.
    status = Column(String(10))
    status_reason = Column(Text)
    status_changed_at = Column(DateTime)
    status_changed_by = Column(String(255))

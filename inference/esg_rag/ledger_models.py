"""
ESG accounting ledger tables (EsgBase, migrated by Alembic).

Tenant integrity is enforced in the database, not only in queries: child rows reference
(organization_id, id) of their parent through composite foreign keys, so a record can never
point at another organization's facility, period or calculation.
"""
import datetime
import uuid

from sqlalchemy import (
    JSON, Boolean, CheckConstraint, Column, Date, DateTime, ForeignKey, ForeignKeyConstraint,
    Index, Integer, Numeric, String, Text, UniqueConstraint, text,
)

from . import audit_chain
from .accounting import FACTOR_KINDS, INSTRUMENT_TYPES, VALUE_CHAIN_KINDS
from .base_year import BASES, KINDS as BASE_YEAR_CHANGE_KINDS
from .database import EsgBase
from .models import ESGOrganization  # noqa: F401  (FK target on the same metadata)


def _id():
    return str(uuid.uuid4())


def _now():
    return datetime.datetime.now(datetime.timezone.utc)


def _in(column, values):
    return f"{column} IN ('" + "','".join(values) + "')"


_JOINT = "joint_financial_share_pct IS NULL OR (joint_financial_share_pct > 0 AND joint_financial_share_pct < 100)"
QTY = Numeric(28, 10)
KG = Numeric(28, 6)

PERIOD_STATUSES = ("OPEN", "LOCKED")
ACTIVITY_STATUSES = ("DRAFT", "SUBMITTED", "APPROVED", "REJECTED", "SUPERSEDED")
SCOPE3_STATUSES = ACTIVITY_STATUSES + ("EXCLUDED",)  # left out by an independent reviewer, with a reason
FACTOR_STATUSES = ("DRAFT", "APPROVED", "RETIRED")  # certificates and instruments
FACTOR_LIFECYCLE = ("DRAFT", "APPROVED", "REJECTED", "SUPERSEDED", "RETIRED")
PROVENANCE_CLASSES = ("SYNTHETIC", "PUBLISHED", "DERIVED_FROM_PUBLISHED", "TEST")
FACTOR_METHODS = ("direct", "location", "market", "scope3")
DATA_QUALITY_GRADES = ("metered", "billed", "estimated", "default")
SOURCE_TYPES = ("manual", "document", "csv")
BOUNDARY_METHODS = ("operational_control", "financial_control", "equity_share")
EQUIPMENT_KINDS = ("generator", "refrigeration")
EQUIPMENT_EVENT_TYPES = ("install", "retire", "recharge")
RESTATEMENT_TRIGGERS = ("ERROR_CORRECTION", "STRUCTURAL_CHANGE", "METHODOLOGY_UPDATE", "AUDITOR_FINDING")
RESTATEMENT_STATUSES = ("PENDING", "APPROVED", "REJECTED")
BILL_DEFINITION_STATUSES = ("DRAFT", "APPROVED", "RETIRED")
BILL_STATUSES = ("UNKNOWN_PROFILE", "AMBIGUOUS_PROFILE", "EXTRACTED", "POSTED")
BILL_SOURCES = ("pdf_text", "ocr", "manual")
BILL_VALUE_STATUSES = ("extracted", "confirmed", "corrected", "entered", "rejected", "unmapped", "derived", "superseded")


DOCUMENT_STATUSES = ("DRAFT", "UPLOADED", "PROCESSING", "EXTRACTED", "NEEDS_REVIEW", "APPROVED", "REJECTED", "SUPERSEDED",
                     "ARCHIVED")
DOCUMENT_TYPES = ("electricity_bill", "gas_bill", "fuel_record", "refrigerant_record", "renewable_record", "meter_reading",
                  "supplier_declaration", "factor_source", "environmental_compliance", "other")
DOCUMENT_ORIGINS = ("upload", "guided_intake", "manual_entry", "demo_dataset")
DOCUMENT_SENSITIVITY = ("internal", "confidential", "restricted")
DOCUMENT_LANGUAGES = ("en", "bn", "mixed", "unknown")
SCAN_STATUSES = ("NOT_SCANNED", "CLEAN")
FILE_STATUSES = ("NONE", "RETAINED", "NOT_RETAINED", "DELETED")
CLOSED_DOCUMENTS = "status NOT IN ('REJECTED','SUPERSEDED','ARCHIVED')"


def _org_fk():
    return Column(String(36), ForeignKey("esg_organization.id", ondelete="CASCADE"), nullable=False, index=True)


class LegalEntity(EsgBase):
    __tablename__ = "esg_legal_entity"
    __table_args__ = (UniqueConstraint("organization_id", "id", name="uq_esg_legal_entity_org_id"),)

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    name = Column(String(200), nullable=False)
    country = Column(String(2), nullable=False)
    registration_number = Column(String(100))
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    archived_at = Column(DateTime(timezone=True))


class Facility(EsgBase):
    __tablename__ = "esg_facility"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_facility_org_id"),
        ForeignKeyConstraint(["organization_id", "legal_entity_id"],
                             ["esg_legal_entity.organization_id", "esg_legal_entity.id"],
                             name="fk_esg_facility_legal_entity"),
        CheckConstraint("equity_share_pct >= 0 AND equity_share_pct <= 100", name="ck_esg_facility_equity"),
        CheckConstraint(_JOINT, name="ck_esg_facility_joint_share"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    legal_entity_id = Column(String(36), nullable=False)
    name = Column(String(200), nullable=False)
    country = Column(String(2), nullable=False)
    # Region code used for factor matching (e.g. a national grid). Free text, set by the org.
    grid_region = Column(String(50), nullable=False)
    address = Column(Text)
    time_zone = Column(String(40))  # IANA name; NULL = derived from the country, see meter_time.zone_of
    # Used only while the facility has no FacilityOwnership rows; dated rows take precedence.
    operational_control = Column(Boolean, nullable=False, default=True)
    financial_control = Column(Boolean, nullable=False, default=True)
    equity_share_pct = Column(Numeric(7, 4), nullable=False, default=100)
    # Joint financial control: the share the group consolidates under the financial control approach. NULL = not joint.
    joint_financial_share_pct = Column(Numeric(7, 4))
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    archived_at = Column(DateTime(timezone=True))


class Equipment(EsgBase):
    """Facility asset register: captive generators and refrigeration / air-conditioning units. The reference is
    unique per facility, so 'G1' at two factories is two assets (generator fuel and output link through it)."""
    __tablename__ = "esg_equipment"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_equipment_org_id"),
        UniqueConstraint("facility_id", "equipment_ref", name="uq_esg_equipment_facility_ref"),
        ForeignKeyConstraint(["organization_id", "facility_id"], ["esg_facility.organization_id", "esg_facility.id"],
                             name="fk_esg_equipment_facility"),
        CheckConstraint(_in("kind", EQUIPMENT_KINDS), name="ck_esg_equipment_kind"),
        CheckConstraint("kind = 'generator' OR fuel IS NULL", name="ck_esg_equipment_fuel"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    facility_id = Column(String(36), nullable=False)
    equipment_ref = Column(String(100), nullable=False)
    kind = Column(String(20), nullable=False)
    description = Column(Text)
    fuel = Column(String(20))  # generators only: diesel, natural_gas, furnace_oil, ...
    rated_kw = Column(Numeric(12, 3))
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)


class EquipmentEvent(EsgBase):
    """Dated register event for a refrigeration unit: install (full charge of one gas), retire (whole unit) or
    recharge (kg added after a leak). Append-only: a wrong event is voided with a reason, never edited or deleted."""
    __tablename__ = "esg_equipment_event"
    __table_args__ = (
        ForeignKeyConstraint(["organization_id", "equipment_id"], ["esg_equipment.organization_id", "esg_equipment.id"],
                             name="fk_esg_equipment_event_equipment"),
        CheckConstraint(_in("event_type", EQUIPMENT_EVENT_TYPES), name="ck_esg_equipment_event_type"),
        CheckConstraint("(event_type = 'retire' AND refrigerant IS NULL AND charge_kg IS NULL) OR "
                        "(event_type <> 'retire' AND refrigerant IS NOT NULL AND charge_kg > 0)",
                        name="ck_esg_equipment_event_charge"),
        CheckConstraint("voided_at IS NULL OR void_reason IS NOT NULL", name="ck_esg_equipment_event_void"),
        Index("ix_esg_equipment_event_equipment", "equipment_id", "event_date"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    equipment_id = Column(String(36), nullable=False)
    event_type = Column(String(10), nullable=False)
    event_date = Column(Date, nullable=False)
    refrigerant = Column(String(30))  # install / recharge only
    charge_kg = Column(KG)  # install: full charge of this gas in the unit; recharge: kg added
    source_ref = Column(String(200))
    evidence_snippet = Column(Text)
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    voided_at = Column(DateTime(timezone=True))
    voided_by = Column(String(255))
    void_reason = Column(Text)


class GasCertificate(EsgBase):
    """A distributor's gas-analysis certificate for one facility, kept as evidence with its validity period.
    Once a second person approves it, it is the facility's heating value for natural gas used inside that period."""
    __tablename__ = "esg_gas_certificate"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_gas_certificate_org_id"),
        ForeignKeyConstraint(["organization_id", "facility_id"], ["esg_facility.organization_id", "esg_facility.id"],
                             name="fk_esg_gas_certificate_facility"),
        CheckConstraint(_in("status", FACTOR_STATUSES), name="ck_esg_gas_certificate_status"),
        CheckConstraint("valid_to >= valid_from", name="ck_esg_gas_certificate_validity"),
        CheckConstraint("gcv_mj_per_m3 > 0 AND ncv_to_gcv > 0 AND ncv_to_gcv <= 1", name="ck_esg_gas_certificate_values"),
        CheckConstraint("approved_by IS NULL OR approved_by <> created_by", name="ck_esg_gas_certificate_dual_control"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    facility_id = Column(String(36), nullable=False)
    distributor = Column(String(100), nullable=False)
    certificate_ref = Column(String(200), nullable=False)
    gcv_mj_per_m3 = Column(Numeric(18, 8), nullable=False)
    ncv_to_gcv = Column(Numeric(7, 6), nullable=False)
    reference_conditions = Column(String(100), nullable=False)
    valid_from = Column(Date, nullable=False)
    valid_to = Column(Date, nullable=False)
    uncertainty_pct = Column(Numeric(12, 6))
    source_document_id = Column(String(36))
    evidence_snippet = Column(Text)
    status = Column(String(10), nullable=False, default="DRAFT")
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    approved_by = Column(String(255))
    approved_at = Column(DateTime(timezone=True))


class ContractualInstrument(EsgBase):
    """A contractual instrument for market-based Scope 2 (Scope 2 Guidance ch. 6-7): energy attribute certificates retired
    for the reporting entity (e.g. I-RECs) or a power purchase agreement conveying the generation's attributes. It covers
    one facility's grid electricity inside [applies_from, applies_to] of one reporting period, so its MWh cannot be
    applied in two periods. Each Scope 2 Quality Criterion it meets is attested with its evidence; a second person
    approves it before a calculation uses it."""
    __tablename__ = "esg_contractual_instrument"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_instrument_org_id"),
        ForeignKeyConstraint(["organization_id", "facility_id"], ["esg_facility.organization_id", "esg_facility.id"],
                             name="fk_esg_instrument_facility"),
        ForeignKeyConstraint(["organization_id", "period_id"],
                             ["esg_reporting_period.organization_id", "esg_reporting_period.id"],
                             name="fk_esg_instrument_period"),
        CheckConstraint(_in("status", FACTOR_STATUSES), name="ck_esg_instrument_status"),
        CheckConstraint(_in("instrument_type", INSTRUMENT_TYPES), name="ck_esg_instrument_type"),
        CheckConstraint("mwh > 0 AND emission_rate_kg_per_kwh >= 0", name="ck_esg_instrument_values"),
        CheckConstraint("applies_to >= applies_from AND generation_end >= generation_start",
                        name="ck_esg_instrument_dates"),
        CheckConstraint("approved_by IS NULL OR approved_by <> created_by", name="ck_esg_instrument_dual_control"),
        CheckConstraint("uncertainty_pct IS NULL OR (uncertainty_pct >= 0 AND uncertainty_pct <= 1000)",
                        name="ck_esg_instrument_uncertainty"),
        # The same certificates or contract can be claimed once: references compared in normalised form.
        Index("uq_esg_instrument_active_ref", "organization_id", "instrument_type", "ref_key", unique=True,
              sqlite_where=text("status <> 'RETIRED'"), postgresql_where=text("status <> 'RETIRED'")),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    facility_id = Column(String(36), nullable=False)
    period_id = Column(String(36), nullable=False)
    instrument_type = Column(String(40), nullable=False)
    instrument_ref = Column(String(200), nullable=False)  # certificate serial range or contract reference
    ref_key = Column(String(200), nullable=False)  # accounting.instrument_ref_key(instrument_ref)
    registry = Column(String(100))  # tracking system the certificates were retired in
    generation_market = Column(String(50), nullable=False)  # grid region of the generating plant
    generation_technology = Column(String(50))
    generation_start = Column(Date, nullable=False)  # vintage of the generation the instrument conveys
    generation_end = Column(Date, nullable=False)
    mwh = Column(Numeric(28, 6), nullable=False)
    emission_rate_kg_per_kwh = Column(Numeric(18, 8), nullable=False)
    uncertainty_pct = Column(Numeric(12, 6))  # of the emission rate; NULL = not known
    applies_from = Column(Date, nullable=False)
    applies_to = Column(Date, nullable=False)
    quality_criteria = Column(JSON, nullable=False)  # {criterion: the evidence that it is met}
    source_document_id = Column(String(36))
    evidence_snippet = Column(Text)
    status = Column(String(10), nullable=False, default="DRAFT")
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    approved_by = Column(String(255))
    approved_at = Column(DateTime(timezone=True))


class ReportingPeriod(EsgBase):
    __tablename__ = "esg_reporting_period"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_period_org_id"),
        UniqueConstraint("organization_id", "name", name="uq_esg_period_org_name"),
        CheckConstraint("end_date > start_date", name="ck_esg_period_dates"),
        CheckConstraint(_in("status", PERIOD_STATUSES), name="ck_esg_period_status"),
        CheckConstraint(_in("boundary_method", BOUNDARY_METHODS), name="ck_esg_period_boundary"),
        CheckConstraint("gwp_basis IS NULL OR gwp_basis IN ('AR5','AR6')", name="ck_esg_period_gwp_basis"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    name = Column(String(100), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    boundary_method = Column(String(30), nullable=False)
    # Inventory GWP basis; factors on another basis block (MIXED_GWP_BASIS). NULL = period created before 0004.
    gwp_basis = Column(String(10))
    status = Column(String(10), nullable=False, default="OPEN")
    revision = Column(Integer, nullable=False, default=1)
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)


class EmissionFactor(EsgBase):
    """Immutable once it leaves DRAFT, by trigger; a change is a new version in the same family. Lifecycle: DRAFT, then
    APPROVED or REJECTED by a second person; an approved version becomes SUPERSEDED when a new version covers all of its
    dates, or RETIRED by two people. Reports keep the version they were locked with."""
    __tablename__ = "esg_emission_factor"
    __table_args__ = (
        UniqueConstraint("family", "version", name="uq_esg_factor_family_version"),
        CheckConstraint(_in("status", FACTOR_LIFECYCLE), name="ck_esg_factor_status"),
        CheckConstraint("reviewed_by IS NULL OR reviewed_by <> created_by", name="ck_esg_factor_review_dual_control"),
        CheckConstraint("retired_by IS NULL OR retired_by <> retire_requested_by", name="ck_esg_factor_retire_dual_control"),
        CheckConstraint("(method = 'scope3') = (factor_kind IS NOT NULL AND " + _in("factor_kind", VALUE_CHAIN_KINDS) + ")",
                        name="ck_esg_factor_scope3_kind"),
        CheckConstraint("uncertainty_pct IS NULL OR (uncertainty_pct >= 0 AND uncertainty_pct <= 1000)",
                        name="ck_esg_factor_uncertainty"),
        CheckConstraint(_in("method", FACTOR_METHODS), name="ck_esg_factor_method"),
        CheckConstraint("kgco2e_per_unit >= 0", name="ck_esg_factor_nonnegative"),
        CheckConstraint("valid_to IS NULL OR valid_to >= valid_from", name="ck_esg_factor_validity"),
        CheckConstraint("approved_by IS NULL OR approved_by <> created_by", name="ck_esg_factor_dual_control"),
        CheckConstraint("factor_kind IS NULL OR " + _in("factor_kind", FACTOR_KINDS), name="ck_esg_factor_kind"),
        # Location-based Scope 2 is the grid AVERAGE rate; a CDM combined margin is never a Scope 2 factor.
        CheckConstraint("NOT (factor_kind = 'grid_combined_margin' AND method IN ('location','market'))",
                        name="ck_esg_factor_no_margin_scope2"),
        CheckConstraint("NOT (activity_type = 'electricity' AND method = 'location' AND factor_kind <> 'grid_average')",
                        name="ck_esg_factor_location_grid_average"),
        CheckConstraint("method <> 'direct' OR factor_kind IS NULL", name="ck_esg_factor_direct_kind"),
        CheckConstraint("provenance_class IS NULL OR " + _in("provenance_class", PROVENANCE_CLASSES),
                        name="ck_esg_factor_provenance"),
        CheckConstraint("source_page_number IS NULL OR source_page_number >= 1",
                        name="ck_esg_factor_source_page_positive"),
        Index("uq_esg_global_factor_ref", "family", "version", "region", "valid_from", unique=True,
              sqlite_where=text("organization_id IS NULL"), postgresql_where=text("organization_id IS NULL")),
        Index("uq_esg_tenant_factor_ref", "organization_id", "family", "version", "region", "valid_from", unique=True,
              sqlite_where=text("organization_id IS NOT NULL"), postgresql_where=text("organization_id IS NOT NULL")),
    )

    id = Column(String(36), primary_key=True, default=_id)
    # NULL = platform-wide factor (created/approved by platform operators only)
    organization_id = Column(String(36), ForeignKey("esg_organization.id", ondelete="CASCADE"), index=True)
    family = Column(String(120), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    activity_type = Column(String(40), nullable=False)
    unit = Column(String(10), nullable=False)
    kgco2e_per_unit = Column(QTY, nullable=False)
    region = Column(String(50), nullable=False)
    gwp_basis = Column(String(20), nullable=False)
    method = Column(String(10), nullable=False)
    # NULL only on rows created before migration 0003; new Scope 2 electricity factors must declare it.
    factor_kind = Column(String(30))
    provenance_class = Column(String(30), nullable=False, default="PUBLISHED")
    # Gas-level factor: [{"gas": "CO2", "kg_per_unit": "56.1", "uncertainty_pct": "3.92"}, ...]. kgco2e_per_unit is
    # then computed from it with gwp_basis by the service. NULL = a CO2e-only factor.
    gas_components = Column(JSON)
    uncertainty_pct = Column(Numeric(12, 6))  # 95 % half-width in %, for CO2e-only factors
    valid_from = Column(Date, nullable=False)
    valid_to = Column(Date)
    source_publisher = Column(String(200), nullable=False)
    source_document = Column(String(300), nullable=False)
    source_url = Column(String(500))
    source_table_ref = Column(String(200))
    source_file_sha256 = Column(String(64))
    source_page_number = Column(Integer)
    source_year = Column(Integer, nullable=False)
    source_version = Column(String(100))  # edition or release of the source document
    methodology = Column(Text)  # how the source calculated the value, and what it includes
    uncertainty_source = Column(Text)  # where the uncertainty comes from; none stated = unknown
    correlations = Column(JSON)  # [{"family": ..., "r": "0.5", "reason": ...}] with other factor families
    licence_note = Column(Text)
    is_custom = Column(Boolean, nullable=False, default=False)
    status = Column(String(10), nullable=False, default="DRAFT")
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    approved_by = Column(String(255))
    approved_at = Column(DateTime(timezone=True))
    reviewed_by = Column(String(255))  # who approved or rejected it
    review_comment = Column(Text)
    superseded_by_id = Column(String(36), ForeignKey("esg_emission_factor.id"))
    retire_requested_by = Column(String(255))
    retire_requested_at = Column(DateTime(timezone=True))
    retire_reason = Column(Text)
    retired_by = Column(String(255))
    retired_at = Column(DateTime(timezone=True))


class ActivityRecord(EsgBase):
    __tablename__ = "esg_activity_record"
    __table_args__ = (
        UniqueConstraint("organization_id", "idempotency_key", name="uq_esg_activity_idempotency"),
        ForeignKeyConstraint(["organization_id", "facility_id"], ["esg_facility.organization_id", "esg_facility.id"],
                             name="fk_esg_activity_facility"),
        ForeignKeyConstraint(["organization_id", "period_id"],
                             ["esg_reporting_period.organization_id", "esg_reporting_period.id"],
                             name="fk_esg_activity_period"),
        CheckConstraint(_in("status", ACTIVITY_STATUSES), name="ck_esg_activity_status"),
        CheckConstraint(_in("source_type", SOURCE_TYPES), name="ck_esg_activity_source"),
        CheckConstraint("quantity >= 0 AND quantity_raw >= 0", name="ck_esg_activity_nonnegative"),
        CheckConstraint("uncertainty_pct IS NULL OR (uncertainty_pct >= 0 AND uncertainty_pct <= 1000)",
                        name="ck_esg_activity_uncertainty"),
        CheckConstraint("activity_end >= activity_start", name="ck_esg_activity_dates"),
        CheckConstraint("reviewed_by IS NULL OR reviewed_by <> created_by", name="ck_esg_activity_dual_control"),
        CheckConstraint("data_quality IS NULL OR " + _in("data_quality", DATA_QUALITY_GRADES),
                        name="ck_esg_activity_data_quality"),
        Index("ix_esg_activity_period_status", "organization_id", "period_id", "status"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    facility_id = Column(String(36), nullable=False)
    period_id = Column(String(36), nullable=False)
    activity_type = Column(String(40), nullable=False)
    quantity_raw = Column(QTY, nullable=False)
    unit_raw = Column(String(10), nullable=False)
    quantity = Column(QTY, nullable=False)
    unit = Column(String(10), nullable=False)
    activity_start = Column(Date, nullable=False)
    activity_end = Column(Date, nullable=False)
    meter_ref = Column(String(100))
    meter_point_id = Column(String(36))  # drafted from a meter; a trigger refuses any point that is not PHYSICAL (meter_tables)
    separate_supply = Column(Boolean)  # a person's statement: this meter is a connection of its own, not behind another one
    source_type = Column(String(10), nullable=False)
    source_document_id = Column(String(36))
    source_ref = Column(String(200))
    evidence_snippet = Column(Text)
    factor_id = Column(String(36), ForeignKey("esg_emission_factor.id"), index=True)
    market_factor_id = Column(String(36), ForeignKey("esg_emission_factor.id"), index=True)
    data_quality = Column(String(12))  # metered / billed / estimated / default
    uncertainty_pct = Column(Numeric(12, 6))  # activity data, 95 % half-width in %
    generator_ref = Column(String(100))  # esg_equipment ref at this facility: links generator fuel and output
    heating_value = Column(JSON)  # natural gas: gcv_mj_per_m3, ncv_to_gcv, reference_conditions, source, ...
    volume_correction = Column(QTY)  # billed m3 → m3 at the heating value's reference conditions
    refrigerant = Column(String(30))
    # refrigerant kg: stored_start/end, purchased, returned_or_sold, plus the register's equipment_charge_start/end
    mass_balance = Column(JSON)
    notes = Column(Text)
    status = Column(String(12), nullable=False, default="DRAFT")
    supersedes_id = Column(String(36), ForeignKey("esg_activity_record.id"), index=True)
    idempotency_key = Column(String(100))
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    submitted_at = Column(DateTime(timezone=True))
    reviewed_by = Column(String(255))
    reviewed_at = Column(DateTime(timezone=True))
    review_comment = Column(Text)


class CalculationRun(EsgBase):
    __tablename__ = "esg_calculation_run"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_calc_org_id"),
        ForeignKeyConstraint(["organization_id", "period_id"],
                             ["esg_reporting_period.organization_id", "esg_reporting_period.id"],
                             name="fk_esg_calc_period"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    period_id = Column(String(36), nullable=False, index=True)
    period_revision = Column(Integer, nullable=False)
    methodology_version = Column(String(50), nullable=False)
    boundary_method = Column(String(30), nullable=False)
    input_sha256 = Column(String(64), nullable=False)
    scope1_kg = Column(KG, nullable=False)
    scope2_location_kg = Column(KG, nullable=False)
    scope2_market_kg = Column(KG)
    blocking = Column(Boolean, nullable=False)
    exceptions = Column(JSON, nullable=False)
    excluded = Column(JSON, nullable=False)
    memo = Column(JSON, nullable=False)
    by_facility = Column(JSON, nullable=False)
    gwp_basis = Column(String(10))
    uncertainty = Column(JSON)  # per total and per facility: uncertainty.py
    # Since methodology 1.5 the whole report is calculated here, so the approver sees what will be locked.
    scope3_kg = Column(KG)  # NULL = nothing calculated, which is not zero
    scope3 = Column(JSON)
    energy = Column(JSON)
    base_year = Column(JSON)
    combined_uncertainty = Column(JSON)
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)


class CalculationLine(EsgBase):
    __tablename__ = "esg_calculation_line"
    __table_args__ = (
        ForeignKeyConstraint(["organization_id", "run_id"], ["esg_calculation_run.organization_id", "esg_calculation_run.id"],
                             name="fk_esg_calc_line_run", ondelete="CASCADE"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    organization_id = _org_fk()
    run_id = Column(String(36), nullable=False, index=True)
    activity_id = Column(String(36), ForeignKey("esg_activity_record.id"), index=True, nullable=False)
    facility_id = Column(String(36), nullable=False)
    scope = Column(String(1), nullable=False)
    method = Column(String(10), nullable=False)
    quantity = Column(QTY, nullable=False)
    unit = Column(String(10), nullable=False)
    inclusion_share = Column(Numeric(12, 8), nullable=False)
    factor_id = Column(String(36), ForeignKey("esg_emission_factor.id"), index=True)  # NULL for GWP-based refrigerant lines
    factor_version = Column(Integer)
    factor_value = Column(QTY, nullable=False)
    emissions_kg = Column(KG, nullable=False)
    formula = Column(Text, nullable=False)
    data_quality = Column(String(12))
    uncertainty_pct = Column(Numeric(12, 6))
    factor_ref = Column(String(200))  # e.g. "IPCC AR6 GWP-100 R-410A" when there is no factor row
    details = Column(JSON)  # heating value conversion, gas breakdown, mass balance


class ReportSnapshot(EsgBase):
    """Immutable, content-addressed record of a locked period revision."""
    __tablename__ = "esg_report_snapshot"
    __table_args__ = (
        UniqueConstraint("period_id", "revision", name="uq_esg_snapshot_period_revision"),
        ForeignKeyConstraint(["organization_id", "period_id"],
                             ["esg_reporting_period.organization_id", "esg_reporting_period.id"],
                             name="fk_esg_snapshot_period"),
        ForeignKeyConstraint(["organization_id", "calculation_run_id"],
                             ["esg_calculation_run.organization_id", "esg_calculation_run.id"],
                             name="fk_esg_snapshot_run"),
        CheckConstraint("approved_by <> prepared_by", name="ck_esg_snapshot_dual_control"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    period_id = Column(String(36), nullable=False)
    revision = Column(Integer, nullable=False)
    calculation_run_id = Column(String(36), nullable=False)
    content = Column(Text, nullable=False)  # canonical JSON, byte-for-byte what is exported
    content_sha256 = Column(String(64), nullable=False)
    prepared_by = Column(String(255), nullable=False)
    approved_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)


class AuditEvent(EsgBase):
    """Append-only: who did what, when and why. Enforced by triggers and a hash chain: see audit_chain.py."""
    __tablename__ = "esg_audit_event"
    __table_args__ = (Index("ix_esg_audit_org_time", "organization_id", "created_at"),
                      UniqueConstraint("organization_id", "chain_seq", name="uq_esg_audit_chain_seq"))

    id = Column(Integer, primary_key=True, autoincrement=True)
    organization_id = Column(String(36), ForeignKey("esg_organization.id", ondelete="CASCADE"), index=True)
    actor_sub = Column(String(255), nullable=False)
    action = Column(String(60), nullable=False)
    entity_type = Column(String(40), nullable=False)
    entity_id = Column(String(36))
    data = Column(JSON)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    chain_seq = Column(Integer, nullable=False)
    prev_hash = Column(String(64), nullable=False)
    event_hash = Column(String(64), nullable=False)
    hash_version = Column(Integer, nullable=False)


class Invitation(EsgBase):
    __tablename__ = "esg_invitation"
    __table_args__ = (UniqueConstraint("token_sha256", name="uq_esg_invitation_token"),)

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    email = Column(String(320), nullable=False)
    role = Column(String(40), nullable=False)
    facility_access = Column(String(10), nullable=False, default="ASSIGNED", server_default="ASSIGNED")
    token_sha256 = Column(String(64), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    invited_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    accepted_by = Column(String(255))
    accepted_at = Column(DateTime(timezone=True))
    revoked_at = Column(DateTime(timezone=True))


class MetricObservation(EsgBase):
    """Aggregated E/S/G figure for a period (optionally a facility), with evidence and review."""
    __tablename__ = "esg_metric_observation"
    __table_args__ = (
        UniqueConstraint("organization_id", "idempotency_key", name="uq_esg_metric_idempotency"),
        ForeignKeyConstraint(["organization_id", "period_id"],
                             ["esg_reporting_period.organization_id", "esg_reporting_period.id"],
                             name="fk_esg_metric_period"),
        ForeignKeyConstraint(["organization_id", "facility_id"], ["esg_facility.organization_id", "esg_facility.id"],
                             name="fk_esg_metric_facility"),
        CheckConstraint(_in("status", ACTIVITY_STATUSES), name="ck_esg_metric_status"),
        CheckConstraint("value >= 0", name="ck_esg_metric_nonnegative"),
        CheckConstraint("reviewed_by IS NULL OR reviewed_by <> created_by", name="ck_esg_metric_dual_control"),
        Index("ix_esg_metric_period_key", "organization_id", "period_id", "metric_key"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    period_id = Column(String(36), nullable=False)
    facility_id = Column(String(36))  # NULL = organization-wide figure
    metric_key = Column(String(60), nullable=False)
    dimensions = Column(JSON, nullable=False, default=dict)
    dimension_key = Column(String(300), nullable=False, default="")
    value = Column(QTY, nullable=False)
    unit = Column(String(20), nullable=False)
    source_document_id = Column(String(36))
    evidence_ref = Column(String(200))
    evidence_snippet = Column(Text)
    notes = Column(Text)
    status = Column(String(12), nullable=False, default="DRAFT")
    supersedes_id = Column(String(36), ForeignKey("esg_metric_observation.id"))
    idempotency_key = Column(String(100))
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    submitted_at = Column(DateTime(timezone=True))
    reviewed_by = Column(String(255))
    reviewed_at = Column(DateTime(timezone=True))
    review_comment = Column(Text)


class DisclosureResponse(EsgBase):
    __tablename__ = "esg_disclosure_response"
    __table_args__ = (
        UniqueConstraint("organization_id", "period_id", "framework", "requirement_ref", name="uq_esg_disclosure_response"),
        ForeignKeyConstraint(["organization_id", "period_id"],
                             ["esg_reporting_period.organization_id", "esg_reporting_period.id"],
                             name="fk_esg_disclosure_period"),
        CheckConstraint("status IN ('NOT_STARTED','NOT_APPLICABLE','DRAFT','IN_REVIEW','APPROVED','PUBLISHED')",
                        name="ck_esg_disclosure_status"),
        CheckConstraint("status <> 'NOT_APPLICABLE' OR applicability_rationale IS NOT NULL", name="ck_esg_disclosure_rationale"),
        CheckConstraint("approved_by IS NULL OR approved_by <> updated_by", name="ck_esg_disclosure_dual_control"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    period_id = Column(String(36), nullable=False)
    framework = Column(String(30), nullable=False)
    requirement_ref = Column(String(60), nullable=False)
    status = Column(String(15), nullable=False, default="NOT_STARTED")
    narrative = Column(Text)
    applicability_rationale = Column(Text)
    evidence_refs = Column(JSON, nullable=False, default=list)
    updated_by = Column(String(255), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    approved_by = Column(String(255))
    approved_at = Column(DateTime(timezone=True))


class BillParameter(EsgBase):
    """A versioned bill parameter definition (one per field key). Immutable once APPROVED; a change is a new
    version, approved by someone other than its author. NULL organization = platform-wide."""
    __tablename__ = "esg_bill_parameter"
    __table_args__ = (
        UniqueConstraint("organization_id", "key", "version", name="uq_esg_bill_parameter_version"),
        CheckConstraint(_in("status", BILL_DEFINITION_STATUSES), name="ck_esg_bill_parameter_status"),
        CheckConstraint("approved_by IS NULL OR approved_by <> created_by", name="ck_esg_bill_parameter_dual_control"),
        Index("ix_esg_bill_parameter_key", "key", "version"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = Column(String(36), ForeignKey("esg_organization.id", ondelete="CASCADE"), index=True)
    key = Column(String(100), nullable=False)
    version = Column(Integer, nullable=False)
    definition = Column(JSON, nullable=False)
    content_sha256 = Column(String(64), nullable=False)
    status = Column(String(10), nullable=False, default="DRAFT")
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    approved_by = Column(String(255))
    approved_at = Column(DateTime(timezone=True))


class BillProfile(EsgBase):
    """A versioned, self-contained bill profile (issuer, document type, layout). A bill keeps the version it was
    read with. Two-person approval; NULL organization = platform-wide."""
    __tablename__ = "esg_bill_profile"
    __table_args__ = (
        UniqueConstraint("organization_id", "profile_key", "version", name="uq_esg_bill_profile_version"),
        CheckConstraint(_in("status", BILL_DEFINITION_STATUSES), name="ck_esg_bill_profile_status"),
        CheckConstraint("approved_by IS NULL OR approved_by <> created_by", name="ck_esg_bill_profile_dual_control"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_esg_bill_profile_dates"),
        Index("ix_esg_bill_profile_key", "profile_key", "version"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = Column(String(36), ForeignKey("esg_organization.id", ondelete="CASCADE"), index=True)
    profile_key = Column(String(80), nullable=False)
    version = Column(Integer, nullable=False)
    issuer = Column(String(100), nullable=False)
    document_type = Column(String(30), nullable=False)
    layout_version = Column(String(100), nullable=False)
    effective_from = Column(Date, nullable=False)
    effective_to = Column(Date)
    definition = Column(JSON, nullable=False)  # expanded rules + parameter snapshot (bill_profiles.validate_profile)
    content_sha256 = Column(String(64), nullable=False)
    status = Column(String(10), nullable=False, default="DRAFT")
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    approved_by = Column(String(255))
    approved_at = Column(DateTime(timezone=True))


class Bill(EsgBase):
    """An uploaded bill: the document's words (for re-reading), the profile version it was read with and its
    current validation findings. UNKNOWN_PROFILE / AMBIGUOUS_PROFILE bills wait for a person to route them."""
    __tablename__ = "esg_bill"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_bill_org_id"),
        ForeignKeyConstraint(["organization_id", "facility_id"], ["esg_facility.organization_id", "esg_facility.id"],
                             name="fk_esg_bill_facility"),
        CheckConstraint(_in("status", BILL_STATUSES), name="ck_esg_bill_status"),
        CheckConstraint(_in("source", BILL_SOURCES), name="ck_esg_bill_source"),
        Index("ix_esg_bill_org_facility", "organization_id", "facility_id"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    facility_id = Column(String(36), nullable=False)
    profile_id = Column(String(36), ForeignKey("esg_bill_profile.id"))
    profile_key = Column(String(80))
    profile_version = Column(Integer)
    status = Column(String(20), nullable=False)
    source = Column(String(10), nullable=False)
    filename = Column(String(255))
    document_sha256 = Column(String(64), nullable=False)
    document = Column(JSON, nullable=False)  # pages of words with boxes, so the bill can be re-read
    findings = Column(JSON, nullable=False, default=list)
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    posted_by = Column(String(255))
    posted_at = Column(DateTime(timezone=True))


class EvidenceDocument(EsgBase):
    """One version of one source document: who brought it, what it is, how it was read and who decided about it.
    evidence_service.TRANSITIONS says which status may follow which; every change is also an audit event."""
    __tablename__ = "esg_evidence_document"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_evidence_document_org_id"),
        ForeignKeyConstraint(["organization_id", "facility_id"], ["esg_facility.organization_id", "esg_facility.id"],
                             name="fk_esg_evidence_document_facility"),
        ForeignKeyConstraint(["organization_id", "bill_id"], ["esg_bill.organization_id", "esg_bill.id"],
                             name="fk_esg_evidence_document_bill"),
        ForeignKeyConstraint(["organization_id", "supersedes_id"],
                             ["esg_evidence_document.organization_id", "esg_evidence_document.id"],
                             name="fk_esg_evidence_document_supersedes"),
        CheckConstraint(_in("status", DOCUMENT_STATUSES), name="ck_esg_evidence_document_status"),
        CheckConstraint(_in("document_type", DOCUMENT_TYPES), name="ck_esg_evidence_document_type"),
        CheckConstraint(_in("origin", DOCUMENT_ORIGINS), name="ck_esg_evidence_document_origin"),
        CheckConstraint(_in("sensitivity", DOCUMENT_SENSITIVITY), name="ck_esg_evidence_document_sensitivity"),
        CheckConstraint(_in("language", DOCUMENT_LANGUAGES), name="ck_esg_evidence_document_language"),
        CheckConstraint(_in("scan_status", SCAN_STATUSES), name="ck_esg_evidence_document_scan"),
        CheckConstraint(_in("file_status", FILE_STATUSES), name="ck_esg_evidence_document_file"),
        CheckConstraint("status = 'DRAFT' OR status = 'ARCHIVED' OR sha256 IS NOT NULL", name="ck_esg_evidence_document_hash"),
        CheckConstraint("status NOT IN ('APPROVED','REJECTED') OR reviewed_by IS NOT NULL",
                        name="ck_esg_evidence_document_reviewer"),
        CheckConstraint("status <> 'APPROVED' OR reviewed_by <> uploaded_by", name="ck_esg_evidence_document_dual_control"),
        CheckConstraint("version >= 1", name="ck_esg_evidence_document_version"),
        Index("ix_esg_evidence_document_queue", "status", "queued_at"),
        Index("uq_esg_evidence_document_file", "organization_id", "sha256", unique=True,
              postgresql_where=text(f"origin = 'upload' AND {CLOSED_DOCUMENTS}"),
              sqlite_where=text(f"origin = 'upload' AND {CLOSED_DOCUMENTS}")),
        Index("uq_esg_evidence_document_successor", "organization_id", "supersedes_id", unique=True,
              postgresql_where=text(CLOSED_DOCUMENTS), sqlite_where=text(CLOSED_DOCUMENTS)),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    facility_id = Column(String(36))
    bill_id = Column(String(36))
    supersedes_id = Column(String(36))
    version = Column(Integer, nullable=False, default=1)
    document_type = Column(String(30), nullable=False)
    suggested_type = Column(String(30))  # by the words on the document; shown to the reviewer, never applied
    sensitivity = Column(String(12), nullable=False, default="confidential")
    origin = Column(String(15), nullable=False)
    source_note = Column(String(500))  # where the paper or file came from, in the uploader's words
    filename = Column(String(255))
    media_type = Column(String(40))
    size_bytes = Column(Integer)
    sha256 = Column(String(64))
    language = Column(String(8), nullable=False, default="unknown")
    period_start = Column(Date)
    period_end = Column(Date)
    status = Column(String(12), nullable=False)
    scan_status = Column(String(12), nullable=False, default="NOT_SCANNED")
    file_status = Column(String(12), nullable=False, default="NONE")
    extraction_version = Column(String(80))
    pages = Column(JSON)  # words with boxes, for documents that are not bills
    findings = Column(JSON, nullable=False, default=list)
    attempts = Column(Integer, nullable=False, default=0)
    queued_at = Column(DateTime(timezone=True))
    lease_until = Column(DateTime(timezone=True))
    read_ms = Column(Integer)
    uploaded_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    reviewed_by = Column(String(255))
    reviewed_at = Column(DateTime(timezone=True))
    review_comment = Column(Text)


class BillValue(EsgBase):
    """One extracted, derived or unmapped value: long-form, with its evidence (page, box, raw text) and its review
    status. confidence is NULL unless it was measured. Rows are never deleted: re-reading supersedes them."""
    __tablename__ = "esg_bill_value"
    __table_args__ = (
        ForeignKeyConstraint(["organization_id", "bill_id"], ["esg_bill.organization_id", "esg_bill.id"],
                             name="fk_esg_bill_value_bill"),
        CheckConstraint(_in("status", BILL_VALUE_STATUSES), name="ck_esg_bill_value_status"),
        CheckConstraint(_in("source", BILL_SOURCES + ("derived",)), name="ck_esg_bill_value_source"),
        CheckConstraint("status NOT IN ('confirmed','corrected','entered','rejected') OR confirmed_by IS NOT NULL",
                        name="ck_esg_bill_value_reviewer"),
        CheckConstraint("status = 'unmapped' OR status = 'superseded' OR parameter_key IS NOT NULL",
                        name="ck_esg_bill_value_key"),
        Index("ix_esg_bill_value_bill", "bill_id"),
        Index("ix_esg_bill_value_key", "organization_id", "parameter_key", "status"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    organization_id = _org_fk()
    bill_id = Column(String(36), nullable=False)
    parameter_key = Column(String(100))  # NULL = UNMAPPED candidate
    profile_version = Column(Integer)
    group_index = Column(String(200), nullable=False, default="")
    raw_text = Column(Text)
    value_text = Column(String(500))  # normalised value in the canonical unit (decimal, ISO date, text, true/false)
    unit = Column(String(30))
    page = Column(Integer)
    bbox = Column(JSON)
    source = Column(String(10), nullable=False)
    status = Column(String(12), nullable=False)
    confidence = Column(Numeric(6, 5))
    extracted_value_text = Column(String(500))  # what extraction read, kept when a person corrects it
    review_comment = Column(Text)
    confirmed_by = Column(String(255))
    confirmed_at = Column(DateTime(timezone=True))
    activity_id = Column(String(36), ForeignKey("esg_activity_record.id"), index=True)  # ledger record this value created
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

class FacilityOwnership(EsgBase):
    """Dated organizational boundary & equity ownership spans for GHG Protocol Ch. 5 time-weighting."""
    __tablename__ = "esg_facility_ownership"
    __table_args__ = (
        ForeignKeyConstraint(["organization_id", "facility_id"], ["esg_facility.organization_id", "esg_facility.id"],
                             name="fk_esg_fac_ownership_facility"),
        CheckConstraint("equity_share_pct >= 0 AND equity_share_pct <= 100", name="ck_esg_fac_ownership_equity"),
        CheckConstraint(_JOINT, name="ck_esg_fac_ownership_joint_share"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_esg_fac_ownership_dates"),
        Index("ix_esg_fac_ownership_facility_date", "organization_id", "facility_id", "effective_from"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    facility_id = Column(String(36), nullable=False)
    effective_from = Column(Date, nullable=False)
    effective_to = Column(Date)
    operational_control = Column(Boolean, nullable=False, default=True)
    financial_control = Column(Boolean, nullable=False, default=True)
    equity_share_pct = Column(Numeric(7, 4), nullable=False, default=100)
    # Joint financial control: the share the group consolidates under the financial control approach. NULL = not joint.
    joint_financial_share_pct = Column(Numeric(7, 4))
    change_reason = Column(Text)
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    voided_by = Column(String(255))
    voided_at = Column(DateTime(timezone=True))
    void_reason = Column(Text)


BASE_YEAR_POLICY_STATUSES = ("PENDING", "APPROVED", "REJECTED", "SUPERSEDED")
BASE_YEAR_CHANGE_STATUSES = ("PENDING", "APPROVED", "REJECTED", "APPLIED")
BASE_YEAR_SOURCES = ("SNAPSHOT", "ENTERED", "RESTATEMENT")


def _one(name, columns, condition):
    """At most one row per value while the condition holds."""
    columns = (columns,) if isinstance(columns, str) else columns
    return Index(name, *columns, unique=True, sqlite_where=text(condition), postgresql_where=text(condition))


class BaseYearPolicy(EsgBase):
    """One version of the organization's base year and recalculation policy (GHG Protocol Corporate Standard ch. 5).
    A version is never edited: a change is a new version that a second person approves."""
    __tablename__ = "esg_base_year_policy"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_base_year_org_id"),
        UniqueConstraint("organization_id", "version", name="uq_esg_base_year_org_version"),
        ForeignKeyConstraint(["organization_id", "base_year_period_id"],
                             ["esg_reporting_period.organization_id", "esg_reporting_period.id"],
                             name="fk_esg_base_year_period"),
        CheckConstraint("significance_threshold_pct > 0 AND significance_threshold_pct <= 100",
                        name="ck_esg_base_year_threshold"),
        CheckConstraint(_in("status", BASE_YEAR_POLICY_STATUSES), name="ck_esg_base_year_status"),
        CheckConstraint(_in("source", BASE_YEAR_SOURCES), name="ck_esg_base_year_source"),
        CheckConstraint(_in("cumulative_basis", BASES), name="ck_esg_base_year_basis"),
        CheckConstraint("reviewed_by IS NULL OR reviewed_by <> updated_by", name="ck_esg_base_year_dual_control"),
        _one("uq_esg_base_year_current", "organization_id", "status = 'APPROVED'"),
        _one("uq_esg_base_year_pending", "organization_id", "status = 'PENDING'"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    version = Column(Integer, nullable=False, default=1)
    status = Column(String(12), nullable=False, default="PENDING")
    base_year_period_id = Column(String(36), nullable=False)
    significance_threshold_pct = Column(Numeric(6, 2), nullable=False, default=5)
    cumulative_basis = Column(String(5), nullable=False, default="gross")
    base_year_scope1_tco2e = Column(KG, nullable=False, default=0)
    base_year_scope2_tco2e = Column(KG, nullable=False, default=0)
    base_year_scope3_tco2e = Column(KG)  # NULL = Scope 3 is not part of the base year
    source = Column(String(12), nullable=False, default="ENTERED")
    snapshot_id = Column(String(36), ForeignKey("esg_report_snapshot.id"))
    evidence = Column(Text)
    reason = Column(Text)
    restatement_history = Column(JSON, nullable=False, default=list)  # from before 0016, kept as it was
    updated_by = Column(String(255), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    reviewed_by = Column(String(255))  # NULL on an APPROVED version 1: one person set it before 0016
    reviewed_at = Column(DateTime(timezone=True))
    review_comment = Column(Text)


class BaseYearRestatement(EsgBase):
    """Request to recalculate the base year for the approved changes; a second person decides."""
    __tablename__ = "esg_base_year_restatement"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_base_year_restatement_org_id"),
        CheckConstraint(_in("status", RESTATEMENT_STATUSES), name="ck_esg_base_year_restatement_status"),
        CheckConstraint("reviewed_by IS NULL OR reviewed_by <> requested_by", name="ck_esg_base_year_restatement_dual_control"),
        _one("uq_esg_base_year_restatement_pending", "organization_id", "status = 'PENDING'"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    from_version = Column(Integer, nullable=False)
    to_version = Column(Integer)
    assessment = Column(JSON, nullable=False)  # base_year.assess() at the time of the request
    reason = Column(Text, nullable=False)
    status = Column(String(12), nullable=False, default="PENDING")
    requested_by = Column(String(255), nullable=False)
    requested_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    reviewed_by = Column(String(255))
    reviewed_at = Column(DateTime(timezone=True))
    review_comment = Column(Text)


class BaseYearChange(EsgBase):
    """A structural change, methodology change or data correction measured against the base year."""
    __tablename__ = "esg_base_year_change"
    __table_args__ = (
        ForeignKeyConstraint(["organization_id", "facility_id"], ["esg_facility.organization_id", "esg_facility.id"],
                             name="fk_esg_base_year_change_facility"),
        ForeignKeyConstraint(["organization_id", "restatement_id"],
                             ["esg_base_year_restatement.organization_id", "esg_base_year_restatement.id"],
                             name="fk_esg_base_year_change_restatement"),
        CheckConstraint(_in("kind", BASE_YEAR_CHANGE_KINDS), name="ck_esg_base_year_change_kind"),
        CheckConstraint(_in("status", BASE_YEAR_CHANGE_STATUSES), name="ck_esg_base_year_change_status"),
        CheckConstraint("reviewed_by IS NULL OR reviewed_by <> created_by", name="ck_esg_base_year_change_dual_control"),
        CheckConstraint("share_before >= 0 AND share_before <= 1 AND share_after >= 0 AND share_after <= 1",
                        name="ck_esg_base_year_change_shares"),
        # An ownership entry moves the base year once when it begins and once when it ends.
        _one("uq_esg_base_year_change_ownership", ("ownership_id", "effective_date"), "status <> 'REJECTED'"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    kind = Column(String(30), nullable=False)
    facility_id = Column(String(36))
    ownership_id = Column(String(36), ForeignKey("esg_facility_ownership.id"))
    effective_date = Column(Date, nullable=False)
    # Emissions of the whole operation in the base year; the signed difference for a methodology change or correction.
    scope1_tco2e = Column(KG)
    scope2_tco2e = Column(KG)
    scope3_tco2e = Column(KG)
    share_before = Column(Numeric(12, 8), nullable=False)
    share_after = Column(Numeric(12, 8), nullable=False)
    reason = Column(Text, nullable=False)
    evidence_ref = Column(Text, nullable=False)
    status = Column(String(12), nullable=False, default="PENDING")
    restatement_id = Column(String(36))
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    reviewed_by = Column(String(255))
    reviewed_at = Column(DateTime(timezone=True))
    review_comment = Column(Text)


SCOPE3_CATEGORIES_ENUM = tuple(f"cat_{i}_{suffix}" for i, suffix in (
    (1, "purchased_goods"), (2, "capital_goods"), (3, "fuel_energy_related"),
    (4, "upstream_transport"), (5, "waste_generated"), (6, "business_travel"),
    (7, "employee_commuting"), (8, "upstream_leased_assets"), (9, "downstream_transport"),
    (10, "processing_sold_products"), (11, "use_sold_products"), (12, "eol_sold_products"),
    (13, "downstream_leased_assets"), (14, "franchises"), (15, "investments"),
))
SCOPE3_METHODS_ENUM = ("supplier_specific", "hybrid", "average_data", "spend_based")


class Scope3Record(EsgBase):
    """Approved value-chain activity across GHG Protocol Scope 3 Categories 1–15 with dual control."""
    __tablename__ = "esg_scope3_record"
    __table_args__ = (
        ForeignKeyConstraint(["organization_id", "period_id"],
                             ["esg_reporting_period.organization_id", "esg_reporting_period.id"],
                             name="fk_esg_scope3_period"),
        ForeignKeyConstraint(["organization_id", "facility_id"],
                             ["esg_facility.organization_id", "esg_facility.id"],
                             name="fk_esg_scope3_facility"),
        CheckConstraint(_in("category", SCOPE3_CATEGORIES_ENUM), name="ck_esg_scope3_category"),
        CheckConstraint(_in("calculation_method", SCOPE3_METHODS_ENUM), name="ck_esg_scope3_method"),
        CheckConstraint(_in("status", SCOPE3_STATUSES), name="ck_esg_scope3_status"),
        CheckConstraint("status <> 'EXCLUDED' OR (reviewed_by IS NOT NULL AND review_comment IS NOT NULL)",
                        name="ck_esg_scope3_exclusion_reason"),
        CheckConstraint("quantity >= 0 AND factor_kgco2e_per_unit >= 0 AND emissions_kg >= 0",
                        name="ck_esg_scope3_nonnegative"),
        CheckConstraint("reviewed_by IS NULL OR reviewed_by <> created_by", name="ck_esg_scope3_dual_control"),
        CheckConstraint("activity_end >= activity_start", name="ck_esg_scope3_dates"),
        CheckConstraint("uncertainty_pct IS NULL OR (uncertainty_pct >= 0 AND uncertainty_pct <= 1000)",
                        name="ck_esg_scope3_uncertainty"),
        Index("ix_esg_scope3_period_cat", "organization_id", "period_id", "category"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    period_id = Column(String(36), nullable=False)
    facility_id = Column(String(36))
    category = Column(String(40), nullable=False)
    calculation_method = Column(String(20), nullable=False)
    supplier_name = Column(String(200))
    activity_description = Column(String(500), nullable=False)
    quantity = Column(QTY, nullable=False)
    unit = Column(String(30), nullable=False)
    factor_kgco2e_per_unit = Column(QTY, nullable=False)
    factor_source = Column(String(400), nullable=False)
    factor_id = Column(String(36), ForeignKey("esg_emission_factor.id"))  # approved factor instead of a typed one
    gwp_basis = Column(String(10))  # of a typed factor; NULL = not stated
    activity_start = Column(Date)  # NULL on rows from before 0016: the whole period
    activity_end = Column(Date)
    share_note = Column(String(500))  # equity share, no facility: how the share was applied
    source_ref = Column(String(200))
    source_document_id = Column(String(36))
    emissions_kg = Column(KG, nullable=False)  # before the organization's share; the calculation run applies it
    data_quality = Column(String(12))
    uncertainty_pct = Column(Numeric(12, 6))
    status = Column(String(12), nullable=False, default="DRAFT")
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    submitted_at = Column(DateTime(timezone=True))
    reviewed_by = Column(String(255))
    reviewed_at = Column(DateTime(timezone=True))
    review_comment = Column(Text)



class PeriodRestatementRequest(EsgBase):
    """Dual-control request to reopen a LOCKED reporting period as revision N+1.

    Earlier ReportSnapshot rows stay immutable; reopening requires an independent reviewer.
    """
    __tablename__ = "esg_period_restatement_request"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "period_id"],
            ["esg_reporting_period.organization_id", "esg_reporting_period.id"],
            name="fk_esg_restate_req_period",
        ),
        CheckConstraint(_in("trigger_category", RESTATEMENT_TRIGGERS), name="ck_esg_restate_req_trigger"),
        CheckConstraint(_in("status", RESTATEMENT_STATUSES), name="ck_esg_restate_req_status"),
        CheckConstraint("reviewed_by IS NULL OR reviewed_by <> requested_by", name="ck_esg_restate_req_dual_control"),
        Index("ix_esg_restate_req_period_status", "organization_id", "period_id", "status"),
        Index("uq_esg_restate_req_pending", "period_id", unique=True, sqlite_where=text("status = 'PENDING'"),
              postgresql_where=text("status = 'PENDING'")),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    period_id = Column(String(36), nullable=False)
    from_revision = Column(Integer, nullable=False)
    to_revision = Column(Integer)
    prior_snapshot_sha256 = Column(String(64))
    trigger_category = Column(String(30), nullable=False, default="ERROR_CORRECTION")
    reason = Column(Text, nullable=False)
    status = Column(String(12), nullable=False, default="PENDING")
    requested_by = Column(String(255), nullable=False)
    requested_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    reviewed_by = Column(String(255))
    reviewed_at = Column(DateTime(timezone=True))
    review_comment = Column(Text)


audit_chain.install_on_create_all(EsgBase.metadata)

"""
Phase P2.3 — Grouped Factory Solar Digital MRV Models (UNFCCC AMS-I.D / ACM0002 + Tool 07 CM).
Implements:
  - Master Grouped Program / PoA eligibility rules & Tool 07 Combined Margin grid factor
  - Factory CPA Instances with ownership, I-REC/Scope-3 double-counting guards & calibration expiry
  - 15-min/hourly meter telemetry intervals with automated QA/QC flags & raw payload SHA-256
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


class SolarGroupedProgram(Base):
    __tablename__ = "solar_grouped_program"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("dmrv_project.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    methodology_code = Column(String(32), nullable=False, default="AMS_ID")  # AMS_ID | ACM0002
    max_instance_kwp = Column(Float, nullable=False, default=15000.0)  # 15 MW small-scale AMS-I.D cap
    earliest_commissioning_date = Column(Date, nullable=True)
    grid_region = Column(String(64), nullable=False, default="BD-NATIONAL")
    # Tool 07 Combined Margin (CM) in tCO2e/MWh (never location grid_average)
    ef_grid_cm_tco2e_mwh = Column(Float, nullable=False)
    ef_grid_om_tco2e_mwh = Column(Float, nullable=True)
    ef_grid_bm_tco2e_mwh = Column(Float, nullable=True)
    grid_factor_source_ref = Column(String(255), nullable=False)
    grid_factor_kind = Column(String(32), nullable=False, default="combined_margin")
    requires_prior_consideration = Column(Boolean, nullable=False, default=True)
    created_by = Column(String(128), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)

    instances = relationship("SolarFactoryInstance", back_populates="program", cascade="all, delete-orphan")


class SolarFactoryInstance(Base):
    __tablename__ = "solar_factory_instance"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("dmrv_project.id", ondelete="CASCADE"), nullable=False, index=True)
    program_id = Column(String(36), ForeignKey("solar_grouped_program.id", ondelete="CASCADE"), nullable=False, index=True)
    cpa_code = Column(String(64), nullable=False)
    factory_legal_name = Column(String(255), nullable=False)
    trade_license_no = Column(String(128), nullable=True)
    esg_facility_id = Column(String(64), nullable=True)  # Optional bridge to ESG Facility ledger
    ownership_model = Column(String(32), nullable=False, default="FACTORY_OWNED")  # FACTORY_OWNED | DEVELOPER_PPA | LEASE
    grid_connection_type = Column(String(32), nullable=False, default="NET_METERING")  # NET_METERING | CAPTIVE | GRID_EXPORT
    installed_kwp = Column(Float, nullable=False)
    commissioning_date = Column(Date, nullable=False)
    inverter_model = Column(String(128), nullable=False)
    meter_serial = Column(String(128), nullable=False)
    meter_accuracy_class = Column(String(32), nullable=False, default="IEC_62053_22_0.5S")
    calibration_expiry_date = Column(Date, nullable=False)
    calibration_cert_artifact_id = Column(String(36), ForeignKey("dmrv_evidence_artifact.id"), nullable=True)
    sld_artifact_id = Column(String(36), ForeignKey("dmrv_evidence_artifact.id"), nullable=True)
    prior_consideration_artifact_id = Column(String(36), ForeignKey("dmrv_evidence_artifact.id"), nullable=True)
    gps_lat = Column(Float, nullable=True)
    gps_lng = Column(Float, nullable=True)
    # Blueprint Section 4.4 Double-Counting & Ownership Proofs
    carbon_rights_assigned = Column(Boolean, nullable=False, default=False)
    no_irec_or_rec_declaration = Column(Boolean, nullable=False, default=False)
    no_buyer_scope3_double_claim = Column(Boolean, nullable=False, default=False)
    no_other_carbon_registry = Column(Boolean, nullable=False, default=False)
    # PENDING_CHECK | INCLUDED | EXCLUDED
    inclusion_status = Column(String(24), nullable=False, default="PENDING_CHECK", index=True)
    inclusion_deficiencies_json = Column(Text, nullable=True)
    # VVB Risk Sampling Tier (Blueprint Sec 8.2.1): HIGH_RISK | MEDIUM_RISK | LOW_RISK
    vvb_risk_tier = Column(String(24), nullable=False, default="HIGH_RISK")
    created_by = Column(String(128), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("program_id", "cpa_code", name="uq_solar_instance_prog_cpa"),
    )

    program = relationship("SolarGroupedProgram", back_populates="instances")
    intervals = relationship("SolarGenerationInterval", back_populates="instance", cascade="all, delete-orphan")


class SolarGenerationInterval(Base):
    __tablename__ = "solar_generation_interval"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("dmrv_project.id", ondelete="CASCADE"), nullable=False, index=True)
    period_id = Column(String(36), ForeignKey("dmrv_monitoring_period.id", ondelete="SET NULL"), nullable=True, index=True)
    instance_id = Column(String(36), ForeignKey("solar_factory_instance.id", ondelete="CASCADE"), nullable=False, index=True)
    interval_start_utc = Column(DateTime, nullable=False, index=True)
    interval_end_utc = Column(DateTime, nullable=False)
    net_mwh = Column(Float, nullable=False)  # Revenue-grade primary meter AC generation
    inverter_mwh = Column(Float, nullable=True)  # Secondary inverter cross-check
    irradiance_wm2 = Column(Float, nullable=True)
    cumulative_meter_kwh = Column(Float, nullable=True)
    source_type = Column(String(32), nullable=False, default="SMART_METER_CSV")  # SMART_METER_CSV | INVERTER_API | UTILITY_NET_METER
    # OK | EXCEEDS_NAMEPLATE | NIGHTTIME_GEN | METER_ROLLBACK_OR_RESET | METER_INVERTER_MISMATCH | CALIBRATION_EXPIRED
    qa_flag = Column(String(32), nullable=False, default="OK", index=True)
    qa_detail = Column(Text, nullable=True)
    raw_payload_sha256 = Column(String(64), nullable=False)
    device_signature_hex = Column(String(128), nullable=True)
    recorded_by = Column(String(128), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("instance_id", "interval_start_utc", name="uq_solar_interval_inst_start"),
    )

    instance = relationship("SolarFactoryInstance", back_populates="intervals")

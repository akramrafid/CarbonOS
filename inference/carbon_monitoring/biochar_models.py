"""
Phase P2.1 — Boichitra CHT Biochar Pilot Models (Verra VM0044 / Puro.earth 2025).
Implements:
  - Farmer onboarding, CHT land categories (A=Recorded, B=Customary, C=Excluded)
  - 21-item document checklist, FPIC cooling-off (>= 3 days), Form 4 No-Dispute & Form 5 Residue declarations
  - Bilingual Bangla/English Farmer Agreement (residue supply & carbon rights only; never land transfer)
  - Feedstock Lot -> Pyrolysis Batch (QR serial) -> ISO 17025 Lab Certificate -> GPS Soil Application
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


class BiocharFarmerProfile(Base):
    __tablename__ = "biochar_farmer_profile"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("dmrv_project.id", ondelete="CASCADE"), nullable=False, index=True)
    farmer_code = Column(String(64), nullable=False)  # Boichitra Farmer ID
    full_name_en = Column(String(255), nullable=False)
    full_name_bn = Column(String(255), nullable=True)
    guardian_name = Column(String(255), nullable=False)  # Father's / husband's name
    nid_sha256 = Column(String(64), nullable=False, index=True)  # SHA-256 of NID (never log raw NID)
    nid_last4 = Column(String(4), nullable=False)
    phone = Column(String(32), nullable=True)
    para_village = Column(String(128), nullable=False)
    mouza = Column(String(128), nullable=False)
    upazila = Column(String(128), nullable=False)
    district = Column(String(64), nullable=False)  # Rangamati | Khagrachari | Bandarban
    payment_method = Column(String(32), nullable=False, default="MFS")  # MFS | BANK
    payment_account_holder = Column(String(255), nullable=False)
    payment_account_masked = Column(String(64), nullable=False)
    # PENDING_SCREENING | NEEDS_CORRECTION | APPROVED | REJECTED_CATEGORY_C | REJECTED_RED_FLAG
    file_check_status = Column(String(32), nullable=False, default="PENDING_SCREENING", index=True)
    file_check_note = Column(Text, nullable=True)
    file_checked_by = Column(String(128), nullable=True)
    file_checked_at = Column(DateTime, nullable=True)
    red_flags_json = Column(Text, nullable=True)
    created_by = Column(String(128), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("project_id", "farmer_code", name="uq_biochar_farmer_proj_code"),
    )

    parcels = relationship("BiocharLandParcel", back_populates="farmer", cascade="all, delete-orphan")
    agreements = relationship("BiocharAgreementRecord", back_populates="farmer", cascade="all, delete-orphan")


class BiocharLandParcel(Base):
    __tablename__ = "biochar_land_parcel"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("dmrv_project.id", ondelete="CASCADE"), nullable=False, index=True)
    farmer_id = Column(String(36), ForeignKey("biochar_farmer_profile.id", ondelete="CASCADE"), nullable=False, index=True)
    parcel_code = Column(String(64), nullable=False)
    # CATEGORY_A (Recorded) | CATEGORY_B (Customary - High Risk Flag) | CATEGORY_C (Excluded)
    land_category = Column(String(24), nullable=False, index=True)
    exclusion_reason = Column(Text, nullable=True)  # populated if CATEGORY_C
    high_risk_customary_flag = Column(Boolean, nullable=False, default=False)
    basis_of_right = Column(String(64), nullable=False)  # khatian | deed | council_lease | customary_jum
    khatian_or_deed_ref = Column(String(128), nullable=True)
    crop_type = Column(String(64), nullable=False)  # paddy | pineapple | bamboo | mixed_residue
    area_acres = Column(Float, nullable=False)
    polygon_geojson = Column(Text, nullable=False)
    headman_cert_ref = Column(String(128), nullable=True)
    circle_chief_countersigned = Column(Boolean, nullable=False, default=False)
    karbari_consent_recorded = Column(Boolean, nullable=False, default=False)
    counsel_or_council_confirmed = Column(Boolean, nullable=False, default=False)
    no_dispute_form4_signed = Column(Boolean, nullable=False, default=False)
    dispute_search_clear = Column(Boolean, nullable=False, default=False)
    no_forest_clearing_form5 = Column(Boolean, nullable=False, default=False)
    no_other_carbon_program = Column(Boolean, nullable=False, default=False)
    baseline_residue_use = Column(String(64), nullable=False, default="open_burning")
    checklist_docs_json = Column(Text, nullable=True)  # maps doc #1..#21 -> artifact_id
    overlap_checked_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("project_id", "parcel_code", name="uq_biochar_parcel_proj_code"),
    )

    farmer = relationship("BiocharFarmerProfile", back_populates="parcels")


class BiocharAgreementRecord(Base):
    """
    Bilingual Bangla + English Farmer Agreement (Annex A) & Form 3 FPIC Consent Record.
    Golden Rule: cannot be signed until farmer file_check_status == 'APPROVED'.
    Strictly covers residue supply & carbon benefit assignment (never transfers/leases land).
    """
    __tablename__ = "biochar_agreement_record"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("dmrv_project.id", ondelete="CASCADE"), nullable=False, index=True)
    farmer_id = Column(String(36), ForeignKey("biochar_farmer_profile.id", ondelete="CASCADE"), nullable=False, index=True)
    parcel_id = Column(String(36), ForeignKey("biochar_land_parcel.id", ondelete="CASCADE"), nullable=False, index=True)
    template_version = Column(String(32), nullable=False, default="BOICHITRA-ANNEX-A-V1-BN-EN")
    fpic_meeting_date = Column(Date, nullable=False)
    fpic_language = Column(String(64), nullable=False, default="Bangla / Local CHT Language")
    fpic_cooling_off_days = Column(Integer, nullable=False)  # must be >= 3 per Guide Sec 4 step 7
    fpic_decision = Column(String(24), nullable=False)  # AGREES | DECLINES | NEEDS_MORE_TIME
    signed_date = Column(Date, nullable=False)
    signing_method = Column(String(32), nullable=False, default="SIGNATURE")  # SIGNATURE | THUMBPRINT_READ_ALOUD
    witness_1_name = Column(String(255), nullable=False)
    witness_2_name = Column(String(255), nullable=False)
    benefit_share_pct = Column(Float, nullable=False)
    residue_floor_bdt_per_tonne = Column(Float, nullable=False, default=0.0)
    term_years = Column(Integer, nullable=False, default=10)
    no_land_transfer_clause = Column(Boolean, nullable=False, default=True)
    irrevocable_carbon_rights_assigned = Column(Boolean, nullable=False, default=True)
    grievance_channel_explained = Column(Boolean, nullable=False, default=True)
    signed_agreement_artifact_id = Column(String(36), ForeignKey("dmrv_evidence_artifact.id"), nullable=True)
    agreement_sha256 = Column(String(64), nullable=False)
    created_by = Column(String(128), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)

    farmer = relationship("BiocharFarmerProfile", back_populates="agreements")


class BiocharFeedstockLot(Base):
    __tablename__ = "biochar_feedstock_lot"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("dmrv_project.id", ondelete="CASCADE"), nullable=False, index=True)
    period_id = Column(String(36), ForeignKey("dmrv_monitoring_period.id", ondelete="SET NULL"), nullable=True, index=True)
    farmer_id = Column(String(36), ForeignKey("biochar_farmer_profile.id", ondelete="RESTRICT"), nullable=False, index=True)
    parcel_id = Column(String(36), ForeignKey("biochar_land_parcel.id", ondelete="RESTRICT"), nullable=False, index=True)
    lot_code = Column(String(64), nullable=False)
    feedstock_type = Column(String(64), nullable=False)  # paddy_straw | pineapple_leaf | bamboo_residue
    delivery_date = Column(Date, nullable=False)
    wet_mass_kg = Column(Float, nullable=False)
    moisture_pct = Column(Float, nullable=False)
    dry_mass_kg = Column(Float, nullable=False)
    transport_km = Column(Float, nullable=False, default=0.0)
    contamination_free = Column(Boolean, nullable=False, default=True)
    land_use_change_free = Column(Boolean, nullable=False, default=True)
    load_receipt_artifact_id = Column(String(36), ForeignKey("dmrv_evidence_artifact.id"), nullable=True)
    recorded_by = Column(String(128), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("project_id", "lot_code", name="uq_biochar_lot_proj_code"),
    )


class BiocharPyrolysisBatch(Base):
    __tablename__ = "biochar_pyrolysis_batch"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("dmrv_project.id", ondelete="CASCADE"), nullable=False, index=True)
    period_id = Column(String(36), ForeignKey("dmrv_monitoring_period.id", ondelete="SET NULL"), nullable=True, index=True)
    feedstock_lot_id = Column(String(36), ForeignKey("biochar_feedstock_lot.id", ondelete="RESTRICT"), nullable=False, index=True)
    batch_serial = Column(String(64), nullable=False, unique=True, index=True)  # QR traceable serial ID
    kiln_id = Column(String(64), nullable=False)
    start_ts = Column(DateTime, nullable=False)
    end_ts = Column(DateTime, nullable=False)
    min_temp_c = Column(Float, nullable=False)
    peak_temp_c = Column(Float, nullable=False)
    mean_temp_c = Column(Float, nullable=False)
    residence_time_min = Column(Integer, nullable=False)
    input_dry_kg = Column(Float, nullable=False)
    output_biochar_dry_kg = Column(Float, nullable=False)
    yield_ratio = Column(Float, nullable=False)
    syngas_flared_verified = Column(Boolean, nullable=False, default=True)
    aux_fuel_liters = Column(Float, nullable=False, default=0.0)
    grid_kwh = Column(Float, nullable=False, default=0.0)
    thermocouple_artifact_id = Column(String(36), ForeignKey("dmrv_evidence_artifact.id"), nullable=True)
    recorded_by = Column(String(128), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)


class BiocharLabCertificate(Base):
    __tablename__ = "biochar_lab_certificate"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("dmrv_project.id", ondelete="CASCADE"), nullable=False, index=True)
    batch_id = Column(String(36), ForeignKey("biochar_pyrolysis_batch.id", ondelete="CASCADE"), nullable=False, index=True)
    lab_name = Column(String(255), nullable=False)
    iso_17025_accred_no = Column(String(128), nullable=False)
    sample_qr_code = Column(String(64), nullable=False)
    analysis_date = Column(Date, nullable=False)
    organic_carbon_pct = Column(Float, nullable=False)
    h_c_org_molar_ratio = Column(Float, nullable=False)
    o_c_org_molar_ratio = Column(Float, nullable=True)
    ash_pct = Column(Float, nullable=True)
    ph = Column(Float, nullable=True)
    ec_ds_m = Column(Float, nullable=True)
    moisture_pct = Column(Float, nullable=False, default=0.0)
    heavy_metals_pass = Column(Boolean, nullable=False)
    pah_pass = Column(Boolean, nullable=False)
    cert_artifact_id = Column(String(36), ForeignKey("dmrv_evidence_artifact.id"), nullable=True)
    recorded_by = Column(String(128), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)


class BiocharSoilApplication(Base):
    __tablename__ = "biochar_soil_application"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("dmrv_project.id", ondelete="CASCADE"), nullable=False, index=True)
    period_id = Column(String(36), ForeignKey("dmrv_monitoring_period.id", ondelete="SET NULL"), nullable=True, index=True)
    batch_id = Column(String(36), ForeignKey("biochar_pyrolysis_batch.id", ondelete="RESTRICT"), nullable=False, index=True)
    parcel_id = Column(String(36), ForeignKey("biochar_land_parcel.id", ondelete="RESTRICT"), nullable=False, index=True)
    applied_mass_dry_kg = Column(Float, nullable=False)
    application_rate_t_ha = Column(Float, nullable=False)
    soil_temp_c = Column(Float, nullable=False, default=25.0)
    applied_at = Column(DateTime, nullable=False)
    gps_lat = Column(Float, nullable=False)
    gps_lng = Column(Float, nullable=False)
    before_photo_id = Column(String(36), ForeignKey("dmrv_evidence_artifact.id"), nullable=True)
    mixing_photo_id = Column(String(36), ForeignKey("dmrv_evidence_artifact.id"), nullable=True)
    after_photo_id = Column(String(36), ForeignKey("dmrv_evidence_artifact.id"), nullable=True)
    recipient_consent_id = Column(String(36), ForeignKey("dmrv_evidence_artifact.id"), nullable=True)
    recorded_by = Column(String(128), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)

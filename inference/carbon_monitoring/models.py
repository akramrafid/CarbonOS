from sqlalchemy import Column, String, Float, Boolean, DateTime, Date, ForeignKey, Integer, Text
from sqlalchemy.orm import relationship
from .database import Base
import datetime
import uuid

def generate_uuid():
    return str(uuid.uuid4())

class AnalysisJob(Base):
    __tablename__ = 'farmers_ai_analysisjob'

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(100), nullable=True)
    organization_id = Column(String(64), nullable=True, index=True)
    status = Column(String(50), default='pending')
    polygon_geojson = Column(Text, nullable=False)
    analysis_type = Column(String(50), default='ndvi')
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    processing_time = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    # Relationships
    result = relationship("CarbonResult", uselist=False, back_populates="job", cascade="all, delete-orphan")
    layers = relationship("SatelliteLayer", back_populates="job", cascade="all, delete-orphan")
    reports = relationship("CarbonReport", back_populates="job", cascade="all, delete-orphan")
    baseline = relationship("BaselineAssessment", uselist=False, back_populates="job", cascade="all, delete-orphan")


class CarbonResult(Base):
    __tablename__ = 'farmers_ai_carbonresult'

    id = Column(String(36), primary_key=True, default=generate_uuid)
    job_id = Column(String(36), ForeignKey('farmers_ai_analysisjob.id', ondelete='CASCADE'), unique=True, nullable=False)
    estimated_biomass = Column(Float, nullable=False)
    estimated_carbon = Column(Float, nullable=False)
    tonnes_co2e = Column(Float, nullable=False)
    avg_ndvi = Column(Float, nullable=False)
    forest_area_ha = Column(Float, nullable=False)
    confidence = Column(Float, nullable=True)  # NULL since P01: no calibrated confidence exists
    satellite_sources = Column(String(255), default='Sentinel-2')
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # --- Prediction interval (part a) ---
    # Nullable: older rows predate this column and legitimately have no interval.
    # Never backfill these with a guess - NULL means "not computed", not zero.
    biomass_lower_90 = Column(Float, nullable=True)
    biomass_upper_90 = Column(Float, nullable=True)
    carbon_lower_90 = Column(Float, nullable=True)
    carbon_upper_90 = Column(Float, nullable=True)
    interval_method = Column(String(50), nullable=True)  # e.g. 'rf_tree_quantile'

    # --- Multi-pool carbon stock vector (Sprint 2: IPCC Tier-3 / Verra VM0047) ---
    forest_stratum = Column(String(50), default="SUNDARBANS_MANGROVE", nullable=True)
    carbon_agb_tc_ha = Column(Float, nullable=True)  # Aboveground Biomass Carbon (tC/ha)
    carbon_bgb_tc_ha = Column(Float, nullable=True)  # Belowground Biomass Carbon (tC/ha)
    carbon_soc_tc_ha = Column(Float, nullable=True)  # Soil Organic Carbon (tC/ha)

    # --- Verra VM0047 Conformal Uncertainty & Precision Deductions (Sprint 4) ---
    relative_margin_of_error = Column(Float, nullable=True)
    verra_precision_discount_pct = Column(Float, nullable=True)
    conservative_creditable_tco2e = Column(Float, nullable=True)

    # Optional convenient fields for parcels and JSON bundles
    parcel_id = Column(String(255), nullable=True)
    biomass_agb_mg_ha = Column(Float, nullable=True)
    biomass_bgb_mg_ha = Column(Float, nullable=True)
    indices_json = Column(Text, nullable=True)
    interval_json = Column(Text, nullable=True)

    job = relationship("AnalysisJob", back_populates="result")
    provenance = relationship("EstimateProvenance", uselist=False, back_populates="result", cascade="all, delete-orphan")
    verification_tasks = relationship("VerificationTask", back_populates="result", cascade="all, delete-orphan")

    @property
    def analysis_date(self):
        return self.created_at


class GroundTruthPlot(Base):
    """
    Part (b): real field measurements used to calibrate/validate the model.
    Every row here should represent an actual person who went to an actual
    location and measured actual trees - this table is what makes the model's
    accuracy claims real rather than asserted.
    """
    __tablename__ = 'carbon_mrv_groundtruthplot'

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(100), nullable=True)
    organization_id = Column(String(64), nullable=True, index=True)
    plot_name = Column(String(255), nullable=False)
    location_lat = Column(Float, nullable=False)
    location_lng = Column(Float, nullable=False)
    plot_radius_m = Column(Float, default=15.0)  # field plot radius used for the measurement
    measured_biomass_mg_ha = Column(Float, nullable=False)
    measured_carbon_tc_ha = Column(Float, nullable=False)
    measurement_date = Column(Date, nullable=False)
    measurement_method = Column(String(100), nullable=False)  # e.g. 'destructive_sampling', 'allometric_field_inventory'
    collected_by = Column(String(255), nullable=False)
    notes = Column(Text, nullable=True)
    # Set true once this plot has been consumed by a successful recalibration run,
    # so re-running calibration doesn't need to guess what's new.
    used_in_training = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class EstimateProvenance(Base):
    """
    Part (c): immutable, hash-chained provenance record for every carbon estimate.
    This is the artifact you hand a VVB auditor - it answers "prove this number
    came from what you say it came from" without them having to trust the UI.

    Immutability is enforced at the application layer: no update/resolve/delete
    endpoint is ever exposed for this table (see router.py). In production,
    additionally revoke UPDATE/DELETE grants on this table for the app's DB role.
    """
    __tablename__ = 'carbon_mrv_estimateprovenance'

    id = Column(String(36), primary_key=True, default=generate_uuid)
    result_id = Column(String(36), ForeignKey('farmers_ai_carbonresult.id', ondelete='CASCADE'), unique=True, nullable=False)

    data_source = Column(String(20), nullable=False)  # 'gee_live' or 'simulated' - never fudge this
    satellite_scene_ids = Column(Text, nullable=True)  # JSON list of Sentinel-2 system:index values
    gedi_tree_height_source = Column(String(50), nullable=False)  # honest label, see satellite.py

    model_type = Column(String(20), nullable=False)  # 'random_forest' or 'xgboost'
    model_version = Column(String(50), nullable=False)  # bumped by calibration.py on each promoted retrain
    model_trained_on = Column(String(50), nullable=False)  # 'synthetic-v1' or 'real-plots-blend-vN'

    feature_vector_json = Column(Text, nullable=False)  # exact inputs used, for full reproducibility
    geolocation_lat = Column(Float, nullable=False)
    geolocation_lng = Column(Float, nullable=False)

    record_hash = Column(String(64), nullable=False)       # sha256 of this record's own content
    previous_hash = Column(String(64), nullable=False)      # sha256 of the prior record, or 'GENESIS'
    chain_index = Column(Integer, nullable=True, index=True)
    quantification_snapshot_json = Column(Text, nullable=True)  # canonical JSON of CarbonResult/Baseline/AOI hash
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    result = relationship("CarbonResult", back_populates="provenance")
    signatures = relationship("ValidatorSignature", back_populates="provenance_record", cascade="all, delete-orphan")



class SatelliteLayer(Base):
    __tablename__ = 'farmers_ai_satellitelayer'

    id = Column(String(36), primary_key=True, default=generate_uuid)
    job_id = Column(String(36), ForeignKey('farmers_ai_analysisjob.id', ondelete='CASCADE'), nullable=False)
    layer_type = Column(String(50), nullable=False)
    layer_url = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    job = relationship("AnalysisJob", back_populates="layers")


class UploadedBoundary(Base):
    __tablename__ = 'farmers_ai_uploadedboundary'

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(100), nullable=True)
    organization_id = Column(String(64), nullable=True, index=True)
    name = Column(String(255), nullable=False)
    file_type = Column(String(50), nullable=False)
    boundary_data = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class CarbonReport(Base):
    __tablename__ = 'farmers_ai_carbonreport'

    id = Column(String(36), primary_key=True, default=generate_uuid)
    job_id = Column(String(36), ForeignKey('farmers_ai_analysisjob.id', ondelete='CASCADE'), nullable=False)
    project_name = Column(String(255), nullable=False)
    report_type = Column(String(50), nullable=False)
    file_path = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    job = relationship("AnalysisJob", back_populates="reports")


class CarbonAlert(Base):
    __tablename__ = 'farmers_ai_carbonalert'

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(100), nullable=True)
    organization_id = Column(String(64), nullable=True, index=True)
    alert_type = Column(String(100), nullable=False)
    severity = Column(String(50), nullable=False)
    location_lat = Column(Float, nullable=False)
    location_lng = Column(Float, nullable=False)
    message = Column(Text, nullable=False)
    suggested_action = Column(Text, nullable=False)
    is_resolved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class BaselineAssessment(Base):
    """
    Sprint 3: Dynamic Synthetic Control Baseline & Leakage Monitoring (Verra VM0047).
    Records pre-intervention donor pool weights, counterfactual carbon trajectory,
    leakage belt buffer deductions, and non-permanence buffer pool withholding.
    """
    __tablename__ = 'carbon_mrv_baselineassessment'

    id = Column(String(36), primary_key=True, default=generate_uuid)
    job_id = Column(String(36), ForeignKey('farmers_ai_analysisjob.id', ondelete='CASCADE'), unique=True, nullable=False)
    
    baseline_method = Column(String(50), default="synthetic_control_abadie")
    donor_pool_count = Column(Integer, default=10)
    pre_treatment_rmse = Column(Float, nullable=False)
    weights_json = Column(Text, nullable=False)  # JSON dictionary of donor_id -> weight
    
    historical_trajectory_json = Column(Text, nullable=False)  # JSON of pre/post project vs synthetic baseline
    counterfactual_carbon_tc_ha = Column(Float, nullable=False)
    # simulated | measured_imagery | unknown (stored before the origin was recorded)
    data_origin = Column(String(32), nullable=False, default="unknown", server_default="unknown")
    # Withdrawn in P01: old values are kept, new rows leave them NULL and no endpoint returns them.
    gross_additionality_tco2e = Column(Float, nullable=True)
    
    # 10 km Leakage Belt Monitoring
    leakage_belt_area_ha = Column(Float, nullable=False)
    leakage_deduction_tco2e = Column(Float, nullable=True)
    leakage_risk_rating = Column(String(20), nullable=True)
    
    # Non-Permanence Risk Buffer Pool (Verra AFOLU)
    buffer_deduction_pct = Column(Float, nullable=True)
    buffer_withheld_tco2e = Column(Float, nullable=True)
    net_creditable_tco2e = Column(Float, nullable=True)
    
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
 
    job = relationship("AnalysisJob", back_populates="baseline")


class VerificationTask(Base):
    """
    dMRV v2: Uncertainty-Tiered Monitoring (Treeconomy pattern).
    Triggered when satellite prediction interval relative width exceeds threshold (e.g. > 0.35).
    Dispatches a targeted second verification tier (drone survey or field visit).
    """
    __tablename__ = 'carbon_mrv_verificationtask'

    id = Column(String(36), primary_key=True, default=generate_uuid)
    result_id = Column(String(36), ForeignKey('farmers_ai_carbonresult.id', ondelete='CASCADE'), nullable=False)
    status = Column(String(50), default='pending')  # 'pending', 'assigned', 'completed', 'cancelled'
    assigned_to = Column(String(255), nullable=True)
    verification_method = Column(String(50), default='drone_survey')  # 'drone_survey' or 'field_visit'
    due_date = Column(Date, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    result = relationship("CarbonResult", back_populates="verification_tasks")
    drone_result = relationship("DroneSurveyResult", uselist=False, back_populates="task", cascade="all, delete-orphan")

    @property
    def surveys(self):
        return [self.drone_result] if self.drone_result else []

    @property
    def carbon_result(self):
        return self.result


class DroneSurveyResult(Base):
    """
    dMRV v2: High-resolution drone survey verification payload.
    Feeds back into recalibration alongside GroundTruthPlot data.
    Must carry data_source and collected_by to prevent unaudited backdoors.
    """
    __tablename__ = 'carbon_mrv_dronesurveyresult'

    id = Column(String(36), primary_key=True, default=generate_uuid)
    verification_task_id = Column(String(36), ForeignKey('carbon_mrv_verificationtask.id', ondelete='CASCADE'), unique=True, nullable=False)
    measured_biomass_mg_ha = Column(Float, nullable=False)
    measured_carbon_tc_ha = Column(Float, nullable=False)
    survey_date = Column(Date, nullable=False)
    drone_platform = Column(String(255), default='DJI Matrice 300 RTK + Multispectral LiDAR')
    raw_imagery_path = Column(Text, nullable=True)
    collected_by = Column(String(255), nullable=False)  # Organization / Operator
    data_source = Column(String(50), default='drone_survey', nullable=False)
    notes = Column(Text, nullable=True)
    used_in_training = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    task = relationship("VerificationTask", back_populates="drone_result")

    @property
    def verification_task(self):
        return self.task


class ValidatorSignature(Base):
    """
    dMRV v2: Multi-Validator Cryptographic Trust Layer (Open Forest Protocol pattern).
    Independent human validators co-sign the EstimateProvenance record_hash using Ed25519.
    Distinguishes 'hash-chain intact' from 'independently verified'.
    """
    __tablename__ = 'carbon_mrv_validatorsignature'

    id = Column(String(36), primary_key=True, default=generate_uuid)
    provenance_record_id = Column(String(36), ForeignKey('carbon_mrv_estimateprovenance.id', ondelete='CASCADE'), nullable=False)
    validator_id = Column(String(100), nullable=False)
    validator_name = Column(String(255), nullable=False)
    validator_organization = Column(String(255), nullable=False)
    validator_public_key = Column(String(128), nullable=False)  # Hex-encoded Ed25519 public key
    signature = Column(String(256), nullable=False)  # Hex-encoded Ed25519 signature of record_hash
    comments = Column(Text, nullable=True)
    signed_at = Column(DateTime, default=datetime.datetime.utcnow)

    provenance_record = relationship("EstimateProvenance", back_populates="signatures")


class AccreditedValidator(Base):
    """
    Accredited VVB / Designated Operational Entity (DOE) public-key trust registry.
    Prevents self-asserted public keys from satisfying validator quorum.
    """
    __tablename__ = 'carbon_mrv_accreditedvalidator'

    id = Column(String(36), primary_key=True, default=generate_uuid)
    validator_id = Column(String(100), nullable=False, unique=True, index=True)
    validator_name = Column(String(255), nullable=False)
    validator_organization = Column(String(255), nullable=False)
    public_key_hex = Column(String(128), nullable=False, unique=True)
    accreditation_standard = Column(String(100), default="Verra VVB / ISO 14065", nullable=False)
    registered_by_sub = Column(String(128), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    revoked_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

# Register Phase P2.0 universal dMRV spine models on Base.metadata
from . import project_models  # noqa: E402,F401
# Register Phase P2.1 Boichitra Biochar models on Base.metadata
from . import biochar_models  # noqa: E402,F401
# Register Phase P2.2 Forestry ARR/Mangrove models on Base.metadata
from . import forestry_models  # noqa: E402,F401
# Register Phase P2.3 Grouped Factory Solar models on Base.metadata
from . import solar_models  # noqa: E402,F401

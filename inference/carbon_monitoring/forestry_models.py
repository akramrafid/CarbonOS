"""
Phase P2.2 — Forest Department ARR (Verra VM0047) & Mangrove (Verra VM0033) Models.
Implements strata, permanent sample plots, tree-level measurements (Chave 2014 / Komiyama),
deadwood/litter quadrats, depth-wise soil cores (0-100 cm) with VM0033 salinity/redox hydrology,
and multi-epoch removal deltas (standing stock alone = 0 creditable).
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


class ForestryStratum(Base):
    __tablename__ = "forestry_stratum"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("dmrv_project.id", ondelete="CASCADE"), nullable=False, index=True)
    stratum_code = Column(String(64), nullable=False)
    stratum_name = Column(String(255), nullable=False)
    # ARR_UPLAND | ARR_HILL | SUNDARBANS_MANGROVE | COASTAL_CHAR
    eco_zone = Column(String(48), nullable=False)
    # CHAVE_2014 | KOMIYAMA_MANGROVE | BD_LOCAL
    allometric_model = Column(String(32), nullable=False)
    area_ha = Column(Float, nullable=False)
    root_to_shoot_ratio = Column(Float, nullable=False, default=0.24)
    carbon_fraction = Column(Float, nullable=False, default=0.47)
    buffer_pool_pct = Column(Float, nullable=False, default=18.0)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("project_id", "stratum_code", name="uq_forestry_stratum_proj_code"),
    )

    plots = relationship("ForestrySamplePlot", back_populates="stratum", cascade="all, delete-orphan")


class ForestrySamplePlot(Base):
    __tablename__ = "forestry_sample_plot"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("dmrv_project.id", ondelete="CASCADE"), nullable=False, index=True)
    period_id = Column(String(36), ForeignKey("dmrv_monitoring_period.id", ondelete="CASCADE"), nullable=False, index=True)
    stratum_id = Column(String(36), ForeignKey("forestry_stratum.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_code = Column(String(64), nullable=False)
    measurement_date = Column(Date, nullable=False)
    center_lat = Column(Float, nullable=False)
    center_lng = Column(Float, nullable=False)
    gps_accuracy_m = Column(Float, nullable=False, default=2.0)
    plot_radius_m = Column(Float, nullable=False, default=15.0)
    qa_remeasurement = Column(Boolean, nullable=False, default=False)
    deadwood_tc_ha = Column(Float, nullable=False, default=0.0)
    litter_tc_ha = Column(Float, nullable=False, default=0.0)
    # VM0033 Mangrove hydrology parameters
    tidal_regime = Column(String(32), nullable=True)  # DIURNAL | SEMIDIURNAL | INTERTIDAL
    porewater_salinity_ppt = Column(Float, nullable=True)
    redox_eh_mv = Column(Float, nullable=True)
    water_table_cm = Column(Float, nullable=True)
    field_sheet_artifact_id = Column(String(36), ForeignKey("dmrv_evidence_artifact.id"), nullable=True)
    recorded_by = Column(String(128), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("period_id", "plot_code", name="uq_forestry_plot_period_code"),
    )

    stratum = relationship("ForestryStratum", back_populates="plots")
    trees = relationship("ForestryPlotTree", back_populates="plot", cascade="all, delete-orphan")
    soil_cores = relationship("ForestrySoilCore", back_populates="plot", cascade="all, delete-orphan")


class ForestryPlotTree(Base):
    __tablename__ = "forestry_plot_tree"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    plot_id = Column(String(36), ForeignKey("forestry_sample_plot.id", ondelete="CASCADE"), nullable=False, index=True)
    tree_tag = Column(String(32), nullable=False)
    species = Column(String(128), nullable=False)
    dbh_cm = Column(Float, nullable=False)  # Diameter at 1.3 m
    height_m = Column(Float, nullable=False)
    wood_density_g_cm3 = Column(Float, nullable=False, default=0.62)
    live_status = Column(String(24), nullable=False, default="LIVE")  # LIVE | STANDING_DEAD
    decay_class = Column(Integer, nullable=True)  # 1 | 2 | 3 if STANDING_DEAD
    subplot_radius_m = Column(Float, nullable=True)  # optional nested circular subplot radius
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)

    plot = relationship("ForestrySamplePlot", back_populates="trees")


class ForestrySoilCore(Base):
    __tablename__ = "forestry_soil_core"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    plot_id = Column(String(36), ForeignKey("forestry_sample_plot.id", ondelete="CASCADE"), nullable=False, index=True)
    sample_qr_code = Column(String(64), nullable=False)
    depth_interval_cm = Column(String(24), nullable=False)  # 0-15 | 15-30 | 30-50 | 50-100
    depth_thickness_cm = Column(Float, nullable=False)
    bulk_density_g_cm3 = Column(Float, nullable=False)
    organic_carbon_pct = Column(Float, nullable=False)
    # CHN_DRY_COMBUSTION | LOI_CALIBRATED | LOI_UNCALIBRATED
    analysis_method = Column(String(32), nullable=False, default="CHN_DRY_COMBUSTION")
    acid_pretreated = Column(Boolean, nullable=False, default=True)
    is_blind_duplicate = Column(Boolean, nullable=False, default=False)
    lab_iso_17025_id = Column(String(128), nullable=True)
    cert_artifact_id = Column(String(36), ForeignKey("dmrv_evidence_artifact.id"), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)

    plot = relationship("ForestrySamplePlot", back_populates="soil_cores")


class ForestryEpochDelta(Base):
    """
    Immutable persisted multi-epoch net removal record linking baseline/prior period t0 -> current period t1.
    Standing stock alone (without epoch delta) is never creditable.
    """
    __tablename__ = "forestry_epoch_delta"

    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(64), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("dmrv_project.id", ondelete="CASCADE"), nullable=False, index=True)
    baseline_period_id = Column(String(36), ForeignKey("dmrv_monitoring_period.id", ondelete="RESTRICT"), nullable=False, index=True)
    current_period_id = Column(String(36), ForeignKey("dmrv_monitoring_period.id", ondelete="RESTRICT"), nullable=False, index=True)
    methodology_code = Column(String(32), nullable=False)
    elapsed_years = Column(Float, nullable=False)
    delta_project_tco2e = Column(Float, nullable=False)
    delta_baseline_tco2e = Column(Float, nullable=False, default=0.0)
    non_co2_emissions_tco2e = Column(Float, nullable=False, default=0.0)
    leakage_tco2e = Column(Float, nullable=False, default=0.0)
    buffer_withheld_tco2e = Column(Float, nullable=False, default=0.0)
    uncertainty_deduction_tco2e = Column(Float, nullable=False, default=0.0)
    net_draft_removals_tco2e = Column(Float, nullable=False)
    rme_90_pct = Column(Float, nullable=True)
    breakdown_json = Column(Text, nullable=False)
    computed_by = Column(String(128), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)

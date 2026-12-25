"""
Phase P2.2 — Forest Department ARR (VM0047) & Mangrove (VM0033) FastAPI Router (/api/dmrv/v2/forestry).
"""
import datetime
import json
import os
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .auth import CarbonUser, require_permission
from .database import get_db
from .forestry_engine import (
    compute_and_record_epoch_delta,
    compute_period_standing_stock,
    create_sample_plot,
    create_stratum,
    run_spatial_block_cv,
)
from .forestry_models import ForestryEpochDelta, ForestryStratum
from .spine_service import _get_project_scoped

router = APIRouter(prefix="/api/dmrv/v2/forestry", tags=["Forestry ARR & Mangrove dMRV"])


class CreateStratumRequest(BaseModel):
    stratum_code: str = Field(..., min_length=2, max_length=64)
    stratum_name: str = Field(..., min_length=2, max_length=255)
    eco_zone: str = Field(..., description="ARR_UPLAND | ARR_HILL | SUNDARBANS_MANGROVE | COASTAL_CHAR")
    allometric_model: str = Field(..., description="CHAVE_2014 | KOMIYAMA_MANGROVE | BD_LOCAL")
    area_ha: float = Field(..., gt=0)
    root_to_shoot_ratio: float = Field(0.24, gt=0, le=1.5)
    carbon_fraction: Optional[float] = Field(None, gt=0.2, le=0.6)
    buffer_pool_pct: Optional[float] = Field(None, ge=0, le=100, description="From the risk rating of this project. Nothing is assumed when it is not stated")


class TreeInput(BaseModel):
    tree_tag: Optional[str] = None
    species: str
    dbh_cm: float = Field(..., gt=0)
    height_m: float = Field(..., gt=0)
    wood_density_g_cm3: float = Field(0.62, gt=0.1, le=1.5)
    live_status: str = "LIVE"
    decay_class: Optional[int] = Field(None, ge=1, le=3)
    subplot_radius_m: Optional[float] = Field(None, gt=0)


class SoilCoreInput(BaseModel):
    sample_qr_code: str
    depth_interval_cm: str
    depth_thickness_cm: float = Field(..., gt=0, le=200)
    bulk_density_g_cm3: float = Field(..., gt=0, le=2.6)
    organic_carbon_pct: float = Field(..., ge=0, le=60)
    analysis_method: str = "CHN_DRY_COMBUSTION"
    acid_pretreated: bool = True
    is_blind_duplicate: bool = False
    lab_iso_17025_id: Optional[str] = None
    cert_artifact_id: Optional[str] = None


class CreatePlotRequest(BaseModel):
    period_id: str
    stratum_id: str
    plot_code: str = Field(..., min_length=2, max_length=64)
    measurement_date: datetime.date
    center_lat: float
    center_lng: float
    gps_accuracy_m: float = Field(2.0, gt=0)
    plot_radius_m: float = Field(15.0, gt=0)
    qa_remeasurement: bool = False
    deadwood_tc_ha: float = Field(0.0, ge=0)
    litter_tc_ha: float = Field(0.0, ge=0)
    tidal_regime: Optional[str] = None
    porewater_salinity_ppt: Optional[float] = None
    redox_eh_mv: Optional[float] = None
    water_table_cm: Optional[float] = None
    field_sheet_artifact_id: Optional[str] = None
    trees: List[TreeInput] = Field(default_factory=list)
    soil_cores: List[SoilCoreInput] = Field(default_factory=list)


class ComputeEpochDeltaRequest(BaseModel):
    baseline_period_id: str
    current_period_id: str
    delta_baseline_tco2e: float = Field(..., ge=0)  # not stated is not zero
    leakage_tco2e: float = Field(..., ge=0)


class SpatialCvRow(BaseModel):
    lat: float
    lng: float
    observed_tc_ha: float
    predicted_tc_ha: float


class SpatialCvRequest(BaseModel):
    block_deg: float = Field(0.05, gt=0.001, le=5.0)
    plots: List[SpatialCvRow]


@router.post("/projects/{project_id}/strata", status_code=201)
def api_create_stratum(
    project_id: str,
    body: CreateStratumRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("write")),
):
    st = create_stratum(
        db=db, user=user, project_id=project_id, stratum_code=body.stratum_code,
        stratum_name=body.stratum_name, eco_zone=body.eco_zone, allometric_model=body.allometric_model,
        area_ha=body.area_ha, root_to_shoot_ratio=body.root_to_shoot_ratio,
        carbon_fraction=body.carbon_fraction, buffer_pool_pct=body.buffer_pool_pct,
    )
    return {
        "id": st.id, "stratum_code": st.stratum_code, "eco_zone": st.eco_zone,
        "allometric_model": st.allometric_model, "area_ha": st.area_ha,
        "carbon_fraction": st.carbon_fraction, "buffer_pool_pct": st.buffer_pool_pct,
    }


@router.get("/projects/{project_id}/strata")
def api_list_strata(
    project_id: str,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("read")),
):
    proj = _get_project_scoped(db, user, project_id)
    rows = db.query(ForestryStratum).filter(ForestryStratum.project_id == proj.id).all()
    return {
        "strata": [
            {
                "id": st.id, "stratum_code": st.stratum_code, "stratum_name": st.stratum_name,
                "eco_zone": st.eco_zone, "allometric_model": st.allometric_model, "area_ha": st.area_ha,
            }
            for st in rows
        ]
    }


@router.post("/projects/{project_id}/plots", status_code=201)
def api_create_plot(
    project_id: str,
    body: CreatePlotRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("write")),
):
    plot = create_sample_plot(
        db=db, user=user, project_id=project_id, period_id=body.period_id, stratum_id=body.stratum_id,
        plot_code=body.plot_code, measurement_date=body.measurement_date,
        center_lat=body.center_lat, center_lng=body.center_lng, gps_accuracy_m=body.gps_accuracy_m,
        plot_radius_m=body.plot_radius_m, qa_remeasurement=body.qa_remeasurement,
        deadwood_tc_ha=body.deadwood_tc_ha, litter_tc_ha=body.litter_tc_ha,
        tidal_regime=body.tidal_regime, porewater_salinity_ppt=body.porewater_salinity_ppt,
        redox_eh_mv=body.redox_eh_mv, water_table_cm=body.water_table_cm,
        field_sheet_artifact_id=body.field_sheet_artifact_id,
        trees=[t.model_dump() for t in body.trees],
        soil_cores=[c.model_dump() for c in body.soil_cores],
    )
    return {
        "id": plot.id, "plot_code": plot.plot_code, "period_id": plot.period_id,
        "stratum_id": plot.stratum_id, "tree_count": len(plot.trees), "soil_core_count": len(plot.soil_cores),
    }


@router.get("/projects/{project_id}/periods/{period_id}/standing-stock")
def api_standing_stock(
    project_id: str,
    period_id: str,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("read")),
):
    return compute_period_standing_stock(db, user, project_id, period_id)


def no_removal_figure(user: CarbonUser = Depends(require_permission("write"))):  # who asks comes first, then the answer
    """Withheld (P08): these deductions are not those of VM0047 v1.1 or VM0033 v2.1, and the baseline is a number the caller types in."""
    if os.getenv("CARBON_RESEARCH_MODEL") != "1":
        raise HTTPException(409, "Not creditable: this calculation does not follow a methodology in force", headers={"X-Error-Code": "NO_TESTED_MODEL"})


@router.post("/projects/{project_id}/epoch-deltas", status_code=201, dependencies=[Depends(no_removal_figure)])
def api_compute_epoch_delta(
    project_id: str,
    body: ComputeEpochDeltaRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("write")),
):
    rec = compute_and_record_epoch_delta(
        db=db, user=user, project_id=project_id,
        baseline_period_id=body.baseline_period_id, current_period_id=body.current_period_id,
        delta_baseline_tco2e=body.delta_baseline_tco2e, leakage_tco2e=body.leakage_tco2e,
    )
    return {
        "id": rec.id,
        "project_id": rec.project_id,
        "methodology_code": rec.methodology_code,
        "elapsed_years": rec.elapsed_years,
        "delta_project_tco2e": rec.delta_project_tco2e,
        "delta_baseline_tco2e": rec.delta_baseline_tco2e,
        "non_co2_emissions_tco2e": rec.non_co2_emissions_tco2e,
        "leakage_tco2e": rec.leakage_tco2e,
        "buffer_withheld_tco2e": rec.buffer_withheld_tco2e,
        "uncertainty_deduction_tco2e": rec.uncertainty_deduction_tco2e,
        "net_draft_removals_tco2e": rec.net_draft_removals_tco2e,
        "rme_90_pct": rec.rme_90_pct,
        "breakdown": json.loads(rec.breakdown_json),
    }


@router.post("/spatial-cv")
def api_spatial_cv(
    body: SpatialCvRequest,
    user: CarbonUser = Depends(require_permission("read")),
):
    return run_spatial_block_cv([r.model_dump() for r in body.plots], block_deg=body.block_deg)

"""
Phase P2.3 — Grouped Factory Solar FastAPI Router (/api/dmrv/v2/solar).
"""
import datetime
import json
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends
from pydantic import AwareDatetime, BaseModel, Field, FiniteFloat, field_validator
from sqlalchemy.orm import Session

from .auth import CarbonUser, require_permission
from .database import get_db
from .solar_engine import (
    metered_generation,
    create_grouped_program,
    ingest_generation_intervals,
    register_factory_instance,
)

router = APIRouter(prefix="/api/dmrv/v2/solar", tags=["Grouped Factory Solar dMRV"])


class CreateProgramRequest(BaseModel):
    ef_grid_cm_tco2e_mwh: float = Field(..., gt=0, le=2.0)
    grid_factor_source_ref: str = Field(..., min_length=3)
    max_instance_kwp: float = Field(15000.0, gt=0)
    earliest_commissioning_date: Optional[datetime.date] = None
    grid_region: str = "BD-NATIONAL"
    ef_grid_om_tco2e_mwh: Optional[float] = None
    ef_grid_bm_tco2e_mwh: Optional[float] = None
    grid_factor_kind: str = "combined_margin"
    requires_prior_consideration: bool = True


class RegisterInstanceRequest(BaseModel):
    cpa_code: str = Field(..., min_length=2, max_length=64)
    factory_legal_name: str = Field(..., min_length=2, max_length=255)
    installed_kwp: float = Field(..., gt=0)
    commissioning_date: datetime.date
    inverter_model: str
    meter_serial: str
    calibration_expiry_date: datetime.date
    carbon_rights_assigned: bool
    no_irec_or_rec_declaration: bool
    no_buyer_scope3_double_claim: bool
    no_other_carbon_registry: bool
    trade_license_no: Optional[str] = None
    esg_facility_id: Optional[str] = None
    ownership_model: str = "FACTORY_OWNED"
    grid_connection_type: str = "NET_METERING"
    meter_accuracy_class: str = "IEC_62053_22_0.5S"
    calibration_cert_artifact_id: Optional[str] = None
    sld_artifact_id: Optional[str] = None
    prior_consideration_artifact_id: Optional[str] = None
    gps_lat: Optional[float] = None
    gps_lng: Optional[float] = None


class GenerationIntervalItem(BaseModel):
    """The times need a zone (…Z or …+06:00) and are stored in UTC. source_type is what the person who sends it says; nothing here has checked a device."""
    interval_start_utc: AwareDatetime
    interval_end_utc: AwareDatetime
    net_mwh: FiniteFloat = Field(..., ge=0)
    inverter_mwh: Optional[FiniteFloat] = Field(None, ge=0)
    irradiance_wm2: Optional[FiniteFloat] = Field(None, ge=0)
    cumulative_meter_kwh: Optional[FiniteFloat] = Field(None, ge=0)
    source_type: str = Field("SMART_METER_CSV", max_length=32)
    device_signature_hex: Optional[str] = None

    @field_validator("device_signature_hex")
    @classmethod
    def no_unchecked_signature(cls, value):
        if value is not None:  # until P09 any text was stored here and never checked
            raise ValueError("Signatures are not accepted here: this entrance cannot check them")
        return value


class IngestIntervalsRequest(BaseModel):
    period_id: Optional[str] = None
    records: List[GenerationIntervalItem] = Field(..., min_length=1)


@router.post("/projects/{project_id}/program", status_code=201)
def api_create_program(
    project_id: str,
    body: CreateProgramRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("write")),
):
    prog = create_grouped_program(
        db=db, user=user, project_id=project_id,
        ef_grid_cm_tco2e_mwh=body.ef_grid_cm_tco2e_mwh,
        grid_factor_source_ref=body.grid_factor_source_ref,
        max_instance_kwp=body.max_instance_kwp,
        earliest_commissioning_date=body.earliest_commissioning_date,
        grid_region=body.grid_region,
        ef_grid_om_tco2e_mwh=body.ef_grid_om_tco2e_mwh,
        ef_grid_bm_tco2e_mwh=body.ef_grid_bm_tco2e_mwh,
        grid_factor_kind=body.grid_factor_kind,
        requires_prior_consideration=body.requires_prior_consideration,
    )
    return {
        "id": prog.id,
        "project_id": prog.project_id,
        "methodology_code": prog.methodology_code,
        "max_instance_kwp": prog.max_instance_kwp,
        "ef_grid_cm_tco2e_mwh": prog.ef_grid_cm_tco2e_mwh,
        "grid_factor_kind": prog.grid_factor_kind,
    }


@router.post("/projects/{project_id}/instances", status_code=201)
def api_register_instance(
    project_id: str,
    body: RegisterInstanceRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("write")),
):
    inst = register_factory_instance(
        db=db, user=user, project_id=project_id,
        cpa_code=body.cpa_code, factory_legal_name=body.factory_legal_name,
        installed_kwp=body.installed_kwp, commissioning_date=body.commissioning_date,
        inverter_model=body.inverter_model, meter_serial=body.meter_serial,
        calibration_expiry_date=body.calibration_expiry_date,
        carbon_rights_assigned=body.carbon_rights_assigned,
        no_irec_or_rec_declaration=body.no_irec_or_rec_declaration,
        no_buyer_scope3_double_claim=body.no_buyer_scope3_double_claim,
        no_other_carbon_registry=body.no_other_carbon_registry,
        trade_license_no=body.trade_license_no, esg_facility_id=body.esg_facility_id,
        ownership_model=body.ownership_model, grid_connection_type=body.grid_connection_type,
        meter_accuracy_class=body.meter_accuracy_class,
        calibration_cert_artifact_id=body.calibration_cert_artifact_id,
        sld_artifact_id=body.sld_artifact_id,
        prior_consideration_artifact_id=body.prior_consideration_artifact_id,
        gps_lat=body.gps_lat, gps_lng=body.gps_lng,
    )
    return {
        "id": inst.id,
        "cpa_code": inst.cpa_code,
        "factory_legal_name": inst.factory_legal_name,
        "installed_kwp": inst.installed_kwp,
        "inclusion_status": inst.inclusion_status,
        "inclusion_deficiencies": json.loads(inst.inclusion_deficiencies_json) if inst.inclusion_deficiencies_json else [],
        "vvb_risk_tier": inst.vvb_risk_tier,
    }


@router.post("/instances/{instance_id}/intervals", status_code=201)
def api_ingest_intervals(
    instance_id: str,
    body: IngestIntervalsRequest,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("write")),
):
    return ingest_generation_intervals(
        db=db,
        user=user,
        instance_id=instance_id,
        records=[r.model_dump() for r in body.records],
        period_id=body.period_id,
    )


@router.get("/projects/{project_id}/calculate")
def api_calculate_solar(
    project_id: str,
    period_id: Optional[str] = None,
    db: Session = Depends(get_db),
    user: CarbonUser = Depends(require_permission("read")),
):
    return metered_generation(
        db=db,
        user=user,
        project_id=project_id,
        period_id=period_id,
    )

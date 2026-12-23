"""HTTP layer for Climate Intelligence (mounted under /api/esg). Rules are in climate_service and climate_alerts."""
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from . import climate_alerts as alerts
from . import climate_service as service
from .auth import Principal, require
from .capabilities import capability
from .climate_series import TARGETS
from .climate_tables import ALERT_CATEGORIES, ALERT_SEVERITIES, ALERT_STATUSES, ClimateAlert, ClimateForecast
from .database import get_db
from .ledger_router import Limit, Offset, _list, out, run
from .ratelimit import limited

router = APIRouter(prefix="/climate", tags=["Climate Intelligence"])
Target, Horizon = Literal[TARGETS], Literal[1, 3, 6, 12]
Status, Severity, Category = Literal[ALERT_STATUSES], Literal[ALERT_SEVERITIES], Literal[ALERT_CATEGORIES]


class ForecastIn(BaseModel):
    target: Target
    horizon: Horizon
    facility_id: Optional[str] = Field(None, max_length=36)
    data_sha256: Optional[str] = Field(None, pattern=r"^[0-9a-f]{64}$")  # of the forecast the person saw


class ActionIn(BaseModel):
    comment: Optional[str] = Field(None, max_length=2000)
    evidence_document_id: Optional[str] = Field(None, max_length=36)
    assigned_to: Optional[str] = Field(None, max_length=255)


@router.get("/models")
def models(p: Principal = Depends(require("read"))):
    """The model registry with versions, evidence, metrics and limits. Changed only by a reviewed change of the code."""
    return {**service.REGISTRY, "capabilities": [capability("climate_forecast"), capability("climate_anomalies")]}


@router.get("/forecast")
def forecast(target: Target, horizon: int = Query(6), facility_id: Optional[str] = Query(None, max_length=36),
             p: Principal = Depends(limited("calculate", "read")), db: Session = Depends(get_db)):
    """A forecast, or the reasons why there is none. Stores nothing."""
    if horizon not in service.cf.HORIZONS:
        run(_refuse_horizon)
    return run(service.compute, db, p, target, horizon, facility_id)


def _refuse_horizon():
    raise service.CodedError(422, "UNKNOWN_HORIZON", "Forecasts reach 1, 3, 6 or 12 months ahead")


@router.post("/forecasts", status_code=201)
def save_forecast(body: ForecastIn, response: Response, p: Principal = Depends(limited("calculate", "write")), db: Session = Depends(get_db)):
    """Keep this forecast unchanged, to compare it later with what was approved. Asking twice gives the same row."""
    row, created = run(service.save, db, p, **body.model_dump())
    response.status_code = 201 if created else 200
    return {**{k: v for k, v in out(row).items() if k != "content"}, "created": created}


@router.get("/forecasts")
def list_forecasts(limit: int = Limit, offset: int = Offset, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    listing = _list(db, ClimateForecast, p, limit, offset, order=(ClimateForecast.created_at.desc(), ClimateForecast.id))
    return {**listing, "items": [{k: v for k, v in r.items() if k != "content"} for r in listing["items"]]}


@router.get("/forecasts/{forecast_id}")
def get_forecast(forecast_id: str, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return run(service.detail, db, p, forecast_id)


@router.get("/review")
def review(p: Principal = Depends(limited("calculate", "read")), db: Session = Depends(get_db)):
    """Diagnostics of data, saved forecasts and alerts, worked out when asked for."""
    return run(service.review, db, p)


@router.get("/alerts")
def list_alerts(status: Optional[Status] = None, severity: Optional[Severity] = None, category: Optional[Category] = None,
                facility_id: Optional[str] = Query(None, max_length=36), present: Optional[bool] = None, limit: int = Limit,
                offset: int = Offset, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    filters = [column == value for column, value in ((ClimateAlert.status, status), (ClimateAlert.severity, severity),
                                                     (ClimateAlert.category, category), (ClimateAlert.facility_id, facility_id),
                                                     (ClimateAlert.present, present)) if value is not None]
    last = service.last_check(db, p)
    return {**_list(db, ClimateAlert, p, limit, offset, *filters, order=alerts.ORDER),
            "last_check": last and {"at": last.created_at, "by": last.actor_sub, **last.data,
                                    "data_changed": last.data["data_sha256"] != alerts.data_sha256(db, p)}}


@router.post("/alerts/check")
def check_alerts(p: Principal = Depends(limited("calculate", "write")), db: Session = Depends(get_db)):
    """Run the rules over the approved records now."""
    return run(alerts.check, db, p)


@router.get("/alerts/{alert_id}")
def get_alert(alert_id: str, p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    found = run(alerts.detail, db, p, alert_id)
    keep = ("id", "facility_id", "activity_type", "activity_start", "activity_end", "quantity", "unit", "quantity_raw", "unit_raw", "meter_ref",
            "source_ref", "source_document_id", "status", "created_by", "reviewed_by")
    return {**found, "alert": out(found["alert"]), "records": [{k: v for k, v in out(r).items() if k in keep} for r in found["records"]]}


@router.post("/alerts/{alert_id}/{alert_action}")
def act_on_alert(alert_id: str, alert_action: Literal["acknowledge", "investigate", "comment", "resolve", "dismiss", "reopen"],
                 body: ActionIn = ActionIn(), p: Principal = Depends(require("read")), db: Session = Depends(get_db)):
    return out(run(alerts.act, db, p, alert_id, alert_action, **body.model_dump()))

"""HTTP layer of meters (mounted under /api/esg/meters). Rules are in meter_registry, meter_entrance, meter_views and meter_incidents."""
import datetime as dt
import os
from typing import Annotated, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from . import demo, demo_seed, meter_entrance as entrance, meter_incidents as incidents, meter_registry as registry, meter_retention as retention, meter_simulator as simulator, meter_time, meter_views as views, meter_watch as watch
from .auth import Principal, require
from .database import get_db
from .ledger import _get, _need
from .ledger_router import Limit, Offset, out as ledger_out, run
from .meter_energy import KINDS
from .meter_tables import Calibration, Device, DeviceKey, MeterPoint, MeterSetting
from .models import ESGMembership
from .ratelimit import limited

router = APIRouter(prefix="/meters", tags=["Meters"])
Id = Annotated[str, Field(max_length=36)]
Name = Annotated[str, Field(min_length=1, max_length=120)]
Why = Annotated[str, Field(min_length=3, max_length=2000)]
Number = Annotated[str, Field(pattern=r"^-?\d{1,12}(\.\d{1,6})?$")]  # digits as text: no rounding on the way
Origin = Literal["PHYSICAL", "SIMULATED"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


# --- the entrance: a gateway with its key, no person -------------------------------------------------------------------

async def _body(request: Request) -> bytes:
    """The bytes as sent, cut off as soon as they are too many. In production a key never travels over an open line unnoticed: the scheme
    is that of the connection, or what a proxy named in FORWARDED_ALLOW_IPS reports."""
    if os.getenv("ESG_ENV") == "production" and request.url.scheme != "https":
        raise HTTPException(403, "Readings are taken over HTTPS only", headers={"X-Error-Code": "HTTPS_NEEDED"})
    out = bytearray()
    async for part in request.stream():
        out += part
        if len(out) > entrance.MOST_BYTES:
            raise HTTPException(413, "The message is too large", headers={"X-Error-Code": "MESSAGE_TOO_LARGE"})
    return bytes(out)


@router.post("/readings", openapi_extra={"requestBody": {"required": True, "content": {"application/json": {"schema": {"type": "object"}}}}})
def readings(request: Request, body: bytes = Depends(_body), db: Session = Depends(get_db)):
    """One message of a gateway. Contract: docs/carbonos-v4/p09/09_INGESTION_INTERFACE.md."""
    h = request.headers
    try:
        return run(entrance.receive, db, h.get("authorization"), h.get("x-batch"), h.get("x-sent-at"), h.get("x-signature"), body)
    except HTTPException as e:
        if e.status_code in (429, 503):
            e.headers = {**(e.headers or {}), "Retry-After": "60"}
        raise
    except DBAPIError as e:  # nothing was stored, or it is not known: the gateway keeps the batch and sends it again
        db.rollback()
        if not e.connection_invalidated and type(e).__name__ not in ("OperationalError", "InterfaceError"):
            raise
        raise HTTPException(503, "The readings could not be stored; send this batch again", headers={"X-Error-Code": "TRY_AGAIN", "Retry-After": "60"}) from None


# --- register --------------------------------------------------------------------------------------------------------------

class DeviceIn(Strict):
    facility_id: Id
    origin: Origin
    role: Literal["GATEWAY", "METER"]
    gateway_id: Optional[Id] = None
    name: Name
    maker: Name
    model: Name
    serial: Name
    firmware: Optional[Annotated[str, Field(max_length=60)]] = None


class MoveIn(Strict):
    state: Literal["IN_SERVICE", "PAUSED", "REMOVED"]
    reason: Why


class KeyIn(Strict):
    days: int = Field(90, ge=1, le=registry.KEY_DAYS)
    public_key: Optional[Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]] = None


class WhyIn(Strict):
    reason: Why


class PointIn(Strict):
    facility_id: Id
    code: str = Field(pattern=r"^[A-Za-z0-9._-]{1,60}$")
    name: Annotated[str, Field(min_length=1, max_length=200)]
    kind: Literal[tuple(KINDS)]
    unit: Annotated[str, Field(max_length=10)]
    origin: Origin


class SettingContent(Strict):
    every_s: int = Field(ge=1, le=86400)
    ratio: Optional[Number] = None
    transformer_pct: Optional[Number] = None
    digits: Optional[int] = Field(None, ge=1, le=18)
    most: Optional[Number] = None
    least: Optional[Number] = None
    step: Optional[Number] = None
    stuck_after_s: Optional[int] = Field(None, ge=60, le=30 * 86400)
    high: Optional[Number] = None
    low: Optional[Number] = None
    idle: Optional[Number] = None
    unusual: bool = False
    days_off: List[Annotated[int, Field(ge=0, le=6)]] = Field(default_factory=list, max_length=7)
    opens: Optional[int] = Field(None, ge=0, le=23)
    closes: Optional[int] = Field(None, ge=1, le=24)
    holidays: List[Annotated[str, Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d)$|^\d{4}-(0[13-9]|1[0-2])-30$|^\d{4}-(0[13578]|1[02])-31$")]] = Field(default_factory=list, max_length=100)
    meter_ref: Optional[Annotated[str, Field(max_length=100)]] = None


class SettingIn(Strict):
    valid_from: dt.datetime
    device_id: Id
    parent_id: Optional[Id] = None
    content: SettingContent
    reason: Why


class DecisionIn(Strict):
    approve: bool
    comment: Why


class TestPoint(Strict):
    reference: Number
    shown: Number


class CalibrationIn(Strict):
    calibrated_on: dt.date
    valid_until: dt.date
    laboratory: Annotated[str, Field(min_length=1, max_length=200)]
    certificate_no: Annotated[str, Field(min_length=1, max_length=100)]
    evidence_id: Id
    points: List[TestPoint] = Field(default_factory=list, max_length=50)
    uncertainty_pct: Optional[Number] = None


@router.get("/kinds")
def kinds(p: Principal = Depends(require("read", facility=True))):
    return {k: {"nature": v.nature, "base": v.base, "units": list(v.units), "supply": v.supply} for k, v in KINDS.items()}


@router.get("/overview")
def overview(facility_id: Optional[str] = Query(None, max_length=36), p: Principal = Depends(require("read", facility=True)), db: Session = Depends(get_db)):
    return run(views.overview, db, p, facility_id)


@router.post("/devices", status_code=201)
def create_device(body: DeviceIn, p: Principal = Depends(require("write", facility=True)), db: Session = Depends(get_db)):
    return views.device_out(run(registry.create_device, db, p, body.model_dump()))


@router.get("/devices/{device_id}")
def device(device_id: str, p: Principal = Depends(require("read", facility=True)), db: Session = Depends(get_db)):
    d = run(_get, db, Device, p, device_id)
    certificates = db.query(Calibration).filter(Calibration.organization_id == p.organization_id, Calibration.device_id == d.id).order_by(Calibration.calibrated_on.desc()).all()
    keys = db.query(DeviceKey).filter(DeviceKey.organization_id == p.organization_id, DeviceKey.device_id == d.id).order_by(DeviceKey.created_at.desc()).all()
    decided = registry.decisions(db, p, [c.id for c in certificates])
    return {**views.device_out(d), "simulated": d.origin == "SIMULATED", "health": views.device_health(db, p, [d]).get(d.id), "keys": [_key(k) for k in keys],
            "calibrations": [{**_calibration(c), "state": decided[c.id].action if c.id in decided else "WAITING"} for c in certificates],
            "history": [incidents.event_out(e) for e in run(registry.history, db, p, d.id)]}


def _key(k):  # never the hash
    return {**{c: getattr(k, c) for c in ("id", "device_id", "last4", "created_by", "revoked_by")}, "signs": bool(k.public_key), "usable": registry.usable_key(k),
            **{c: meter_time.stored(getattr(k, c)).isoformat() if getattr(k, c) else None for c in ("created_at", "expires_at", "revoked_at")}}


def _calibration(c):
    return {k: getattr(c, k) for k in ("id", "device_id", "calibrated_on", "valid_until", "laboratory", "certificate_no", "evidence_id", "points", "created_by")} | {
        "uncertainty_pct": views.text(c.uncertainty_pct)}


@router.post("/devices/{device_id}/state")
def move_device(device_id: str, body: MoveIn, p: Principal = Depends(require("read", facility=True)), db: Session = Depends(get_db)):
    return views.device_out(run(registry.move_device, db, p, device_id, body.state, body.reason))


@router.post("/devices/{device_id}/keys", status_code=201)
def create_key(device_id: str, body: KeyIn, response: Response, p: Principal = Depends(require("admin")), db: Session = Depends(get_db)):
    row, key = run(registry.create_key, db, p, device_id, body.days, body.public_key)
    response.headers["Cache-Control"] = "no-store"
    return {**_key(row), "key": key}


@router.post("/keys/{key_id}/revoke")
def revoke_key(key_id: str, body: WhyIn, p: Principal = Depends(require("admin")), db: Session = Depends(get_db)):
    return _key(run(registry.revoke_key, db, p, key_id, body.reason))


@router.post("/devices/{device_id}/calibrations", status_code=201)
def create_calibration(device_id: str, body: CalibrationIn, p: Principal = Depends(require("write", facility=True)), db: Session = Depends(get_db)):
    return _calibration(run(registry.create_calibration, db, p, device_id, body.model_dump()))


@router.post("/calibrations/{calibration_id}/decision")
def decide_calibration(calibration_id: str, body: DecisionIn, p: Principal = Depends(require("review", facility=True)), db: Session = Depends(get_db)):
    return _calibration(run(registry.decide, db, p, "CALIBRATION", calibration_id, body.approve, body.comment))


@router.post("/points", status_code=201)
def create_point(body: PointIn, p: Principal = Depends(require("write", facility=True)), db: Session = Depends(get_db)):
    return views.point_out(run(registry.create_point, db, p, body.model_dump()))


@router.get("/points/{point_id}")
def point(point_id: str, p: Principal = Depends(require("read", facility=True)), db: Session = Depends(get_db)):
    row = run(_get, db, MeterPoint, p, point_id)
    settings = db.query(MeterSetting).filter(MeterSetting.organization_id == p.organization_id, MeterSetting.point_id == row.id).order_by(MeterSetting.version.desc()).all()
    decided = registry.decisions(db, p, [s.id for s in settings])
    return {**views.point_out(row), "simulated": row.origin == "SIMULATED",
            "settings": [views.setting_out(s, decided[s.id].action if s.id in decided else "WAITING") for s in settings], "history": [incidents.event_out(e) for e in run(registry.history, db, p, row.id)]}


@router.post("/points/{point_id}/settings", status_code=201)
def propose_setting(point_id: str, body: SettingIn, p: Principal = Depends(require("write", facility=True)), db: Session = Depends(get_db)):
    if body.valid_from.tzinfo is None:
        raise HTTPException(422, "The time needs its zone", headers={"X-Error-Code": "TIME_WITHOUT_ZONE"})
    return views.setting_out(run(registry.propose_setting, db, p, point_id, {**body.model_dump(exclude={"content"}), "content": body.content.model_dump(exclude_none=True)}), "WAITING")


@router.post("/settings/{setting_id}/decision")
def decide_setting(setting_id: str, body: DecisionIn, p: Principal = Depends(require("review", facility=True)), db: Session = Depends(get_db)):
    return views.setting_out(run(registry.decide, db, p, "SETTING", setting_id, body.approve, body.comment), "APPROVED" if body.approve else "REJECTED")


# --- what the readings say ---------------------------------------------------------------------------------------------------

@router.get("/points/{point_id}/report")
def report(point_id: str, start: dt.date, end: dt.date, step: Literal["quarter", "hour", "day"] = "hour", p: Principal = Depends(limited("map", "read", facility=True)), db: Session = Depends(get_db)):
    return run(views.point_report, db, p, point_id, start, end, step)


@router.get("/points/{point_id}/unusual")
def unusual(point_id: str, start: dt.date, end: dt.date, p: Principal = Depends(limited("map", "read", facility=True)), db: Session = Depends(get_db)):
    return run(views.unusual_report, db, p, point_id, start, end)


@router.get("/points/{point_id}/readings")
def raw(point_id: str, start: dt.datetime, end: dt.datetime, limit: int = Query(200, ge=1, le=2000), p: Principal = Depends(limited("map", "read", facility=True)), db: Session = Depends(get_db)):
    if start.tzinfo is None or end.tzinfo is None:
        raise HTTPException(422, "The time needs its zone", headers={"X-Error-Code": "TIME_WITHOUT_ZONE"})
    return run(views.raw_readings, db, p, point_id, start, end, limit)


@router.get("/balance")
def balance(facility_id: str = Query(max_length=36), start: dt.date = Query(), end: dt.date = Query(), p: Principal = Depends(limited("calculate", "read", facility=True)), db: Session = Depends(get_db)):
    return run(views.balance, db, p, facility_id, start, end)


@router.get("/bills")
def bills(facility_id: Optional[str] = Query(None, max_length=36), p: Principal = Depends(limited("calculate", "read", facility=True)), db: Session = Depends(get_db)):
    return run(views.bills, db, p, facility_id)


class DraftIn(Strict):
    period_id: Id
    start: dt.date
    end: dt.date


@router.post("/points/{point_id}/draft", status_code=201)
def draft(point_id: str, body: DraftIn, p: Principal = Depends(require("write", facility=True)), db: Session = Depends(get_db)):
    return ledger_out(run(views.draft_activity, db, p, point_id, body.period_id, body.start, body.end))


# --- incidents ------------------------------------------------------------------------------------------------------------------

class IncidentIn(Strict):
    action: Literal["comment", "acknowledge", "investigate", "resolve", "dismiss", "reopen"]
    comment: Optional[Annotated[str, Field(max_length=2000)]] = None
    assigned_to: Optional[Annotated[str, Field(max_length=255)]] = None
    outcome: Optional[Literal["DEFECT_CONFIRMED", "DATA_FAULT", "EXPECTED", "NOT_EXPLAINED"]] = None
    evidence_document_id: Optional[Id] = None


@router.get("/incidents")
def list_incidents(facility_id: Optional[str] = Query(None, max_length=36), subject_id: Optional[str] = Query(None, max_length=36), only_open: bool = False, limit: int = Limit,
                   offset: int = Offset, p: Principal = Depends(require("read", facility=True)), db: Session = Depends(get_db)):
    return run(incidents.listing, db, p, facility_id, subject_id, only_open, limit, offset)


@router.post("/incidents/check")
def check_incidents(p: Principal = Depends(limited("calculate", "write", facility=True)), db: Session = Depends(get_db)):
    return run(incidents.check, db, p)


@router.get("/incidents/{incident_id}")
def incident(incident_id: str, p: Principal = Depends(require("read", facility=True)), db: Session = Depends(get_db)):
    return run(incidents.detail, db, p, incident_id)


@router.post("/incidents/{incident_id}")
def act(incident_id: str, body: IncidentIn, p: Principal = Depends(require("read", facility=True)), db: Session = Depends(get_db)):
    done = run(incidents.act, db, p, incident_id, body.action, body.comment, body.assigned_to, body.outcome, body.evidence_document_id)
    return run(incidents.detail, db, p, done.id)


# --- checks by a timer ---------------------------------------------------------------------------------------------------------

class FacilityIn(Strict):
    facility_id: Id


class WatchIn(Strict):
    enabled: bool
    every_minutes: int = Field(15, ge=5, le=1440)
    quiet_minutes: int = Field(240, ge=0, le=10080)
    notify_from: Literal["high", "medium", "low", "none"] = "high"


@router.get("/watch/{facility_id}")
def watch_status(facility_id: str, p: Principal = Depends(require("read", facility=True)), db: Session = Depends(get_db)):
    return run(watch.status, db, p, facility_id)


@router.put("/watch/{facility_id}")
def set_watch(facility_id: str, body: WatchIn, p: Principal = Depends(require("write", facility=True)), db: Session = Depends(get_db)):
    run(watch.configure, db, p, facility_id, body.model_dump())
    return run(watch.status, db, p, facility_id)


# --- how long readings are kept: for the whole organization, so closed to people of single facilities --------------------------------

class PolicyIn(Strict):
    archive_after_days: Optional[int] = Field(None, ge=7, le=36500)
    keep_days: Optional[int] = Field(None, ge=1825, le=36500)
    hold: bool = False
    reason: Why


@router.get("/retention")
def retention_overview(p: Principal = Depends(limited("calculate", "read")), db: Session = Depends(get_db)):
    return run(retention.overview, db, p)


@router.post("/retention/policies", status_code=201)
def propose_policy(body: PolicyIn, p: Principal = Depends(require("admin")), db: Session = Depends(get_db)):
    return retention.policy_out(run(retention.propose, db, p, body.model_dump()))


@router.post("/retention/policies/{retention_id}/decision")
def decide_policy(retention_id: str, body: DecisionIn, p: Principal = Depends(require("review")), db: Session = Depends(get_db)):
    return retention.policy_out(run(retention.decide, db, p, retention_id, body.approve, body.comment))


@router.post("/retention/archives", status_code=201)
def create_archive(body: FacilityIn, p: Principal = Depends(limited("plan", "admin")), db: Session = Depends(get_db)):
    return retention.archive_out(run(retention.create_archive, db, p, body.facility_id))


@router.get("/retention/archives/{archive_id}")
def verify_archive(archive_id: str, p: Principal = Depends(limited("calculate", "read")), db: Session = Depends(get_db)):
    return run(retention.verify_archive, db, p, archive_id)


# --- simulation ------------------------------------------------------------------------------------------------------------------

@router.post("/simulation", status_code=201)
def simulate(body: FacilityIn, p: Principal = Depends(limited("plan", "write")), db: Session = Depends(get_db)):
    """Load the invented factory into a demonstration workspace. The demonstration's own people do it, so that the history shows two of them."""
    run(_need, p, "write")
    if not p.is_demo:
        raise HTTPException(403, "Simulated devices exist only in a demonstration workspace", headers={"X-Error-Code": "SIMULATION_ONLY_IN_DEMO"})
    owner = db.query(ESGMembership).filter(ESGMembership.organization_id == p.organization_id, ESGMembership.role == "org_owner").first().user_sub
    who = lambda person, role: Principal(sub=demo_seed.subject(owner, person), organization_id=p.organization_id, role=role, is_demo=True, is_platform_operator=False)
    roles = demo_seed.fixture()["people"]
    db.commit()  # nothing is held while waiting for the turn
    with demo.one_load_at_a_time(db):
        return run(simulator.install, db, *(who(x, roles[x]) for x in ("owner", "contributor", "reviewer")), body.facility_id)

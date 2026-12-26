"""
Evidence of a carbon project is never typed: it is a pointer to a record of another section, with what that record said on the day.

`resolve` reads the source and answers three questions: what is it, where does it come from, and may it count. Simulated readings,
example data, forecasts, plans, estimates and anything a second person has not accepted never count, whoever links them.
`changed` compares the source of today with the fingerprint taken when it was linked.
"""
import datetime as dt
import re
from contextlib import contextmanager
from decimal import Decimal

from . import meter_views
from .climate_tables import ClimateForecast
from .compliance_service import sha
from .compliance_tables import ComplianceRecord, ComplianceReview
from .decarb_tables import DecarbScenario
from .evidence_service import CodedError
from .geo_tables import GeoRecord, GeoReview
from .ledger import _get
from .ledger_models import ActivityRecord, Bill, BillValue, CalculationRun, EvidenceDocument, ReportingPeriod, ReportSnapshot
from .meter_tables import Calibration, Device, MeterPoint

SOURCES = ("INVENTORY", "ACTIVITY", "BILL", "DOCUMENT", "FORECAST", "PLAN", "COMPLIANCE", "GEO", "FIELD", "METER", "CALIBRATION")
WHOLE = ("INVENTORY", "FORECAST", "PLAN", "COMPLIANCE", "GEO", "FIELD")  # about the whole organization: closed to people who are limited to facilities
KINDS = {"GEO": ("SCENE", "RESULT", "REPORT"), "FIELD": ("FIELD",)}  # an outline of land is a statement and no observation
USABLE = "USABLE"
FITNESS = (USABLE, "SIMULATED", "EXAMPLE_DATA", "NOT_ACCEPTED_YET", "FORECAST_NOT_MEASURED", "PLAN_NOT_MEASURED", "ESTIMATED", "TIME_MISSING", "NOT_CALIBRATED", "NO_LONGER_VALID")
MOST_DAYS = 366


def _file(name):
    """The name a person gave the file, without the fingerprint that the storage puts in front of it."""
    return re.sub(r"^[0-9a-f]{64}_", "", name or "")


def _text(v):
    return format(v, "f") if isinstance(v, Decimal) else v


def _figure(key, value, unit):
    return {"key": key, "value": _text(value), "unit": unit}


def _last(db, principal, model, column, record_id, when):
    row = db.query(model).filter(model.organization_id == principal.organization_id, column == record_id).order_by(when.desc(), model.id.desc()).first()
    return row.decision if row else None


def _inventory(db, p, i, *_):
    r = _get(db, ReportSnapshot, p, i)
    period = _get(db, ReportingPeriod, p, r.period_id)
    run = _get(db, CalculationRun, p, r.calculation_run_id)
    return dict(label=f"{period.name}, revision {r.revision}", first=period.start_date, last=period.end_date, sha256=r.content_sha256, nature="CALCULATED", state="LOCKED", fitness=USABLE,
                versions={"methodology": run.methodology_version, "input": run.input_sha256}, figures=[_figure("scope1", run.scope1_kg, "kgCO2e"), _figure("scope2_location", run.scope2_location_kg, "kgCO2e")])


@contextmanager
def loaded(db, principal, contents):
    """Read the sources that a project has many of in one question each, instead of one question for every piece of evidence."""
    known = {}
    for source, model in (("ACTIVITY", ActivityRecord), ("DOCUMENT", EvidenceDocument)):
        ids = {c["source_id"] for c in contents if c["source"] == source}
        if ids:
            known.update({(model, r.id): r for r in db.query(model).filter(model.organization_id == principal.organization_id, model.id.in_(ids)).populate_existing()})
    db.info["carbon_sources"] = known
    try:
        yield
    finally:
        db.info.pop("carbon_sources")


def _one(db, model, p, i):
    return db.info.get("carbon_sources", {}).get((model, i)) or _get(db, model, p, i)


def _activity(db, p, i, *_):
    r = _one(db, ActivityRecord, p, i)
    fit = "NOT_ACCEPTED_YET" if r.status != "APPROVED" else "ESTIMATED" if r.data_quality in ("estimated", "default") else USABLE
    if r.status in ("REJECTED", "SUPERSEDED"):
        fit = "NO_LONGER_VALID"
    content = {k: getattr(r, k) for k in ("activity_type", "quantity", "unit", "activity_start", "activity_end", "facility_id", "source_document_id", "data_quality", "status")}
    return dict(label=r.activity_type, facility_id=r.facility_id, first=r.activity_start, last=r.activity_end, sha256=sha(content), nature="MEASURED", state=r.status, fitness=fit,
                figures=[_figure(r.activity_type, r.quantity, r.unit)], versions={"quality": r.data_quality})


def _bill(db, p, i, *_):
    r = _get(db, Bill, p, i)
    linked = db.query(BillValue.activity_id).filter(BillValue.organization_id == p.organization_id, BillValue.bill_id == r.id, BillValue.activity_id.isnot(None))
    rows = db.query(ActivityRecord).filter(ActivityRecord.organization_id == p.organization_id, ActivityRecord.id.in_(linked), ActivityRecord.status == "APPROVED").order_by(ActivityRecord.activity_start, ActivityRecord.id).all()
    return dict(label=_file(r.filename) or r.profile_key or "bill", facility_id=r.facility_id, first=min((a.activity_start for a in rows), default=None), last=max((a.activity_end for a in rows), default=None),
                sha256=sha({"file": r.document_sha256, "status": r.status, "amounts": [[a.activity_type, a.quantity, a.unit, a.activity_start, a.activity_end] for a in rows]}), nature="MEASURED", state=r.status,
                fitness=USABLE if r.status == "POSTED" and rows else "NOT_ACCEPTED_YET", figures=[_figure(a.activity_type, a.quantity, a.unit) for a in rows], versions={"layout": f"{r.profile_key} {r.profile_version}"})


def _document(db, p, i, *_):
    r = _one(db, EvidenceDocument, p, i)
    return dict(label=_file(r.filename) or r.document_type, facility_id=r.facility_id, sha256=r.sha256 or "", nature="DOCUMENT", state=r.status,
                fitness=USABLE if r.status == "APPROVED" else "NO_LONGER_VALID" if r.status in ("REJECTED", "SUPERSEDED", "ARCHIVED") else "NOT_ACCEPTED_YET", versions={"version": r.version, "type": r.document_type})


def _forecast(db, p, i, *_):
    r = _get(db, ClimateForecast, p, i)
    return dict(label=r.target, facility_id=r.facility_id, first=r.last_month, sha256=r.content_sha256, nature="FORECAST", state="SAVED", fitness="FORECAST_NOT_MEASURED", versions={"model": r.model_version})


def _plan(db, p, i, *_):
    r = _get(db, DecarbScenario, p, i)
    return dict(label=r.name, sha256=r.content_sha256, nature="PLAN", state=f"VERSION_{r.version}", fitness="PLAN_NOT_MEASURED", versions={"version": r.version})


def _compliance(db, p, i, *_):
    r = _get(db, ComplianceRecord, p, i)
    last = _last(db, p, ComplianceReview, ComplianceReview.record_id, r.id, ComplianceReview.reviewed_at)
    return dict(label=r.title, sha256=r.content_sha256, nature="DOCUMENT", state=last or "PREPARED", fitness=USABLE if last in ("REVIEWED", "APPROVED", "ACTIVE") else "NO_LONGER_VALID" if last in ("WITHDRAWN", "SUPERSEDED") else "NOT_ACCEPTED_YET",
                versions={"version": r.version})


def _geo(db, p, i, *_):
    r = _get(db, GeoRecord, p, i)
    last = _last(db, p, GeoReview, GeoReview.record_id, r.id, GeoReview.reviewed_at)
    day = r.observed_on
    return dict(label=r.title, first=day, last=day, sha256=r.content_sha256, nature={"SCENE": "OBSERVED", "FIELD": "MEASURED"}.get(r.kind, "CALCULATED"), state=last or "RECEIVED",
                fitness=USABLE if last in ("ACCEPTED_INTERNALLY", "EXTERNALLY_VERIFIED") else "NO_LONGER_VALID" if last == "REJECTED" else "NOT_ACCEPTED_YET", versions={"version": r.version, "class": r.data_class, "kind": r.kind})


def _meter(db, p, i, first, last):
    if first is None or last is None or not 0 <= (last - first).days < MOST_DAYS:
        raise CodedError(422, "DAYS_NEEDED", "Choose the first and the last day of the readings, at most one year")
    r = _get(db, MeterPoint, p, i)
    report = meter_views.point_report(db, p, r.id, first, last, "day")
    s, states = report["summary"] or {}, report["states"]
    unsafe = [k for k in ("SUSPECT", "INVALID", "NOT_CALIBRATED") if states.get(k)]
    fit = ("SIMULATED" if report["simulated"] else "TIME_MISSING" if not s.get("complete") else "NOT_CALIBRATED" if "NOT_CALIBRATED" in unsafe or not states.get("VALID") else USABLE)
    figures = [_figure(r.kind, s["total"], report["unit"])] if s.get("total") is not None else []
    return dict(label=r.name, facility_id=r.facility_id, first=first, last=last, nature="MEASURED", state=r.origin, fitness=fit, figures=figures, flags=unsafe,
                sha256=sha({"point": r.id, "first": first, "last": last, "summary": s, "states": states, "setting": report["setting"]}), versions={**report["versions"], "measured_share": s.get("measured_share")})


def _calibration(db, p, i, *_):
    r = _get(db, Calibration, p, i)
    device = _get(db, Device, p, r.device_id)
    paper = db.query(EvidenceDocument.status).filter(EvidenceDocument.organization_id == p.organization_id, EvidenceDocument.id == r.evidence_id).scalar()
    return dict(label=f"{device.name}: {r.certificate_no}", facility_id=device.facility_id, first=r.calibrated_on, last=r.valid_until, nature="DOCUMENT", state=paper or "NO_DOCUMENT",
                fitness="SIMULATED" if r.origin == "SIMULATED" else USABLE if paper == "APPROVED" else "NOT_ACCEPTED_YET",
                sha256=sha({k: getattr(r, k) for k in ("device_id", "calibrated_on", "valid_until", "laboratory", "certificate_no", "evidence_id", "points", "uncertainty_pct")}), versions={"laboratory": r.laboratory})


_READ = {"INVENTORY": _inventory, "ACTIVITY": _activity, "BILL": _bill, "DOCUMENT": _document, "FORECAST": _forecast, "PLAN": _plan, "COMPLIANCE": _compliance, "GEO": _geo, "FIELD": _geo, "METER": _meter, "CALIBRATION": _calibration}


def _day(v):
    return dt.date.fromisoformat(v) if isinstance(v, str) else v


def resolve(db, principal, source, source_id, first=None, last=None) -> dict:
    """What the source says now. In an example workspace nothing counts as evidence, not even a genuine satellite image."""
    if principal.facilities is not None and source in WHOLE:
        raise CodedError(403, "FACILITY_ACCESS_ONLY", "Your access is limited to single facilities")
    out = {"facility_id": None, "first": None, "last": None, "figures": [], "flags": [], **_READ[source](db, principal, source_id, _day(first), _day(last))}
    if source in KINDS and out["versions"]["kind"] not in KINDS[source]:
        raise CodedError(422, "WRONG_KIND_OF_SOURCE", "This record belongs to another kind of source")
    if principal.is_demo and out["fitness"] == USABLE:
        out["fitness"] = "EXAMPLE_DATA"
    return {"source": source, "source_id": source_id, **out}


def changed(db, principal, content) -> bool:
    """True when the source no longer says what was linked, or is gone."""
    try:
        return resolve(db, principal, content["source"], content["source_id"], content.get("asked_first"), content.get("asked_last"))["sha256"] != content["sha256"]
    except CodedError as e:
        if e.code == "FACILITY_ACCESS_ONLY":
            return False  # this reader may not look, which says nothing about the source
        return True
    except Exception as e:
        if getattr(e, "status", None) == 404:
            return True
        raise


def choices(db, principal, source, facility_id=None, most=100) -> list:
    """Records that can be linked, newest first. Names only: their content is read when one is chosen."""
    if principal.facilities is not None and source in WHOLE:
        raise CodedError(403, "FACILITY_ACCESS_ONLY", "Your access is limited to single facilities")
    model = {"INVENTORY": ReportSnapshot, "ACTIVITY": ActivityRecord, "BILL": Bill, "DOCUMENT": EvidenceDocument, "FORECAST": ClimateForecast, "PLAN": DecarbScenario, "COMPLIANCE": ComplianceRecord,
             "GEO": GeoRecord, "FIELD": GeoRecord, "METER": MeterPoint, "CALIBRATION": Calibration}[source]
    q = db.query(model).filter(model.organization_id == principal.organization_id)
    if source in KINDS:
        q = q.filter(GeoRecord.kind.in_(KINDS[source]))
    if source == "ACTIVITY":
        q = q.filter(ActivityRecord.status == "APPROVED")
    if facility_id and hasattr(model, "facility_id"):
        q = q.filter(model.facility_id == facility_id)
    name = {"ACTIVITY": lambda r: f"{r.activity_type}, {r.activity_start} to {r.activity_end}", "BILL": lambda r: _file(r.filename) or r.profile_key or r.id[:8],
            "DOCUMENT": lambda r: _file(r.filename) or r.document_type, "FORECAST": lambda r: r.target, "PLAN": lambda r: f"{r.name} ({r.version})", "COMPLIANCE": lambda r: r.title, "METER": lambda r: r.name, "CALIBRATION": lambda r: r.certificate_no}
    periods = {x.id: x.name for x in db.query(ReportingPeriod).filter(ReportingPeriod.organization_id == principal.organization_id)} if source == "INVENTORY" else {}
    label = (lambda r: f"{periods.get(r.period_id, '')}, revision {r.revision}") if source == "INVENTORY" else name.get(source, lambda r: r.title)
    return [{"id": r.id, "label": label(r)} for r in q.order_by(model.created_at.desc(), model.id).limit(most)]

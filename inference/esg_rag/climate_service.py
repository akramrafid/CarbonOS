"""
Forecasts for the product: history from climate_series, numbers from climate_forecast, one answer with everything a reader
needs to judge it. A forecast is an estimate. It never enters the ledger, and no ledger code reads it.

compute() writes nothing. save() stores one immutable copy that review() later compares with what was really approved.
"""
import datetime as dt
import hashlib
import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import climate_forecast as cf
from . import climate_series as cs
from .climate_tables import ClimateForecast
from .evidence_service import CodedError
from .ledger import _get, _jsonable, _need, _serialize, audit, canonical_json
from .ledger_models import AuditEvent

CONTRACT = "carbonos-prediction/1"
HERE = Path(__file__).resolve().parent
REGISTRY = json.loads((HERE / "climate_models.json").read_text(encoding="utf-8"))
MODELS = {m["id"]: m for m in REGISTRY["forecasting"]}
CANDIDATE = next(m["id"] for m in REGISTRY["forecasting"] if m["class"] == "validated_internal_candidate")
STALE_MONTHS = 3
REVIEWED = 100  # newest saved forecasts that review() looks at


@lru_cache(maxsize=None)
def file_sha256(name: str) -> str:
    return hashlib.sha256((HERE / name).read_bytes()).hexdigest()


def check_engine(model: dict) -> None:
    """The evaluation belongs to one exact version of the engine. Another version has not been evaluated."""
    if model["engine_sha256"] != file_sha256("climate_forecast.py") or model["engine"] != cf.ENGINE:
        raise CodedError(503, "MODEL_VERSION_MISMATCH", "The forecasting engine is not the version that was evaluated")


def version(model_id: str) -> str:
    m = MODELS[model_id]
    return f"{m['engine']}/{m['id']}@{m['version']}"


def _number(x):
    return None if x is None or not np.isfinite(x) else float(x)


def _clean(obj):
    """Numbers for JSON: no NaN and no numpy types."""
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, np.ndarray)):
        return [_clean(v) for v in obj]
    if isinstance(obj, (float, np.floating)):
        return _number(obj)
    return obj


def compute(db, principal, target: str, horizon: int, facility_id=None) -> dict:
    """The prediction-result contract, for a forecast as well as for a refusal."""
    _need(principal, "read")
    check_engine(MODELS[CANDIDATE])
    h = cs.build(db, principal, target, facility_id)
    longest = cf.longest_horizon(len(h["months"])) if not h["reasons"] else 0
    reasons, answer = list(h["reasons"]), None
    if not reasons and horizon > longest:
        reasons.append({"code": "HORIZON_TOO_LONG", "longest": longest, "have": len(h["months"]), "need": cf.MIN_MONTHS_YEAR})
    if not reasons:
        answer = cf.forecast(h["values"], horizon, CANDIDATE, known=h["known"])
        if not all(np.isfinite(answer[k]).all() for k in ("values", "low", "high")):
            reasons, answer = [{"code": "NO_INTERVAL", "need": cf.MIN_MISSES}], None
    model, origin = MODELS[answer["model"]] if answer else None, cs.data_origin(db, principal)
    months = h["months"]
    out = {
        "contract": CONTRACT, "kind": "MODEL_ESTIMATE", "status": "FORECAST" if answer else "DECLINED", "reasons": reasons,
        "target": target, "scope": target if target.startswith("scope") else None, "organization_id": principal.organization_id,
        "facility_id": facility_id, "unit": h["unit"], "horizon": horizon, "longest_horizon": longest,
        "history": h["history"], "points": [],
        "data": {"origin": origin, "sha256": h["data_sha256"], "usable_months": len(months),
                 "needed_months": cf.MIN_MONTHS, "first_month": str(months[0]) if months else None,
                 "last_month": str(months[-1]) if months else None, "records": len(h["records"]), "parts": h["parts"],
                 "missing": [x for x in h["history"] if x["status"] != "usable"]},
        "model": None, "comparison": None,
        "uncertainty": {
            "model": None, "accounting": h["accounting_uncertainty"],
            "missing_data": "NOT_ESTIMATED" if any(x["status"] != "usable" for x in h["history"]) else "NONE_MISSING",
            "scenario": "NONE_ASSUMED", "combined": None},
        "evaluation": {"status": "INTERNAL_ON_PUBLIC_DATA", "outside_evaluator": False, "real_factory_data": "NOT_EVALUATED",
                       "public_data": {k: {"metrics": MODELS[CANDIDATE]["metrics"][k], "coverage": MODELS[CANDIDATE]["product_coverage"][k]}
                                       for k in MODELS[CANDIDATE]["metrics"]}},
        "limitations": h["limitations"] + [{"code": "FICTIONAL_DATA"}] * (origin == "FICTIONAL_DEMONSTRATION")
        + [{"code": c} for c in (model or MODELS[cf.BASELINE])["limitations"]],
        "available": h["available"], "suggested_facility_id": None, "saved_id": None,
    }
    if not answer and not facility_id:  # a plant that has a complete history of its own, if there is one
        stuck = {r["facility_id"] for r in reasons if "facility_id" in r}
        ready = [p["facility_id"] for p in h["parts"] if p["facility_id"] not in stuck and p["usable_months"] >= cf.MIN_MONTHS]
        out["suggested_facility_id"] = ready[0] if ready else None
    if answer:
        ahead = [str(cs.add_months(months[-1], i + 1)) for i in range(horizon)]
        other = answer["alternatives"]
        out["points"] = [{"month": m, "step": i + 1, "value": answer["values"][i], "low": answer["low"][i], "high": answer["high"][i],
                          "baseline": other[cf.BASELINE][i], "candidate": other[CANDIDATE][i]} for i, m in enumerate(ahead)]
        out["model"] = {"id": model["id"], "version": version(model["id"]), "family": model["family"], "class": model["class"],
                        "engine_sha256": model["engine_sha256"]}
        out["comparison"] = {"baseline": cf.BASELINE, "candidate": CANDIDATE, "decision": answer["decision"], "backtest": answer["backtest"]}
        out["uncertainty"]["model"] = {"coverage_pct": 100 * cf.COVERAGE, "status": "PROVISIONAL", "method": "relative-smooth-last12"}
        found = db.query(ClimateForecast.id).filter(ClimateForecast.organization_id == principal.organization_id,
                                                    ClimateForecast.request_sha256 == _request(out)).scalar()
        out["saved_id"] = found
    return {**_clean(out), "generated_at": dt.datetime.now(dt.timezone.utc).isoformat()}


def _request(answer: dict) -> str:
    """Equal data, question and model give the same forecast, so they share one saved row."""
    return hashlib.sha256(canonical_json([CONTRACT, answer["target"], answer["facility_id"], answer["horizon"], answer["data"]["sha256"],
                                          version(cf.BASELINE), version(CANDIDATE)]).encode()).hexdigest()


def save(db, principal, target: str, horizon: int, facility_id=None, data_sha256=None) -> tuple:
    """(row, created). The numbers are computed here again and never taken from the request."""
    _need(principal, "write")
    _serialize(db, principal)
    answer = compute(db, principal, target, horizon, facility_id)
    if answer["status"] != "FORECAST":
        raise CodedError(409, "FORECAST_DECLINED", "There is no forecast to save: " + ", ".join(r["code"] for r in answer["reasons"]))
    if data_sha256 and data_sha256 != answer["data"]["sha256"]:
        raise CodedError(409, "FORECAST_DATA_CHANGED", "Approved records changed since this forecast was shown; load it again")
    if answer["saved_id"]:
        return _get(db, ClimateForecast, principal, answer["saved_id"]), False
    content = {k: v for k, v in answer.items() if k not in ("saved_id", "available", "suggested_facility_id")}
    row = ClimateForecast(
        organization_id=principal.organization_id, facility_id=facility_id, target=target, horizon=horizon,
        last_month=dt.date.fromisoformat(answer["data"]["last_month"]), model_id=answer["model"]["id"],
        model_version=answer["model"]["version"], data_sha256=answer["data"]["sha256"], data_origin=answer["data"]["origin"],
        request_sha256=_request(answer), content=_jsonable(content), created_by=principal.sub,
        content_sha256=hashlib.sha256(canonical_json(content).encode()).hexdigest())
    db.add(row)
    db.flush()
    audit(db, principal, "climate_forecast.save", "climate_forecast", row.id,
          {"target": target, "facility_id": facility_id, "horizon": horizon, "model": row.model_version, "data_sha256": row.data_sha256})
    db.commit()
    return row, True


def compare(row: ClimateForecast, current: dict) -> dict:
    """One saved forecast against what has been approved since. `current` is build() for the same target."""
    now = {x["month"]: x["value"] for x in current["history"] if x["status"] == "usable"}
    points = []
    for p in row.content["points"]:
        actual = now.get(p["month"])
        points.append({**p, "actual": actual, "inside": None if actual is None else p["low"] <= actual <= p["high"]})
    seen = [p for p in points if p["actual"] is not None]
    mean = lambda key: sum(abs(p[key] - p["actual"]) for p in seen) / len(seen) if seen else None
    return {"id": row.id, "target": row.target, "facility_id": row.facility_id, "horizon": row.horizon, "unit": row.content["unit"],
            "model_version": row.model_version, "created_at": row.created_at, "created_by": row.created_by,
            "last_month": str(row.last_month), "points": points, "compared": len(seen), "inside": sum(p["inside"] for p in seen),
            "mae": mean("value"), "baseline_mae": mean("baseline"),
            "data_changed": current["data_sha256"] != row.data_sha256}


def review(db, principal) -> dict:
    """Diagnostics on request: errors and coverage of saved forecasts, age and drift of the data, number of alerts.
    Nothing runs by itself: there is no live feed and no schedule behind these figures."""
    from .climate_alerts import volume
    _need(principal, "read")
    rows = db.query(ClimateForecast).filter(ClimateForecast.organization_id == principal.organization_id) \
        .order_by(ClimateForecast.created_at.desc(), ClimateForecast.id).limit(REVIEWED).all()
    builds = {}
    for r in rows:
        key = (r.target, r.facility_id)
        if key not in builds:
            builds[key] = cs.build(db, principal, *key)
    saved = [compare(r, builds[(r.target, r.facility_id)]) for r in rows]
    compared, inside = sum(s["compared"] for s in saved), sum(s["inside"] for s in saved)
    today = cs.month_of(dt.date.today())
    series = []
    for (facility, kind), s in cs.load(db, principal).items():
        run = s.run()
        values = np.array([float(s.cells[m].value) for m in run])
        year = len(values) >= 15 and values[-15:-12].sum() > 0  # three months against the same three a year before
        series.append({
            "facility_id": facility, "activity_type": kind, "usable_months": len(run), "last_month": str(run[-1]) if run else None,
            "months_old": len(cs.months_between(run[-1], today)) - 1 if run else None,
            "missing_months": sum(c.status != "usable" for c in s.cells.values()),
            "change_on_last_year_pct": float(100 * (values[-3:].sum() / values[-15:-12].sum() - 1)) if year else None})
    return _clean({
        "mode": "ON_REQUEST", "saved": saved, "reviewed_limit": REVIEWED,
        "coverage": {"compared": compared, "inside": inside, "pct": 100 * inside / compared if compared >= 20 else None, "needed": 20},
        "series": series, "stale_after_months": STALE_MONTHS, "alerts": volume(db, principal),
        "engine": {"version": cf.ENGINE, "sha256": file_sha256("climate_forecast.py"),
                   "matches_registry": MODELS[CANDIDATE]["engine_sha256"] == file_sha256("climate_forecast.py")}})


def detail(db, principal, forecast_id: str) -> dict:
    _need(principal, "read")
    row = _get(db, ClimateForecast, principal, forecast_id)
    return {**row.content, "saved_id": row.id, "content_sha256": row.content_sha256, "created_by": row.created_by,
            "later": _clean(compare(row, cs.build(db, principal, row.target, row.facility_id)))}


def last_check(db, principal):
    return db.query(AuditEvent).filter(AuditEvent.organization_id == principal.organization_id, AuditEvent.action == "climate_alerts.check") \
        .order_by(AuditEvent.id.desc()).first()

"""
Alerts: months and records worth a look, and what people did about them.

check() runs the rules over the approved records when somebody asks for it. A flag is stored once: the same rule, place,
month and value give the same fingerprint, so a dismissed flag does not come back unless the recorded value changes. A flag
that no longer applies is marked as gone; only a person closes it.

DETECTED -> OPEN (acknowledged) -> INVESTIGATING -> RESOLVED or DISMISSED. Closing needs the review permission, a reason, and
somebody who did not create the records in question. Nothing here writes to the ledger: a wrong record is corrected
through the usual correction with its own approval.
"""
import hashlib
from collections import Counter
from decimal import Decimal

from sqlalchemy import case, func, update

from . import climate_anomalies as ca
from . import climate_forecast as cf
from . import climate_series as cs
from .climate_tables import ALERT_STATUSES, CLOSED, ClimateAlert
from .evidence_service import CodedError
from .ledger import _assert_independent_reviewer, _get, _jsonable, _need, _serialize, audit, canonical_json
from .ledger_models import ActivityRecord, AuditEvent, Equipment, EvidenceDocument, _now
from .models import ESGMembership

VERSION = f"{ca.RULES_VERSION}/records-1"
RULES = {  # rule -> (category, severity)
    "MISSING_MONTH": ("data_quality", "medium"),       # low while a record waits for approval
    "SCALE_JUMP": ("data_quality", "high"),
    "UNIT_CHANGED": ("data_quality", "low"),
    "REPEATED_VALUE": ("data_quality", "low"),
    "NO_EVIDENCE": ("reporting", "low"),
    "POSSIBLE_DUPLICATE": ("reporting", "high"),
    "RATE_JUMP": ("reporting", "medium"),
    "ABOVE_CAPACITY": ("operational", "high"),
    "LEVEL_SHIFT": ("operational", "medium"),
    "UNEXPECTED_HIGH": ("statistical", "medium"),      # high from HIGH_FROM on
    "UNEXPECTED_LOW": ("statistical", "medium"),
}
HIGH_FROM = 0.5        # difference from the expected value, as a share of it
RATE_JUMP = 0.10       # change of kg CO2e per unit from one month to the next
ENDED_AFTER = 3        # months without a record at the end of a series, after which it counts as ended
SIGNIFICANT = 0.05     # share of the organization's use of that kind of energy, below which missing evidence is not flagged
TRANSITIONS = {"DETECTED": ("OPEN", "INVESTIGATING", "RESOLVED", "DISMISSED"), "OPEN": ("INVESTIGATING", "RESOLVED", "DISMISSED"),
               "INVESTIGATING": ("OPEN", "RESOLVED", "DISMISSED"), "RESOLVED": ("OPEN",), "DISMISSED": ("OPEN",)}


# --- the rules on records ----------------------------------------------------------------------------

def _runs(months):
    out = []
    for m in months:
        if out and cs.add_months(out[-1][-1], 1) == m:
            out[-1].append(m)
        else:
            out.append([m])
    return out


def _missing(series):
    """Months without usable records. After the end of a series only the first ENDED_AFTER months are asked for."""
    usable = series.usable()
    if not usable:
        return
    history = lambda m: [float(series.cells[x].value) for x in next((r for r in _runs(usable) if r[-1] == cs.add_months(m, -1)), [])]
    tail = [m for m in series.cells if m > usable[-1]]
    ended = len(tail) > ENDED_AFTER
    for m, c in series.cells.items():
        if c.status == "usable" or (ended and m > cs.add_months(usable[-1], ENDED_AFTER)):
            continue
        before = history(m)
        expected = ca.expected_next(before)
        low = high = None
        if expected and len(before) >= ca.FIRST_JUDGED:
            misses = [before[i] / e - 1 for i in range(cf.SEASON, len(before)) if (e := ca.expected_next(before[:i]))]
            if len(misses) >= cf.MIN_MISSES:
                centre, spread = ca._spread(misses)
                limit = max(ca.LIMIT_SCALES * spread, ca.LIMIT_SHARE)
                low, high = max(0.0, expected * (1 + centre - limit)), expected * (1 + centre + limit)
        yield "MISSING_MONTH", m, None, expected, low, high, {"status": c.status}, c.records


def _records(series, organization_use):
    """Rules on single records and on neighbouring months."""
    months, cells = series.usable(), series.cells
    live = [r for r in series.records if r.status == "APPROVED"]
    for a, b in zip(months, months[1:]):
        old, new = ({r.unit_raw for r in cells[m].records} for m in (a, b))
        if old != new and cs.add_months(a, 1) == b:
            yield "UNIT_CHANGED", b, float(cells[b].value), None, None, None, {"before": sorted(old), "now": sorted(new)}, cells[b].records
    seen = {}
    for r in live:  # the same amount for the same days on two meters: often one bill entered twice
        key = (r.activity_start, r.activity_end, Decimal(r.quantity))
        twin = seen.setdefault(key, r)
        if twin is not r and r.quantity:
            yield "POSSIBLE_DUPLICATE", cs.month_of(r.activity_start), float(r.quantity), None, None, None, \
                {"meters": sorted({str(twin.meter_ref or "-"), str(r.meter_ref or "-")})}, [twin, r]
    bare = [r for r in live if not r.source_document_id and not (r.source_ref or "").strip()]
    share = float(sum((Decimal(r.quantity) for r in bare), Decimal(0)) / organization_use) if organization_use else 0.0
    if bare and share >= SIGNIFICANT:
        newest = max(bare, key=lambda r: r.activity_end)
        yield "NO_EVIDENCE", cs.month_of(newest.activity_end), float(sum(Decimal(r.quantity) for r in bare)), None, None, None, \
            {"records": len(bare), "share": share}, bare


def _statistics(series):
    for run in _runs(series.usable()):
        flags = ca.check([float(series.cells[m].value) for m in run])
        same = {f.index for f in flags if f.rule == "REPEATED_VALUE"}
        for f in flags:
            if f.rule == "REPEATED_VALUE" and f.index - 1 in same:
                continue  # one flag for a run of equal months, not one for each
            details = {**f.details, **({"seen_at": str(run[f.details["seen_at"]])} if "seen_at" in f.details else {})}
            yield f.rule, run[f.index], f.observed, f.expected, f.low, f.high, details, series.cells[run[f.index]].records


def _rates(series, rates):
    """The ledger's own kg CO2e per unit changed: a new factor, heating value or share. Usually right, worth knowing."""
    if series.activity_type not in cs.accounting.ACTIVITY_TYPES:
        return
    method = "direct" if cs.ACTIVITIES[series.activity_type] == "1" else "location"
    last = None
    for m in series.usable():
        cell = series.cells[m]
        kg = rates.reported(cell, method)
        rate = float(kg / cell.value) if kg is not None and cell.value else None
        if rate is not None and last and abs(rate / last - 1) > RATE_JUMP:
            yield "RATE_JUMP", m, float(cell.value), None, None, None, {"before_kg_per_unit": last, "now_kg_per_unit": rate}, cell.records
        last = rate if rate is not None else last


def _capacity(series, rated_kw):
    for r in series.records:
        kw = rated_kw.get((r.facility_id, r.generator_ref))
        if r.status == "APPROVED" and kw and series.activity_type == "captive_generation_output":
            most = float(kw) * 24 * ((r.activity_end - r.activity_start).days + 1)
            if float(r.quantity) > most:
                yield "ABOVE_CAPACITY", cs.month_of(r.activity_start), float(r.quantity), None, None, most, \
                    {"rated_kw": float(kw), "equipment": r.generator_ref}, [r]


def findings(db, principal):
    """Every flag for the approved records as they are now."""
    everything, rates = cs.load(db, principal), cs.Rates(db, principal)
    rated = {(e.facility_id, e.equipment_ref): e.rated_kw for e in db.query(Equipment).filter(
        Equipment.organization_id == principal.organization_id, Equipment.rated_kw.isnot(None))}
    use = Counter()
    for s in everything.values():
        use[s.activity_type] += sum((Decimal(r.quantity) for r in s.records if r.status == "APPROVED"), Decimal(0))
    out = []
    for key, s in everything.items():
        for rules in (_missing(s), _records(s, use[s.activity_type]), _statistics(s), _rates(s, rates), _capacity(s, rated)):
            for rule, month, observed, expected, low, high, details, records in rules:
                category, severity = RULES[rule]
                if rule == "MISSING_MONTH" and details["status"] == "waiting":
                    severity = "low"
                if rule.startswith("UNEXPECTED") and abs(details["difference_share"]) >= HIGH_FROM:
                    severity = "high"
                difference = observed / expected - 1 if observed is not None and expected else None
                out.append({
                    "facility_id": key[0], "activity_type": key[1], "scope": cs.ACTIVITIES[key[1]], "unit": s.unit, "rule": rule,
                    "rules_version": VERSION, "category": category, "severity": severity, "month": month, "observed": observed,
                    "expected": expected, "expected_low": low, "expected_high": high,
                    "details": _jsonable({**details, "difference_from_expected": difference}), "record_ids": sorted(r.id for r in records)})
    return out


def data_sha256(db, principal) -> str:
    """Changes when an approved record is added or replaced, or one starts or stops waiting for approval."""
    rows = db.query(ActivityRecord.id, ActivityRecord.status).filter(ActivityRecord.organization_id == principal.organization_id,
                                                                    ActivityRecord.status != "REJECTED").order_by(ActivityRecord.id)
    return hashlib.sha256(canonical_json([list(r) for r in rows]).encode()).hexdigest()


def _fingerprint(f: dict) -> str:
    observed = None if f["observed"] is None else repr(f["observed"])
    return hashlib.sha256(canonical_json([f["rule"], f["facility_id"], f["activity_type"], f["month"], observed]).encode()).hexdigest()


def check(db, principal) -> dict:
    """Run the rules and store what is new. Running it again changes nothing but the time of the last check."""
    _need(principal, "write")
    _serialize(db, principal)
    found, origin, now, sha = {}, cs.data_origin(db, principal), _now(), data_sha256(db, principal)
    for f in findings(db, principal):
        found.setdefault(_fingerprint(f), f)
    stored = {a.fingerprint: a for a in db.query(ClimateAlert).filter(ClimateAlert.organization_id == principal.organization_id)}
    new = [ClimateAlert(organization_id=principal.organization_id, fingerprint=k, data_sha256=sha, data_origin=origin, status="DETECTED",
                        detected_by=principal.sub, detected_at=now, last_seen_at=now, **f) for k, f in found.items() if k not in stored]
    db.add_all(new)
    gone = back = 0
    for k, a in stored.items():
        if k in found:
            back += not a.present
            a.present, a.last_seen_at = True, now
            if a.status not in CLOSED:  # the reasons may have changed: waiting for approval, a longer history
                for column in ("severity", "expected", "expected_low", "expected_high", "details", "record_ids"):
                    setattr(a, column, found[k][column])
        elif a.present:
            a.present, gone = False, gone + 1
    db.flush()
    summary = {"new": len(new), "gone": gone, "back": back, "present": len(found), "data_sha256": sha, "rules_version": VERSION}
    audit(db, principal, "climate_alerts.check", "climate_alert", None, summary)
    db.commit()
    return {**summary, "checked_at": now}


# --- what people do ------------------------------------------------------------------------------------

def _event(db, principal, alert, action, comment=None, evidence_document_id=None, **data):
    if evidence_document_id:
        _get(db, EvidenceDocument, principal, evidence_document_id)
    audit(db, principal, f"climate_alert.{action}", "climate_alert", alert.id,
          {"comment": (comment or "").strip() or None, "evidence_document_id": evidence_document_id, **data})


def _step(db, principal, alert, to, **values):
    """The only way a status changes: from the status the person saw, once."""
    was = alert.status
    if to not in TRANSITIONS[was]:
        raise CodedError(409, "ALERT_MOVED_ON", f"An alert that is {was} cannot become {to}")
    changed = db.execute(update(ClimateAlert).where(ClimateAlert.id == alert.id, ClimateAlert.status == was,
                                                    ClimateAlert.organization_id == principal.organization_id)
                         .values(status=to, **values).execution_options(synchronize_session=False)).rowcount
    if changed != 1:
        db.rollback()
        raise CodedError(409, "ALERT_MOVED_ON", "Somebody else changed this alert; load it again")
    db.expire(alert)
    return was


def act(db, principal, alert_id: str, action: str, comment=None, evidence_document_id=None, assigned_to=None) -> ClimateAlert:
    closing = action in ("resolve", "dismiss")
    if closing or action == "reopen":
        _need(principal, "review")
    elif not (principal.can("write") or principal.can("review")):
        _need(principal, "write")
    _serialize(db, principal)
    alert = _get(db, ClimateAlert, principal, alert_id)
    note = (comment or "").strip()
    if action in ("comment", "resolve", "dismiss", "reopen") and not note:
        raise CodedError(422, "ALERT_REASON_NEEDED", "Write down why")
    if action == "comment":
        _event(db, principal, alert, "comment", note, evidence_document_id)
    elif action == "acknowledge":
        was = _step(db, principal, alert, "OPEN", acknowledged_by=principal.sub, acknowledged_at=_now())
        _event(db, principal, alert, "acknowledge", note, evidence_document_id, **{"from": was, "to": "OPEN"})
    elif action == "investigate":
        who = assigned_to or principal.sub
        member = db.query(ESGMembership).filter(ESGMembership.organization_id == principal.organization_id,
                                                ESGMembership.user_sub == who).first()
        if member is None:
            raise CodedError(422, "NOT_A_MEMBER", "Only a member of this organization can be asked to look into an alert")
        seen = {} if alert.acknowledged_by else {"acknowledged_by": principal.sub, "acknowledged_at": _now()}
        was = _step(db, principal, alert, "INVESTIGATING", assigned_to=who, **seen)
        _event(db, principal, alert, "investigate", note, evidence_document_id, **{"from": was, "to": "INVESTIGATING", "assigned_to": who})
    elif closing:
        for creator, in db.query(ActivityRecord.created_by).filter(ActivityRecord.organization_id == principal.organization_id,
                                                                  ActivityRecord.id.in_(alert.record_ids or [])).distinct().all():
            _assert_independent_reviewer(db, principal, creator, noun="record behind this alert")
        to = "RESOLVED" if action == "resolve" else "DISMISSED"
        was = _step(db, principal, alert, to, closed_by=principal.sub, closed_at=_now(), close_reason=note)
        _event(db, principal, alert, action, note, evidence_document_id, **{"from": was, "to": to})
    else:  # reopen
        was = _step(db, principal, alert, "OPEN", closed_by=None, closed_at=None, close_reason=None)
        _event(db, principal, alert, "reopen", note, evidence_document_id, **{"from": was, "to": "OPEN"})
    db.commit()
    db.refresh(alert)
    return alert


# --- reading ---------------------------------------------------------------------------------------------

ORDER = (case((ClimateAlert.status.in_(CLOSED), 1), else_=0),  # open ones first
         ClimateAlert.present.desc(), case({"high": 0, "medium": 1, "low": 2}, value=ClimateAlert.severity),
         ClimateAlert.month.desc(), ClimateAlert.id)


def detail(db, principal, alert_id: str) -> dict:
    _need(principal, "read")
    alert = _get(db, ClimateAlert, principal, alert_id)
    records = db.query(ActivityRecord).filter(ActivityRecord.organization_id == principal.organization_id,
                                              ActivityRecord.id.in_(alert.record_ids or [])).order_by(ActivityRecord.activity_start).all()
    events = db.query(AuditEvent).filter(AuditEvent.organization_id == principal.organization_id, AuditEvent.entity_type == "climate_alert",
                                         AuditEvent.entity_id == alert.id).order_by(AuditEvent.id).limit(200).all()
    series = cs.load(db, principal).get((alert.facility_id, alert.activity_type))
    around = [m for m in series.cells if cs.add_months(alert.month, -13) <= m <= cs.add_months(alert.month, 6)] if series else []
    return {"alert": alert, "records": records,
            "series": [{"month": str(m), "status": series.cells[m].status,
                        "value": None if series.cells[m].value is None else float(series.cells[m].value)} for m in around],
            "history": [{"id": e.id, "action": e.action, "actor_sub": e.actor_sub, "created_at": e.created_at, **(e.data or {})} for e in events],
            "allowed": [t for t in TRANSITIONS[alert.status]]}


def volume(db, principal) -> dict:
    """How many flags there are, by state, and the share that was dismissed: the only false-alarm figure this organization
    can state, and only for the flags that somebody has decided."""
    counts = dict(db.query(ClimateAlert.status, func.count()).filter(ClimateAlert.organization_id == principal.organization_id)
                  .group_by(ClimateAlert.status).all())
    decided = counts.get("RESOLVED", 0) + counts.get("DISMISSED", 0)
    return {"by_status": counts, "total": sum(counts.values()), "decided": decided,
            "dismissed_pct": 100 * counts.get("DISMISSED", 0) / decided if decided >= 20 else None, "needed": 20}


assert set(TRANSITIONS) == set(ALERT_STATUSES)

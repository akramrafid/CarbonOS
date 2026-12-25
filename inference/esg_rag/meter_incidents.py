"""
Incidents: something about a meter that a person should look at.

check() looks at the last days when somebody asks for it; meter_watch does the same by a timer, where somebody has switched that on. It opens at most one incident for each point or device and rule, and adds to it
while the reason continues. A silent gateway is one incident, not one for every meter behind it. An incident says what was seen. That
something is defective is only ever said by the person who closes it, with a reason, and that is somebody who did not register the meter.

DETECTED -> OPEN (seen by somebody) -> INVESTIGATING -> RESOLVED or DISMISSED -> OPEN again if needed. Nothing here writes to the
ledger, changes a reading or switches a machine, and no message leaves this platform.
"""
import datetime as dt
from collections import defaultdict

from sqlalchemy import case, func, update

from . import meter_energy as me, meter_flags as mf, meter_quality as mq, meter_time, meter_views as views
from .evidence_service import CodedError
from .ledger import _assert_independent_reviewer, _get, _jsonable, _need, _serialize
from .ledger_models import EvidenceDocument, Facility, _now
from .meter_registry import _reason, approved_settings, note
from .meter_tables import INCIDENT_CLOSED, INCIDENT_STATES, ORIGINS, OUTCOMES, PHYSICAL, Device, Incident, MeterEvent, MeterPoint, MeterSetting
from .models import ALL, ESGMembership, FacilityAssignment

VERSION = f"{mq.VERSION}/{mf.VERSION}/incidents-1".replace("meter-", "")
DAYS_BACK = 7
RULES = {  # rule -> severity
    "GATEWAY_SILENT": "high", "POINT_SILENT": "medium", "BATCH_CHANGED": "high", "SIGNATURE_REFUSED": "high", "CLOCK_WRONG": "medium", "READINGS_REFUSED": "low",
    "IMPOSSIBLE": "high", "COUNTER_FELL": "high", "MORE_THAN_POSSIBLE": "high", "STUCK": "medium", "JUMP": "low", "LIMIT": "high", "AFTER_HOURS": "medium",
    "PARTS_EXCEED_WHOLE": "medium", "DIFFERS_FROM_BILL": "medium", "CALIBRATION_ENDS": "low", "KEY_ENDS": "low",
}
OVERDUE = {"high": dt.timedelta(days=1), "medium": dt.timedelta(days=3), "low": dt.timedelta(days=14)}  # after detection, while still open
SOON = dt.timedelta(days=30)
KEY_SOON = dt.timedelta(days=14)
MOVES = {"DETECTED": ("OPEN", "INVESTIGATING", "RESOLVED", "DISMISSED"), "OPEN": ("INVESTIGATING", "RESOLVED", "DISMISSED"), "INVESTIGATING": ("OPEN", "RESOLVED", "DISMISSED"),
         "RESOLVED": ("OPEN",), "DISMISSED": ("OPEN",)}
assert set(MOVES) == set(INCIDENT_STATES)


def findings(db, principal, now, tick=lambda: None):
    """(subject, row, rule, first, last, count, details) for everything that applies now. `tick` is called before each meter and may stop the work."""
    org, begin = principal.organization_id, now - dt.timedelta(days=DAYS_BACK)
    points = {p.id: p for p in db.query(MeterPoint).filter(MeterPoint.organization_id == org)}
    devices = {d.id: d for d in db.query(Device).filter(Device.organization_id == org)}
    settings = approved_settings(db, principal)
    health, silent = views.device_health(db, principal, devices.values(), now), set()
    for i, h in health.items():
        d = devices[i]
        if d.state != "IN_SERVICE":
            silent.add(i)  # nobody expects anything from it
            continue
        heard = dt.datetime.fromisoformat(h["last_message_at"]) if h["last_message_at"] else None
        if h["contact"] == "SILENT":
            silent.add(i)
            yield "DEVICE", d, "GATEWAY_SILENT", heard, now, 1, {"last_message_at": h["last_message_at"], "expected_within_s": h["silent_after_s"]}
        elif h["contact"] == "NEVER_HEARD":
            silent.add(i)
        if h["clock_wrong"]:
            yield "DEVICE", d, "CLOCK_WRONG", heard, heard, 1, {"offset_s": h["clock_offset_s"]}
        if h["last_day"]["refused"]:
            yield "DEVICE", d, "READINGS_REFUSED", now - dt.timedelta(days=1), heard, h["last_day"]["refused"], {}
        if h["key_ends_at"] and dt.datetime.fromisoformat(h["key_ends_at"]) - now < KEY_SOON:
            yield "DEVICE", d, "KEY_ENDS", now, now, 1, {"ends_at": h["key_ends_at"]}
    refused = defaultdict(list)
    for e in db.query(MeterEvent).filter(MeterEvent.organization_id == org, MeterEvent.subject == "BATCH", MeterEvent.at >= begin):
        refused[e.subject_id, "BATCH_CHANGED" if e.action == "BATCH_CHANGED" else "SIGNATURE_REFUSED"].append(meter_time.stored(e.at))
    for (i, rule), times in refused.items():
        if i in devices:
            yield "DEVICE", devices[i], rule, min(times), max(times), len(times), {}

    last = views.last_readings(db, principal, points.values())
    a, b = me.micros(begin), me.micros(now)
    for i, rows in settings.items():
        tick()
        p, s = points[i], rows[-1]
        gateway = devices[s.device_id].gateway_id or s.device_id
        at = last.get(i, (None,))[0]
        limit = max(views.SILENT_LEAST, dt.timedelta(seconds=views.SILENT_AFTER * int(s.content["every_s"])))
        if gateway not in silent and at is not None and now - at > limit:
            yield "POINT", p, "POINT_SILENT", at, now, 1, {"last_reading_at": at.isoformat()}
        series = views.Series(db, principal, p, a, b, rows)
        groups = defaultdict(list)
        for f in series.findings:
            if f.code in RULES:
                groups[f.code].append((me.moment(f.start), me.moment(f.end), f.count))
        for f in views.flags_of(series, meter_time.zone_of(db.get(Facility, p.facility_id))):  # the experimental rule is not among them
            groups[f.rule].append((f.start, f.end, f.hours))
        for rule, seen in groups.items():
            yield "POINT", p, rule, min(x[0] for x in seen), max(x[1] for x in seen), sum(x[2] for x in seen), {"times": [[x[0].isoformat(), x[1].isoformat()] for x in seen[:20]]}
        if p.origin == PHYSICAL:
            ends = max((c.valid_until for c in views.calibrations(db, principal, [s.device_id]).get(s.device_id, [])), default=None)
            if ends and ends - now.date() < SOON:
                yield "POINT", p, "CALIBRATION_ENDS", now, now, 1, {"valid_until": ends.isoformat()}
    day = now.date() - dt.timedelta(days=1)
    for facility in {p.facility_id for p in points.values()}:
        for item in views.balance(db, principal, facility, day - dt.timedelta(days=DAYS_BACK - 1), day)["items"]:
            if item["verdict"] == "PARTS_EXCEED_WHOLE":
                yield "POINT", points[item["point_id"]], "PARTS_EXCEED_WHOLE", begin, now, 1, {"amount": item["amount"], "rest": item["rest"]}
    for item in views.bills(db, principal)["items"]:
        if item["verdict"] == "DIFFERS":
            when = dt.datetime.fromisoformat(item["end"]).replace(tzinfo=dt.timezone.utc)
            yield "POINT", points[item["point_id"]], "DIFFERS_FROM_BILL", when, when, 1, {k: item[k] for k in ("record_id", "meter", "bill", "difference_pct")}


def check(db, principal, now=None) -> dict:
    """The look that a person asks for, at every facility this person sees."""
    _need(principal, "write")
    found, continued, now = look(db, principal, now or _now())
    db.commit()
    return {"new": len(found), "continued": continued, "checked_at": now.isoformat(), "days_back": DAYS_BACK, "rules_version": VERSION}


def look(db, principal, now, origins=ORIGINS, tick=lambda: None):
    """(new incidents, how many others continue, now). The caller commits, so that the look and its record are one step."""
    _serialize(db, principal)
    org = principal.organization_id
    still, closed = {}, {}
    for i in db.query(Incident).filter(Incident.organization_id == org).order_by(Incident.last_at):
        (closed if i.state in INCIDENT_CLOSED else still)[i.subject_id, i.rule] = i
    new, continued = [], 0
    for subject, row, rule, first, last, count, details in findings(db, principal, now, tick):
        if row.origin not in origins:
            continue
        old, done = still.get((row.id, rule)), closed.get((row.id, rule))
        if old is None and done is not None and last <= max(meter_time.stored(done.last_at), meter_time.stored(done.closed_at) if rule in ("GATEWAY_SILENT", "POINT_SILENT") else dt.datetime.min.replace(tzinfo=dt.timezone.utc)):
            continue  # a person has decided about exactly this
        details = _jsonable(details)
        if old is None:
            old = Incident(organization_id=org, facility_id=row.facility_id, subject=subject, subject_id=row.id, origin=row.origin, rule=rule, rules_version=VERSION,
                           severity=RULES[rule], state="DETECTED", first_at=first, last_at=last, findings=count, details=details, detected_at=now)
            db.add(old)
            db.flush()
            still[row.id, rule] = old
            note(db, principal, "INCIDENT", old.id, "DETECTED", rule=rule, subject_id=row.id)
            new.append(old)
        else:
            old.last_at, old.findings, old.details = max(meter_time.stored(old.last_at), last), max(old.findings, count), details
            continued += 1
    return new, continued, now


def act(db, principal, incident_id, action, comment=None, assigned_to=None, outcome=None, evidence_document_id=None) -> Incident:
    closing = action in ("resolve", "dismiss")
    if closing or action == "reopen":
        _need(principal, "review")
    else:
        _need(principal, "operate")
    _serialize(db, principal)
    incident = _get(db, Incident, principal, incident_id)
    text = _reason(comment) if closing or action in ("comment", "reopen") else (comment or "").strip() or None
    extra = {}
    if evidence_document_id:
        extra["evidence_document_id"] = _get(db, EvidenceDocument, principal, evidence_document_id).id
    if action == "comment":
        note(db, principal, "INCIDENT", incident.id, "COMMENTED", text, **extra)
        db.commit()
        return incident
    seen = {} if incident.acknowledged_by else {"acknowledged_by": principal.sub, "acknowledged_at": _now()}
    if action == "acknowledge":
        to, values = "OPEN", seen
    elif action == "investigate":
        who = assigned_to or principal.sub
        member = db.query(ESGMembership).filter(ESGMembership.organization_id == principal.organization_id, ESGMembership.user_sub == who).first()
        if member is None or member.facility_access != ALL and db.query(FacilityAssignment.id).filter(
                FacilityAssignment.organization_id == principal.organization_id, FacilityAssignment.user_sub == who, FacilityAssignment.facility_id == incident.facility_id).first() is None:
            raise CodedError(422, "NOT_A_MEMBER", "Only a member of this organization who works at this facility can be asked to look into an incident")
        to, values = "INVESTIGATING", {**seen, "assigned_to": who}
        extra["assigned_to"] = who
    elif closing:
        if outcome not in OUTCOMES:
            raise CodedError(422, "OUTCOME_NEEDED", "Say what it was")
        subject = _get(db, MeterPoint if incident.subject == "POINT" else Device, principal, incident.subject_id)
        makers = {subject.created_by} | {s for s, in db.query(MeterSetting.created_by).filter(
            MeterSetting.organization_id == principal.organization_id, MeterSetting.point_id == incident.subject_id)}
        for person in makers:
            _assert_independent_reviewer(db, principal, person, noun="meter behind this incident")
        to = "RESOLVED" if action == "resolve" else "DISMISSED"
        values = {**seen, "closed_by": principal.sub, "closed_at": _now(), "outcome": outcome, "close_reason": text}
        extra["outcome"] = outcome
    else:
        if db.query(Incident.id).filter(Incident.organization_id == principal.organization_id, Incident.subject_id == incident.subject_id, Incident.rule == incident.rule,
                                        Incident.id != incident.id, Incident.state.notin_(INCIDENT_CLOSED)).first():
            raise CodedError(409, "NEWER_INCIDENT_OPEN", "A newer incident about the same thing is open")
        to, values = "OPEN", {"closed_by": None, "closed_at": None, "outcome": None, "close_reason": None}
    was = incident.state
    if to not in MOVES[was] or (was in INCIDENT_CLOSED) != (action == "reopen"):
        raise CodedError(409, "INCIDENT_MOVED_ON", f"An incident that is {was} cannot become {to}")
    if db.execute(update(Incident).where(Incident.id == incident.id, Incident.state == was, Incident.organization_id == principal.organization_id)
                  .values(state=to, **values).execution_options(synchronize_session=False)).rowcount != 1:
        db.rollback()
        raise CodedError(409, "INCIDENT_MOVED_ON", "Somebody else changed this incident; load it again")
    db.expire(incident)
    note(db, principal, "INCIDENT", incident.id, to, text, **{"from": was, **extra})
    db.commit()
    db.refresh(incident)
    return incident


# --- reading ---------------------------------------------------------------------------------------------------------

def out(i, now) -> dict:
    row = {c.name: getattr(i, c.name) for c in Incident.__table__.columns if c.name != "organization_id"}
    for k in ("first_at", "last_at", "detected_at", "acknowledged_at", "closed_at"):
        row[k] = meter_time.stored(row[k]).isoformat() if row[k] else None
    due = meter_time.stored(i.detected_at) + OVERDUE[i.severity]
    return {**row, "due_at": due.isoformat(), "overdue": i.state not in INCIDENT_CLOSED and now > due, "simulated": i.origin != PHYSICAL, "allowed": list(MOVES[i.state])}


def listing(db, principal, facility_id=None, subject_id=None, only_open=False, limit=50, offset=0) -> dict:
    _need(principal, "read")
    q = db.query(Incident).filter(Incident.organization_id == principal.organization_id)
    for column, value in ((Incident.facility_id, facility_id), (Incident.subject_id, subject_id)):
        q = q.filter(column == value) if value else q
    q = q.filter(Incident.state.notin_(INCIDENT_CLOSED)) if only_open else q
    rows = q.order_by(case((Incident.state.in_(INCIDENT_CLOSED), 1), else_=0), case({"high": 0, "medium": 1, "low": 2}, value=Incident.severity), Incident.last_at.desc(), Incident.id)
    decided = dict(db.query(Incident.outcome, func.count()).filter(Incident.organization_id == principal.organization_id, Incident.outcome.isnot(None)).group_by(Incident.outcome).all())
    now = _now()
    return {"total": q.count(), "items": [out(i, now) for i in rows.limit(limit).offset(offset)], "outcomes": decided}


def detail(db, principal, incident_id) -> dict:
    _need(principal, "read")
    i = _get(db, Incident, principal, incident_id)
    events = db.query(MeterEvent).filter(MeterEvent.organization_id == principal.organization_id, MeterEvent.subject_id == i.id).order_by(MeterEvent.at, MeterEvent.id).limit(200).all()
    subject = _get(db, MeterPoint if i.subject == "POINT" else Device, principal, i.subject_id)
    return {"incident": out(i, _now()), "subject": views.point_out(subject) if i.subject == "POINT" else views.device_out(subject),
            "history": [event_out(e) for e in events]}


def event_out(e) -> dict:
    return {"id": e.id, "subject": e.subject, "subject_id": e.subject_id, "action": e.action, "person": e.person, "prepared_by": e.prepared_by, "reason": e.reason, "data": e.data,
            "at": meter_time.stored(e.at).isoformat()}

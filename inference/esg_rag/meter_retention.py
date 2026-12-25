"""
How long readings are kept, and copies of old ones in files.

Without an approved policy everything is kept without end. A policy is proposed by one person and approved by another. It can say after how
many days readings are copied into an archive file, and after how many days they would no longer be needed. **Nothing here deletes a
reading, and nothing runs by itself**: `overview` counts what a policy would mean, and the database refuses to delete readings of a real
organization. Whether anything may ever be deleted in production is for the owner and the authorities to say, so outside a
demonstration a policy can be written down and discussed but not approved.
"""
import datetime as dt
import gzip
import hashlib
import json

from sqlalchemy import func

from . import document_store, meter_time
from .evidence_service import CodedError
from .ledger import _assert_independent_reviewer, _get, _need, _serialize, audit
from .ledger_models import ActivityRecord, Facility, _now
from .meter_registry import _reason
from .meter_tables import Archive, Incident, MeterPoint, Reading, RetentionPolicy

DAY = dt.timedelta(days=1)
MOST = 2_000_000  # readings in one file, so that it fits into memory; the next file continues where this one ends
FORMAT = "carbonos-readings-1"


# --- policies ----------------------------------------------------------------------------------------------------------

def propose(db, principal, data) -> RetentionPolicy:
    _need(principal, "admin")
    archive, keep = data.get("archive_after_days"), data.get("keep_days")
    if keep is not None and (archive is None or keep <= archive):
        raise CodedError(422, "ARCHIVE_FIRST", "Readings are archived before the time ends for which they are kept")
    _serialize(db, principal)
    version = (db.query(func.max(RetentionPolicy.version)).filter(RetentionPolicy.organization_id == principal.organization_id).scalar() or 0) + 1
    p = RetentionPolicy(organization_id=principal.organization_id, version=version, archive_after_days=archive, keep_days=keep, hold=data["hold"], state="PROPOSED",
                        reason=_reason(data["reason"]), created_by=principal.sub, created_at=_now())
    db.add(p)
    db.flush()
    audit(db, principal, "retention.propose", "retention_policy", p.id, {"version": version, "archive_after_days": archive, "keep_days": keep, "hold": p.hold, "reason": p.reason})
    db.commit()
    return p


def decide(db, principal, policy_id, approve, comment) -> RetentionPolicy:
    _need(principal, "review")
    comment = _reason(comment)
    _serialize(db, principal)
    p = _get(db, RetentionPolicy, principal, policy_id)
    if p.state != "PROPOSED":
        raise CodedError(409, "ALREADY_DECIDED", "This policy was decided before")
    _assert_independent_reviewer(db, principal, p.created_by, noun="retention policy")
    if approve and not principal.is_demo:
        raise CodedError(403, "RETENTION_NOT_RELEASED", "Outside a demonstration this needs the decision of the owner and the rules of the authorities first")
    now = current(db, principal)
    if approve and now is not None and now.version > p.version:
        raise CodedError(409, "NEWER_POLICY", "A newer policy is in force")
    p.state, p.decided_by, p.decided_at, p.decision = "APPROVED" if approve else "REJECTED", principal.sub, _now(), comment
    audit(db, principal, f"retention.{p.state.lower()}", "retention_policy", p.id, {"version": p.version, "comment": comment})
    db.commit()
    return p


def current(db, principal):
    """The approved policy with the highest number, or None: keep everything."""
    return db.query(RetentionPolicy).filter(RetentionPolicy.organization_id == principal.organization_id, RetentionPolicy.state == "APPROVED").order_by(RetentionPolicy.version.desc()).first()


# --- what it means -----------------------------------------------------------------------------------------------------

def _points(db, org, facility):
    return {p.id: p for p in db.query(MeterPoint).filter(MeterPoint.organization_id == org, MeterPoint.facility_id == facility)}


def _readings(db, org, points, since, until):
    q = db.query(Reading).filter(Reading.organization_id == org, Reading.point_id.in_(list(points)), Reading.at < until)
    return q.filter(Reading.at >= since) if since else q


def _until(db, org, facility):
    last = db.query(func.max(Archive.until)).filter(Archive.organization_id == org, Archive.facility_id == facility).scalar()
    return meter_time.stored(last) if last else None


def _needed(db, org, points):
    """Spans of (point, first, last) that something else rests on: a ledger record or an incident."""
    for i, a, b in db.query(ActivityRecord.meter_point_id, ActivityRecord.activity_start, ActivityRecord.activity_end).filter(
            ActivityRecord.organization_id == org, ActivityRecord.meter_point_id.in_(list(points))):
        yield i, dt.datetime.combine(a, dt.time(), dt.timezone.utc) - DAY, dt.datetime.combine(b, dt.time(), dt.timezone.utc) + 2 * DAY  # a day more on both sides, for every time zone
    for i, a, b in db.query(Incident.subject_id, Incident.first_at, Incident.last_at).filter(Incident.organization_id == org, Incident.subject_id.in_(list(points))):
        yield i, meter_time.stored(a) - 7 * DAY, meter_time.stored(b) + DAY


def _count_needed(db, org, points, before) -> int:
    spans, total = {}, 0
    for i, a, b in _needed(db, org, points):
        if a < before:
            spans.setdefault(i, []).append((a, min(b, before)))
    for i, some in spans.items():
        merged = []
        for a, b in sorted(some):
            if merged and a <= merged[-1][1]:
                merged[-1][1] = max(b, merged[-1][1])
            else:
                merged.append([a, b])
        total += sum(_readings(db, org, [i], a, b).count() for a, b in merged)
    return total


def overview(db, principal, now=None) -> dict:
    """ponytail: counts row by row; with tens of millions of readings, keep daily counts instead."""
    _need(principal, "read")
    now, org, rule = now or _now(), principal.organization_id, current(db, principal)
    sites = []
    for f in db.query(Facility).filter(Facility.organization_id == org).order_by(Facility.name, Facility.id):
        points = _points(db, org, f.id)
        if not points:
            continue
        stored, first = db.query(func.count(), func.min(Reading.at)).filter(Reading.organization_id == org, Reading.point_id.in_(list(points))).one()
        done = _until(db, org, f.id)
        item = {"facility_id": f.id, "facility": f.name, "readings": stored, "first_at": meter_time.stored(first).isoformat() if first else None,
                "archived_until": done.isoformat() if done else None, "to_archive": 0, "past_time": 0, "still_needed": 0}
        if rule and rule.archive_after_days is not None:
            cut = _day(now - rule.archive_after_days * DAY)
            item["to_archive"] = _readings(db, org, points, done, cut).count() if not done or done < cut else 0
        if rule and rule.keep_days is not None and not rule.hold:
            cut = _day(now - rule.keep_days * DAY)
            item["past_time"], item["still_needed"] = _readings(db, org, points, None, cut).count(), _count_needed(db, org, points, cut)
        sites.append(item)
    rows = db.query(RetentionPolicy).filter(RetentionPolicy.organization_id == org).order_by(RetentionPolicy.version.desc()).limit(20).all()
    files = db.query(Archive).filter(Archive.organization_id == org).order_by(Archive.created_at.desc(), Archive.id).limit(100).all()
    return {"policy": policy_out(rule) if rule else None, "policies": [policy_out(p) for p in rows], "facilities": sites, "archives": [archive_out(a) for a in files],
            "deletes": False, "can_approve": principal.is_demo}


def _day(t):
    return t.replace(hour=0, minute=0, second=0, microsecond=0)


# --- archive files -----------------------------------------------------------------------------------------------------

def _lines(db, org, points, since, until):
    """The readings as text, in a fixed order, so that the same readings always give the same bytes."""
    q = _readings(db, org, points, since, until).with_entities(Reading.point_id, Reading.at, Reading.value, Reading.origin, Reading.batch_id, Reading.received_at)
    for i, at, value, origin, batch, received in q.order_by(Reading.point_id, Reading.at).yield_per(10_000):
        yield json.dumps([i, meter_time.stored(at).isoformat(), value, origin, batch, meter_time.stored(received).isoformat()], separators=(",", ":")) + "\n"


def create_archive(db, principal, facility_id, now=None) -> Archive:
    """Copy the oldest readings that are due into one file. The readings stay where they are."""
    _need(principal, "admin")
    _serialize(db, principal)
    now, org, rule = now or _now(), principal.organization_id, current(db, principal)
    facility = _get(db, Facility, principal, facility_id)
    if rule is None or rule.archive_after_days is None:
        raise CodedError(409, "NO_ARCHIVE_POLICY", "No approved policy asks for an archive")
    points, cut = _points(db, org, facility.id), _day(now - rule.archive_after_days * DAY)
    first = _readings(db, org, points, _until(db, org, facility.id), cut).with_entities(func.min(Reading.at)).scalar()
    if first is None:
        raise CodedError(409, "NOTHING_TO_ARCHIVE", "No reading is old enough")
    since, until = _until(db, org, facility.id) or _day(meter_time.stored(first)), cut
    while _readings(db, org, points, since, until).count() > MOST:
        half = _day(since + (until - since) / 2)
        if half <= since:
            raise CodedError(409, "TOO_MANY_READINGS", "One day has more readings than fit into one file")
        until = half
    head = {"format": FORMAT, "organization_id": org, "facility_id": facility.id, "since": since.isoformat(), "until": until.isoformat(), "policy_version": rule.version,
            "columns": ["point_id", "at", "value", "origin", "batch_id", "received_at"],
            "points": [{"id": p.id, "code": p.code, "kind": p.kind, "unit": p.unit, "origin": p.origin} for p in sorted(points.values(), key=lambda p: p.id)]}
    content, out, n = hashlib.sha256(), [json.dumps(head, sort_keys=True, ensure_ascii=False) + "\n"], 0
    for line in _lines(db, org, points, since, until):
        content.update(line.encode())
        out.append(line)
        n += 1
    data = gzip.compress("".join(out).encode(), mtime=0)
    name = hashlib.sha256(data).hexdigest()
    document_store.save_document(org, data, name, waiting=True)  # same store as documents: encrypted there if a key is set, written completely or not at all
    row = Archive(organization_id=org, facility_id=facility.id, policy_id=rule.id, since=since, until=until, readings=n, content_sha256=content.hexdigest(), file_sha256=name,
                  bytes=len(data), created_by=principal.sub, created_at=_now())
    db.add(row)
    db.flush()
    audit(db, principal, "retention.archive", "archive", row.id, {"facility_id": facility.id, "since": since, "until": until, "readings": n, "file_sha256": name})
    db.commit()
    return row


def verify_archive(db, principal, archive_id) -> dict:
    """Read the file back and compare it with its checksums and with the readings in the database."""
    _need(principal, "read")
    a = _get(db, Archive, principal, archive_id)
    data = document_store.read_document(a.organization_id, a.file_sha256)
    whole = data is not None and hashlib.sha256(data).hexdigest() == a.file_sha256
    content = n = None
    if whole:
        rows = gzip.decompress(data).splitlines(keepends=True)[1:]
        content, n = hashlib.sha256(b"".join(rows)).hexdigest(), len(rows)
    here = hashlib.sha256()
    points = _points(db, a.organization_id, a.facility_id)
    for line in _lines(db, a.organization_id, points, meter_time.stored(a.since), meter_time.stored(a.until)):
        here.update(line.encode())
    return {"id": a.id, "file": "WHOLE" if whole else "MISSING" if data is None else "CHANGED", "content": content == a.content_sha256 and n == a.readings if whole else False,
            "same_as_database": here.hexdigest() == a.content_sha256}


def policy_out(p) -> dict:
    return {**{k: getattr(p, k) for k in ("id", "version", "archive_after_days", "keep_days", "hold", "state", "reason", "created_by", "decided_by", "decision")},
            **{k: meter_time.stored(getattr(p, k)).isoformat() if getattr(p, k) else None for k in ("created_at", "decided_at")}}


def archive_out(a) -> dict:
    return {**{k: getattr(a, k) for k in ("id", "facility_id", "readings", "content_sha256", "file_sha256", "bytes", "created_by")},
            **{k: meter_time.stored(getattr(a, k)).isoformat() for k in ("since", "until", "created_at")}}

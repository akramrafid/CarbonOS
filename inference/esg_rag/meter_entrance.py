"""
The entrance for readings: one message of a gateway, checked, stored once, answered.

Who sends is known from the key alone. The key opens one row, that row names the organization, and nothing in the message can name
another one. A message may be sent again after a lost answer: the same batch number with the same content changes nothing. Delivery is
"at least once" by the gateway and "stored once" here; nobody is promised more. A reading is never changed, filled in or averaged.
"""
import datetime as dt
import hashlib
import json
import re
from collections import Counter, defaultdict

from sqlalchemy import and_, or_, select
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.exc import IntegrityError

from . import meter_signature, meter_time, tenancy
from .auth import Principal
from .evidence_service import CodedError
from .ledger import audit
from .ledger_models import _now
from .meter_registry import approved_settings, key_hash, usable_key
from .meter_tables import Device, DeviceKey, MeterEvent, MeterPoint, Reading, ReadingBatch
from .models import ESGOrganization
from .ratelimit import BUCKETS

MOST_BYTES, MOST_READINGS = 256 * 1024, 1000
FUTURE, PAST = dt.timedelta(minutes=5), dt.timedelta(days=30)
VALUE = re.compile(r"-?\d{1,18}(\.\d{1,12})?")
SENT = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ")
SHOWN_REFUSALS = 50   # of one batch, in the answer and in the record; all of them are counted
ATTEMPTS = 5


def authenticate(db, authorization):
    """(key, gateway) or 401. The session belongs to the organization of the key afterwards."""
    refused = CodedError(401, "KEY_REFUSED", "This key is not accepted")  # one answer for every reason: a stranger learns nothing
    if not (authorization or "").lower().startswith("bearer "):
        raise refused
    digest = key_hash(authorization[7:].strip())
    tenancy.bind(db, invitation_sha256=digest)
    key = db.query(DeviceKey).filter(DeviceKey.key_sha256 == digest).first()
    if key is None or not usable_key(key):
        raise refused
    tenancy.enter(db, key.organization_id)
    organization = db.get(ESGOrganization, key.organization_id)
    gateway = db.query(Device).filter(Device.organization_id == key.organization_id, Device.id == key.device_id).first()
    if organization is None or organization.archived_at is not None or gateway is None:
        raise refused
    if gateway.state != "IN_SERVICE":
        raise CodedError(403, "DEVICE_NOT_IN_SERVICE", "This gateway is not in service")
    for bucket, name in (("readings", key.id), ("readings_all", key.organization_id)):
        if not BUCKETS[bucket].hit(name):
            raise CodedError(429, "TOO_MANY_MESSAGES", "Too many messages; send this batch again in a minute")
    return key, gateway


def _read(reading, now):
    """(point code, instant, value, unit), or a code. What is wrong with one reading is no reason to refuse the others."""
    if not isinstance(reading, dict) or set(reading) != {"point", "at", "value", "unit"} or not all(isinstance(v, str) for v in reading.values()):
        return "MALFORMED"
    if len(reading["point"]) > 60 or len(reading["at"]) > 40:
        return "MALFORMED"
    if not VALUE.fullmatch(reading["value"]):
        return "NOT_A_NUMBER"
    try:
        at = meter_time.to_utc(dt.datetime.fromisoformat(reading["at"]))
    except ValueError as e:
        return "TIME_WITHOUT_ZONE" if str(e) == "TIME_WITHOUT_ZONE" else "NOT_A_TIME"
    except OverflowError:
        return "NOT_A_TIME"
    if at > now + FUTURE:
        return "IN_THE_FUTURE"
    if at < now - PAST:
        return "TOO_OLD"
    return reading["point"], at, reading["value"], reading["unit"]


def _permitted(db, principal, gateway, codes):
    """{code: (point, [(from, may this gateway send for it?), ...])}"""
    points = {p.id: p for p in db.query(MeterPoint).filter(MeterPoint.organization_id == principal.organization_id, MeterPoint.code.in_(codes))} if codes else {}
    settings = approved_settings(db, principal, points) if points else {}
    devices = {i for i, in db.query(Device.id).filter(Device.organization_id == principal.organization_id, Device.state != "REMOVED", or_(
        Device.id == gateway.id, Device.gateway_id == gateway.id))}
    return {p.code: (p, [(meter_time.stored(s.valid_from), s.device_id in devices) for s in settings.get(i, [])]) for i, p in points.items()}


def _refuse(db, principal, status, code, message, gateway, batch, body, count=1):
    """A refusal that must leave a trace."""
    db.rollback()
    db.add(MeterEvent(organization_id=principal.organization_id, subject="BATCH", subject_id=gateway.id, action=code, person=principal.sub, at=_now(),
                      data={"batch": batch, "content_sha256": hashlib.sha256(body).hexdigest(), "beginning": body[:200].decode("utf-8", "replace")}))
    db.commit()
    raise CodedError(status, code, message)


def _answer(row, again):
    return {"batch": row.batch, "result": "ALREADY_RECEIVED" if again else "RECEIVED", "grade": row.grade, "received": row.received, "stored": row.stored,
            "repeated": row.repeated, "refused": row.refused, "refusals": row.refusals, "received_at": meter_time.stored(row.received_at).isoformat()}


def receive(db, authorization, batch, sent_at, signature, body: bytes, now=None) -> dict:
    key, gateway = authenticate(db, authorization)
    # The people of the organization see this name in their history; it has no rights of its own.
    principal = Principal(sub=f"gateway:{gateway.id}", organization_id=key.organization_id, role="", is_demo=gateway.origin != "PHYSICAL", is_platform_operator=False)
    now = now or _now()
    if not meter_signature.NAME.fullmatch(batch or "") or not SENT.fullmatch(sent_at or ""):
        raise CodedError(422, "HEADERS_NEEDED", "X-Batch and X-Sent-At (UTC, for example 2026-03-01T06:00:00Z) are needed")
    try:
        sent = dt.datetime.fromisoformat(sent_at)
    except ValueError:
        raise CodedError(422, "HEADERS_NEEDED", "X-Sent-At is not a time") from None
    fingerprint = None
    if key.public_key:
        try:
            fingerprint = meter_signature.verify(signature, key.id, batch, sent_at, body, now, lambda _: bytes.fromhex(key.public_key), lambda f: db.query(
                ReadingBatch.id).filter(ReadingBatch.signature_sha256 == f).first() is not None)
        except meter_signature.SignatureRefused as e:
            _refuse(db, principal, 401 if e.code != "REPLAYED" else 409, f"SIGNATURE_{e.code}", "The signature of this message is not accepted", gateway, batch, body)
    elif signature:
        raise CodedError(422, "NO_PUBLIC_KEY", "This key has no public key: the signature cannot be checked")

    content = hashlib.sha256(body).hexdigest()

    def known():
        row = db.query(ReadingBatch).filter(ReadingBatch.organization_id == principal.organization_id, ReadingBatch.device_id == gateway.id, ReadingBatch.batch == batch).first()
        if row is not None and row.content_sha256 != content:
            _refuse(db, principal, 409, "BATCH_CHANGED", "This batch number was used for other content", gateway, batch, body)
        return row
    if row := known():
        return _answer(row, True)
    try:
        readings = json.loads(body)["readings"]
        if not isinstance(readings, list) or not readings:
            raise ValueError
    except (ValueError, KeyError, TypeError, RecursionError):
        raise CodedError(422, "MESSAGE_NOT_READABLE", 'The message is {"readings": [...]} in JSON') from None
    if len(readings) > MOST_READINGS:
        raise CodedError(413, "TOO_MANY_READINGS", f"At most {MOST_READINGS} readings in one message")

    read = [_read(r, now) for r in readings]
    for attempt in range(ATTEMPTS):
        try:
            return _answer(_store(db, principal, gateway, batch, content, fingerprint, sent, now, readings, read), False)
        except IntegrityError:  # the same batch, or a reading of the same instant, arrived in another request at this moment
            db.rollback()
            if row := known():
                return _answer(row, True)
    raise CodedError(503, "TRY_AGAIN", "Too many messages for the same instants at once; send this batch again")


def _store(db, principal, gateway, batch, content, fingerprint, sent, now, readings, read) -> ReadingBatch:
    org = principal.organization_id
    permitted = _permitted(db, principal, gateway, {r[0] for r in read if not isinstance(r, str)})
    wanted, refusals, repeated = {}, [], 0

    def refuse(n, code):
        refusals.append({"n": n, "code": code, **({"point": readings[n]["point"][:60], "at": readings[n]["at"][:40]} if code not in ("MALFORMED",) else {})})
    for n, r in enumerate(read):
        if isinstance(r, str):
            refuse(n, r)
            continue
        code, at, value, unit = r
        point, since = permitted.get(code, (None, []))
        if point is None or point.origin != gateway.origin:
            refuse(n, "UNKNOWN_POINT")
        elif not next((mine for start, mine in reversed(since) if start <= at), False):
            refuse(n, "POINT_NOT_APPROVED")
        elif unit != point.unit:
            refuse(n, "WRONG_UNIT")
        elif (point.id, at) in wanted:
            if wanted[point.id, at][1] == value:
                repeated += 1
            else:
                refuse(n, "DIFFERENT_VALUE")
        else:
            wanted[point.id, at] = (n, value)
    times = defaultdict(list)
    for i, at in wanted:
        times[i].append(at)
    if times:
        for i, at, value in db.execute(select(Reading.point_id, Reading.at, Reading.value).where(Reading.organization_id == org, or_(*(
                and_(Reading.point_id == i, Reading.at.in_(ats)) for i, ats in times.items())))):
            n, new = wanted.pop((i, meter_time.stored(at)))
            if new == value:
                repeated += 1
            else:
                refuse(n, "DIFFERENT_VALUE")  # the first value stays; a person sees both
    refusals.sort(key=lambda r: r["n"])
    if any(r["code"] == "DIFFERENT_VALUE" for r in refusals):
        refusals = [{**r, "sent": readings[r["n"]]["value"][:32]} if r["code"] == "DIFFERENT_VALUE" else r for r in refusals]
    row = ReadingBatch(organization_id=org, device_id=gateway.id, origin=gateway.origin, batch=batch, grade=meter_signature.grade(gateway.origin, fingerprint is not None),
                       content_sha256=content, signature_sha256=fingerprint, sent_at=sent, received_at=now, received=len(readings), stored=len(wanted), repeated=repeated,
                       refused=len(refusals), refusals=refusals[:SHOWN_REFUSALS])
    db.add(row)
    db.flush()
    if wanted:
        insert = postgresql.insert if db.get_bind().dialect.name == "postgresql" else sqlite.insert
        done = db.execute(insert(Reading.__table__).values([{"point_id": i, "at": at, "organization_id": org, "value": value, "origin": gateway.origin, "batch_id": row.id,
                                                             "received_at": now} for (i, at), (_, value) in sorted(wanted.items())]).on_conflict_do_nothing())
        if done.rowcount != len(wanted):
            raise IntegrityError("another message stored the same instant", None, None)
    if refusals:
        audit(db, principal, "meter.readings.refused", "meter_batch", row.id, {"batch": batch, "codes": dict(Counter(r["code"] for r in refusals))})
    db.commit()
    return row

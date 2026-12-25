"""
Register of meters: devices, measuring points, their settings, keys and calibration certificates.

Writing something down makes nothing true. A setting or a certificate counts only after a second person approved it, a device may send
only after a second person put it into service, and whether it really sends is read from its messages, never from this register.

Gate G00-C is closed: a PHYSICAL device can be written down for planning, but it gets no key and cannot be put into service.
"""
import datetime as dt
import hashlib
import re
import secrets
from decimal import Decimal, InvalidOperation

from sqlalchemy.exc import IntegrityError

from . import meter_time
from .evidence_service import CodedError
from .ledger import _assert_independent_reviewer, _get, _jsonable, _need, _serialize, audit
from .ledger_models import EvidenceDocument, Facility, _now
from .meter_energy import COUNTER, KINDS, MOMENTARY
from .meter_flags import Calendar
from .meter_quality import Rules
from .meter_tables import DECISIONS, PHYSICAL, SIMULATED, Calibration, Device, DeviceKey, MeterEvent, MeterPoint, MeterSetting

PHYSICAL_DEVICES_BLOCKED = True  # gate G00-C. Opening it is a decision of the owner, not a setting
KEY_START, KEY_DAYS, KEYS_AT_ONCE = "cbn_gw_", 365, 2  # two, so that a key can be changed without a pause
CODE = re.compile(r"[A-Za-z0-9._-]{1,60}")
NUMBERS = ("ratio", "most", "least", "step", "high", "low", "idle", "transformer_pct")


def key_hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def note(db, principal, subject, row_id, action, reason=None, prepared_by=None, **data):
    """One event for the history of the record, one for the audit chain of the organization."""
    db.add(MeterEvent(organization_id=principal.organization_id, subject=subject, subject_id=row_id, action=action, prepared_by=prepared_by,
                      person=principal.sub, reason=reason, data=_jsonable(data), at=_now()))
    audit(db, principal, f"meter.{subject.lower()}.{action.lower()}", f"meter_{subject.lower()}", row_id, {"reason": reason, **data})


def _reason(text) -> str:
    if len((text or "").strip()) < 3:
        raise CodedError(422, "REASON_NEEDED", "Write down why")
    return text.strip()


def _new(db, row, code, message):
    """The database knows the rows of facilities this person cannot see; the answer does not say where the other one stands."""
    db.add(row)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise CodedError(409, code, message) from None


def _origin(principal, origin):
    if origin == SIMULATED and not principal.is_demo:
        raise CodedError(403, "SIMULATION_ONLY_IN_DEMO", "Simulated devices exist only in a demonstration workspace")


# --- devices and keys --------------------------------------------------------------------------------------

def create_device(db, principal, data) -> Device:
    _need(principal, "write")
    _origin(principal, data["origin"])
    _serialize(db, principal)
    _get(db, Facility, principal, data["facility_id"])
    if data.get("gateway_id"):
        gateway = _get(db, Device, principal, data["gateway_id"])
        if data["role"] != "METER" or gateway.role != "GATEWAY" or (gateway.origin, gateway.facility_id) != (data["origin"], data["facility_id"]) or gateway.state == "REMOVED":
            raise CodedError(422, "GATEWAY_DOES_NOT_FIT", "A meter stands behind a gateway of the same facility and origin")
    if db.query(Device.id).filter(Device.organization_id == principal.organization_id, Device.maker == data["maker"], Device.serial == data["serial"]).first():
        raise CodedError(409, "DEVICE_EXISTS", "A device of this maker with this serial number is already registered")
    device = Device(organization_id=principal.organization_id, state="REGISTERED", created_by=principal.sub, created_at=_now(), **data)
    _new(db, device, "DEVICE_EXISTS", "A device of this maker with this serial number is already registered")
    note(db, principal, "DEVICE", device.id, "REGISTERED", **data)
    db.commit()
    return device


MOVES = {"REGISTERED": ("IN_SERVICE", "REMOVED"), "IN_SERVICE": ("PAUSED", "REMOVED"), "PAUSED": ("IN_SERVICE", "REMOVED"), "REMOVED": ()}


def move_device(db, principal, device_id, to, reason) -> Device:
    """IN_SERVICE means "may send". It says nothing about whether the device works: that is read from its messages."""
    _need(principal, "review" if to == "IN_SERVICE" else "write")
    reason = _reason(reason)
    _serialize(db, principal)
    device = _get(db, Device, principal, device_id)
    if to not in MOVES[device.state]:
        raise CodedError(409, "DEVICE_MOVED_ON", f"A device that is {device.state} cannot become {to}")
    if to == "IN_SERVICE":
        if device.origin == PHYSICAL and PHYSICAL_DEVICES_BLOCKED:
            raise CodedError(403, "PHYSICAL_DEVICES_BLOCKED", "Real devices are not released yet (gate G00-C)")
        _assert_independent_reviewer(db, principal, device.created_by, noun="device")
    was, device.state, device.state_by, device.state_at = device.state, to, principal.sub, _now()
    if to == "REMOVED":
        for key in db.query(DeviceKey).filter(DeviceKey.organization_id == principal.organization_id, DeviceKey.device_id == device.id, DeviceKey.revoked_at.is_(None)):
            key.revoked_at, key.revoked_by = _now(), principal.sub
    note(db, principal, "DEVICE", device.id, to, reason, **{"from": was})
    db.commit()
    return device


def usable_key(key, now=None) -> bool:
    return key.revoked_at is None and meter_time.stored(key.expires_at) > (now or _now())


def create_key(db, principal, device_id, days=90, public_key=None):
    """(row, key). The key is returned here once and is not stored."""
    _need(principal, "admin")
    _serialize(db, principal)
    device = _get(db, Device, principal, device_id)
    if device.origin == PHYSICAL and PHYSICAL_DEVICES_BLOCKED:
        raise CodedError(403, "PHYSICAL_DEVICES_BLOCKED", "Real devices are not released yet (gate G00-C)")
    if device.role != "GATEWAY" or device.state != "IN_SERVICE":
        raise CodedError(409, "DEVICE_NOT_IN_SERVICE", "Only a gateway in service gets a key")
    if sum(usable_key(k) for k in db.query(DeviceKey).filter(DeviceKey.organization_id == principal.organization_id, DeviceKey.device_id == device.id)) >= KEYS_AT_ONCE:
        raise CodedError(409, "TOO_MANY_KEYS", f"A gateway has at most {KEYS_AT_ONCE} keys; revoke one first")
    key = KEY_START + secrets.token_urlsafe(32)
    row = DeviceKey(organization_id=principal.organization_id, device_id=device.id, key_sha256=key_hash(key), last4=key[-4:], public_key=public_key,
                    created_by=principal.sub, created_at=_now(), expires_at=_now() + dt.timedelta(days=min(days, KEY_DAYS)))
    db.add(row)
    db.flush()
    note(db, principal, "KEY", row.id, "CREATED", device_id=device.id, expires_at=row.expires_at, signs=bool(public_key))
    db.commit()
    return row, key


def revoke_key(db, principal, key_id, reason) -> DeviceKey:
    _need(principal, "admin")
    reason = _reason(reason)
    _serialize(db, principal)
    row = _get(db, DeviceKey, principal, key_id)
    if row.revoked_at is not None:
        raise CodedError(409, "KEY_ALREADY_REVOKED", "This key was revoked before")
    row.revoked_at, row.revoked_by = _now(), principal.sub
    note(db, principal, "KEY", row.id, "REVOKED", reason, device_id=row.device_id)
    db.commit()
    return row


# --- points and settings -------------------------------------------------------------------------------------

def create_point(db, principal, data) -> MeterPoint:
    _need(principal, "write")
    _origin(principal, data["origin"])
    _serialize(db, principal)
    _get(db, Facility, principal, data["facility_id"])
    if data["kind"] not in KINDS or data["unit"] not in KINDS[data["kind"]].units:
        raise CodedError(422, "UNIT_NOT_PERMITTED", "This unit does not belong to this kind of measurement")
    if not CODE.fullmatch(data["code"]):
        raise CodedError(422, "CODE_NOT_PERMITTED", "The code has letters, digits, dot, hyphen and underscore only")
    if db.query(MeterPoint.id).filter(MeterPoint.organization_id == principal.organization_id, MeterPoint.code == data["code"]).first():
        raise CodedError(409, "CODE_EXISTS", "Another measuring point has this code")
    point = MeterPoint(organization_id=principal.organization_id, created_by=principal.sub, created_at=_now(), **data)
    _new(db, point, "CODE_EXISTS", "Another measuring point has this code")
    note(db, principal, "POINT", point.id, "REGISTERED", **data)
    db.commit()
    return point


def _number(content, name):
    text = content.get(name)
    if text is None:
        return None
    try:
        value = Decimal(text)
    except InvalidOperation:
        value = Decimal("NaN")
    if not value.is_finite():
        raise CodedError(422, "NOT_A_NUMBER", f"{name} is not a number")
    return value


def decisions(db, principal, ids) -> dict:
    """{subject id: its one decision}"""
    ids = list(ids)
    return {e.subject_id: e for i in range(0, len(ids), 500) for e in db.query(MeterEvent).filter(
        MeterEvent.organization_id == principal.organization_id, MeterEvent.subject_id.in_(ids[i:i + 500]), MeterEvent.action.in_(DECISIONS))}


def approved_settings(db, principal, point_ids=None) -> dict:
    """{point id: [setting, ...]} oldest first. One ends where the next begins."""
    q = db.query(MeterSetting).join(MeterEvent, (MeterEvent.subject_id == MeterSetting.id) & (MeterEvent.organization_id == MeterSetting.organization_id)
                                    & (MeterEvent.action == "APPROVED")).filter(MeterSetting.organization_id == principal.organization_id)
    if point_ids is not None:
        q = q.filter(MeterSetting.point_id.in_(list(point_ids)))
    out = {}
    for s in q.order_by(MeterSetting.valid_from, MeterSetting.version):
        out.setdefault(s.point_id, []).append(s)
    return out


def rules_of(point, setting) -> Rules:
    c, kind = setting.content, KINDS[point.kind]
    n = lambda name: _number(c, name)
    return Rules(every=int(c["every_s"]) * 1_000_000, scale=kind.units[point.unit] * (n("ratio") or Decimal(1)), digits=c.get("digits"), most=n("most"),
                 least=n("least"), step=n("step"), stuck_after=int(c["stuck_after_s"]) * 1_000_000 if c.get("stuck_after_s") else None)


def calendar_of(setting, zone: str) -> Calendar:
    c = setting.content
    return Calendar(zone, frozenset(c.get("days_off", ())), c.get("opens"), c.get("closes"), frozenset(dt.date.fromisoformat(d) for d in c.get("holidays", ())))


def propose_setting(db, principal, point_id, data) -> MeterSetting:
    _need(principal, "write")
    reason, content = _reason(data["reason"]), data["content"]
    _serialize(db, principal)
    point, device = _get(db, MeterPoint, principal, point_id), _get(db, Device, principal, data["device_id"])
    if (device.origin, device.facility_id) != (point.origin, point.facility_id) or device.state == "REMOVED":
        raise CodedError(422, "DEVICE_DOES_NOT_FIT", "The device stands at the same facility, has the same origin and is not removed")
    kind = KINDS[point.kind]
    for name in NUMBERS:
        value = _number(content, name)
        if value is not None and name in ("ratio", "most", "step", "transformer_pct") and value <= 0:
            raise CodedError(422, "NOT_A_NUMBER", f"{name} must be more than 0")
    if kind.nature != COUNTER and content.get("digits") is not None or kind.nature != MOMENTARY and any(content.get(n) is not None for n in ("least", "step", "stuck_after_s")):
        raise CodedError(422, "SETTING_DOES_NOT_FIT", "This limit does not belong to this kind of measurement")
    if (content.get("opens") is None) != (content.get("closes") is None) or (content.get("opens") is not None and content["opens"] >= content["closes"]):
        raise CodedError(422, "WORKING_HOURS", "Working hours need a beginning before their end")
    if data.get("parent_id"):
        above, tree = _get(db, MeterPoint, principal, data["parent_id"]), approved_settings(db, principal)
        if (above.facility_id, above.kind, above.origin) != (point.facility_id, point.kind, point.origin):
            raise CodedError(422, "PARENT_DOES_NOT_FIT", "The meter above measures the same thing at the same facility")
        _no_circle(point.id, above.id, tree)
    last = db.query(MeterSetting).filter(MeterSetting.organization_id == principal.organization_id, MeterSetting.point_id == point.id).order_by(MeterSetting.version.desc()).first()
    setting = MeterSetting(organization_id=principal.organization_id, point_id=point.id, origin=point.origin, version=last.version + 1 if last else 1,
                           valid_from=meter_time.to_utc(data["valid_from"]), parent_id=data.get("parent_id"), device_id=device.id, content=_jsonable(content), reason=reason,
                           created_by=principal.sub, created_at=_now())
    db.add(setting)
    db.flush()
    note(db, principal, "SETTING", setting.id, "PROPOSED", reason, point_id=point.id, version=setting.version, valid_from=setting.valid_from,
         parent_id=setting.parent_id, device_id=device.id, content=content)
    db.commit()
    return setting


def _no_circle(point_id, above_id, tree):
    seen = {point_id}
    while above_id:
        if above_id in seen:
            raise CodedError(422, "METERS_IN_A_CIRCLE", "A meter cannot stand behind itself")
        seen.add(above_id)
        above_id = tree[above_id][-1].parent_id if above_id in tree else None


def decide(db, principal, subject, row_id, approve, comment):
    """The one decision about a setting or a certificate, by somebody who did not prepare it."""
    _need(principal, "review")
    comment = _reason(comment)
    _serialize(db, principal)
    row = _get(db, {"SETTING": MeterSetting, "CALIBRATION": Calibration}[subject], principal, row_id)
    _assert_independent_reviewer(db, principal, row.created_by, noun=subject.lower())
    if decisions(db, principal, [row.id]):
        raise CodedError(409, "ALREADY_DECIDED", "Somebody decided this before")
    if approve and subject == "CALIBRATION" and _get(db, EvidenceDocument, principal, row.evidence_id).status != "APPROVED":
        raise CodedError(409, "EVIDENCE_NOT_APPROVED", "The document of the certificate has to be checked and approved first")
    if approve and subject == "SETTING":
        tree = approved_settings(db, principal)
        before = tree.get(row.point_id)
        if before and meter_time.stored(row.valid_from) <= meter_time.stored(before[-1].valid_from):
            raise CodedError(409, "SETTING_IS_OLDER", "A setting begins after the one in force; the past keeps its own")
        _no_circle(row.point_id, row.parent_id, tree)  # the tree may have changed since it was proposed
    note(db, principal, subject, row.id, "APPROVED" if approve else "REJECTED", comment, prepared_by=row.created_by)
    db.commit()
    return row


# --- calibration -----------------------------------------------------------------------------------------------

def create_calibration(db, principal, device_id, data) -> Calibration:
    _need(principal, "write")
    _serialize(db, principal)
    device = _get(db, Device, principal, device_id)
    if device.origin != PHYSICAL:
        raise CodedError(422, "SIMULATED_CANNOT_BE_CALIBRATED", "Nobody can calibrate a device that does not exist")
    document = _get(db, EvidenceDocument, principal, data["evidence_id"])
    if data["valid_until"] < data["calibrated_on"] or data["calibrated_on"] > _now().date():
        raise CodedError(422, "CALIBRATION_DATES", "The dates of the certificate do not fit")
    for p in data["points"]:
        _number(p, "reference"), _number(p, "shown")
    row = Calibration(organization_id=principal.organization_id, device_id=device.id, origin=PHYSICAL, created_by=principal.sub, created_at=_now(),
                      **{**data, "evidence_id": document.id, "points": _jsonable(data["points"])})
    db.add(row)
    db.flush()
    note(db, principal, "CALIBRATION", row.id, "PROPOSED", **{**data, "device_id": device.id})
    db.commit()
    return row


def calibrations(db, principal, device_ids) -> dict:
    """{device id: approved certificates}. The certificate's days are whole days in UTC of the first to the last."""
    q = db.query(Calibration).join(MeterEvent, (MeterEvent.subject_id == Calibration.id) & (MeterEvent.organization_id == Calibration.organization_id)
                                   & (MeterEvent.action == "APPROVED")).filter(Calibration.organization_id == principal.organization_id, Calibration.device_id.in_(list(device_ids)))
    out = {}
    for c in q.order_by(Calibration.calibrated_on):
        out.setdefault(c.device_id, []).append(c)
    return out


# --- how meters are wired: asked by the ledger ----------------------------------------------------------------------

def wired_behind(db, principal, facility_id, activity_type, ref_a, ref_b, day: dt.date):
    """(lower, upper) meter number if the approved wiring of that day says that one of two meters stands behind the other, else None."""
    if not ref_a or not ref_b:
        return None
    points = {p.id: p for p in db.query(MeterPoint).filter(MeterPoint.organization_id == principal.organization_id, MeterPoint.facility_id == facility_id, MeterPoint.origin == PHYSICAL)
              if KINDS[p.kind].supply == activity_type}
    end = dt.datetime.combine(day, dt.time.max, dt.timezone.utc)
    now = {i: next((s for s in reversed(rows) if meter_time.stored(s.valid_from) <= end), None) for i, rows in approved_settings(db, principal, points).items()} if points else {}
    ref = {i: s.content.get("meter_ref") for i, s in now.items() if s}
    for low, high in ((ref_a, ref_b), (ref_b, ref_a)):
        for i in [i for i, r in ref.items() if r == low]:
            above, steps = now[i].parent_id, 0
            while above and steps < 50:
                if ref.get(above) == high:
                    return low, high
                above, steps = now[above].parent_id if now.get(above) else None, steps + 1
    return None


def history(db, principal, row_id, limit=200):
    """Events of one record and, for a point or device, of everything that belongs to it."""
    _need(principal, "read")
    ids = {row_id}
    for model, column in ((MeterSetting, MeterSetting.point_id), (DeviceKey, DeviceKey.device_id), (Calibration, Calibration.device_id)):
        ids |= {i for i, in db.query(model.id).filter(model.organization_id == principal.organization_id, column == row_id)}
    return db.query(MeterEvent).filter(MeterEvent.organization_id == principal.organization_id, MeterEvent.subject_id.in_(list(ids))).order_by(
        MeterEvent.at.desc(), MeterEvent.id).limit(limit).all()

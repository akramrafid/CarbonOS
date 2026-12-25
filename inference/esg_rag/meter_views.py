"""
What the readings say. Everything here is calculated on request from the stored readings with the settings that were in force at the
time; nothing is written, except by draft_activity, which writes an ordinary draft for the ordinary approval.

A time without readings is "not measured". A figure built on simulated readings says so in the same answer.
"""
import datetime as dt
from collections import Counter
from decimal import Decimal

from sqlalchemy import func, select, text as sql

from . import ledger, meter_energy as me, meter_flags as mf, meter_quality as mq, meter_time
from .evidence_service import CodedError
from .ledger import _get, _need
from .ledger_models import ActivityRecord, Facility, _now
from .meter_registry import approved_settings, calendar_of, calibrations, rules_of, usable_key, _number
from .meter_tables import PHYSICAL, SIMULATED, STILL_OPEN, Device, DeviceKey, Incident, MeterPoint, MeterSetting, Reading, ReadingBatch

D = Decimal
STEPS = {"quarter": 900, "hour": 3600, "day": None}
MOST_STEPS, MOST_DAYS = 3000, 93
SILENT_AFTER = 4          # times the usual distance of readings; at least SILENT_LEAST
SILENT_LEAST = dt.timedelta(minutes=15)
BILL_CLASS_PCT = None     # the accuracy class of the supplier's meter is not on the bills this platform reads
EXPERIMENTAL = ("UNUSUAL",)  # docs/carbonos-v4/p09/07: missed its limits in seven of nine cases


def iso(us: int) -> str:
    return me.moment(us).isoformat()


def text(value):
    return None if value is None else format(value, "f")


# --- the readings of a point with the settings of their time --------------------------------------------------------

def spans(settings, start: int, end: int):
    """[(from, to, setting or None)]: which setting was in force when."""
    borders = [(me.micros(meter_time.stored(s.valid_from)), s) for s in settings]
    out, at = [], start
    for i, (begin, s) in enumerate(borders):
        stop = borders[i + 1][0] if i + 1 < len(borders) else end
        a, b = max(begin, start), min(stop, end)
        if a < b:
            if at < a:
                out.append((at, a, None))
            out.append((a, b, s))
            at = b
    return out + ([(at, end, None)] if at < end else [])


def rows_of(db, principal, point, start: int, end: int):
    """(time, value, received), sorted, as numbers."""
    q = select(Reading.at, Reading.value, Reading.received_at).where(Reading.organization_id == principal.organization_id, Reading.point_id == point.id,
                                                                     Reading.at >= me.moment(start), Reading.at <= me.moment(end)).order_by(Reading.at)
    return [(me.micros(meter_time.stored(a)), D(v), me.micros(meter_time.stored(r))) for a, v, r in db.execute(q)]


def certified(certificates):
    """[(from, to)] in microseconds, whole days."""
    day = lambda d: me.micros(dt.datetime.combine(d, dt.time(), dt.timezone.utc))
    return [(day(c.calibrated_on), day(c.valid_until + dt.timedelta(days=1))) for c in certificates]


class Series:
    """The judged readings of one point between two instants."""

    def __init__(self, db, principal, point, start: int, end: int, settings=None):
        self.point, self.kind, self.start, self.end = point, me.KINDS[point.kind], start, end
        self.spans = spans(settings if settings is not None else approved_settings(db, principal, [point.id]).get(point.id, []), start, end)
        self.setting = next((s for _, _, s in reversed(self.spans) if s), None)
        self.certificates = calibrations(db, principal, {s.device_id for _, _, s in self.spans if s}) if point.origin == PHYSICAL else {}
        self.rows, self.states, self.findings, self.not_judged = [], [], [], set()
        self.segments, self.known = [], {}
        margin = max((rules_of(point, s).gap for _, _, s in self.spans if s), default=0)
        everything = rows_of(db, principal, point, start - margin, end + margin) if self.setting else []
        for a, b, s in self.spans:
            if s is None:
                self.segments.append((a, b, None, [], []))
                continue
            rules = rules_of(point, s)
            # A reading exactly at the change belongs to both sides: the old setting ends with it and the new one begins with it.
            rows = [r for r in everything if (a if a > start else start - margin) <= r[0] <= (b if b < end else end + margin)]
            states, findings, not_judged = mq.judge(self.kind, rules, rows, certified(self.certificates.get(s.device_id, [])), a, b)
            self.segments.append((a, b, rules, rows, states))
            inside = [i for i, r in enumerate(rows) if a <= r[0] < b or (r[0] == b == end)]
            self.rows += [rows[i] for i in inside]
            self.states += [states[i] for i in inside]
            self.findings += [f for f in findings if f.end >= a and f.start <= b]
            self.not_judged |= set(not_judged)

    def parts(self, edges):
        """The amount in every stretch between the edges, each piece with the setting of its time."""
        out = [me.Part(a, b) for a, b in zip(edges, edges[1:])]
        for number, (a, b, rules, rows, states) in enumerate(self.segments):
            cut = sorted({a, b, *(e for e in edges if a < e < b)})
            if rules is None:
                pieces = [me.Part(x, y, unknown=[(x, y, "NO_SETTING")]) for x, y in zip(cut, cut[1:])]
            else:
                if number not in self.known:
                    good = mq.usable(rows, states)
                    self.known[number] = good, me.steps(good, rules.scale, rules.digits, rules.most) if self.kind.nature == me.COUNTER else None
                good, amounts = self.known[number]
                pieces = me.measure(self.kind.nature, good, cut, rules.gap, rules.scale, rules.digits, rules.most, amounts)
            i = 0
            for p in pieces:
                while i < len(out) and out[i].end <= p.start:
                    i += 1
                if i < len(out) and out[i].start <= p.start:
                    out[i].known += p.known
                    out[i].measured += p.measured
                    for u in p.unknown:
                        out[i].miss(*u)
        return out

    def hours(self, least=None):
        """Whole hours: (starts, mean of the measured time or None). `least`: the share that must be measured; without it, all of it."""
        begin = self.start + (-self.start) % me.HOUR
        edges = list(range(begin, self.end + 1, me.HOUR))
        parts = self.parts(edges) if len(edges) > 1 else []
        return [me.moment(p.start) for p in parts], [float(p.average) if (p.complete if least is None else p.measured and p.share >= least) else None for p in parts]


def edges_of(start: dt.date, end: dt.date, step: str, zone: str):
    """Edges in UTC of the local days start to end (inclusive). A day of a clock change has 23 or 25 hours."""
    days = [start + dt.timedelta(days=i) for i in range((end - start).days + 1)]
    borders = [me.micros(meter_time.local_day(d, zone)[0]) for d in days] + [me.micros(meter_time.local_day(end, zone)[1])]
    if STEPS[step] is None:
        return borders
    return list(range(borders[0], borders[-1], STEPS[step] * me.SECOND)) + [borders[-1]]


def _range(start, end, step):
    if end < start or (end - start).days >= MOST_DAYS:
        raise CodedError(422, "RANGE_TOO_LONG", f"Choose at most {MOST_DAYS} days")
    if STEPS[step] and (end - start).days * 86400 // STEPS[step] > MOST_STEPS:
        raise CodedError(422, "RANGE_TOO_LONG", "Choose longer steps or fewer days")


def flags_of(series: Series, zone: str):
    """Flags of the rules with a limit that a person entered."""
    if series.setting is None or series.kind.nature == me.STATE or all(series.setting.content.get(k) is None for k in ("high", "low", "idle")):
        return []
    number = lambda name: None if series.setting.content.get(name) is None else float(_number(series.setting.content, name))
    return mf.check(*series.hours(), calendar_of(series.setting, zone), high=number("high"), low=number("low"), idle=number("idle"))


def unusual_report(db, principal, point_id, start: dt.date, end: dt.date) -> dict:
    """The experimental rule and what it says about itself; `unusual` is None where nobody switched it on. A question of its own, because it reads
    fourteen weeks more: six for "usual" and eight to test itself. No figure waits for it. Its weeks begin at fixed times, so that the answer does
    not depend on the days that are shown."""
    _need(principal, "read")
    _range(start, end, "day")
    point = _get(db, MeterPoint, principal, point_id)
    zone = meter_time.zone_of(_get(db, Facility, principal, point.facility_id))
    edges = edges_of(start, end, "day", zone)
    first, last = edges[0], min(edges[-1], me.micros(_now()))
    settings = approved_settings(db, principal, [point.id]).get(point.id, [])
    setting = next((s for _, _, s in reversed(spans(settings, first, last)) if s), None) if first < last else None
    out = {"flags": [], "unusual": None, "simulated": point.origin == SIMULATED, "version": mf.VERSION}
    if setting is None or me.KINDS[point.kind].nature == me.STATE or not setting.content.get("unusual"):
        return out
    week = mf.WEEK * me.HOUR
    times, amounts = Series(db, principal, point, (first - 14 * week) // week * week, last, settings).hours(0.5)
    flags, tested = mf.unusual(times, amounts, calendar_of(setting, zone))
    begin = me.moment(first)
    judged = [f for a, b, f in tested if times[b - 1] >= begin]
    itself = judged[-1] if judged else mf.Fitness(None)
    return {**out, "flags": [_flag(f) for f in flags if f.end > begin][:200],
            "unusual": {"judges": itself.judges, "flags_a_week": round(itself.flags_a_week, 2), "noticed_high": round(itself.noticed_high, 3),
                        "noticed_low": round(itself.noticed_low, 3), "tested": itself.limit is not None}}


def _flag(f):
    return {"rule": f.rule, "start": f.start.isoformat(), "end": f.end.isoformat(), "hours": f.hours, "observed": round(f.observed, 3), "direction": f.direction,
            "expected": None if f.expected is None else round(f.expected, 3), "low": None if f.low is None else round(f.low, 3),
            "high": None if f.high is None else round(f.high, 3), "experimental": f.rule in EXPERIMENTAL}


def point_report(db, principal, point_id, start: dt.date, end: dt.date, step="hour") -> dict:
    _need(principal, "read")
    _range(start, end, step)
    point = _get(db, MeterPoint, principal, point_id)
    facility = _get(db, Facility, principal, point.facility_id)
    zone = meter_time.zone_of(facility)
    edges = edges_of(start, end, step, zone)
    now = me.micros(_now())
    edges = [e for e in edges if e < now] + ([now] if edges[-1] > now else [])  # the future is not "missing"
    out = {"point": point_out(point), "time_zone": zone, "step": step, "unit": me.KINDS[point.kind].base, "nature": me.KINDS[point.kind].nature,
           "simulated": point.origin == SIMULATED, "versions": {"energy": me.VERSION, "quality": mq.VERSION, "flags": mf.VERSION}}
    if len(edges) < 2:
        return {**out, "parts": [], "summary": None, "findings": [], "flags": [], "states": {}, "not_judged": [], "setting": None}
    s = Series(db, principal, point, edges[0], edges[-1])
    whole = s.parts([edges[0], edges[-1]])[0]
    summary = {"start": iso(edges[0]), "end": iso(edges[-1]), "measured_share": text(whole.share.quantize(me.STEP)), "complete": whole.complete}
    parts = []
    if s.kind.nature == me.STATE:
        gap = max((r.gap for _, _, r, _, _ in s.segments if r), default=0)
        summary["durations_s"] = {k: v // me.SECOND for k, v in me.durations(mq.usable(s.rows, s.states), edges[0], edges[-1], gap).items()}
    else:
        for p in s.parts(edges):
            parts.append({"start": iso(p.start), "end": iso(p.end), "average": text(p.average) if p.measured else None, "amount": text(p.known.quantize(me.STEP)) if p.measured else None,
                          "share": float(p.share), "reason": p.unknown[0][2] if p.unknown else None})
        if s.kind.nature == me.COUNTER or s.kind.base == "kW":
            quarter = 900 * me.SECOND
            first = edges[0] + (-edges[0]) % quarter
            top, at, left_out = me.peak(s.parts(list(range(first, edges[-1] + 1, quarter)))) if edges[-1] - first >= quarter else (None, None, 0)
            summary.update(amount=text(whole.known.quantize(me.STEP)), total=text(whole.total), peak=text(top), peak_at=iso(at) if at else None, quarters_not_measured=left_out)
        summary.update(average=text(whole.average) if whole.measured else None)
    flags = flags_of(s, zone)
    counts = Counter()
    for f in s.findings:
        counts[f.code] += 1
    return {**out, "parts": parts, "summary": summary, "states": dict(Counter(s.states)), "readings": len(s.rows),
            "findings": [{"code": f.code, "state": f.state, "start": iso(f.start), "end": iso(f.end), "count": f.count} for f in s.findings[:200]], "finding_counts": dict(counts),
            "flags": [_flag(f) for f in flags[:200]], "not_judged": sorted(s.not_judged),
            "setting": setting_out(s.setting) if s.setting else None, "settings_in_range": sum(x is not None for _, _, x in s.spans)}


def raw_readings(db, principal, point_id, start: dt.datetime, end: dt.datetime, limit: int) -> dict:
    """The readings as they were sent, with the state each has now. For a person who checks a figure."""
    _need(principal, "read")
    point = _get(db, MeterPoint, principal, point_id)
    a, b = me.micros(meter_time.to_utc(start)), me.micros(meter_time.to_utc(end))
    if b <= a or b - a > 32 * 24 * me.HOUR:
        raise CodedError(422, "RANGE_TOO_LONG", "Choose at most 32 days")
    s = Series(db, principal, point, a, b)
    state = {r[0]: x for r, x in zip(s.rows, s.states)}
    q = db.query(Reading.at, Reading.value, Reading.received_at, Reading.batch_id, ReadingBatch.batch, ReadingBatch.grade).join(
        ReadingBatch, (ReadingBatch.id == Reading.batch_id) & (ReadingBatch.organization_id == Reading.organization_id)).filter(
        Reading.organization_id == principal.organization_id, Reading.point_id == point.id, Reading.at >= me.moment(a), Reading.at <= me.moment(b)).order_by(Reading.at)
    rows = q.limit(limit + 1).all()
    return {"unit": point.unit, "simulated": point.origin == SIMULATED, "more": len(rows) > limit, "items": [
        {"at": meter_time.stored(r.at).isoformat(), "value": r.value, "received_at": meter_time.stored(r.received_at).isoformat(), "batch": r.batch, "grade": r.grade,
         "state": state.get(me.micros(meter_time.stored(r.at)))} for r in rows[:limit]]}


# --- devices: what their messages show ------------------------------------------------------------------------------

def device_health(db, principal, devices, now=None) -> dict:
    """{device id: ...}. A device is called sending because a message arrived, never because it is configured."""
    now = now or _now()
    org = principal.organization_id
    gateways = [d for d in devices if d.role == "GATEWAY"]
    settings = [s[-1] for s in approved_settings(db, principal).values()]
    every, behind = {}, {d.id: d.gateway_id or d.id for d in db.query(Device).filter(Device.organization_id == org)}
    for s in settings:
        g = behind.get(s.device_id)
        every[g] = min(every.get(g, 10**9), int(s.content["every_s"]))
    out = {}
    for d in gateways:
        last = db.query(ReadingBatch).filter(ReadingBatch.organization_id == org, ReadingBatch.device_id == d.id).order_by(ReadingBatch.received_at.desc()).limit(mq.CLOCK_MESSAGES).all()
        day = db.query(func.count(), func.coalesce(func.sum(ReadingBatch.stored), 0), func.coalesce(func.sum(ReadingBatch.refused), 0), func.coalesce(func.sum(ReadingBatch.repeated), 0)).filter(
            ReadingBatch.organization_id == org, ReadingBatch.device_id == d.id, ReadingBatch.received_at >= now - dt.timedelta(days=1)).one()
        heard = meter_time.stored(last[0].received_at) if last else None
        limit = max(SILENT_LEAST, dt.timedelta(seconds=SILENT_AFTER * every[d.id])) if d.id in every else None
        offset = mq.clock([(me.micros(meter_time.stored(b.sent_at)), me.micros(meter_time.stored(b.received_at))) for b in reversed(last)])
        state = "NEVER_HEARD" if heard is None else "NOT_IN_SERVICE" if d.state != "IN_SERVICE" else "NO_POINTS" if limit is None else "SILENT" if now - heard > limit else "HEARD"
        keys = db.query(DeviceKey).filter(DeviceKey.organization_id == org, DeviceKey.device_id == d.id).all()
        ends = [meter_time.stored(k.expires_at) for k in keys if usable_key(k, now)]
        out[d.id] = {"contact": state, "last_message_at": heard.isoformat() if heard else None, "silent_after_s": int(limit.total_seconds()) if limit else None,
                     "clock_offset_s": None if offset is None else round(offset / me.SECOND, 1), "clock_wrong": offset is not None and abs(offset) > mq.CLOCK_LIMIT,
                     "last_day": {"messages": day[0], "stored": int(day[1]), "refused": int(day[2]), "repeated": int(day[3])},
                     "key_ends_at": max(ends).isoformat() if ends else None}
    return out


def last_readings(db, principal, points) -> dict:
    """{point id: (instant, value)} of the newest reading."""
    out = {}
    for p in points:  # one short look into the key for each point
        r = db.execute(select(Reading.at, Reading.value).where(Reading.point_id == p.id, Reading.organization_id == principal.organization_id).order_by(Reading.at.desc()).limit(1)).first()
        if r:
            out[p.id] = (meter_time.stored(r.at), r.value)
    return out


def point_out(p):
    return {k: getattr(p, k) for k in ("id", "facility_id", "code", "name", "kind", "unit", "origin", "created_by", "created_at")}


def setting_out(s, decision=None):
    return {"id": s.id, "point_id": s.point_id, "version": s.version, "valid_from": meter_time.stored(s.valid_from).isoformat(), "parent_id": s.parent_id, "device_id": s.device_id,
            "content": s.content, "reason": s.reason, "created_by": s.created_by, **({} if decision is None else {"state": decision})}


def device_out(d):
    return {k: getattr(d, k) for k in ("id", "facility_id", "origin", "role", "gateway_id", "name", "maker", "model", "serial", "firmware", "state", "state_by", "created_by", "created_at")}


def overview(db, principal, facility_id=None) -> dict:
    """One page: the sites, their meters as a tree, the last reading of each and what is open."""
    _need(principal, "read")
    org = principal.organization_id
    sites = db.query(Facility).filter(Facility.organization_id == org, *([Facility.id == facility_id] if facility_id else [])).order_by(Facility.name).all()
    if facility_id and not sites:
        _get(db, Facility, principal, facility_id)
    ids = [f.id for f in sites]
    points = db.query(MeterPoint).filter(MeterPoint.organization_id == org, MeterPoint.facility_id.in_(ids)).order_by(MeterPoint.code).all()
    devices = db.query(Device).filter(Device.organization_id == org, Device.facility_id.in_(ids)).order_by(Device.name, Device.id).all()
    settings, last, health, now = approved_settings(db, principal), last_readings(db, principal, points), device_health(db, principal, devices), _now()
    waiting = db.query(MeterSetting.point_id, func.count()).filter(MeterSetting.organization_id == org).group_by(MeterSetting.point_id).all()
    decided = Counter(s.point_id for rows in settings.values() for s in rows)
    open_ = Counter()
    for subject, severity, n in db.query(Incident.subject_id, Incident.severity, func.count()).filter(Incident.organization_id == org, sql(STILL_OPEN)).group_by(Incident.subject_id, Incident.severity):
        open_[subject, severity] = n
    incidents = lambda i: {s: open_[i, s] for s in ("high", "medium", "low") if open_[i, s]}

    def one(p):
        s = settings.get(p.id, [None])[-1]
        at, value = last.get(p.id, (None, None))
        limit = max(SILENT_LEAST, dt.timedelta(seconds=SILENT_AFTER * int(s.content["every_s"]))) if s else None
        contact = "NO_SETTING" if s is None else "NEVER_HEARD" if at is None else "SILENT" if now - at > limit else "HEARD"
        return {**point_out(p), "simulated": p.origin == SIMULATED, "parent_id": s.parent_id if s else None, "device_id": s.device_id if s else None, "meter_ref": s.content.get("meter_ref") if s else None,
                "last_at": at.isoformat() if at else None, "last_value": value, "contact": contact, "incidents": incidents(p.id), "nature": me.KINDS[p.kind].nature, "base": me.KINDS[p.kind].base}
    return {"now": now.isoformat(), "physical_devices": "BLOCKED", "facilities": [{"id": f.id, "name": f.name, "country": f.country, "time_zone": meter_time.zone_of(f)} for f in sites],
            "points": [one(p) for p in points], "devices": [{**device_out(d), "simulated": d.origin == SIMULATED, "health": health.get(d.id), "incidents": incidents(d.id)} for d in devices],
            "undecided_settings": sum(max(0, n - decided[i]) for i, n in dict(waiting).items() if i in {p.id for p in points}),
            "simulated_only": bool(points) and all(p.origin == SIMULATED for p in points)}


# --- comparison: the parts with the whole, the meter with the bill -----------------------------------------------------------

def _meter_pct(series):
    """95 % half-width of the chain meter and transformer, only as far as certificates and settings state it."""
    pcts = [c.uncertainty_pct for s in {x for _, _, x in series.spans if x} for c in series.certificates.get(s.device_id, [])]
    transformer = {_number(x.content, "transformer_pct") if _number(x.content, "ratio") not in (None, D(1)) else D(0) for _, _, x in series.spans if x}
    return me.combined_pct(max(pcts) if pcts and None not in pcts else None, max(transformer) if transformer and None not in transformer else None)


def balance(db, principal, facility_id, start: dt.date, end: dt.date) -> dict:
    """Every meter that has meters behind it: its amount, theirs, and what lies between."""
    _need(principal, "read")
    _range(start, end, "day")
    facility = _get(db, Facility, principal, facility_id)
    zone = meter_time.zone_of(facility)
    a, b = me.micros(meter_time.local_day(start, zone)[0]), min(me.micros(meter_time.local_day(end, zone)[1]), me.micros(_now()))
    points = {p.id: p for p in db.query(MeterPoint).filter(MeterPoint.organization_id == principal.organization_id, MeterPoint.facility_id == facility.id).order_by(MeterPoint.code)}
    settings = approved_settings(db, principal, points) if points else {}
    out, parts, changed = [], {}, set()

    def part(i):
        if i not in parts:
            s = Series(db, principal, points[i], a, b, settings.get(i, []))
            parts[i] = (s.parts([a, b])[0], s)
        return parts[i]
    if a >= b:
        return {"time_zone": zone, "items": []}
    above = {}
    for i, rows in settings.items():
        parents = {x.parent_id for _, _, x in spans(rows, a, b) if x}
        if len(parents) > 1:
            changed.add(i)
        above[i] = next(iter(parents)) if len(parents) == 1 else None
    for i, p in points.items():
        below = [k for k, parent in above.items() if parent == i]
        if not below or me.KINDS[p.kind].nature != me.COUNTER:
            continue
        whole, children = part(i)[0], [(k, part(k)[0]) for k in below]
        known = all(x.share >= me.ENOUGH for x in [whole, *(c for _, c in children)])
        total = sum((c.known for _, c in children), D(0))
        rest = (whole.known - total).quantize(me.STEP) if known else None
        out.append({"point_id": i, "code": p.code, "name": p.name, "unit": me.KINDS[p.kind].base, "simulated": p.origin == SIMULATED, "amount": text(whole.known.quantize(me.STEP)),
                    "share": float(whole.share), "below": [{"point_id": k, "code": points[k].code, "name": points[k].name, "amount": text(c.known.quantize(me.STEP)), "share": float(c.share)} for k, c in children],
                    "rest": text(rest), "verdict": "NOT_COMPARABLE" if rest is None else "PARTS_EXCEED_WHOLE" if rest < 0 else "REST_NOT_MEASURED_SEPARATELY"})
    return {"time_zone": zone, "items": out, "wiring_changed": sorted(points[i].code for i in changed)}


def bills(db, principal, facility_id=None, limit=50) -> dict:
    """Approved records of the ledger beside the meter that carries the same number. Neither is changed; the bill stays the source."""
    _need(principal, "read")
    org = principal.organization_id
    points = {p.id: p for p in db.query(MeterPoint).filter(MeterPoint.organization_id == org, *([MeterPoint.facility_id == facility_id] if facility_id else []))}
    if facility_id:
        _get(db, Facility, principal, facility_id)
    settings, out = approved_settings(db, principal, points) if points else {}, []
    for i, rows in settings.items():
        p, ref = points[i], rows[-1].content.get("meter_ref")
        supply = me.KINDS[p.kind].supply
        if not ref or not supply:
            continue
        zone = meter_time.zone_of(db.get(Facility, p.facility_id))
        for r in db.query(ActivityRecord).filter(ActivityRecord.organization_id == org, ActivityRecord.facility_id == p.facility_id, ActivityRecord.activity_type == supply,
                                                 ActivityRecord.meter_ref == ref, ActivityRecord.status == "APPROVED", ActivityRecord.meter_point_id.is_(None)).order_by(ActivityRecord.activity_start.desc()).limit(limit):
            a, b = me.micros(meter_time.local_day(r.activity_start, zone)[0]), me.micros(meter_time.local_day(r.activity_end, zone)[1])
            s = Series(db, principal, p, a, b, rows)
            calibrated = bool(s.rows) and set(s.states) <= {mq.VALID}
            answer = me.compare(s.parts([a, b])[0], _meter_pct(s), D(r.quantity), D(r.uncertainty_pct) if r.uncertainty_pct is not None else BILL_CLASS_PCT, calibrated)
            out.append({"record_id": r.id, "point_id": i, "code": p.code, "meter_ref": ref, "activity_type": supply, "unit": r.unit, "start": r.activity_start.isoformat(),
                        "end": r.activity_end.isoformat(), "simulated": p.origin == SIMULATED, **{k: text(v) if isinstance(v, Decimal) else v for k, v in answer.items()}})
    out.sort(key=lambda x: (x["start"], x["code"]), reverse=True)
    return {"items": out[:limit]}


def draft_activity(db, principal, point_id, period_id, start: dt.date, end: dt.date):
    """An ordinary draft in the ledger, made from a calibrated physical meter, for days that no bill covers. It is approved like any other."""
    _need(principal, "write")
    point = _get(db, MeterPoint, principal, point_id)
    if point.origin != PHYSICAL:
        raise CodedError(409, "SIMULATED_NEVER_IN_LEDGER", "Simulated readings never enter the ledger")
    supply = me.KINDS[point.kind].supply
    _range(start, end, "day")
    zone = meter_time.zone_of(_get(db, Facility, principal, point.facility_id))
    a, b = me.micros(meter_time.local_day(start, zone)[0]), me.micros(meter_time.local_day(end, zone)[1])
    s = Series(db, principal, point, a, b)
    whole = s.parts([a, b])[0]
    if supply is None or s.setting is None or any(x is None or x.parent_id for _, _, x in s.spans):
        raise CodedError(409, "NOT_A_SUPPLY_METER", "Only a meter at the connection to the supplier can stand in the ledger")
    if b > me.micros(_now()) or whole.total is None:
        raise CodedError(409, "NOT_FULLY_MEASURED", "Some of these days are not measured. The gap is not filled with an estimate")
    if set(s.states) != {mq.VALID}:
        raise CodedError(409, "NOT_CALIBRATED", "The certificate does not cover these days, or some readings are in question")
    rec, _ = ledger.create_activity(db, principal, {
        "facility_id": point.facility_id, "period_id": period_id, "activity_type": supply, "quantity": whole.total, "unit": s.kind.base, "activity_start": start, "activity_end": end,
        "meter_ref": s.setting.content.get("meter_ref") or point.code, "meter_point_id": point.id, "source_type": "manual", "source_ref": f"Meter {point.code}, {len(s.rows)} readings, {me.VERSION}",
        "data_quality": "metered", "uncertainty_pct": _meter_pct(s), "idempotency_key": f"meter:{point.id}:{start}:{end}:{whole.total}"[:100]})
    return rec

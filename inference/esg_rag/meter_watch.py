"""
Checks by a timer: a process of its own looks at each facility whose watch is switched on, with the rules of meter_incidents.

    cd inference && python -m esg_rag.meter_watch            run until stopped
    cd inference && python -m esg_rag.meter_watch --once     do what is due, then end

A watch is off until somebody switches it on. The table esg_meter_watch is the queue, so nothing is lost when a process stops. A look, its
incidents, its notices and its record are one transaction, and a due time is finished once: any number of these processes may run.
It opens incidents about SIMULATED meters only, with the fixed rules in AUTOMATIC. The experimental rule for unusual use is not among
them. Notices go to a test file on this computer (notice_sink); no message leaves it.
"""
import datetime as dt
import logging
import os
import sys
import time

from sqlalchemy import func, or_, select, text, update
from sqlalchemy.exc import DBAPIError

from . import meter_incidents as incidents, meter_time, notice_sink, tenancy
from .auth import Principal
from .database import SessionLocal
from .evidence_service import CodedError
from .ledger import DomainError, _get, _need, _serialize, audit
from .ledger_models import Facility, _now
from .meter_tables import INCIDENT_CLOSED, SIMULATED, Incident, MeterWatch, MeterWatchRun, Notice
from .models import ESGOrganization
from .stopping import Stop

log = logging.getLogger("esg.watch")
SYSTEM = "system:meter-watch"
AUTOMATIC = frozenset(incidents.RULES)  # rules with a fixed limit, each tested against planted faults. "UNUSUAL" failed its test
IDLE_S = 5.0
LOOK_S, LEASE = 60, dt.timedelta(minutes=5)  # one look may take a minute; a process that died gives its place free after five
BACKOFF_MOST = dt.timedelta(hours=6)
SEND_TRIES = 5
RANK = {"high": 3, "medium": 2, "low": 1, "none": 9}
USUAL = {"enabled": False, "every_minutes": 15, "quiet_minutes": 240, "notify_from": "high"}
stop = Stop()


class TooLong(Exception):
    pass


# --- what people set and see -----------------------------------------------------------------------------------------

def configure(db, principal, facility_id, data) -> MeterWatch:
    _need(principal, "write")
    _serialize(db, principal)
    facility = _get(db, Facility, principal, facility_id)
    if data["enabled"] and not principal.is_demo:
        raise CodedError(403, "AUTOMATIC_ONLY_SIMULATED", "Automatic checks are released for simulated meters in a demonstration workspace only")
    w = db.query(MeterWatch).filter(MeterWatch.organization_id == principal.organization_id, MeterWatch.facility_id == facility.id).first()
    if w is None:
        w = MeterWatch(organization_id=principal.organization_id, facility_id=facility.id, failures=0, enabled=False)
        db.add(w)
    if data["enabled"] and (not w.enabled or w.every_minutes != data["every_minutes"]):
        w.due_at, w.failures, w.last_error, w.lease_by, w.lease_until = _now(), 0, None, None, None  # a look that runs now loses its place
    w.due_at = w.due_at or _now()
    for k in USUAL:
        setattr(w, k, data[k])
    w.changed_by, w.changed_at = principal.sub, _now()
    db.flush()
    audit(db, principal, "meter.watch.set", "meter_watch", w.id, {"facility_id": facility.id, **{k: data[k] for k in USUAL}})
    db.commit()
    return w


def state_of(w, now) -> str:
    """OFF, FAILING (the last look failed), LATE (nobody has come: does the process run?), RUNNING or WAITING."""
    if w is None or not w.enabled:
        return "OFF"
    if w.failures:
        return "FAILING"
    due, lease = meter_time.stored(w.due_at), w.lease_until and meter_time.stored(w.lease_until)
    if lease and lease > now:
        return "RUNNING"
    return "LATE" if now - due > dt.timedelta(minutes=5) else "WAITING"


def status(db, principal, facility_id) -> dict:
    _need(principal, "read")
    facility, now, org = _get(db, Facility, principal, facility_id), _now(), principal.organization_id
    w = db.query(MeterWatch).filter(MeterWatch.organization_id == org, MeterWatch.facility_id == facility.id).first()
    runs = db.query(MeterWatchRun).filter(MeterWatchRun.organization_id == org, MeterWatchRun.facility_id == facility.id).order_by(MeterWatchRun.finished_at.desc(), MeterWatchRun.id).limit(20).all()
    notices = db.query(Notice).filter(Notice.organization_id == org, Notice.facility_id == facility.id).order_by(Notice.created_at.desc(), Notice.id).limit(20).all()
    counts = dict(db.query(Notice.state, func.count()).filter(Notice.organization_id == org, Notice.facility_id == facility.id).group_by(Notice.state).all())
    at = lambda t: meter_time.stored(t).isoformat() if t else None
    return {"facility_id": facility.id, "state": state_of(w, now), "can_enable": principal.is_demo, "rules": sorted(AUTOMATIC), "now": now.isoformat(),
            **{k: getattr(w, k) if w else v for k, v in USUAL.items()}, "failures": w.failures if w else 0, "last_error": w.last_error if w else None,
            **{k: at(getattr(w, k)) if w else None for k in ("due_at", "last_run_at", "last_done_at", "changed_at")}, "changed_by": w.changed_by if w else None,
            "runs": [{**{k: getattr(r, k) for k in ("id", "result", "found", "continued", "error")}, **{k: at(getattr(r, k)) for k in ("due_at", "started_at", "finished_at")}} for r in runs],
            "notice_counts": counts,
            "notices": [{**{k: getattr(n, k) for k in ("id", "incident_id", "subject_id", "rule", "severity", "kind", "sink", "state", "attempts", "error")},
                         "created_at": at(n.created_at), "delivered_at": at(n.delivered_at)} for n in notices]}


# --- the process -----------------------------------------------------------------------------------------------------

def next_due(slot, every, now):
    """The next time of this rhythm that lies ahead. What was missed while nobody ran is not made up for: a look covers the last days."""
    return slot + every * (max(0, (now - slot) // every) + 1)


def claim(db, worker, now=None):
    """(watch id, organization, facility, due time) of the facility that waits longest, now leased to this worker; or None."""
    now = now or _now()
    tenancy.bind(db, meter_watcher="1")
    free = or_(MeterWatch.lease_until.is_(None), MeterWatch.lease_until < now)
    waiting = db.execute(select(MeterWatch.id, MeterWatch.organization_id, MeterWatch.facility_id, MeterWatch.due_at, MeterWatch.lease_by, MeterWatch.last_run_at).where(
        MeterWatch.enabled, MeterWatch.due_at <= now, free).order_by(MeterWatch.due_at).limit(5)).all()
    for i, org, facility, due, before, begun in waiting:
        tenancy.bind(db, organization_id=org)
        tenancy.limit(db, [facility])  # one facility, whatever the code below asks for
        if db.execute(update(MeterWatch).where(MeterWatch.id == i, MeterWatch.enabled, MeterWatch.due_at == due, free).values(
                lease_by=worker, lease_until=now + LEASE, last_run_at=now).execution_options(synchronize_session=False)).rowcount == 1:
            if before:  # somebody had it and never came back
                db.add(MeterWatchRun(organization_id=org, facility_id=facility, due_at=due, started_at=begun or due, finished_at=now, result="INTERRUPTED", worker=before))
            db.commit()
            return i, org, facility, meter_time.stored(due)
        db.rollback()
    db.rollback()
    return None


def _finish(db, watch, worker, due, **values) -> bool:
    """Give the place back. False when it is no longer ours: another worker took over after the lease, or somebody changed the watch."""
    return db.execute(update(MeterWatch).where(MeterWatch.id == watch, MeterWatch.lease_by == worker, MeterWatch.due_at == due).values(
        lease_by=None, lease_until=None, **values).execution_options(synchronize_session=False)).rowcount == 1


def look_once(session=SessionLocal, worker=None, now=None) -> bool:
    """Do one look that is due. False when none is."""
    worker = worker or f"{os.uname().nodename}:{os.getpid()}"[:80]
    with session() as db:
        taken = claim(db, worker, now)
        if taken is None:
            return False
        watch, org, facility, due = taken
        me = Principal(sub=SYSTEM, organization_id=org, role="data_contributor", is_demo=True, is_platform_operator=False, facilities=frozenset({facility}))
        started, begin, error = now or _now(), time.monotonic(), None

        def tick():
            if stop.is_set() or time.monotonic() - begin > LOOK_S:
                raise TooLong
        try:
            if db.get_bind().dialect.name == "postgresql":
                db.execute(text(f"SET LOCAL statement_timeout = {LOOK_S * 1000}"))
            where = db.get(ESGOrganization, org)
            if where.archived_at is not None or not where.is_demo:
                raise CodedError(403, "AUTOMATIC_ONLY_SIMULATED", "Not a demonstration workspace")
            new, continued, _ = incidents.look(db, me, started, origins=(SIMULATED,), tick=tick)
            row = db.query(MeterWatch).filter(MeterWatch.id == watch).populate_existing().one()
            _write_notices(db, row, new, started)
            db.add(MeterWatchRun(organization_id=org, facility_id=facility, due_at=due, started_at=started, finished_at=now or _now(), result="DONE", worker=worker, found=len(new), continued=continued))
            if not _finish(db, watch, worker, due, due_at=next_due(due, dt.timedelta(minutes=row.every_minutes), started), failures=0, last_error=None, last_done_at=started):
                raise CodedError(409, "PLACE_LOST", "Another worker has taken over")
            db.commit()
        except TooLong:
            error = "STOPPED" if stop.is_set() else "TOO_LONG"
        except DomainError as e:
            error = getattr(e, "code", None) or "REFUSED"
        except DBAPIError as e:
            error = "TOO_LONG" if "statement timeout" in str(e.orig) else "DATABASE"
        except Exception as e:  # noqa: BLE001  one facility with bad data must not stop the others
            log.exception("look failed facility=%s", facility)
            error = type(e).__name__[:60]
        if error:
            db.rollback()
            _failed(db, org, facility, watch, worker, due, started, error, now)
        log.info("meter_look facility=%s ms=%d result=%s", facility, (time.monotonic() - begin) * 1000, error or "DONE")
        if not error:
            deliver(db, org, facility, now)
        return True


def _failed(db, org, facility, watch, worker, due, started, error, now=None):
    w = db.query(MeterWatch).filter(MeterWatch.id == watch).populate_existing().one()
    if error == "STOPPED":  # somebody stopped this process in good order: no failure, and the next process looks at once
        if _finish(db, watch, worker, due):
            db.add(MeterWatchRun(organization_id=org, facility_id=facility, due_at=due, started_at=started, finished_at=now or _now(), result="INTERRUPTED", worker=worker))
            db.commit()
        else:
            db.rollback()
        return
    wait = min(dt.timedelta(minutes=w.every_minutes) * 2 ** min(w.failures, 10), BACKOFF_MOST)
    if _finish(db, watch, worker, due, due_at=(now or _now()) + wait, failures=w.failures + 1, last_error=error):
        db.add(MeterWatchRun(organization_id=org, facility_id=facility, due_at=due, started_at=started, finished_at=now or _now(), result="FAILED", worker=worker, error=error))
        db.commit()
    else:
        db.rollback()


# --- notices ---------------------------------------------------------------------------------------------------------

def _write_notices(db, watch, new, now):
    """One for each new incident and one when nobody has closed it in time, from the severity that was chosen. While a meter and rule are
    quiet after a notice, the next one is written down as HELD_BACK. The incident itself is always there."""
    least = RANK[watch.notify_from]
    late = [i for i in db.query(Incident).filter(Incident.organization_id == watch.organization_id, Incident.facility_id == watch.facility_id, Incident.origin == SIMULATED,
                                                 Incident.state.notin_(INCIDENT_CLOSED)) if now > meter_time.stored(i.detected_at) + incidents.OVERDUE[i.severity]]
    told = {i for i, in db.query(Notice.incident_id).filter(Notice.organization_id == watch.organization_id, Notice.facility_id == watch.facility_id, Notice.kind == "OVERDUE")}
    for kind, i in [("OPENED", i) for i in new] + [("OVERDUE", i) for i in late if i.id not in told]:
        if RANK[i.severity] < least:
            continue
        quiet = kind == "OPENED" and db.query(Notice.id).filter(
            Notice.organization_id == watch.organization_id, Notice.subject_id == i.subject_id, Notice.rule == i.rule, Notice.state != "HELD_BACK",
            Notice.created_at > now - dt.timedelta(minutes=watch.quiet_minutes)).first() is not None
        db.add(Notice(organization_id=watch.organization_id, facility_id=watch.facility_id, incident_id=i.id, subject_id=i.subject_id, rule=i.rule, severity=i.severity, kind=kind,
                      sink="TEST_SINK", state="HELD_BACK" if quiet else "WAITING", attempts=0, created_at=now, next_at=now))
        db.flush()


def deliver(db, org, facility, now=None) -> int:
    """Send what waits at this facility. Sent first, marked afterwards: a crash in between sends it again with the same number."""
    now, sent = now or _now(), 0
    for n in db.query(Notice).filter(Notice.organization_id == org, Notice.facility_id == facility, Notice.state == "WAITING", Notice.next_at <= now).order_by(
            Notice.created_at, Notice.id).limit(100).with_for_update(skip_locked=True).all():
        try:
            notice_sink.SINKS[n.sink]({"id": n.id, "test": True, "simulated": True, "kind": n.kind, "organization_id": org, "facility_id": facility, "incident_id": n.incident_id,
                                       "rule": n.rule, "severity": n.severity, "created_at": meter_time.stored(n.created_at).isoformat()})
            n.state, n.delivered_at, n.error = "DELIVERED", now, None
            sent += 1
        except Exception as e:  # noqa: BLE001  whatever the other side does: it is written down and tried again
            n.error = type(e).__name__[:60]
            n.state, n.next_at = ("FAILED", now) if n.attempts + 1 >= SEND_TRIES else ("WAITING", now + dt.timedelta(minutes=2 ** n.attempts))
        n.attempts += 1
    db.commit()
    return sent


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    stop.on_signals()
    while not stop.is_set():
        try:
            busy = look_once()
        except Exception:  # noqa: BLE001  the database is away or not ready: the watch keeps its place in the table
            log.exception("meter watch: attempt failed")
            busy = False
            stop.wait(IDLE_S)
        if not busy:
            if "--once" in sys.argv:
                return
            stop.wait(IDLE_S)


if __name__ == "__main__":
    main()

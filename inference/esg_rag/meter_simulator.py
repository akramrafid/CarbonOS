"""
A factory that does not exist, for tests and for the demonstration.

The same seed gives the same readings, digit for digit. The readings go through the ordinary entrance with an ordinary key, so the
simulation tests the entrance too, and everything it sends carries the origin SIMULATED for ever. What the factory "used" is known
exactly here (`truth`), which no real meter can offer: that is what the simulation is good for. It says nothing about real meters.
"""
import datetime as dt
import hashlib
import json
from dataclasses import dataclass, field
from decimal import Decimal
from zoneinfo import ZoneInfo

from . import meter_entrance, meter_registry as registry, meter_time
from .evidence_service import CodedError
from .ledger import _get
from .ledger_models import Facility, _now
from .meter_tables import SIMULATED, Device

D = Decimal
VERSION = "meter-simulator-1"
QUARTER = dt.timedelta(minutes=15)
POINTS = {  # code -> (kind, unit, above, usual amount in a quarter-hour of work, and of rest, in thousandths of the unit)
    "SIM-MAIN": ("electricity_energy", "kWh", None, 0, 0),  # the sum of the lines and of what no line measures
    "SIM-LINE-A": ("electricity_energy", "kWh", "SIM-MAIN", 42000, 2500),
    "SIM-LINE-B": ("electricity_energy", "kWh", "SIM-MAIN", 31000, 1800),
    "SIM-COMPRESSOR": ("electricity_energy", "kWh", "SIM-MAIN", 18000, 6000),
    "SIM-GAS": ("gas_volume", "m3", None, 9000, 900),
    "SIM-POWER": ("active_power", "kW", None, 0, 0),        # what the main meter counted, as a mean power
    "SIM-ROOM": ("temperature", "°C", None, 27000, 24000),
}
NAMES = {"SIM-MAIN": "Main electricity meter", "SIM-LINE-A": "Sewing line A", "SIM-LINE-B": "Sewing line B", "SIM-COMPRESSOR": "Compressed air", "SIM-GAS": "Boiler gas",
         "SIM-POWER": "Power at the main meter", "SIM-ROOM": "Temperature in the hall"}
NOT_MEASURED = (6000, 1500)  # lighting and offices: used, counted by the main meter only
FAULTS = ("GAP", "STUCK", "IMPOSSIBLE", "AFTER_HOURS")


def _noise(seed, *where) -> int:
    """0 to 999, from the seed and the place alone: no hidden state, the same on every machine."""
    return int.from_bytes(hashlib.sha256(repr((seed, *where)).encode()).digest()[:4], "big") % 1000


@dataclass
class Run:
    readings: list = field(default_factory=list)    # (point, instant, value as text, unit), as a gateway would send them
    truth: dict = field(default_factory=dict)       # point -> {start of the quarter: Decimal amount used}
    planted: list = field(default_factory=list)     # {"fault", "point", "start", "end"}


def produce(start: dt.datetime, quarters: int, seed=1, zone="Asia/Dhaka", faults=FAULTS) -> Run:
    run, tz = Run(truth={c: {} for c in POINTS}), ZoneInfo(zone)
    start = start.astimezone(dt.timezone.utc).replace(second=0, microsecond=0)
    start -= dt.timedelta(minutes=start.minute % 15)
    counters = {c: D(100000 + 1000 * _noise(seed, c)) for c, p in POINTS.items() if p[0].endswith(("energy", "volume"))}
    times = [start + i * QUARTER for i in range(quarters + 1)]
    local = [t.astimezone(tz) for t in times]
    at_work = [d.weekday() != 4 and 8 <= d.hour < 20 for d in local]
    nights = [i for i in range(quarters) if local[i].hour == 1 and local[i].minute == 0]
    wrong = {}  # (point, number of the reading) -> value, or None for "not sent"

    def plant(fault, code, first, last):
        run.planted.append({"fault": fault, "point": code, "start": times[first], "end": times[last]})
    after = set()
    if "AFTER_HOURS" in faults and len(nights) >= 3:
        after = set(range(nights[-2], min(nights[-2] + 16, quarters)))
        plant("AFTER_HOURS", "SIM-LINE-B", min(after), max(after) + 1)
    used = lambda code, i, work, rest: D((work if at_work[i] else rest) * (950 + _noise(seed, code, i) // 10) // 1000) / 1000
    total = {}
    for code, (kind, unit, above, work, rest) in POINTS.items():
        if work and kind != "temperature":
            for i in range(quarters):
                amount = used(code, i, work, rest) + (D(12) if code == "SIM-LINE-B" and i in after else D(0))
                run.truth[code][times[i]] = amount
                if above:
                    total[i] = total.get(i, D(0)) + amount
    for i in range(quarters):
        run.truth["SIM-MAIN"][times[i]] = total.get(i, D(0)) + used("rest", i, *NOT_MEASURED)
    if "GAP" in faults and quarters > 96 * 3:
        first = quarters - 96 * 3 + 10
        for i in range(first, first + 20):  # five hours
            for code in POINTS:
                wrong[code, i] = None
        plant("GAP", None, first - 1, first + 20)
    if "STUCK" in faults and quarters > 96 * 2:
        first = quarters - 96 * 2 + 30
        for i in range(first, first + 40):  # ten hours at one temperature
            wrong["SIM-ROOM", i] = "26.4"
        plant("STUCK", "SIM-ROOM", first, first + 39)
    if "IMPOSSIBLE" in faults and quarters > 96:
        wrong["SIM-LINE-A", quarters - 50] = "999999999.000"
        plant("IMPOSSIBLE", "SIM-LINE-A", quarters - 50, quarters - 50)
    count = dict(counters)
    for i, t in enumerate(times):
        for code, (kind, unit, _, work, rest) in POINTS.items():
            if code in count:
                if i:
                    count[code] += run.truth[code][times[i - 1]]
                value = f"{count[code]:.3f}"
            elif code == "SIM-POWER":
                value = f"{run.truth['SIM-MAIN'][times[min(i, quarters - 1)]] * 4:.3f}"
            else:
                value = f"{D((work if at_work[min(i, quarters - 1)] else rest) + 3 * _noise(seed, code, i)) / 1000:.1f}"
            value = wrong.get((code, i), value)
            if value is not None:
                run.readings.append((code, t, value, unit))
    return run


def body(readings) -> bytes:
    return json.dumps({"readings": [{"point": c, "at": t.isoformat(), "value": v, "unit": u} for c, t, v, u in readings]}, separators=(",", ":"), ensure_ascii=False).encode()


SETTINGS = {  # what a person would have entered for each point
    "electricity_energy": {"every_s": 900, "digits": 9, "most": "800"}, "gas_volume": {"every_s": 900, "digits": 9, "most": "100"},
    "active_power": {"every_s": 900, "least": "0", "most": "800"}, "temperature": {"every_s": 900, "least": "-10", "most": "60", "stuck_after_s": 21600},
}
WORK = {"days_off": [4], "opens": 8, "closes": 20}


def install(db, owner, author, reviewer, facility_id, days=28, seed=1, now=None) -> dict:
    """Register the invented factory with the ordinary rules (two people) and send its readings through the ordinary entrance. All or nothing."""
    if not owner.is_demo:
        raise CodedError(403, "SIMULATION_ONLY_IN_DEMO", "Simulated devices exist only in a demonstration workspace")
    if db.query(Device.id).filter(Device.organization_id == owner.organization_id, Device.origin == SIMULATED).first():
        raise CodedError(409, "SIMULATION_EXISTS", "The simulated factory is already here")
    facility, now = _get(db, Facility, owner, facility_id), now or _now()
    zone = meter_time.zone_of(facility)
    db.commit()
    db.commit = db.flush  # ponytail: instance override as in demo_seed, so that all steps share one transaction
    try:
        out = _install(db, owner, author, reviewer, facility_id, zone, min(days, 29) * 96, seed, now)
        del db.commit
        db.commit()
        return out
    except BaseException:
        vars(db).pop("commit", None)
        db.rollback()
        raise


def _install(db, owner, author, reviewer, facility_id, zone, quarters, seed, now) -> dict:
    why, start = "Simulation for the demonstration", now - quarters * QUARTER - dt.timedelta(minutes=16)
    run, answers = produce(start, quarters, seed, zone), []  # before the first write: SQLite has one writer, and others wait for it
    device = lambda **more: registry.create_device(db, author, {"facility_id": facility_id, "origin": SIMULATED, "maker": "CarbonOS simulator", "firmware": VERSION, **more}).id
    gateway = device(role="GATEWAY", name="Simulated gateway", model="invented", serial="SIM-GW-1", gateway_id=None)
    registry.move_device(db, reviewer, gateway, "IN_SERVICE", why)
    ids = {}
    for code, (kind, unit, above, _, _) in POINTS.items():
        meter = device(role="METER", name=f"Simulated meter {code}", model="invented", serial=code, gateway_id=gateway)
        ids[code] = registry.create_point(db, author, {"facility_id": facility_id, "code": code, "name": NAMES[code], "kind": kind, "unit": unit, "origin": SIMULATED}).id
        content = {**SETTINGS[kind], **(WORK if kind == "electricity_energy" else {}), **({"idle": "35"} if code == "SIM-LINE-B" else {})}
        setting = registry.propose_setting(db, author, ids[code], {"valid_from": start - dt.timedelta(days=1), "parent_id": ids.get(above), "device_id": meter, "content": content, "reason": why})
        registry.decide(db, reviewer, "SETTING", setting.id, True, why)
    row, key = registry.create_key(db, owner, gateway, 1)
    for n in range(0, len(run.readings), meter_entrance.MOST_READINGS):
        answers.append(meter_entrance.receive(db, f"Bearer {key}", f"SIM-{seed}-{n}", now.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), None,
                                              body(run.readings[n:n + meter_entrance.MOST_READINGS]), now))
    registry.revoke_key(db, owner, row.id, "The simulated history is loaded; the key is not needed again")
    return {"gateway_id": gateway, "points": ids, "messages": len(answers), "stored": sum(a["stored"] for a in answers), "refused": sum(a["refused"] for a in answers),
            "seed": seed, "simulated": True, "planted": [{**p, "start": p["start"].isoformat(), "end": p["end"].isoformat()} for p in run.planted]}

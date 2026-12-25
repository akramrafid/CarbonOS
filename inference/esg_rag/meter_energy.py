"""
Energy from readings. Pure functions on numbers: no database, no clock, no guess.

A series is a list of (time, value): time in whole microseconds since 1970, UTC; value the Decimal that the meter showed, in the unit
of the point. Three rules are never broken: a time without readings is "not measured" and not zero; a line is not drawn across a gap;
and what a counter cannot have counted is unknown, not corrected.
"""
import datetime as dt
from dataclasses import dataclass, field
from decimal import Decimal, localcontext
from typing import Dict, List, Optional, Sequence, Tuple

D = Decimal
VERSION = "meter-energy-1"
HOUR, SECOND = 3_600_000_000, 1_000_000
STEP = D("0.000001")
COUNTER, MOMENTARY, STATE = "COUNTER", "MOMENTARY", "STATE"
EPOCH = dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)
Series = Sequence[Tuple[int, Decimal]]


@dataclass(frozen=True)
class Kind:
    nature: str
    base: str                        # unit of every result
    units: Dict[str, Decimal]        # permitted unit -> how many base units
    low: Decimal                     # what is physically possible at all, in base units
    high: Decimal
    supply: Optional[str] = None     # activity type of the ledger that a bill for it has


KINDS = {
    "electricity_energy": Kind(COUNTER, "kWh", {"kWh": D(1), "MWh": D(1000), "Wh": D("0.001")}, D(0), D("1e12"), "electricity"),
    "electricity_reactive": Kind(COUNTER, "kvarh", {"kvarh": D(1), "Mvarh": D(1000)}, D(0), D("1e12")),
    "gas_volume": Kind(COUNTER, "m3", {"m3": D(1)}, D(0), D("1e12"), "natural_gas"),
    "water_volume": Kind(COUNTER, "m3", {"m3": D(1), "L": D("0.001")}, D(0), D("1e12")),
    "fuel_volume": Kind(COUNTER, "L", {"L": D(1), "m3": D(1000)}, D(0), D("1e12")),
    "active_power": Kind(MOMENTARY, "kW", {"kW": D(1), "MW": D(1000), "W": D("0.001")}, D(-100000), D(100000)),
    "voltage": Kind(MOMENTARY, "V", {"V": D(1), "kV": D(1000)}, D(0), D(500000)),
    "current": Kind(MOMENTARY, "A", {"A": D(1)}, D(0), D(100000)),
    "temperature": Kind(MOMENTARY, "°C", {"°C": D(1)}, D(-80), D(1800)),
    "humidity": Kind(MOMENTARY, "%", {"%": D(1)}, D(0), D(100)),
    "pressure": Kind(MOMENTARY, "bar", {"bar": D(1), "kPa": D("0.01")}, D(-1), D(1000)),
    "machine_state": Kind(STATE, "state", {"state": D(1)}, D(0), D(2)),   # 0 off, 1 on, 2 fault
}


def micros(moment: dt.datetime) -> int:
    return (moment - EPOCH) // dt.timedelta(microseconds=1)


def moment(us: int) -> dt.datetime:
    return EPOCH + dt.timedelta(microseconds=us)


@dataclass
class Part:
    """What is known about one stretch of time."""
    start: int
    end: int
    known: Decimal = D(0)       # energy or amount of the measured time; integral over hours for a momentary value
    measured: int = 0           # microseconds
    unknown: List[Tuple[int, int, str]] = field(default_factory=list)  # (from, to, reason)

    @property
    def complete(self) -> bool:
        return self.measured == self.end - self.start

    @property
    def share(self) -> Decimal:
        return D(self.measured) / D(self.end - self.start)

    @property
    def total(self) -> Optional[Decimal]:
        """The whole amount, or None while any part of the time is not measured."""
        return self.known.quantize(STEP) if self.complete else None

    @property
    def average(self) -> Optional[Decimal]:
        """Mean over the measured time, for example kW from kWh."""
        return (self.known * HOUR / self.measured).quantize(STEP) if self.measured else None

    def miss(self, a: int, b: int, reason: str) -> None:
        if self.unknown and self.unknown[-1][1] == a and self.unknown[-1][2] == reason:
            self.unknown[-1] = (self.unknown[-1][0], b, reason)
        else:
            self.unknown.append((a, b, reason))


def counted(before: Decimal, after: Decimal, length: int, scale: Decimal, digits: Optional[int], most: Optional[Decimal]) -> Tuple[Optional[Decimal], str]:
    """What a counter counted between two readings, in base units, or None and the reason.

    `scale` is unit times transformer ratio. `most` is the highest possible amount in one hour, in base units."""
    amount = (after - before) * scale
    possible = lambda x: most is None or x * HOUR <= most * length
    if amount >= 0:
        return (amount, "") if possible(amount) else (None, "MORE_THAN_POSSIBLE")
    if digits is not None and most is not None:  # it may have passed its end: only believed when the amount is possible
        around = amount + D(10) ** digits * scale
        if possible(around):
            return around, ""
    return None, "COUNTER_FELL"


def steps(series: Series, scale: Decimal, digits: Optional[int], most: Optional[Decimal]) -> List[Tuple[Optional[Decimal], str]]:
    """counted() for every pair of neighbours, once for all questions about the same readings."""
    return [counted(v0, v1, t1 - t0, scale, digits, most) for (t0, v0), (t1, v1) in zip(series, series[1:])]


def measure(nature: str, series: Series, edges: Sequence[int], gap: int, scale: Decimal = D(1), digits: Optional[int] = None,
            most: Optional[Decimal] = None, amounts: Optional[list] = None) -> List[Part]:
    """The amount in every stretch between two neighbouring edges.

    Counter: the difference of two readings, spread evenly between them. Two readings further apart than `gap` still tell the amount
    of a stretch that contains both; they do not tell how it was spread, so a stretch that begins or ends between them is not measured there.
    Momentary value: the area under the straight line between two readings, and nothing across a gap."""
    parts = [Part(a, b) for a, b in zip(edges, edges[1:])]
    if not parts:
        return parts
    begin, end, n, done = edges[0], edges[-1], 0, edges[0]

    def missing(a, b, reason):
        for p in parts:
            x, y = max(a, p.start), min(b, p.end)
            if x < y:
                p.miss(x, y, reason)

    with localcontext() as context:
        context.prec = 50
        if nature == COUNTER and amounts is None:
            amounts = steps(series, scale, digits, most)
        for i, ((t0, v0), (t1, v1)) in enumerate(zip(series, series[1:])):
            if t1 <= begin or t0 >= end:
                continue
            if nature == COUNTER and t0 == done and t1 <= parts[n].end and t1 - t0 <= gap and amounts[i][0] is not None:
                parts[n].known += amounts[i][0]  # the ordinary case: a whole step inside one stretch
                parts[n].measured += t1 - t0
                done = t1
                continue
            x, y = max(t0, begin), min(t1, end)
            if done < x:
                missing(done, x, "NO_READING")
            done = y
            while parts[n].end <= x:
                n += 1
            wide = t1 - t0 > gap
            inside = parts[n].start <= t0 and t1 <= parts[n].end
            if nature == COUNTER:
                amount, reason = amounts[i]
                if amount is None or (wide and not inside):
                    missing(x, y, reason or "GAP")
                    continue
            elif wide:
                missing(x, y, "GAP")
                continue
            k = n
            while k < len(parts) and parts[k].start < y:
                a, b = max(x, parts[k].start), min(y, parts[k].end)
                if nature == COUNTER:
                    parts[k].known += amount if (a, b) == (t0, t1) else amount * (b - a) / (t1 - t0)
                else:
                    slope = lambda t: v0 + (v1 - v0) * (t - t0) / (t1 - t0)
                    first, last = (v0 if a == t0 else slope(a)), (v1 if b == t1 else slope(b))
                    parts[k].known += (first + last) * scale * (b - a) / (2 * HOUR)
                parts[k].measured += b - a
                k += 1
        if done < end:
            missing(done, end, "NO_READING")
    return parts


def durations(series: Series, start: int, end: int, gap: int) -> Dict[str, int]:
    """Microseconds in each state; a state holds until the next reading, but not longer than `gap`. What is left is UNKNOWN."""
    out: Dict[str, int] = {}
    for (t0, v0), (t1, _) in zip(series, series[1:]):
        a, b = max(t0, start), min(t1, end)
        if a < b and t1 - t0 <= gap:
            out[str(int(v0))] = out.get(str(int(v0)), 0) + b - a
    out["UNKNOWN"] = end - start - sum(out.values())
    return out


def peak(parts: Sequence[Part]) -> Tuple[Optional[Decimal], Optional[int], int]:
    """(highest average, start of that stretch, stretches that were not fully measured). The caller cuts the stretches, usually 15 minutes."""
    whole = [p for p in parts if p.complete]
    top = max(whole, key=lambda p: (p.average, -p.start), default=None)
    return (top.average, top.start, len(parts) - len(whole)) if top else (None, None, len(parts))


def power_factor(kwh: Decimal, kvarh: Decimal) -> Optional[Decimal]:
    """From sums over the same time; never a mean of power factors."""
    with localcontext() as context:
        context.prec = 50
        apparent = (kwh * kwh + kvarh * kvarh).sqrt()
        return (abs(kwh) / apparent).quantize(STEP) if apparent else None


def combined_pct(*pcts: Optional[Decimal]) -> Optional[Decimal]:
    """Independent errors of one chain, for example meter and transformer. One that is unknown makes the result unknown."""
    if any(p is None for p in pcts):
        return None
    with localcontext() as context:
        context.prec = 50
        return sum((p * p for p in pcts), D(0)).sqrt().quantize(STEP)


ENOUGH = D("0.99")


def compare(meter: Part, meter_pct: Optional[Decimal], bill: Decimal, bill_pct: Optional[Decimal], calibrated: bool) -> dict:
    """A bill beside the meter for the same connection and time. The bill stays what it is; nothing here decides which one is right."""
    out = {"meter": meter.known.quantize(STEP), "bill": bill, "measured_share": meter.share.quantize(STEP), "difference": None, "difference_pct": None,
           "allowed": None}
    if meter.share < ENOUGH:
        return {**out, "verdict": "NOT_COMPARABLE", "reason": "NOT_ENOUGH_MEASURED"}
    with localcontext() as context:
        context.prec = 50
        difference = meter.known - bill
        out["difference"] = difference.quantize(STEP)
        out["difference_pct"] = (100 * difference / bill).quantize(STEP) if bill else None
        if meter_pct is None or bill_pct is None or not calibrated:
            return {**out, "verdict": "NO_JUDGEMENT", "reason": "UNCERTAINTY_NOT_KNOWN" if meter_pct is None or bill_pct is None else "METER_NOT_CALIBRATED"}
        # The time that was not measured is not filled up: it widens what is allowed, on the side of the bill.
        allowed = ((meter.known * meter_pct / 100) ** 2 + (bill * bill_pct / 100) ** 2).sqrt()
        missing = bill * (1 - meter.share)
        out["allowed"] = allowed.quantize(STEP)
        agrees = -(allowed + missing) <= difference <= allowed
    return {**out, "verdict": "AGREES" if agrees else "DIFFERS", "reason": None}

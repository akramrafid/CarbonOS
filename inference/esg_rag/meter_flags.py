"""
Flags: hours worth a look. Pure functions on hourly amounts. A flag never says "defect", and it never looks into the future.

LIMIT        above or below a limit that a person entered
UNUSUAL      far from the usual amount for this hour. Usual: median of the same hour in the past weeks, times the level of the
             last days. Spread: median of the distances to it. Working days form one group, every day off its own; days off are
             entered by a person. Two steps: three clearly unusual hours in a row, or two very unusual ones
             The level follows the meter: a lasting change is flagged when it begins and is usual after a few days, and a slow
             drift is NOT found by this rule. Comparison with the bill and calibration are there for that
AFTER_HOURS  more than a person allowed outside the working hours
A flag needs several hours in a row; hours without a complete measurement are skipped and never flagged.
"""
import datetime as dt
from dataclasses import dataclass, field
from statistics import median
from typing import Dict, List, Optional, Sequence, Set
from zoneinfo import ZoneInfo

VERSION = "meter-flags-2"
# Chosen on the development data of docs/carbonos-v4/p09/07_FLAG_TEST_PROTOCOL.md. A change needs a new version and unseen data.
WEEKS = 6            # how far the past goes
LEAST_PAST = 4       # comparable hours in the past below which "usual" is not known
LEVEL_HOURS = 72     # measured hours that make the level of the last days; from half of them on it is used
LEVEL_LIMITS = (0.5, 2.0)
STEPS = ((1.5, 0.30, 3), (2.5, 0.35, 2))  # further from usual than this many spreads AND this share of usual, for so many hours in a row
IN_A_ROW = 3         # hours, for limits and after hours
TO_SIGMA = 1.4826    # median distance to standard deviation, normal distribution


@dataclass(frozen=True)
class Calendar:
    zone: str
    days_off: frozenset = frozenset({4})       # Monday is 0; Friday
    opens: Optional[int] = None                # working hours of the factory, local; None: works around the clock or not known
    closes: Optional[int] = None
    holidays: frozenset = frozenset()          # dates

    def day_off(self, day: dt.date) -> bool:
        return day.weekday() in self.days_off or day in self.holidays

    def working(self, t: dt.datetime) -> bool:
        return not self.day_off(t.date()) and (self.opens is None or self.opens <= t.hour < self.closes)


@dataclass
class Flag:
    rule: str
    start: dt.datetime
    end: dt.datetime
    hours: int
    observed: float               # mean of the hours
    expected: Optional[float] = None
    low: Optional[float] = None
    high: Optional[float] = None
    direction: str = "HIGH"
    details: Dict = field(default_factory=dict)


def _runs(marks, hours, needed) -> List[List[int]]:
    """Neighbouring hours with the same mark. An hour without a measurement neither counts nor ends a run."""
    out, run = [], []
    for i, (mark, value) in enumerate(zip(marks, hours)):
        if value is None:
            continue
        if run and mark != marks[run[-1]]:
            out.append(run)
            run = []
        if mark:
            run.append(i)
    return [r for r in out + [run] if len(r) >= needed]


def usual(times: Sequence[dt.datetime], values: Sequence[Optional[float]], calendar: Calendar, skip: Set[int] = frozenset()):
    """For every hour (centre, spread) from the past only, or None. `times` are the starts of the hours in UTC, without a gap between them."""
    zone, past, out, recent = ZoneInfo(calendar.zone), {}, [], []
    for i, (t, v) in enumerate(zip(times, values)):
        local = t.astimezone(zone)
        day = local.date()
        group = "work" if not calendar.day_off(day) else day.weekday() if day.weekday() in calendar.days_off else min(calendar.days_off, default="holiday")
        known = past.setdefault((local.hour, group), [])
        while known and t - known[0][0] > dt.timedelta(weeks=WEEKS):
            known.pop(0)
        use = v is not None and i not in skip
        if len(known) >= LEAST_PAST:
            numbers = [x for _, x in known]
            centre = median(numbers)
            level = min(LEVEL_LIMITS[1], max(LEVEL_LIMITS[0], median(recent))) if len(recent) >= LEVEL_HOURS // 2 else 1.0
            out.append((centre * level, TO_SIGMA * level * median(abs(x - centre) for x in numbers)))
            if use and centre > 0:
                recent.append(v / centre)
                del recent[:-LEVEL_HOURS]
        else:
            out.append(None)
        if use:
            known.append((t, v))
    return out


def check(times: Sequence[dt.datetime], values: Sequence[Optional[float]], calendar: Calendar, high: Optional[float] = None, low: Optional[float] = None,
          idle: Optional[float] = None, hours_in_a_row: int = IN_A_ROW) -> List[Flag]:
    """`idle`: the most that is allowed in one hour outside the working hours."""
    zone, flags = ZoneInfo(calendar.zone), []
    hour = dt.timedelta(hours=1)

    def add(rule, run, **kw):
        flags.append(Flag(rule, times[run[0]], times[run[-1]] + hour, len(run), sum(values[i] for i in run) / len(run), **kw))

    for mark, bound, beyond in (("HIGH", high, lambda v: v > high), ("LOW", low, lambda v: v < low)):
        if bound is not None:
            for run in _runs([v is not None and beyond(v) for v in values], values, hours_in_a_row):
                add("LIMIT", run, direction=mark, **{mark.lower(): bound})
    if idle is not None:
        for run in _runs([v is not None and v > idle and not calendar.working(t.astimezone(zone)) for t, v in zip(times, values)], values, hours_in_a_row):
            add("AFTER_HOURS", run, high=idle)
    norm = usual(times, values, calendar)
    taken = set()
    for spreads, share, needed in STEPS:
        band = [None if n is None else max(spreads * n[1], share * abs(n[0])) for n in norm]
        marks = ["" if v is None or not b or abs(v - n[0]) <= b else "HIGH" if v > n[0] else "LOW" for v, n, b in zip(values, norm, band)]
        for run in _runs(marks, values, needed):
            if taken.isdisjoint(run):
                taken.update(run)
                centre, width = sum(norm[i][0] for i in run) / len(run), sum(band[i] for i in run) / len(run)
                add("UNUSUAL", run, expected=centre, low=centre - width, high=centre + width, direction=marks[run[0]], details={"in_a_row": needed})
    return sorted(flags, key=lambda f: (f.start, f.rule))


def comparable(times, values, calendar) -> float:
    """Share of the hours that could be compared with a usual amount. Said beside the flags: no flag is no finding where nothing was compared."""
    norm = usual(times, values, calendar)
    return sum(v is not None and n is not None for v, n in zip(values, norm)) / len(values) if len(values) else 0.0

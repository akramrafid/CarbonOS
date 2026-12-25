"""
Flags: hours worth a look. Pure functions on hourly amounts. A flag never says "defect", and it never looks into the future.

LIMIT        above or below a limit that a person entered
UNUSUAL      four hours together far from the usual amount for these hours. Usual: median of the same hour in the past weeks, times the
             level of the last days (without the last four hours, so that a fault does not make itself usual). Working days form one
             group, every day off its own; days off are entered by a person.
             Every week the rule sets its own limit from the eight weeks before, so that it would have flagged at most once a
             week, and then tests itself: it changes these weeks by 50 % for four hours, again and again, and counts what it
             would have noticed. Below 90 % it says "cannot judge this meter" and flags nothing. EXPERIMENTAL, see the protocol
             A lasting change is flagged when it begins and is usual after a few days; a slow drift is NOT found by this rule
AFTER_HOURS  more than a person allowed outside the working hours
LIMIT and AFTER_HOURS need several hours in a row and use complete hours only. UNUSUAL also uses hours that were measured at least half.
"""
import datetime as dt
from dataclasses import dataclass, field
from statistics import median
from typing import Dict, List, Optional, Sequence
from zoneinfo import ZoneInfo

VERSION = "meter-flags-3"
# Chosen on the development data of docs/carbonos-v4/p09-r01/04_ANOMALY_EXPERIMENTS.md. A change needs a new version and unseen data.
WEEKS = 6            # how far the past goes
LEAST_PAST = 4       # comparable hours in the past below which "usual" is not known
LEVEL_HOURS = 72     # measured hours that make the level of the last days; from half of them on it is used
LEVEL_LIMITS = (0.5, 2.0)
TOGETHER = 4         # hours that are looked at together; one of them may be missing
WEEK = 168
OWN_PAST, OWN_LEAST = 8 * WEEK, 4 * WEEK  # hours from which the rule sets its limit and tests itself; below the second it does not judge
OWN_FLAGS = 1.0      # flags a week it may have raised there
OWN_FOUND = 0.9      # share of changes of 50 % for four hours it must notice there, up and down
LIMITS = tuple(x / 100 for x in range(30, 155, 5))
QUIET = 12           # hours without a mark that end a flag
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


def usual(times: Sequence[dt.datetime], values: Sequence[Optional[float]], calendar: Calendar):
    """For every hour (centre, spread) from the past only, or None. `times` are the starts of the hours in UTC, without a gap between them."""
    zone, past, out, recent = ZoneInfo(calendar.zone), {}, [], []
    for t, v in zip(times, values):
        local = t.astimezone(zone)
        day = local.date()
        group = "work" if not calendar.day_off(day) else day.weekday() if day.weekday() in calendar.days_off else min(calendar.days_off, default="holiday")
        known = past.setdefault((local.hour, group), [])
        while known and t - known[0][0] > dt.timedelta(weeks=WEEKS):
            known.pop(0)
        if len(known) >= LEAST_PAST:
            numbers = [x for _, x in known]
            centre, before = median(numbers), recent[:-TOGETHER]
            level = min(LEVEL_LIMITS[1], max(LEVEL_LIMITS[0], median(before))) if len(before) >= LEVEL_HOURS // 2 else 1.0
            out.append((centre * level, TO_SIGMA * level * median(abs(x - centre) for x in numbers)))
            if v is not None and centre > 0:
                recent.append(v / centre)
                del recent[:-LEVEL_HOURS - TOGETHER]
        else:
            out.append(None)
        if v is not None:
            known.append((t, v))
    return out


def _distance(v, n):
    """How far a value lies from usual, against half of usual and the spread together. None: nothing to compare."""
    width = 0.5 * n[0] + n[1] if n is not None else 0
    return None if v is None or width <= 0 else (v - n[0]) / width


def _together(distances):
    """Mean of the last hours; None where more than one of them is missing."""
    out = []
    for i in range(len(distances)):
        known = [d for d in distances[max(0, i - TOGETHER + 1):i + 1] if d is not None]
        out.append(sum(known) / len(known) if len(known) >= TOGETHER - 1 else None)
    return out


def _marked(scores, limit, first=0):
    """[(first hour, last hour, sign)] of the stretches beyond the limit. Marks less than QUIET hours apart are one."""
    out, open_ = [], {}
    for i, s in enumerate(scores, first):
        if s is None or abs(s) <= limit:
            continue
        sign = 1 if s > 0 else -1
        if sign in open_ and i - out[open_[sign]][1] <= QUIET:
            out[open_[sign]][1] = i
        else:
            open_[sign] = len(out)
            out.append([i, i, sign])
    return out


@dataclass(frozen=True)
class Fitness:
    """What the rule would have done in this meter's own past."""
    limit: Optional[float]
    flags_a_week: float = 0.0
    noticed_high: float = 0.0
    noticed_low: float = 0.0

    @property
    def judges(self) -> bool:
        return self.limit is not None and min(self.noticed_high, self.noticed_low) >= OWN_FOUND


def fitness(values, norm, scores, end: int) -> Fitness:
    begin = max(0, end - OWN_PAST)
    past = scores[begin:end]
    known = sum(s is not None for s in past)
    if known < OWN_LEAST // 2 or end - begin < OWN_LEAST:
        return Fitness(None)
    weeks = known / WEEK
    limit = next((x for x in LIMITS if len(_marked(past, x)) <= OWN_FLAGS * weeks), None)
    if limit is None:
        return Fitness(None)
    tried, high, low = 0, 0, 0
    for a in range(begin, end - TOGETHER + 1, 7):  # 7 and 24 share no divisor: every hour of the day has its turn
        both = [[_distance(None if v is None else v * f, n) for v, n in zip(values[a:a + TOGETHER], norm[a:a + TOGETHER])] for f in (1.5, 0.5)]
        up, down = _together(both[0])[-1], _together(both[1])[-1]
        if up is not None:
            tried, high, low = tried + 1, high + (up > limit), low + (down < -limit)
    return Fitness(limit, len(_marked(past, limit)) / weeks, high / tried, low / tried) if tried else Fitness(None)


def unusual(times, values, calendar: Calendar):
    """(flags, [(from, to, Fitness)]): each week is judged with the limit of the weeks before it."""
    norm = usual(times, values, calendar)
    alone = [_distance(v, n) for v, n in zip(values, norm)]
    scores = _together(alone)
    marks, tested = [], []
    for a in range(0, len(values), WEEK):
        b = min(a + WEEK, len(values))
        f = fitness(values, norm, scores, a)
        tested.append((a, b, f))
        if f.judges:
            marks += _marked(scores[a:b], f.limit, a)
    flags = []
    for first, last, sign in marks:
        before = next((f for f in reversed(flags) if f[2] == sign), None)
        if before and first - before[1] <= QUIET:  # it went on over the border of a week
            before[1] = last
        else:
            flags.append([first, last, sign])
    out = []
    for first, last, sign in flags:
        run = [i for i in range(max(0, first - TOGETHER + 1), last + 1) if alone[i] is not None and sign * alone[i] > LIMITS[0] / 2]  # without the usual hours at its ends
        centre, width = sum(norm[i][0] for i in run) / len(run), sum(0.5 * norm[i][0] + norm[i][1] for i in run) / len(run)
        out.append(Flag("UNUSUAL", times[run[0]], times[run[-1]] + dt.timedelta(hours=1), len(run), sum(values[i] for i in run) / len(run), expected=centre,
                        low=max(0.0, centre - width), high=centre + width, direction="HIGH" if sign > 0 else "LOW", details={"raised_at": times[first] + dt.timedelta(hours=1)}))
    return out, tested


def check(times: Sequence[dt.datetime], values: Sequence[Optional[float]], calendar: Calendar, high: Optional[float] = None, low: Optional[float] = None,
          idle: Optional[float] = None, hours_in_a_row: int = IN_A_ROW) -> List[Flag]:
    """The rules with a limit that a person entered. `idle`: the most that is allowed in one hour outside the working hours."""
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
    return sorted(flags, key=lambda f: (f.start, f.rule))

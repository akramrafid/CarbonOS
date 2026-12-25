"""
How far a reading can be used. Pure functions; a reading is never changed, it gets a state and reasons.

INVALID        physically impossible: not used
SUSPECT        a rule asks for a look: counted apart
NOT_CALIBRATED passed the rules, no valid certificate: used and marked, never good enough for the ledger
VALID          passed the rules and the certificate covers the day

"Simulated" is no state of quality. It is an origin and stands beside each of these.
"""
from dataclasses import asdict, dataclass
from decimal import Decimal
from statistics import median
from typing import Dict, List, Optional, Sequence, Tuple

from .meter_energy import COUNTER, HOUR, MOMENTARY, SECOND, Kind, counted

D = Decimal
VERSION = "meter-quality-1"
INVALID, SUSPECT, NOT_CALIBRATED, VALID = STATES = ("INVALID", "SUSPECT", "NOT_CALIBRATED", "VALID")  # worst first
MISSING_AFTER = D("2.5")          # times the usual distance
LATE_AFTER = HOUR                 # between the time of the meter and the time of receipt
CLOCK_LIMIT = 120 * SECOND        # between the clock of the gateway and ours, median of its last messages
CLOCK_MESSAGES = 5


@dataclass(frozen=True)
class Rules:
    """What people entered and approved for a point, in the unit of the point."""
    every: int                              # usual distance of two readings, microseconds
    scale: Decimal = D(1)                   # unit times transformer ratio
    digits: Optional[int] = None            # of the counter
    most: Optional[Decimal] = None          # highest possible amount in one hour, in base units (for a momentary value: highest value)
    least: Optional[Decimal] = None         # lowest possible momentary value, base units
    step: Optional[Decimal] = None          # largest possible change in one minute, base units
    stuck_after: Optional[int] = None       # microseconds; without it nobody can say whether a constant value is a fault

    @property
    def gap(self) -> int:
        return int(self.every * MISSING_AFTER)


@dataclass
class Finding:
    code: str
    state: Optional[str]   # what it makes of the readings; None: a remark
    start: int
    end: int
    count: int = 1


def judge(kind: Kind, rules: Rules, rows: Sequence[Tuple[int, Decimal, int]], calibrated: Sequence[Tuple[int, int]] = (), start: Optional[int] = None,
          end: Optional[int] = None) -> Tuple[List[str], List[Finding], List[str]]:
    """rows: (time, value, time received), sorted. Returns the state of every row, the findings, and the rules that could not be applied."""
    state = [VALID if any(a <= t < b for a, b in calibrated) else NOT_CALIBRATED for t, _, _ in rows]
    found: List[Finding] = []

    def mark(code, to, i, since=None):
        t = rows[i][0]
        if to and STATES.index(to) < STATES.index(state[i]):
            state[i] = to
        last = found_by.get(code)
        if last and last[1] == i - 1:
            last[0].end, last[0].count = t, last[0].count + 1
            found_by[code] = (last[0], i)
        else:
            found.append(Finding(code, to, t if since is None else since, t))
            found_by[code] = (found[-1], i)
    found_by: Dict[str, tuple] = {}

    momentary = kind.nature == MOMENTARY
    low = max((x for x in (kind.low, rules.least if momentary else None) if x is not None))
    high = min((x for x in (kind.high, rules.most if momentary else None) if x is not None))
    for i, (t, v, received) in enumerate(rows):
        if not low <= v * rules.scale <= high:
            mark("IMPOSSIBLE", INVALID, i)
        if received - t > LATE_AFTER:
            mark("LATE", None, i)

    good = [i for i in range(len(rows)) if state[i] != INVALID]
    if kind.nature == COUNTER:
        between = lambda i, k: counted(rows[i][1], rows[k][1], rows[k][0] - rows[i][0], rules.scale, rules.digits, rules.most)[0]
        for a, b, c in zip(good, good[1:], good[2:]):  # one reading that fits neither side, while both sides fit each other
            if state[a] != INVALID and between(a, b) is None and between(b, c) is None and between(a, c) is not None:
                mark("IMPOSSIBLE", INVALID, b)
        good = [i for i in good if state[i] != INVALID]
        for a, b in zip(good, good[1:]):
            amount, reason = counted(rows[a][1], rows[b][1], rows[b][0] - rows[a][0], rules.scale, rules.digits, rules.most)
            if amount is None:
                found.append(Finding(reason, None, rows[a][0], rows[b][0]))  # the stretch is unknown, both readings stay
    elif momentary:
        if rules.step is not None:
            for a, b in zip(good, good[1:]):
                length = rows[b][0] - rows[a][0]
                if length <= rules.gap and abs(rows[b][1] - rows[a][1]) * rules.scale * 60 * SECOND > rules.step * length:
                    mark("JUMP", SUSPECT, b)
        if rules.stuck_after is not None:
            run: List[int] = []
            for i in good + [None]:
                if run and (i is None or rows[i][1] != rows[run[0]][1] or rows[i][0] - rows[run[-1]][0] > rules.gap):
                    if rows[run[0]][1] and rows[run[-1]][0] - rows[run[0]][0] >= rules.stuck_after:
                        for k in run:
                            mark("STUCK", SUSPECT, k)
                    run = []
                if i is not None:
                    run.append(i)

    times = [t for t, _, _ in rows]
    for a, b in zip([start, *times] if start is not None else times, [*times, end] if end is not None else times[1:]):
        if b - a > rules.gap:
            found.append(Finding("MISSING", None, a, b))
    if rows and any(s == NOT_CALIBRATED for s in state):
        found.append(Finding("NOT_CALIBRATED", NOT_CALIBRATED, rows[0][0], rows[-1][0], state.count(NOT_CALIBRATED)))
    not_judged = [code for code, missing in (("STUCK", momentary and rules.stuck_after is None), ("JUMP", momentary and rules.step is None),
                                             ("MORE_THAN_POSSIBLE", kind.nature == COUNTER and rules.most is None),
                                             ("PASSED_ITS_END", kind.nature == COUNTER and (rules.digits is None or rules.most is None))) if missing]
    return state, sorted(found, key=lambda f: (f.start, f.code)), not_judged


def usable(rows, states, suspect: bool = False) -> List[Tuple[int, Decimal]]:
    """The series for the calculation of energy."""
    return [(t, v) for (t, v, _), s in zip(rows, states) if s in (VALID, NOT_CALIBRATED) or (suspect and s == SUSPECT)]


def clock(messages: Sequence[Tuple[int, int]]) -> Optional[int]:
    """Median of (received - sent) of the last messages in microseconds, or None with too few of them. The way takes seconds; minutes are the clock."""
    last = messages[-CLOCK_MESSAGES:]
    return int(median(received - sent for sent, received in last)) if len(last) == CLOCK_MESSAGES else None


def corrected(value: Decimal, points: Sequence[dict]) -> Optional[Decimal]:
    """The value after the certificate: a line between its test points, None outside their range. Never replaces the original."""
    known = sorted((D(p["shown"]), D(p["reference"])) for p in points)
    for (x0, y0), (x1, y1) in zip(known, known[1:]):
        if x0 <= value <= x1 and x0 != x1:
            return y0 + (y1 - y0) * (value - x0) / (x1 - x0)
    return next((y for x, y in known if x == value), None)


def as_dict(f: Finding) -> dict:
    return asdict(f)

"""
Rules that find months worth a look. Pure functions: no database, no clock, no random numbers.

A flag is a question to a person, not a finding: it never says error, let alone fraud. Every rule is a sentence that can be
read aloud, and every flag carries the numbers the rule used.

For the statistical rules a month is judged only by the months before it, as on the day it came in. The expected value
is the engine's own one-month forecast. Its past misses say how much this series usually differs; a month is flagged when
it differs by more than LIMIT_SCALES robust standard deviations (from the median absolute deviation) and by at least
LIMIT_SHARE. A flagged month is replaced by its expected value when later months are judged, so that one wrong
bill does not hide the next. Three flagged months in a row on the same side are a new level: it is reported once, and
later months are measured against it.

The limits were chosen on public data with planted faults: docs/carbonos-v4/p05/06.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

import numpy as np

from . import climate_forecast as cf

RULES_VERSION = "carbonos-anomaly-1"
MODEL = "fading_growth_1_0.7"
LIMIT_SCALES = 3.0
LIMIT_SHARE = 0.20
SHIFT_MONTHS = 3
JUMP = 5.0  # times the usual size: a misplaced decimal point, or MWh written as kWh
MIN_FOR_JUMP = 4
FIRST_JUDGED = cf.SEASON + 1 + cf.MIN_MISSES  # months needed before the first statistical judgement


@dataclass
class Flag:
    rule: str
    index: int  # position of the month
    observed: Optional[float]
    expected: Optional[float] = None
    low: Optional[float] = None
    high: Optional[float] = None
    details: Dict[str, object] = field(default_factory=dict)


def expected_next(history: Sequence[float]) -> Optional[float]:
    """The engine's forecast for the month after this history."""
    if len(history) < cf.SEASON:
        return None
    model = MODEL if len(history) > cf.SEASON else cf.BASELINE
    return float(cf.predict(model, np.asarray(history, float), 1)[0])


def _spread(misses: Sequence[float]):
    centre = float(np.median(misses))
    return centre, 1.4826 * float(np.median(np.abs(np.asarray(misses) - centre)))


def scale_jumps(values: Sequence[float]) -> List[Flag]:
    """Months that are JUMP times larger or smaller than the median of all other months."""
    out, y = [], np.asarray(values, float)
    for i, v in enumerate(y):
        others = np.delete(y, i)
        usual = float(np.median(others)) if len(others) >= MIN_FOR_JUMP else 0.0
        if usual > 0 and v > 0 and not 1 / JUMP < v / usual < JUMP:
            out.append(Flag("SCALE_JUMP", i, float(v), usual, details={"times": float(v / usual), "limit_times": JUMP}))
    return out


def repeated_values(values: Sequence[float]) -> List[Flag]:
    """The same figure to the last digit as the month before: often a copied bill or an estimated reading."""
    return [Flag("REPEATED_VALUE", i, float(v), details={}) for i, v in enumerate(values) if i and v and v == values[i - 1]]


def unexpected(values: Sequence[float], scales: float = LIMIT_SCALES, share: float = LIMIT_SHARE) -> List[Flag]:
    """Months far from what the months before them led one to expect, and lasting changes of level."""
    clean, misses, flags, run = [], [], [], []
    jumps = {f.index for f in scale_jumps(values)}
    for i, v in enumerate(values):
        e = expected_next(clean)
        if not e:
            clean.append(float(v)), run.clear()
            continue
        miss = v / e - 1
        judged = len(misses) >= cf.MIN_MISSES
        if judged:
            centre, spread = _spread(misses)
            limit = max(scales * spread, share)
        if i in jumps or judged and abs(miss - centre) > limit:
            usual = _spread(misses)[0] if misses else 0.0
            clean.append(e * (1 + usual))
            if i in jumps:  # has its own flag
                run.clear()
                continue
            f = Flag("UNEXPECTED_HIGH" if miss > centre else "UNEXPECTED_LOW", i, float(v), e * (1 + centre),
                     max(0.0, e * (1 + centre - limit)), e * (1 + centre + limit),
                     {"difference_share": float(miss - centre), "limit_share": float(limit), "usual_spread_share": float(spread),
                      "past_misses": len(misses)})
            flags.append(f)
            run = run + [f] if run and run[-1].index == i - 1 and run[-1].rule == f.rule else [f]
            if len(run) == SHIFT_MONTHS:
                times = float(np.median([r.observed / r.expected for r in run]))
                first = run[0]
                flags = flags[:-SHIFT_MONTHS] + [Flag("LEVEL_SHIFT", first.index, first.observed, first.expected, first.low, first.high,
                                                      {**first.details, "times": times, "months": SHIFT_MONTHS, "seen_at": i})]
                if times > 0:  # from here on the old months count at the new level
                    clean = [c * times for c in clean[:first.index]] + [float(x) for x in values[first.index:i + 1]]
                run = []
        else:
            clean.append(float(v)), run.clear()
            misses.append(miss)
    return flags


def check(values: Sequence[float]) -> List[Flag]:
    """All rules for one unbroken series."""
    return sorted(scale_jumps(values) + repeated_values(values) + unexpected(values), key=lambda f: (f.index, f.rule))

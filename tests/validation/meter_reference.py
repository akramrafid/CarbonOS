"""
A second program for energy from readings, written from the text of docs/carbonos-v4/p09/04_MEASUREMENT_METHODS.md and not from
meter_energy.py. It works with exact fractions and goes the other way round: it cuts the time at every reading and every edge and asks
of each small piece what is known about it. Same author team: internal verification, not an outside check.
"""
from fractions import Fraction as F


def pieces(times, a, b):
    cuts = sorted({a, b, *[t for t in times if a < t < b]})
    return list(zip(cuts, cuts[1:]))


def amount_between(v0, v1, hours, scale, digits, most):
    """What a counter counted, or None."""
    risen = (v1 - v0) * scale
    if risen < 0:
        if digits is None or most is None:
            return None
        risen = (v1 + 10 ** digits - v0) * scale
    return None if most is not None and risen > most * hours else risen


def stretch(counter, readings, a, b, gap, scale, digits, most):
    """(known amount, measured time, [(from, to)] not measured) between a and b."""
    value = {t: F(v) for t, v in readings}
    times = sorted(value)
    known, measured, unknown = F(0), 0, []
    for x, y in pieces(times, a, b):
        before = max((t for t in times if t <= x), default=None)
        after = min((t for t in times if t >= y), default=None)
        amount = None
        if before is not None and after is not None:
            length, v0, v1 = after - before, value[before], value[after]
            near = length <= gap
            if counter:
                whole = amount_between(v0, v1, F(length, 3_600_000_000), scale, digits, most)
                if whole is not None and (near or (before >= a and after <= b)):
                    amount = whole * F(y - x, length)
            elif near:
                middle = v0 + (v1 - v0) * (F(x + y, 2) - before) / length  # the area of a trapezium is its middle times its length
                amount = middle * scale * F(y - x, 3_600_000_000)
        if amount is None:
            if unknown and unknown[-1][1] == x:
                unknown[-1] = (unknown[-1][0], y)
            else:
                unknown.append((x, y))
        else:
            known, measured = known + amount, measured + y - x
    return known, measured, unknown

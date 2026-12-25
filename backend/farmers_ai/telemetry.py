"""
What a hand-entered air reading must satisfy before it is stored. Outside the ranges a value is not "unusual", it is outside
what the usual sensors for these quantities can report at all (ambient air near a field or factory). Ranges say "possible",
never "accurate": nothing here is calibrated.
"""
import datetime as dt
import math

from django.utils import timezone
from django.utils.dateparse import parse_datetime

# field: (lowest, highest, accepted unit, whole number)
FIELDS = {
    "temperature": (-20.0, 60.0, "°C", False),
    "humidity": (0.0, 100.0, "%", False),
    "air_quality": (0, 500, "AQI", True),
    "co2": (300, 10000, "ppm", True),
}
SKEW, OLDEST = dt.timedelta(minutes=5), dt.timedelta(days=30)


def number_problem(field, value):
    """Why this value cannot be used, or None. Also applied to stored rows before they are shown."""
    low, high, _, whole = FIELDS[field]
    if value is None or isinstance(value, bool):
        return "MISSING"
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError):
        return "NOT_A_NUMBER"
    if not math.isfinite(value):
        return "NOT_FINITE"
    if whole and value != int(value):
        return "NOT_A_WHOLE_NUMBER"
    return None if low <= value <= high else "OUT_OF_RANGE"


def check(data):
    """(values, reasons). `units` and `measured_at` are required: a number without them cannot be interpreted."""
    values, reasons = {}, {}
    units = data.get("units")
    for field, (_, _, unit, whole) in FIELDS.items():
        problem = number_problem(field, data.get(field))
        if problem is None and (units.get(field) if isinstance(units, dict) else None) != unit:
            problem = "UNIT_MISSING_OR_WRONG"
        if problem:
            reasons[field] = problem
        else:
            values[field] = int(float(data.get(field))) if whole else float(data.get(field))
    raw = data.get("measured_at")
    try:
        moment = parse_datetime(raw) if isinstance(raw, str) else None
    except ValueError:
        moment = None
    now = timezone.now()
    if moment is None:
        reasons["measured_at"] = "MISSING_OR_NOT_A_TIME"
    elif moment.tzinfo is None:
        reasons["measured_at"] = "TIME_WITHOUT_ZONE"
    elif moment > now + SKEW:
        reasons["measured_at"] = "IN_THE_FUTURE"
    elif moment < now - OLDEST:
        reasons["measured_at"] = "TOO_OLD"
    else:
        values["measured_at"] = moment.astimezone(dt.timezone.utc)
    return values, reasons


def usable(row):
    return all(number_problem(f, getattr(row, f)) is None for f in FIELDS)

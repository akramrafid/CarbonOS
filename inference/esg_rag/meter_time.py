"""
One rule for every time that comes from a meter: it names its zone, it is stored in UTC, and it is shown in the zone of the
facility. A time without a zone is refused, never guessed. Pure functions.
"""
import datetime as dt
from typing import Tuple
from zoneinfo import ZoneInfo, available_timezones

BY_COUNTRY = {"BD": "Asia/Dhaka"}  # countries with one zone, for facilities that name none
UTC = dt.timezone.utc


def known(name: str) -> bool:
    return name in available_timezones()


def zone_of(facility) -> str:
    """The facility's own zone, or its country's, or UTC. The page always names the zone it uses."""
    return getattr(facility, "time_zone", None) or BY_COUNTRY.get(facility.country, "UTC")


def to_utc(moment: dt.datetime) -> dt.datetime:
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise ValueError("TIME_WITHOUT_ZONE")
    return moment.astimezone(UTC)


def stored(moment: dt.datetime) -> dt.datetime:
    """A time as it comes back from the database. SQLite drops the zone; what was stored was UTC."""
    return moment.replace(tzinfo=UTC) if moment.tzinfo is None else moment.astimezone(UTC)


def local(moment: dt.datetime, zone: str) -> dt.datetime:
    return stored(moment).astimezone(ZoneInfo(zone))


def local_day(day: dt.date, zone: str) -> Tuple[dt.datetime, dt.datetime]:
    """Start and end of a calendar day at the facility, in UTC. It lasts 23 or 25 hours where the clocks change."""
    z = ZoneInfo(zone)
    start = dt.datetime.combine(day, dt.time(), z)
    return start.astimezone(UTC), dt.datetime.combine(day + dt.timedelta(days=1), dt.time(), z).astimezone(UTC)

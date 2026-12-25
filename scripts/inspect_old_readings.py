"""
Which stored readings from before P09 should a person look at? Reads only, changes nothing, prints counts and row ids.

    python scripts/inspect_old_readings.py sqlite:///path/to/db.sqlite3
    python scripts/inspect_old_readings.py postgresql+psycopg2://…        (the session is set to read only)

It cannot say which zone an old time was in: that was dropped when it was stored. It lists what points to a wrong one.
"""
import math
import sys
from collections import defaultdict
from datetime import datetime, timedelta

from sqlalchemy import create_engine, inspect, text

FIRST = 20  # ids shown per finding


def solar(rows):
    """rows: id, instance_id, interval_start_utc, interval_end_utc, net_mwh, reported_start"""
    found = defaultdict(list)
    by_meter = defaultdict(list)
    for r in rows:
        by_meter[r["instance_id"]].append(r)
        if r.get("reported_start") is None:
            found["zone was never kept"].append(r["id"])
            if r["net_mwh"] and not 5 <= (r["interval_start_utc"] + timedelta(hours=6)).hour < 20:
                found["generation at night in Bangladesh: perhaps local time stored as UTC"].append(r["id"])
    for meter in by_meter.values():
        meter.sort(key=lambda r: (r["interval_start_utc"], r["interval_end_utc"]))
        times = {(r["interval_start_utc"], r["net_mwh"]) for r in meter if r["net_mwh"]}
        end = None
        for r in meter:
            if end is not None and r["interval_start_utc"] < end:
                found["shares time with another interval of the same meter"].append(r["id"])
            end = max(end or r["interval_end_utc"], r["interval_end_utc"])
            if (r["interval_start_utc"] + timedelta(hours=6), r["net_mwh"]) in times:
                found["the same value stands 6 hours later too: perhaps one reading stored twice"].append(r["id"])
    return dict(found)


def air(rows):
    limits = {"temperature": (-20, 60), "humidity": (0, 100), "air_quality": (0, 500), "co2": (300, 10000)}
    bad = [r["id"] for r in rows if any(r[k] is None or not math.isfinite(r[k]) or not low <= r[k] <= high for k, (low, high) in limits.items())]
    return {"not a possible measurement (left out of histories)": bad} if bad else {}


def when(value):
    return datetime.fromisoformat(value) if isinstance(value, str) else value


def main(url):
    if url.startswith("sqlite:///") and "mode=ro" not in url:
        url = f"sqlite:///file:{url[len('sqlite:///'):]}?mode=ro&uri=true"
    with create_engine(url).connect() as c:
        if c.dialect.name == "postgresql":
            c.execute(text("SET TRANSACTION READ ONLY"))
        tables = set(inspect(c).get_table_names())
        for table, look in (("solar_generation_interval", solar), ("farmers_ai_carbontelemetry", air)):
            if table not in tables:
                print(f"{table}: not in this database")
                continue
            rows = [dict(r) for r in c.execute(text(f"SELECT * FROM {table}")).mappings()]
            for r in rows:
                r.update({k: when(r[k]) for k in ("interval_start_utc", "interval_end_utc") if k in r})
            print(f"{table}: {len(rows)} row(s)")
            for finding, ids in look(rows).items():
                print(f"  {len(ids)} × {finding}: {', '.join(map(str, ids[:FIRST]))}{' …' if len(ids) > FIRST else ''}")


if __name__ == "__main__":
    main(sys.argv[1]) if len(sys.argv) == 2 else sys.exit(__doc__)

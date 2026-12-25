"""
Judges the flag rules on real connections (protocol: docs/carbonos-v4/p09/07_FLAG_TEST_PROTOCOL.md). The data are not in this repository.

    python tests/validation/meter_flags_eval.py LD2011_2014.txt dev  out.json      A-old: may be run while rules are chosen
    python tests/validation/meter_flags_eval.py LD2011_2014.txt judge out.json     A-new and B-new: once
    python tests/validation/meter_flags_eval.py Steel_industry_data.csv steel out.json   once
"""
import datetime as dt
import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "inference"))
from esg_rag import meter_flags as mf  # noqa: E402

HOUR, UTC = dt.timedelta(hours=1), dt.timezone.utc
CALENDAR = mf.Calendar("UTC", frozenset({5, 6}))  # the hours are wall-clock hours of the place, labelled as UTC; Saturday and Sunday off
PLACES = 6     # random times for each fault and connection
FAULTS = {"high50_4h": 4, "low50_4h": 4, "standstill_8h": 8, "night_up": 6, "drift_1pct_day": 24 * 28}
BINDING = ("high50_4h", "low50_4h")


def hourly(quarters, drop=0.0, r=None):
    """Mean of the quarters of each hour, in kW. An hour with a missing quarter is not measured, as in the service."""
    out = []
    for i in range(0, len(quarters) - 3, 4):
        four = quarters[i:i + 4]
        out.append(None if any(q is None for q in four) or (drop and r.random() < 1 - (1 - drop) ** 4) else sum(four) / 4)
    return out


def planted(name, values, at, typical):
    out, n = list(values), FAULTS[name]
    for k in range(at, min(at + n, len(out))):
        if out[k] is None:
            continue
        if name == "high50_4h":
            out[k] *= 1.5
        elif name == "low50_4h":
            out[k] *= 0.5
        elif name == "standstill_8h":
            out[k] = 0.0
        elif name == "night_up":
            out[k] += 0.5 * typical
        else:
            out[k] *= 1 + 0.01 * (k - at) / 24
    return out


def one(job):
    client, start, values, first, drop, seed = job
    r = random.Random(f"{client}-{seed}")
    times = [start + i * HOUR for i in range(len(values))]
    if drop:
        values = [None if v is None or r.random() < 1 - (1 - drop) ** 4 else v for v in values]
    flags = [f for f in mf.check(times, values, CALENDAR) if f.start >= times[first]]
    known = [v for v in values[first:] if v is not None]
    typical, weeks = sum(known) / len(known), (len(values) - first) / 168
    found = {}
    for name, length in FAULTS.items():
        hits, delays = 0, []
        for _ in range(PLACES):
            at = r.randrange(first, len(values) - length)
            if name == "night_up":
                at += (1 - times[at].hour) % 24
                at = min(at, len(values) - length - 1)
            begin = max(0, at - 24 * 7 * mf.WEEKS - mf.LEVEL_HOURS)
            stop = min(len(values), at + length + 6)
            changed = planted(name, values, at, typical)[begin:stop]
            a, b = times[at], times[at] + length * HOUR
            before = [f for f in flags if f.start < b and f.end > a]
            new = [f for f in mf.check(times[begin:stop], changed, CALENDAR) if f.start < b and f.end > a and not any(
                g.rule == f.rule and g.direction == f.direction and g.start == f.start and g.end == f.end for g in before)]
            if new:
                hits += 1
                delays.append((max(new[0].start, a) + new[0].details["in_a_row"] * HOUR - a) / HOUR)
        found[name] = (hits, delays)
    return {"client": client, "weeks": weeks, "false": len(flags), "found": found}


def summary(rows):
    weeks, false = sum(r["weeks"] for r in rows), sum(r["false"] for r in rows)
    each = sorted(r["false"] / r["weeks"] for r in rows)
    out = {"connections": len(rows), "weeks": round(weeks), "false_flags": false, "false_per_meter_week": round(false / weeks, 3),
           "worst_connection_per_week": round(each[-1], 2), "share_of_connections_above_1": round(sum(e > 1 for e in each) / len(each), 3), "found": {}}
    for name in FAULTS:
        hits, delays = sum(r["found"][name][0] for r in rows), sorted(d for r in rows for d in r["found"][name][1])
        tried = PLACES * len(rows)
        out["found"][name] = {"tried": tried, "found": hits, "share": round(hits / tried, 3), "median_delay_h": delays[len(delays) // 2] if delays else None}
    out["binding_share"] = round(sum(out["found"][n]["found"] for n in BINDING) / sum(out["found"][n]["tried"] for n in BINDING), 3)
    out["passes"] = out["false_per_meter_week"] <= 1 and all(out["found"][n]["share"] >= 0.9 for n in BINDING)
    return out


def load(path, wanted, first_year, last_year):
    """{client: (start, hourly values)}; hours when the clocks change are left out."""
    rows, begin = {}, dt.datetime(first_year, 1, 1)
    with open(path) as f:
        names = [n.strip('"') for n in f.readline().strip().split(";")][1:]
        keep = [i for i, n in enumerate(names) if wanted(int(n[3:]))]
        cells, stamps = [[] for _ in keep], []
        for line in f:
            stamp = line[1:20]
            if not str(first_year) <= stamp[:4] <= str(last_year + 1):
                continue
            t = dt.datetime.fromisoformat(stamp) - dt.timedelta(minutes=15)  # the label is the end of the quarter
            if not first_year <= t.year <= last_year:
                continue
            parts, change = line.rstrip().split(";"), t.weekday() == 6 and t.day >= 25 and t.month in (3, 10) and t.hour in (0, 1, 2)
            stamps.append(t)
            for c, i in zip(cells, keep):
                c.append(None if change else float(parts[i + 1].replace(",", ".")))
    assert stamps[0] == begin and stamps[-1] - stamps[0] == dt.timedelta(minutes=15) * (len(stamps) - 1), "the time is not continuous"
    for i, c in zip(keep, cells):
        numbers = [v for v in c if v is not None]
        if sum(numbers) / len(numbers) >= 1 and sum(v == 0 for v in numbers) <= 0.01 * len(numbers):
            rows[names[i]] = (begin.replace(tzinfo=UTC), hourly(c))
    return rows


def judge(data, first, drops=(0.0,), seed=1):
    out = {}
    with ProcessPoolExecutor(7) as pool:
        for drop in drops:
            out[f"missing_{int(drop * 100)}pct"] = summary(list(pool.map(one, [(c, s, v, first(s), drop, seed) for c, (s, v) in data.items()], chunksize=4)))
    return out


def main(path, mode, target):
    after = lambda year: (lambda start: int((dt.datetime(year, 1, 1, tzinfo=UTC) - start) / HOUR))
    settings = {k: getattr(mf, k) for k in ("VERSION", "WEEKS", "LEAST_PAST", "LEVEL_HOURS", "LEVEL_LIMITS", "STEPS")}
    if mode == "dev":
        out = {"A-old": judge(load(path, lambda n: n % 2 == 0, 2012, 2013), lambda s: 24 * 7 * 8)}
    elif mode == "judge":
        drops = (0.0, 0.05, 0.20)
        out = {"A-new": judge(load(path, lambda n: n % 2 == 0, 2013, 2014), after(2014), drops), "B-new": judge(load(path, lambda n: n % 2 == 1, 2013, 2014), after(2014), drops)}
    else:
        import csv
        with open(path, encoding="utf-8-sig") as f:
            rows = [(dt.datetime.strptime(r["date"], "%d/%m/%Y %H:%M"), float(r["Usage_kWh"]) * 4) for r in csv.DictReader(f)]
        # Midnight is written with the date of the day that ends, and the order in the file is the order of time.
        start = rows[0][0].replace(hour=0, minute=0, tzinfo=UTC)
        out = {"steel": judge({"steel": (start, hourly([v for _, v in rows]))}, lambda s: 24 * 7 * 8, (0.0, 0.05, 0.20))}
    Path(target).write_text(json.dumps({"rules": settings, "results": out}, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])

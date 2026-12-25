"""
Judges the rule "unusual" on real meters. Protocol: docs/carbonos-v4/p09-r01/04_ANOMALY_EXPERIMENTS.md. The data are not in this repository.

    python tests/validation/meter_flags_eval.py portugal LD2011_2014.txt out.json [every]     development
    python tests/validation/meter_flags_eval.py steel    Steel_industry_data.csv out.json     development
    python tests/validation/meter_flags_eval.py plants   LoadProfile_20IPs_2016.csv out.json  development; the file of 2017 is final: once
    python tests/validation/meter_flags_eval.py machines hipe.zip out.json odd|even            odd: development, even: final, once

(The first test, of meter-flags-2, was made with this file as it was at commit 984c78f.)
"""
import csv
import datetime as dt
import json
import random
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "inference"))
from esg_rag import meter_flags as mf  # noqa: E402

HOUR, UTC = dt.timedelta(hours=1), dt.timezone.utc
PLACES = 6     # random times for each fault and meter
FAULTS = {"high50_4h": 4, "low50_4h": 4, "standstill_8h": 8, "night_up": 6, "drift_1pct_day": 24 * 28}
BINDING = ("high50_4h", "low50_4h")
PAST = 24 * 7 * 8  # hours that are past only
# Holidays of the whole of Germany, as a person would enter them.
GERMANY = {dt.date(y, m, d) for y, m, d in ((2016, 1, 1), (2016, 3, 25), (2016, 3, 28), (2016, 5, 1), (2016, 5, 5), (2016, 5, 16), (2016, 10, 3), (2016, 12, 25), (2016, 12, 26),
                                            (2017, 1, 1), (2017, 4, 14), (2017, 4, 17), (2017, 5, 1), (2017, 5, 25), (2017, 6, 5), (2017, 10, 3), (2017, 10, 31), (2017, 12, 25), (2017, 12, 26))}


def calendar(holidays=frozenset()):
    return mf.Calendar("UTC", frozenset({5, 6}), holidays=frozenset(holidays))  # wall-clock hours of the place, labelled as UTC


def hourly(quarters, drop, r):
    """Mean of the measured quarters of each hour in kW; at least half of them must be there, as in the service."""
    out = []
    for i in range(0, len(quarters) - 3, 4):
        four = [q for q in quarters[i:i + 4] if q is not None and (not drop or r.random() >= drop)]
        out.append(sum(four) / len(four) if len(four) >= 2 else None)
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
    name, start, quarters, first, drop, days_off = job
    r, c = random.Random(f"{name}-1"), calendar(days_off)
    values = hourly(quarters, drop, r)
    times = [start + i * HOUR for i in range(len(values))]
    clean, tested = mf.unusual(times, values, c)
    raised = {(f.direction, f.details["raised_at"]) for f in clean}
    flags = [f for f in clean if f.details["raised_at"] > times[first]]
    judged = sum(b - max(a, first) for a, b, fit in tested if fit.judges and b > first) / (len(values) - first)
    known = [v for v in values[first:] if v is not None]
    typical, weeks, found = sum(known) / len(known), (len(values) - first) / 168, {}
    for fault, length in FAULTS.items():
        hits, possible, delays = 0, 0, []
        for _ in range(PLACES):
            at = r.randrange(first, len(values) - length)
            if fault == "night_up":
                at = min(at + (1 - times[at].hour) % 24, len(values) - length - 1)
            week = at // mf.WEEK
            possible += tested[week][2].judges
            begin = max(0, week - 15) * mf.WEEK
            stop = min(len(values), at + length)
            end = times[at] + length * HOUR
            new = [f.details["raised_at"] for f in mf.unusual(times[begin:stop], planted(fault, values, at, typical)[begin:stop], c)[0]
                   if times[at] < f.details["raised_at"] <= end and (f.direction, f.details["raised_at"]) not in raised]
            if new:
                hits += 1
                delays.append((min(new) - times[at]) / HOUR)
        found[fault] = (hits, possible, delays)
    return {"meter": name, "weeks": weeks, "judged": judged, "false": len(flags), "found": found}


def summary(rows):
    if not rows:
        return {"meters": 0, "passes": False}  # nobody took part: nothing is shown
    weeks, false = sum(r["weeks"] for r in rows), sum(r["false"] for r in rows)
    each = sorted(r["false"] / r["weeks"] for r in rows)
    out = {"meters": len(rows), "weeks": round(weeks), "share_of_time_judged": round(sum(r["judged"] * r["weeks"] for r in rows) / weeks, 3), "false_flags": false,
           "false_per_meter_week": round(false / weeks, 3), "worst_meter_per_week": round(each[-1], 2), "found": {}}
    for name in FAULTS:
        tried, hits, possible = PLACES * len(rows), sum(r["found"][name][0] for r in rows), sum(r["found"][name][1] for r in rows)
        delays = sorted(d for r in rows for d in r["found"][name][2])
        out["found"][name] = {"tried": tried, "found": hits, "share": round(hits / tried, 3), "tried_where_judged": possible, "share_where_judged": round(hits / possible, 3) if possible else None,
                              "median_delay_h": delays[len(delays) // 2] if delays else None}
    out["passes"] = out["false_per_meter_week"] <= 1 and all(out["found"][n]["share"] >= 0.9 for n in BINDING)
    out["each"] = {r["meter"]: {"judged": round(r["judged"], 2), "false_per_week": round(r["false"] / r["weeks"], 2), "found_high_low": [r["found"][n][0] for n in BINDING]} for r in rows}
    return out


def takes_part(quarters):
    known = [q for q in quarters if q is not None]
    return bool(known) and sum(known) / len(known) >= 1 and sum(q == 0 for q in known) <= 0.01 * len(known)


def judge(data, first=lambda start: PAST, holidays=frozenset()):
    out = {"left_out": sorted(n for n, (_, q) in data.items() if not takes_part(q))}
    data = {n: v for n, v in data.items() if n not in out["left_out"]}
    with ProcessPoolExecutor(9) as pool:
        for drop in (0.0, 0.05, 0.20):
            out[f"missing_{round(drop * 100)}pct"] = summary(list(pool.map(one, [(n, s, q, first(s), drop, holidays) for n, (s, q) in data.items()])))
    return out


def grid(cells, start, end):
    """{quarter: value} -> one value or None for every quarter from start to end."""
    return [cells.get(start + i * HOUR / 4) for i in range(int((end - start) / HOUR * 4))]


def portugal(path, every="1"):
    begin, end = dt.datetime(2013, 1, 1), dt.datetime(2015, 1, 1)
    with open(path) as f:
        names = [n.strip('"') for n in f.readline().strip().split(";")][1:]
        keep = list(range(0, len(names), int(every)))
        cells = [[] for _ in keep]
        for line in f:
            if line[1:5] not in ("2013", "2014", "2015"):
                continue
            t = dt.datetime.fromisoformat(line[1:20]) - dt.timedelta(minutes=15)  # the label is the end of the quarter
            if not begin <= t < end:
                continue
            parts, change = line.rstrip().split(";"), t.weekday() == 6 and t.day >= 25 and t.month in (3, 10) and t.hour in (0, 1, 2)
            for c, i in zip(cells, keep):
                c.append(None if change else float(parts[i + 1].replace(",", ".")))
    return judge({names[i]: (begin.replace(tzinfo=UTC), c) for i, c in zip(keep, cells)}, lambda start: 365 * 24)


def steel(path):
    with open(path, encoding="utf-8-sig") as f:
        rows = [(dt.datetime.strptime(r["date"], "%d/%m/%Y %H:%M"), float(r["Usage_kWh"]) * 4) for r in csv.DictReader(f)]
    return judge({"steel": (rows[0][0].replace(hour=0, minute=0, tzinfo=UTC), [v for _, v in rows])})


def plants(path):
    """Wall-clock time of Germany; the label is the end of the quarter. The second hour of the autumn change is marked "b" and left out."""
    with open(path, encoding="utf-8-sig") as f:
        f.readline()
        rows = list(csv.reader(f, delimiter=";"))
    names, cells = [n.strip() for n in rows[0][1:]], {}
    for r in rows[1:]:
        if not r or not r[0].strip() or r[0].strip().endswith("b"):
            continue
        t = dt.datetime.strptime(r[0].strip().removesuffix(" a").removesuffix("a"), "%d.%m.%Y %H:%M:%S") - dt.timedelta(minutes=15)
        for n, v in zip(names, r[1:]):
            if v.strip():
                cells.setdefault(n, {})[t.replace(tzinfo=UTC)] = float(v.replace(",", "."))
    start = min(min(c) for c in cells.values()).replace(hour=0, minute=0)
    end = max(max(c) for c in cells.values()) + HOUR / 4
    return judge({n: (start, grid(c, start, end)) for n, c in cells.items() if n}, holidays=GERMANY)


def machine(job):
    """Mean power of each quarter, from about 1.4 million rows of 3 GB, read out of the archive as a stream. Wall-clock time; the second autumn hour is left out."""
    path, member = job
    sums = {}
    with zipfile.ZipFile(path) as z, z.open(member) as f:
        at = f.readline().split(b",").index(b"P_kW")
        for line in f:
            parts = line.split(b",", at + 1)
            t = parts[0]  # 2017-10-01T00:00:00.347+02
            if parts[at] and not (t[:13] == b"2017-10-29T02" and t.endswith(b"+01")):
                s = sums.setdefault((t[:13], int(t[14:16]) // 15), [0.0, 0])
                s[0] += float(parts[at])
                s[1] += 1
    return {dt.datetime.fromisoformat(h.decode() + ":00").replace(tzinfo=UTC) + q * HOUR / 4: total / n for (h, q), (total, n) in sums.items()}


def machines(path, which):
    """Every second machine of the alphabetical list. The main meter, which measures them all, belongs to the final set."""
    with zipfile.ZipFile(path) as z:
        members = sorted(n for n in z.namelist() if n.endswith(".csv"))
    main = [m for m in members if m.startswith("MainTerminal")]
    alone = [m for m in members if m not in main]
    chosen = alone[::2] if which == "odd" else alone[1::2] + main
    with ProcessPoolExecutor(6) as pool:
        cells = dict(zip((m.split("_")[0] for m in chosen), pool.map(machine, [(path, m) for m in chosen])))
    start, end = dt.datetime(2017, 10, 1, tzinfo=UTC), dt.datetime(2018, 1, 1, tzinfo=UTC)
    return judge({n: (start, grid(c, start, end)) for n, c in cells.items()}, holidays=GERMANY)


if __name__ == "__main__":
    what, path, target, *more = sys.argv[1:]
    answer = {"rule": {k: getattr(mf, k) for k in ("VERSION", "WEEKS", "LEAST_PAST", "LEVEL_HOURS", "TOGETHER", "OWN_PAST", "OWN_FLAGS", "OWN_FOUND", "QUIET")}, "data": Path(path).name,
              "results": {"portugal": portugal, "steel": steel, "plants": plants, "machines": machines}[what](path, *more)}
    Path(target).write_text(json.dumps(answer, indent=1))
    for name, r in answer["results"].items():
        print(name, r if name == "left_out" or not r["meters"] else {k: r[k] for k in ("meters", "share_of_time_judged", "false_per_meter_week", "worst_meter_per_week", "passes")} | {
            n: (r["found"][n]["share"], r["found"][n]["share_where_judged"]) for n in FAULTS})

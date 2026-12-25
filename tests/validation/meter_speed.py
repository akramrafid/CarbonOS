"""
How long one month of one point takes when the table is large.

    python tests/validation/meter_speed.py out.json --database URL [--rows 60000000]

Fills an empty PostgreSQL with that many readings (one a minute, 43,200 for each point) and then asks for a month of random points, with
the question the service asks and through the service's own calculation. The data are numbers without meaning. Needs about 20 GB.
At the end the same reports as the restricted role of the service, whom row-level security binds: for a person who sees the whole
organization, and for one who is limited to the facility. Last, the experimental rule, which has a request of its own: it reads fourteen
weeks more, therefore ten points get a longer past. It is off unless a person switches it on, and no figure waits for it.
"""
import argparse
import datetime as dt
import json
import os
import platform
import random
import sys
import time
from pathlib import Path

import sqlalchemy as sa

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "inference"), str(ROOT / "tests/validation")]
a = argparse.ArgumentParser()
a.add_argument("out"), a.add_argument("--database", required=True), a.add_argument("--rows", type=int, default=60_000_000), a.add_argument("--keep", action="store_true")
args = a.parse_args()
os.environ["DATABASE_URL"] = args.database
from meter_reliability import empty, numbers  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

UTC, MINUTES = dt.timezone.utc, 43_200
START = dt.datetime(2026, 1, 1, tzinfo=UTC) - dt.timedelta(hours=6)  # 1 January in Dhaka
points = -(-args.rows // MINUTES)


def fill():
    from esg_rag import database
    empty(args.database)
    database.migrate()
    e = database.engine
    with e.begin() as c:
        x = lambda sql, **k: c.execute(sa.text(sql), k)
        x("SET session_replication_role = replica")  # no triggers and keys while filling
        t = "'2026-01-01'"
        x(f"INSERT INTO esg_organization (id, name, is_demo, created_by_sub, created_at) VALUES ('o', 'speed', false, 'a', {t})")
        x("INSERT INTO esg_facility (id, organization_id, legal_entity_id, name, country, grid_region, operational_control, financial_control, equity_share_pct, created_at) "
          f"VALUES ('f', 'o', 'l', 'speed', 'BD', 'BD', true, true, 100, {t})")
        x(f"INSERT INTO esg_device (id, organization_id, facility_id, origin, role, name, maker, model, serial, state, created_by, created_at) VALUES ('d', 'o', 'f', 'PHYSICAL', 'GATEWAY', 'd', 'd', 'd', 'd', 'REGISTERED', 'a', {t})")
        x(f"INSERT INTO esg_meter_point (id, organization_id, facility_id, code, name, kind, unit, origin, created_by, created_at) SELECT 'point-' || p, 'o', 'f', 'P' || p, 'p', 'electricity_energy', 'kWh', 'PHYSICAL', 'a', {t} FROM generate_series(1, :n) p", n=points)
        x("INSERT INTO esg_meter_setting (id, organization_id, point_id, origin, version, valid_from, device_id, content, reason, created_by, created_at) SELECT 's' || p, 'o', 'point-' || p, 'PHYSICAL', 1, "
          f"'2025-01-01', 'd', cast(:c AS json), 'speed', 'a', {t} FROM generate_series(1, :n) p", n=points, c='{"every_s": 60, "digits": 9, "most": "800", "high": "500", "idle": "400", "unusual": true, "days_off": [4], "opens": 8, "closes": 20}')
        x("INSERT INTO esg_meter_event (id, organization_id, subject, subject_id, action, prepared_by, person, at) SELECT 'e' || p, 'o', 'SETTING', 's' || p, 'APPROVED', 'a', 'b', "
          f"{t} FROM generate_series(1, :n) p", n=points)
    for first in range(1, points + 1, 100):
        with e.begin() as c:
            c.execute(sa.text("SET session_replication_role = replica"))
            # by minute first, as readings arrive: the rows of one point are spread over the whole table
            c.execute(sa.text("INSERT INTO esg_reading (point_id, at, organization_id, value, origin, batch_id, received_at) SELECT 'point-' || p, cast(:s AS timestamptz) + m * interval '1 minute', 'o', "
                              "(100000 + m * 1.25)::text, 'PHYSICAL', md5(m || '-' || :a), cast(:s AS timestamptz) + m * interval '1 minute' FROM generate_series(0, :m) m, generate_series(:a, :b) p"),
                      {"s": START, "m": MINUTES - 1, "a": first, "b": min(first + 99, points)})
    with e.connect().execution_options(isolation_level="AUTOCOMMIT") as c:
        c.execute(sa.text("VACUUM ANALYZE esg_reading"))


t0 = time.time()
if not args.keep:
    fill()
filled = time.time() - t0
from esg_rag import database, meter_views as v, tenancy  # noqa: E402
from esg_rag.auth import Principal  # noqa: E402
who, r, read, whole = Principal("a", "o", "esg_admin", False, False), random.Random(3), [], []
with database.engine.connect() as c:
    rows, table, keys = c.execute(sa.text("SELECT count(*), pg_table_size('esg_reading'), pg_indexes_size('esg_reading') FROM esg_reading")).one()
for p in r.sample(range(1, points + 1), min(100, points)):
    with Session(database.engine) as db:
        t = time.perf_counter()
        point = db.get(v.MeterPoint, f"point-{p}")
        got = v.rows_of(db, who, point, v.me.micros(START), v.me.micros(START + dt.timedelta(days=30)))
        read.append(1000 * (time.perf_counter() - t))
        assert len(got) == MINUTES
for p in r.sample(range(1, points + 1), min(60, points)):
    with Session(database.engine) as db:
        t = time.perf_counter()
        out = v.point_report(db, who, f"point-{p}", dt.date(2026, 1, 1), dt.date(2026, 1, 30), "hour")
        whole.append(1000 * (time.perf_counter() - t))
        assert out["readings"] == MINUTES, out["readings"]

APP = "speed_app"
with database.engine.begin() as c:
    if not c.execute(sa.text("SELECT 1 FROM pg_roles WHERE rolname = :r"), {"r": APP}).scalar():
        c.execute(sa.text(f"CREATE ROLE {APP} LOGIN PASSWORD 'speed' NOSUPERUSER NOBYPASSRLS"))
    for ddl in tenancy.grant_ddl(APP):
        c.execute(sa.text(ddl))
app, access, chosen = sa.create_engine(sa.make_url(args.database).set(username=APP, password="speed")), {"organization": [], "one_facility": []}, r.sample(range(1, points + 1), min(40, points))
with Session(app) as db:
    assert db.scalar(sa.select(sa.func.count()).select_from(v.MeterPoint)) == 0  # nobody is bound: the role sees nothing
for p in chosen:
    for name in access:
        with Session(app) as db:
            t = time.perf_counter()
            tenancy.bind(db, user_sub="a", organization_id="o")
            person = who
            if name == "one_facility":
                tenancy.limit(db, {"f"})
                person = Principal("a", "o", "esg_admin", False, False, None, frozenset({"f"}))
            assert v.point_report(db, person, f"point-{p}", dt.date(2026, 1, 1), dt.date(2026, 1, 30), "hour")["readings"] == MINUTES
            access[name].append(1000 * (time.perf_counter() - t))
with Session(app) as db:  # limited to another facility: not one row
    tenancy.bind(db, user_sub="a", organization_id="o"), tenancy.limit(db, {"other"})
    t = time.perf_counter()
    assert db.execute(sa.text("SELECT count(*) FROM esg_reading WHERE point_id = 'point-1'")).scalar() == 0
    foreign = round(1000 * (time.perf_counter() - t), 1)
rule = []
with database.engine.begin() as c:
    c.execute(sa.text("SET session_replication_role = replica"))
    c.execute(sa.text("INSERT INTO esg_reading (point_id, at, organization_id, value, origin, batch_id, received_at) SELECT 'point-' || p, cast(:s AS timestamptz) + m * interval '1 minute', 'o', (100000 + m * 0.6)::text, "
                      "'PHYSICAL', md5(m || '-' || p), cast(:s AS timestamptz) + m * interval '1 minute' FROM generate_series(-150000, -1) m, generate_series(1, 10) p ON CONFLICT DO NOTHING"), {"s": START})
for p in range(1, 11):
    with Session(database.engine) as db:
        t = time.perf_counter()
        assert v.unusual_report(db, who, f"point-{p}", dt.date(2026, 1, 1), dt.date(2026, 1, 30))["unusual"]
        rule.append(1000 * (time.perf_counter() - t))
result = {"rows": rows, "points": points, "table_gb": round(table / 1e9, 2), "keys_gb": round(keys / 1e9, 2), "filled_s": round(filled), "readings_of_a_month": numbers(read), "whole_report_of_a_month": numbers(whole),
          "machine": f"{platform.machine()} {platform.system()} {platform.release()}, {os.cpu_count()} processors", "as_the_service_role": {k: numbers(x) for k, x in access.items()}, "month_of_a_foreign_facility_refused_ms": foreign, "experimental_rule_on_request": numbers(rule),
          "passes": all(numbers(x)["p95_ms"] < 500 for x in (whole, *access.values()))}
Path(args.out).write_text(json.dumps(result, indent=1))
print(json.dumps(result, indent=1))

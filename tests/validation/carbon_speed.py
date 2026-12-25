"""Time of the carbon pages with many records (limits P1 to P4 of docs/carbonos-v4/p10/03_ACCEPTANCE_PLAN.md).

    ESG_TEST_DATABASE_URL=postgresql+psycopg2://... python tests/validation/carbon_speed.py [--json out.json]     (about a minute)

1,000 projects, one of them with 500 accepted pieces of evidence, and one block with 10,000 entries. The rows are written directly, the times
are those of whole requests through the service, with row-level security on PostgreSQL. One person at a time on the machine it runs on.
"""
import argparse
import datetime as dt
import json
import resource
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import test_esg_p10_projects as t  # noqa: E402
from sqlalchemy import text  # noqa: E402
from esg_rag.carbon_tables import CarbonEntry, CarbonEvent, CarbonProject, CarbonRecord  # noqa: E402
from esg_rag.compliance_service import sha  # noqa: E402
from esg_rag.ledger_models import ActivityRecord  # noqa: E402

LIMITS = {"P1 list of 1,000 projects": 300, "P1 search in 1,000 projects": 300, "P2 project with 500 pieces of evidence": 500, "P3 one entry beside 10,000": 250, "P4 frozen file, made": 3000, "P4 frozen file, exported": 3000}


class Speed(t.CarbonCase):
    def runTest(self):
        base = dict(organization_id=self.org_a, created_by="seed")
        big, out = self.project(name="The large one", facility_id=self.fac), {}
        with self.Session() as db:
            for n in range(999):
                p = CarbonProject(**base, category="AGRICULTURE", data_origin="APPROVED_RECORDS")
                db.add(p)
                db.flush()
                content = {**self.body(name=f"Project {n}"), "site_id": None, "location": None}
                r = CarbonRecord(**base, project_id=p.id, kind="PROJECT", record_key=p.id, version=1, title=f"Project {n}", data_origin="APPROVED_RECORDS", content=content, content_sha256=sha(content))
                db.add_all([r, CarbonEvent(organization_id=self.org_a, project_id=p.id, seq=1, subject="PROJECT", subject_id=p.id, code="TO_DRAFT", content={}, actor="seed")])
            db.commit()
        first = self.activity()
        with self.Session() as db:
            seed = {c.name: getattr(db.get(ActivityRecord, first), c.name) for c in ActivityRecord.__table__.columns}
            rows = [ActivityRecord(**{**seed, "id": f"act-{n:04d}", "activity_start": dt.date(2025, 1, 1) + dt.timedelta(n), "activity_end": dt.date(2025, 1, 1) + dt.timedelta(n)}) for n in range(500)]
            db.add_all(rows)
            db.commit()
        from esg_rag import carbon_evidence as ce
        from esg_rag.auth import Principal
        with self.Session() as db:
            me = Principal(sub="writer", organization_id=self.org_a, role="data_contributor", is_demo=False, is_platform_operator=False)
            for n in range(500):
                content = cs_json({**ce.resolve(db, me, "ACTIVITY", f"act-{n:04d}"), "asked_first": None, "asked_last": None, "purpose": "MONITORING", "note": None, "specialist": None})
                r = CarbonRecord(**base, project_id=big, kind="EVIDENCE", record_key=f"ev-{n:04d}", version=1, title="electricity", data_origin="APPROVED_RECORDS", content=content, content_sha256=sha(content))
                db.add(r)
                db.flush()
                db.add(CarbonEvent(organization_id=self.org_a, project_id=big, seq=100 + n, subject="RECORD", subject_id=r.id, code="ACCEPTED", content={}, actor="reviewer"))
            db.commit()
        lot = self.lot(big, 1, 1_000_000)["id"]
        with self.Session() as db:
            for n in range(10_000):
                db.add(CarbonEntry(**base, project_id=big, lot_id=lot, kind="RETIRED", first_no=1 + 10 * n, last_no=10 + 10 * n, effective_on=dt.date(2026, 1, 15), reason="seed", registry_reference="R", evidence_id=self.paper, client_key=f"seed-{n:05d}"))
                if n % 500 == 499:
                    db.commit()
            db.commit()

        def timed(name, times, fn):
            fn(-1)  # the first request loads modules and plans
            took = []
            for n in range(times):
                at = time.perf_counter()
                fn(n)
                took.append((time.perf_counter() - at) * 1000)
            took.sort()
            out[name] = {"times": times, "middle_ms": round(took[len(took) // 2]), "p95_ms": round(took[max(0, -(-len(took) * 95 // 100) - 1)]), "limit_ms": LIMITS[name]}
        timed("P1 list of 1,000 projects", 40, lambda n: self.call("viewer", "GET", "/projects"))
        timed("P1 search in 1,000 projects", 40, lambda n: self.call("viewer", "GET", "/projects?q=Project%2099"))
        timed("P2 project with 500 pieces of evidence", 20, lambda n: self.assertEqual(sum(e["counts"] for e in self.get(big)["evidence"]), 500))
        timed("P3 one entry beside 10,000", 20, lambda n: self.entry(lot, 900_000 + n, 900_000 + n))
        files = []
        timed("P4 frozen file, made", 5, lambda n: files.append(self.call("writer", "POST", f"/projects/{big}/files", {"title": f"File {n}"})["id"]))
        timed("P4 frozen file, exported", 5, lambda n: self.call("writer", "GET", f"/records/{files[n]}/export", raw=True))
        # No limit was set for these before the work, so they are reported and not judged.
        waiting = [self.link(big, "ACTIVITY", f"act-{n:04d}", accept=False)["id"] for n in range(40)]
        def review(i):
            at = time.perf_counter()
            self.accept(waiting[i])
            return (time.perf_counter() - at) * 1000
        at = time.perf_counter()
        with ThreadPoolExecutor(10) as pool:
            took = sorted(pool.map(review, range(40)))
        also = {"40 reviews of one project, ten at a time": {"all_ms": round((time.perf_counter() - at) * 1000), "middle_ms": round(took[20]), "p95_ms": round(took[37])},
                "memory of the process with service and test, highest": f"{resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 ** 2 if sys.platform == 'darwin' else 1024):.0f} MB"}
        if t.TEST_DB:
            with self.Session() as db:
                also["size in the database, with indexes"] = {name: f"{size / 1024 ** 2:.1f} MB, {round(size / rows)} bytes a row" for name in ("esg_carbon_project", "esg_carbon_record", "esg_carbon_event", "esg_carbon_entry")
                                                              if (rows := db.execute(text(f"SELECT count(*) FROM {name}")).scalar()) and (size := db.execute(text(f"SELECT pg_total_relation_size('{name}')")).scalar())}
        for name, value in also.items():
            print(name, value)
        type(self).also = also
        for name, r in out.items():
            print(f"{'ok  ' if r['p95_ms'] < r['limit_ms'] else 'OVER'} {name}: middle {r['middle_ms']} ms, 95 % below {r['p95_ms']} ms, limit {r['limit_ms']} ms")
        type(self).out = out


def cs_json(v):
    from esg_rag.ledger import _jsonable
    return _jsonable(v)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    a = ap.parse_args()
    import unittest
    good = unittest.TextTestRunner(verbosity=0).run(Speed()).wasSuccessful()
    if a.json and good:
        Path(a.json).write_text(json.dumps({"database": "PostgreSQL" if t.TEST_DB else "SQLite", "results": Speed.out, "also": Speed.also}, indent=1) + "\n")
    sys.exit(not good)

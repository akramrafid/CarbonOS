"""One reporting period with many approved records: time to calculate, read, check coverage and lock.
Usage: ESG_TEST_DATABASE_URL=postgresql://... python large_period.py <repository> <records>
Run it on two checkouts to compare. Use a disposable database: the test harness empties it."""
import datetime as dt, statistics, sys, time, uuid
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]) / "tests"))
from test_esg_ledger import LedgerTestCase
from esg_rag import accounting
from esg_rag.ledger_models import ActivityRecord
N = int(sys.argv[2])

class Large(LedgerTestCase):
    def runTest(self):
        one = self.approved(meter_ref="M")
        s = self.Session(); row = s.get(ActivityRecord, one["id"])
        base = {c.name: getattr(row, c.name) for c in ActivityRecord.__table__.columns}
        rows = []
        for i in range(N - 1):
            m = i % 12 + 1; first = dt.date(2025, m, 1); last = (first + dt.timedelta(32)).replace(day=1) - dt.timedelta(1)
            rows.append({**base, "id": str(uuid.uuid4()), "meter_ref": f"M{i // 12}", "activity_start": first, "activity_end": last, "source_ref": f"S{i}"})
        s.execute(ActivityRecord.__table__.insert(), rows); s.commit(); s.close()
        def timed(name, call, n):
            t = []
            for _ in range(n):
                a = time.perf_counter(); out = call(); t.append((time.perf_counter() - a) * 1000)
            print(f"  {name:12} median {statistics.median(t):7.0f} ms  max {max(t):7.0f} ms  (n={n})", flush=True); return out
        print(accounting.METHODOLOGY_VERSION, N, "records")
        run = timed("calculate", lambda: self.post("contrib-a", f"/periods/{self.period}/calculate"), 3)
        assert len(self.call("GET", "viewer-a", f"/calculations/{run['id']}").json()["lines"]) >= N
        timed("read run", lambda: self.call("GET", "viewer-a", f"/calculations/{run['id']}", status=200), 3)
        timed("coverage", lambda: self.call("GET", "viewer-a", f"/periods/{self.period}/coverage", status=200), 5)
        timed("lock", lambda: self.post("user-a", f"/periods/{self.period}/lock", {"calculation_run_id": run["id"]}), 1)
Large().debug()

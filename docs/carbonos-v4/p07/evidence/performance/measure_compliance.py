"""Measures the Compliance Command Center: one web service as a separate process on an empty database, with the fictional company.

    .venv/bin/python docs/carbonos-v4/p07/evidence/performance/measure_compliance.py <database url> > result.json
"""
import json
import os
import platform
import signal
import statistics
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

warnings.simplefilter("ignore")
ROOT = Path(__file__).resolve().parents[5]
BASE = "http://127.0.0.1:8191"
C, N = "/api/esg/compliance", "/api/esg/suppliers"
data = tempfile.mkdtemp(prefix="p07-perf-")
env = {**os.environ, "DATABASE_URL": sys.argv[1], "ESG_AUTH_JWT_SECRET": "measure-only-secret-0123456789-0123456789", "ESG_ACCESS_MODE": "isolated_demo",
       "ESG_UPLOADS_DIR": data + "/up", "CHROMA_PERSIST_DIR": data + "/ix", "GEMINI_API_KEY": "", "HF_HUB_OFFLINE": "1", "ESG_RATE_CALCULATE_PER_MIN": "100000",
       "ESG_RATE_PLAN_PER_MIN": "100000", "ESG_RATE_SUPPLIER_PER_MIN": "100000", "ESG_DEMO_PREPARE_NEXT": "false"}


def call(path, token=None, body=None, method=None):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body is not None else None, method=method,
                                 headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
    t = time.perf_counter()
    with urllib.request.urlopen(req, timeout=90) as r:
        content = r.read()
    try:
        return json.loads(content), (time.perf_counter() - t) * 1000, len(content)
    except ValueError:
        return content, (time.perf_counter() - t) * 1000, len(content)


def spread(values):
    v = sorted(values)
    return {"n": len(v), "median_ms": round(statistics.median(v), 1), "p95_ms": round(v[min(len(v) - 1, int(len(v) * 0.95))], 1), "max_ms": round(v[-1], 1)}


def memory(pid):
    rows = [r.split() for r in subprocess.run(["ps", "-Ao", "pid=,ppid=,rss="], capture_output=True, text=True).stdout.splitlines()]
    return {"service_mb": sum(int(r[2]) for r in rows if int(r[0]) == pid) // 1024, "its_worker_mb": sum(int(r[2]) for r in rows if int(r[1]) == pid) // 1024}


def engines():
    """The engines alone, without service and database, at the largest size the service accepts."""
    sys.path[:0] = [str(ROOT / "inference"), str(ROOT / "tests"), str(ROOT / "tests" / "validation")]
    import compliance_reference as ref
    from esg_rag import cbam, footprint, supplier_checks
    out = {}

    def timed(name, work, ok):
        times = []
        for _ in range(7):
            t = time.perf_counter()
            r = work()
            times.append((time.perf_counter() - t) * 1000)
        assert ok(r), (name, r if len(str(r)) < 500 else str(r)[:500])
        out[name] = spread(times)
    timed("cbam_one_process_one_good", lambda: cbam.calculate(ref.installation(ref.steel())), lambda r: r["status"] == "CALCULATED")
    big = ref.installation(*(ref.steel(tonnes=[(1000 + j, f"73{4 + i % 4:02d}{10 + i // 4:02d}{10 + j:02d}") for j in range(60)], name=f"P{i}") for i in range(30)))
    timed("cbam_30_processes_with_60_goods", lambda: cbam.calculate(big), lambda r: r["status"] == "CALCULATED" and len(r["goods"]) == 1800)
    stage = {"kind": "material", "quantity": 10.0, "unit": "kg", "factor": 2.0, "factor_source": "x", "uncertainty_pct": 5.0}
    timed("footprint_60_stages", lambda: footprint.calculate({"declared_unit": "1 kg", "output_quantity": 1000.0, "output_source": "x", "boundary": "cradle_to_gate",
                                                              "stages": [{**stage, "name": f"s{i}"} for i in range(60)]}), lambda r: r["status"] == "CALCULATED")
    line = {"item": "a", "amount": 10.0, "unit": "kg", "period_start": "2025-07-01", "period_end": "2025-07-31", "boundary": "cradle_to_gate", "emissions_kg": 60.0, "methodology": "m", "factor_source": "f",
            "uncertainty_pct": 10.0, "verification": "self_declared", "documents": ["d"]}
    ask = {"items": [{"code": "a", "label": "A", "unit": "kg", "required": True}], "boundary": "cradle_to_gate", "period_start": "2025-07-01", "period_end": "2026-06-30"}
    timed("checks_of_200_supplier_lines", lambda: supplier_checks.check(ask, [{**line, "product": f"p{i}"} for i in range(200)], {}, []), lambda r: len(r) > 0)
    return out


def statements():
    """Database statements per request, on the test database: SQLite, or the one named in ESG_TEST_DATABASE_URL."""
    from sqlalchemy import event
    from sqlalchemy.engine import Engine
    from test_esg_demo_fixture import API, TestDemoFixture as Fixture
    seen, out = [], {}

    @event.listens_for(Engine, "before_cursor_execute")
    def before(conn, cur, statement, params, ctx, many):
        ctx.began = time.perf_counter()

    @event.listens_for(Engine, "after_cursor_execute")
    def after(conn, cur, statement, params, ctx, many):
        seen.append((time.perf_counter() - ctx.began) * 1000)

    class Count(Fixture):
        def runTest(self):
            who = self.as_("owner")
            period = self.client.get(f"{API}/periods", headers=who).json()["items"][0]["id"]
            for name, path in (("overview", f"/compliance/overview?period_id={period}"), ("one_framework", f"/compliance/frameworks/gri-climate-2025?period_id={period}"), ("sources", "/compliance/sources"), ("scope3_quality", f"/compliance/scope3-quality?period_id={period}"),
                               ("history", "/compliance/history?limit=50"), ("network", "/suppliers"), ("requests", "/suppliers/requests")):
                seen.clear()
                res = self.client.get(API + path, headers=who)
                self.assertEqual(res.status_code, 200, res.text)
                out[name] = {"statements": len(seen), "all_together_ms": round(sum(seen), 1), "slowest_ms": round(max(seen), 1)}
    result = unittest.TextTestRunner(verbosity=0, stream=open(os.devnull, "w")).run(Count())
    assert result.wasSuccessful(), result.errors + result.failures
    return out


if __name__ == "__main__":
    out = {"machine": f"{platform.machine()}, {os.cpu_count()} CPUs", "load_at_start": os.getloadavg()[0], "database": sys.argv[1].split(":")[0],
           "commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(), "engines": engines()}
    t = time.perf_counter()
    web = subprocess.Popen([sys.executable, "-W", "ignore", "-m", "uvicorn", "esg_app:app", "--host", "127.0.0.1", "--port", "8191"], cwd=ROOT / "inference", env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        while True:
            try:
                urllib.request.urlopen(BASE + "/openapi.json", timeout=2)
                break
            except OSError:
                if web.poll() is not None or time.perf_counter() - t > 60:
                    raise SystemExit("the web service did not start; does the database exist?")
                time.sleep(0.05)
        demo, _, _ = call("/api/esg/demo/session", body={})
        who = {k: v["token"] for k, v in demo["personas"].items()}
        me = who["contributor"]
        period = call("/api/esg/periods", me)[0]["items"][0]["id"]
        q = f"?period_id={period}"
        overview = lambda: call(f"{C}/overview{q}", me)
        out["first_overview_ms"] = round(overview()[1], 1)
        out["memory_before"] = memory(web.pid)
        reads = {"overview": f"{C}/overview{q}", "one_framework": f"{C}/frameworks/gri-climate-2025{q}", "sources": f"{C}/sources", "network": N, "requests": f"{N}/requests", "scope3_quality": f"{C}/scope3-quality{q}"}
        for name, path in reads.items():
            answers = [call(path, me) for _ in range(20)]
            out[name] = {**spread([a[1] for a in answers]), "kb": round(answers[0][2] / 1024, 1)}
        examples = call(f"{C}/demo-examples", me)[0]
        out["cbam_calculate"] = spread([call(f"{C}/cbam/calculate", me, examples["cbam"]["inputs"])[1] for _ in range(20)])
        site = next(f["id"] for f in call("/api/esg/facilities", me)[0]["items"] if f["name"] == examples["footprint"]["facility"])
        product = {**examples["footprint"]["inputs"], "facility_id": site, "period_id": period}
        out["footprint_calculate"] = spread([call(f"{C}/footprints/calculate", me, product)[1] for _ in range(20)])
        made = [call(f"{C}/packages", me, {"framework": "gri-climate-2025", "period_id": period, "title": f"p{i}", "base_version": i or None}) for i in range(5)]
        out["save_package"] = spread([m[1] for m in made])
        for form in ("json", "csv"):
            answers = [call(f"{C}/records/{made[0][0]['id']}/export?format={form}", me) for _ in range(10)]
            out[f"export_{form}"] = {**spread([a[1] for a in answers]), "kb": round(answers[0][2] / 1024, 1)}

        # 40 requests to one supplier, and their answers sent eight at a time. Then the same answer sent eight times at once.
        link = call(N, me)[0]["suppliers"][0]["id"]
        ask = {"period_id": period, **{k: v for k, v in examples["request"].items()}}
        asked = [call(f"{N}/links/{link}/requests", me, {**ask, "title": f"r{i}"}) for i in range(41)]
        out["send_request"] = spread([a[1] for a in asked])
        lines = [{k: v for k, v in l.items() if k != "document"} for l in examples["answer"]["lines"]]
        send = lambda rid, key: call(f"{N}/requests/{rid}/submissions", who["supplier"], {"content": {"lines": lines}, "idempotency_key": key})
        t = time.perf_counter()
        with ThreadPoolExecutor(8) as pool:
            times = list(pool.map(lambda a: send(a[0]["id"], f"key-{a[0]['id']}"[:64])[1], asked[:40]))
        out["40_answers_8_at_once"] = {**spread(times), "per_second": round(40 / (time.perf_counter() - t))}
        with ThreadPoolExecutor(8) as pool:
            same = list(pool.map(lambda _: send(asked[40][0]["id"], "the-same-key-again")[0], range(8)))
        assert len({s["id"] for s in same}) == 1, same
        out["the_same_answer_8_times_at_once"] = {"versions": 1, "answers": len(same)}
        out["scope3_quality_with_41_answers"] = spread([call(reads["scope3_quality"], me)[1] for _ in range(10)])
        out["requests_with_41"] = spread([call(reads["requests"], me)[1] for _ in range(10)])
        for people in (4, 10, 20):
            t = time.perf_counter()
            with ThreadPoolExecutor(people) as pool:
                times = list(pool.map(lambda _: overview()[1], range(60)))
            out[f"overview_{people}_at_once"] = {**spread(times), "per_second": round(60 / (time.perf_counter() - t))}
        out["memory_after"] = memory(web.pid)
    finally:
        os.killpg(web.pid, signal.SIGTERM)
        web.wait(20)
    out["statements_per_request"] = statements()
    print(json.dumps(out, indent=1))

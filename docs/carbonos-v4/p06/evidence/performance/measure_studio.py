"""Measures the Decarbonization Studio: one web service as a separate process on an empty database, with the fictional company.

    .venv/bin/python docs/carbonos-v4/p06/evidence/performance/measure_studio.py <database url> > result.json
"""
import itertools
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
import urllib.request
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

warnings.simplefilter("ignore")
ROOT = Path(__file__).resolve().parents[5]
BASE = "http://127.0.0.1:8191"
D = "/api/esg/decarbonization"
data = tempfile.mkdtemp(prefix="p06-perf-")
env = {**os.environ, "DATABASE_URL": sys.argv[1], "ESG_AUTH_JWT_SECRET": "measure-only-secret-0123456789-0123456789", "ESG_ACCESS_MODE": "isolated_demo",
       "ESG_UPLOADS_DIR": data + "/up", "CHROMA_PERSIST_DIR": data + "/ix", "GEMINI_API_KEY": "", "HF_HUB_OFFLINE": "1", "ESG_RATE_CALCULATE_PER_MIN": "100000",
       "ESG_RATE_PLAN_PER_MIN": "100000", "ESG_DEMO_PREPARE_NEXT": "false"}


def call(path, token=None, body=None):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body is not None else None,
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


def engine():
    """The engine alone, without service and database, on random plans of a growing size."""
    t = time.perf_counter()
    sys.path[:0] = [str(ROOT / "inference"), str(ROOT / "tests")]
    from esg_rag import decarb_plan as dp
    out = {"import_ms": round((time.perf_counter() - t) * 1000)}
    import decarb_cases as dc
    kinds = ["led_lighting", "efficient_motors", "variable_speed_drives", "compressed_air_leaks", "hvac_optimization", "metering", "energy_management", "boiler_tuning", "steam_insulation",
             "steam_traps", "condensate_recovery", "wastewater_heat_recovery", "solar_thermal", "heat_pump", "rooftop_pv"]
    for sites, each in ((1, 6), (1, 12), (1, 14), (2, 12), (3, 10), (3, 14), (4, 15)):
        names = [f"s{i + 1}" for i in range(sites)]
        measures = [dc.measure(k, f"{k}-{n}", n, capex=100_000.0 * (i + 1) + 1000 * j) for j, n in enumerate(names) for i, k in enumerate(kinds[:each])]
        base, plan = dc.base(*(dc.site(n, 1_200_000 + 90_000 * j) for j, n in enumerate(names))), dc.plan(measures, names, budget=2_500_000.0 * sites, years=10)
        times, seen = [], None
        for _ in range(3 if sites * each > 24 else 5):
            t = time.perf_counter()
            r = dp.run(base, plan)
            times.append((time.perf_counter() - t) * 1000)
        out[f"{sites} facilities with {each} measures"] = {"status": r["status"], "reasons": [x["code"] for x in r["reasons"]], "median_ms": round(statistics.median(times), 1),
                                                         "combinations": (r["solver"] or {}).get("combinations"), "budget_steps": len(r["frontier"])}
    return out


def statements():
    """Database statements per request."""
    from sqlalchemy import event
    from sqlalchemy.engine import Engine
    from test_esg_demo_fixture import API, TestDemoFixture as Fixture
    seen, out = [], {}

    @event.listens_for(Engine, "before_cursor_execute")
    def before(conn, cur, statement, params, ctx, many):
        ctx.began = time.perf_counter()

    @event.listens_for(Engine, "after_cursor_execute")
    def after(conn, cur, statement, params, ctx, many):
        seen.append(time.perf_counter() - ctx.began)

    class Count(Fixture):
        def runTest(self):
            who, base = self.as_("owner"), f"{API}/decarbonization"
            plan = self.client.get(base + "/context", headers=who).json()["inputs"]
            sid = self.client.post(base + "/scenarios", headers=who, json={"name": "x", "plan": plan}).json()["id"]
            for name, method, path, body in (("context", "GET", "/context", None), ("calculate", "POST", "/calculate", plan), ("sensitivity", "POST", "/sensitivity", plan), ("save", "POST", "/scenarios", {"name": "y", "plan": plan}),
                                             ("list", "GET", "/scenarios", None), ("open", "GET", f"/scenarios/{sid}", None), ("export", "GET", f"/scenarios/{sid}/export", None)):
                seen.clear()
                res = self.client.request(method, base + path, headers=who, json=body)
                self.assertIn(res.status_code, (200, 201), res.text)
                out[name] = {"statements": len(seen), "in_the_database_ms": round(sum(seen) * 1000, 1)}
    result = unittest.TextTestRunner(verbosity=0, stream=open(os.devnull, "w")).run(Count())
    assert result.wasSuccessful(), result.errors + result.failures
    return out


if __name__ == "__main__":
    out = {"machine": f"{platform.machine()}, {os.cpu_count()} CPUs", "load_at_start": os.getloadavg()[0], "database": sys.argv[1].split(":")[0],
           "commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(), "engine": engine()}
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
        out["web_service_ready_s"] = round(time.perf_counter() - t, 2)
        demo, _, _ = call("/api/esg/demo/session", body={})
        me = demo["personas"]["owner"]["token"]
        plan = call(D + "/context", me)[0]["inputs"]
        budget = lambda b: {**plan, "limits": {**plan["limits"], "budget": b}}
        changed = lambda i: {**plan, "economy": {**plan["economy"], "discount_pct": {**plan["economy"]["discount_pct"], "value": 5 + i / 100}}}
        number = itertools.count()
        new = lambda: budget(5e7 + 1e4 * next(number))  # a plan nobody asked about: an answer that is already known would measure nothing
        period = plan["period_id"]
        ledger = lambda _=0: call(f"/api/esg/periods/{period}/calculations/latest", me)[1]
        ledger()
        out["memory_before"] = memory(web.pid)
        out["context"] = spread([call(D + "/context", me)[1] for _ in range(20)])
        first = call(D + "/calculate", me, plan)
        out["first_calculation_ms"], out["answer_kb"] = round(first[1], 1), round(first[2] / 1024, 1)
        out["another_budget"] = spread([call(D + "/calculate", me, budget(1e6 * (i % 150 + 1)))[1] for i in range(60)])
        out["another_assumption"] = spread([call(D + "/calculate", me, changed(i))[1] for i in range(30)])
        fresh = call(D + "/calculate", me, changed(3))[0]
        assert fresh["portfolio"]["npv"] != first[0]["portfolio"]["npv"], "a changed assumption met an old figure"
        out["first_what_if_after_the_page_was_opened_ms"] = round(call(D + "/sensitivity", me, plan)[1], 1)
        out["what_if"] = spread([call(D + "/sensitivity", me, new())[1] for _ in range(15)])
        out["what_if_known"] = spread([call(D + "/sensitivity", me, plan)[1] for _ in range(15)])
        out["ledger_alone"] = spread([ledger() for _ in range(60)])
        for people in (4, 10, 20):
            t = time.perf_counter()
            with ThreadPoolExecutor(people) as pool:
                times = list(pool.map(lambda i: call(D + "/calculate", me, budget(1e6 * (i % 150 + 1)))[1], range(120)))
            out[f"another_budget_{people}_at_once"] = {**spread(times), "per_second": round(120 / (time.perf_counter() - t))}
        with ThreadPoolExecutor(4) as pool:  # does the accounting page wait while four people keep moving the budget?
            load = [pool.submit(lambda i=i: call(D + "/calculate", me, budget(1e6 * (i % 150 + 1)))) for i in range(100)]
            time.sleep(0.2)
            out["ledger_during_4_budget_sliders"] = spread([ledger() for _ in range(30)])
            out["sliders_still_moving_at_the_end"] = not all(f.done() for f in load)
        with ThreadPoolExecutor(4) as pool:  # does the accounting page wait while four people keep asking what if?
            load = [pool.submit(lambda: call(D + "/sensitivity", me, new())[1]) for _ in range(24)]
            time.sleep(0.2)
            out["ledger_during_what_if"] = spread([ledger() for _ in range(60)])
            out["what_if_4_at_once"] = spread([f.result() for f in load])
        made = [call(D + "/scenarios", me, {"name": f"n{i}", "plan": plan}) for i in range(5)]
        out["save_after_the_page_asked_what_if"] = spread([m[1] for m in made])
        out["save_without_known_cases"] = spread([call(D + "/scenarios", me, {"name": f"m{i}", "plan": new()})[1] for i in range(5)])
        sid = made[0][0]["id"]
        for name, path in (("open", f"/scenarios/{sid}"), ("list", "/scenarios?limit=50"), ("verify", f"/scenarios/{sid}/verify"), ("export_json", f"/scenarios/{sid}/export?format=json"), ("export_csv", f"/scenarios/{sid}/export?format=csv")):
            answers = [call(D + path, me) for _ in range(10)]
            out[name] = {**spread([a[1] for a in answers]), "kb": round(answers[0][2] / 1024, 1)}
        out["memory_after"] = memory(web.pid)
    finally:
        os.killpg(web.pid, signal.SIGTERM)
        web.wait(20)
    out["database"] = {"kind": out["database"], "requests": statements()}
    print(json.dumps(out, indent=1))

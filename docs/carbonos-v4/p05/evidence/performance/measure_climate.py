"""Measures Climate Intelligence: one web service as a separate process on an empty database, with the fictional company.

    .venv/bin/python docs/carbonos-v4/p05/evidence/performance/measure_climate.py <database url> > result.json

There is no training and no model file: a forecast is worked out from the approved records at each request.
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
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
BASE = "http://127.0.0.1:8190"
data = tempfile.mkdtemp(prefix="p05-perf-")
env = {**os.environ, "DATABASE_URL": sys.argv[1], "ESG_AUTH_JWT_SECRET": "measure-only-secret-0123456789-0123456789", "ESG_ACCESS_MODE": "isolated_demo",
       "ESG_UPLOADS_DIR": data + "/up", "CHROMA_PERSIST_DIR": data + "/ix", "GEMINI_API_KEY": "", "HF_HUB_OFFLINE": "1", "ESG_RATE_CALCULATE_PER_MIN": "100000",
       "ESG_DEMO_PREPARE_NEXT": "false"}


def call(path, token=None, body=None):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
    t = time.perf_counter()
    with urllib.request.urlopen(req, timeout=60) as r:
        content = r.read()
    return json.loads(content), (time.perf_counter() - t) * 1000, len(content)


def spread(values):
    v = sorted(values)
    return {"n": len(v), "median_ms": round(statistics.median(v), 1), "p95_ms": round(v[min(len(v) - 1, int(len(v) * 0.95))], 1), "max_ms": round(v[-1], 1)}


def process(pid):
    rss, cpu = subprocess.run(["ps", "-o", "rss=,time=", "-p", str(pid)], capture_output=True, text=True).stdout.split()
    seconds = 0.0
    for part in cpu.split(":"):
        seconds = seconds * 60 + float(part)
    return int(rss) / 1024, seconds


def engine():
    """The engine alone, without service and database."""
    t = time.perf_counter()
    sys.path.insert(0, str(ROOT / "inference"))
    from esg_rag import climate_anomalies as ca, climate_forecast as cf
    import numpy as np
    out = {"import_ms": round((time.perf_counter() - t) * 1000)}
    rng = np.random.default_rng(0)
    for months in (24, 36, 48, 120):
        y = 1000 * (1 + 0.1 * np.sin(np.arange(months) * np.pi / 6)) * (1 + rng.normal(0, 0.03, months))
        h = 12 if months >= 36 else 6
        for name, work in ((f"forecast_{months}_months", lambda: cf.forecast(y, h, "fading_growth_1_0.7")), (f"rules_{months}_months", lambda: ca.check(list(y)))):
            times = []
            for _ in range(30):
                t = time.perf_counter()
                work()
                times.append((time.perf_counter() - t) * 1000)
            out[name + "_median_ms"] = round(statistics.median(times), 2)
    out["files_kb"] = {f.name: round(f.stat().st_size / 1024, 1) for f in sorted((ROOT / "inference/esg_rag").glob("climate_*"))}
    return out


def statements():
    """Database statements per request."""
    from sqlalchemy import event
    from sqlalchemy.engine import Engine
    sys.path.insert(0, str(ROOT / "tests"))
    from test_esg_demo_fixture import API, TestDemoFixture as Fixture
    seen, out = [], {}
    event.listen(Engine, "before_cursor_execute", lambda conn, cur, statement, *a: seen.append(statement))

    class Count(Fixture):
        def runTest(self):
            plant = self.seed["facilities"]["spinning"]
            for name, method, path, who in (("forecast, one plant", "GET", f"forecast?target=scope2_location&horizon=6&facility_id={plant}", "auditor"),
                                            ("forecast, whole organization", "GET", "forecast?target=scope2_location&horizon=6", "auditor"),
                                            ("check of the records", "POST", "alerts/check", "contributor"), ("list of flags", "GET", "alerts", "auditor"),
                                            ("review", "GET", "review", "auditor")):
                seen.clear()
                res = self.client.request(method, f"{API}/climate/{path}", headers=self.as_(who))
                self.assertEqual(res.status_code, 200, res.text)
                out[name] = len(seen)
    result = unittest.TextTestRunner(verbosity=0, stream=open(os.devnull, "w")).run(Count())
    assert result.wasSuccessful(), result
    return out


out = {"machine": f"{platform.machine()}, {os.cpu_count()} CPUs", "database": sys.argv[1].split(":")[0],
       "commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(), "engine": engine()}
t = time.perf_counter()
web = subprocess.Popen([sys.executable, "-W", "ignore", "-m", "uvicorn", "esg_app:app", "--host", "127.0.0.1", "--port", "8190"], cwd=ROOT / "inference", env=env,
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
    who = {k: v["token"] for k, v in demo["personas"].items()}
    periods = call("/api/esg/periods?limit=200", who["auditor"])[0]["items"]
    plant = demo["seed_summary"]["facilities"]["spinning"]
    ledger = lambda _=0: call(f"/api/esg/periods/{periods[0]['id']}/calculations/latest", who["auditor"])[1]
    forecast = lambda _=0: call(f"/api/esg/climate/forecast?target=scope2_location&horizon=6&facility_id={plant}", who["auditor"])[1]
    ledger()
    out["memory_before_mb"], cpu = process(web.pid)
    out["memory_before_mb"] = round(out["memory_before_mb"])
    out["first_forecast_ms"] = round(forecast(), 1)
    answer = call(f"/api/esg/climate/forecast?target=scope2_location&horizon=6&facility_id={plant}", who["auditor"])
    assert answer[0]["status"] == "FORECAST"
    out["forecast_answer_kb"] = round(answer[2] / 1024, 1)
    out["forecast_one_person"] = spread([forecast() for _ in range(100)])
    out["ledger_alone"] = spread([ledger() for _ in range(100)])
    for people in (4, 10, 20):
        t = time.perf_counter()
        with ThreadPoolExecutor(people) as pool:
            times = list(pool.map(forecast, range(200)))
        out[f"forecast_{people}_at_once"] = {**spread(times), "per_second": round(200 / (time.perf_counter() - t))}
    with ThreadPoolExecutor(4) as pool:  # does the accounting page wait while four people ask for forecasts without a pause?
        load = [pool.submit(forecast) for _ in range(300)]
        out["ledger_during_forecasts"] = spread([ledger() for _ in range(40)])
        [f.result() for f in load]
    out["check_ms"] = [round(call("/api/esg/climate/alerts/check", who["contributor"], {})[1], 1) for _ in range(5)]
    out["save_ms"] = round(call("/api/esg/climate/forecasts", who["contributor"], {"target": "scope2_location", "horizon": 6, "facility_id": plant})[1], 1)
    out["flags"] = spread([call("/api/esg/climate/alerts?limit=200", who["auditor"])[1] for _ in range(40)])
    out["review"] = spread([call("/api/esg/climate/review", who["auditor"])[1] for _ in range(40)])
    memory, cpu_after = process(web.pid)
    out["memory_after_mb"], out["cpu_seconds_of_the_service"] = round(memory), round(cpu_after - cpu, 1)
finally:
    os.killpg(web.pid, signal.SIGTERM)
    web.wait(20)
out["database_statements"] = statements()
print(json.dumps(out, indent=1))

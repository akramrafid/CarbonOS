"""Measures the Observatory: one web service as a separate process on an empty database, with the stored genuine images and no network.

    .venv/bin/python docs/carbonos-v4/p08/evidence/performance/measure_observatory.py <database url> > result.json      (about a minute)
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
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
BASE, GEO = "http://127.0.0.1:8192", "/api/esg/geo"
data = tempfile.mkdtemp(prefix="p08-perf-")
env = {**os.environ, "DATABASE_URL": sys.argv[1], "ESG_AUTH_JWT_SECRET": "measure-only-secret-0123456789-0123456789", "ESG_ACCESS_MODE": "isolated_demo",
       "ESG_UPLOADS_DIR": data + "/up", "CHROMA_PERSIST_DIR": data + "/ix", "GEMINI_API_KEY": "", "HF_HUB_OFFLINE": "1", "ESG_GEO_LIVE": "false", "ESG_DEMO_PREPARE_NEXT": "false",
       "ESG_DEMO_SESSION_RATE_LIMIT": "1000", **{f"ESG_RATE_{b}_PER_MIN": "100000" for b in ("GEO", "MAP", "UPLOAD")}}


def call(path, token=None, body=None):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
    t = time.perf_counter()
    with urllib.request.urlopen(req, timeout=90) as r:
        content = r.read()
    ms = (time.perf_counter() - t) * 1000
    return (json.loads(content) if content[:1] in b"{[" else content), ms, len(content)


def spread(values):
    v = sorted(values)
    return {"n": len(v), "median_ms": round(statistics.median(v), 1), "p95_ms": round(v[min(len(v) - 1, int(len(v) * 0.95))], 1), "max_ms": round(v[-1], 1)}


def memory(pid):
    return int(subprocess.run(["ps", "-o", "rss=", "-p", str(pid)], capture_output=True, text=True).stdout) // 1024


def largest_site():
    """The arithmetic alone on a window of 14 by 14 km, the largest the service accepts. The pixels are the stored scene laid side by side."""
    sys.path.insert(0, str(ROOT / "inference"))
    import numpy as np
    from esg_rag import geo_layers as gl, geo_raster as gr
    folder, out = ROOT / "inference/esg_rag/geo_demo", {}

    def wide(name):
        s = gr.unpack((folder / f"{name}.npz").read_bytes())
        size = {k: 1400 if b.shape == s.shape else 700 for k, b in s.bands.items()}
        bands = {k: np.tile(b, (size[k] // b.shape[0] + 1, size[k] // b.shape[1] + 1))[:size[k], :size[k]] for k, b in s.bands.items()}
        big = gr.Scene({**s.meta, "grid": {**s.meta["grid"], "w": 1400, "h": 1400}}, bands)
        big.meta["sha256"] = gr.digest(big)
        return big
    a, b = wide("S2B_45QYE_20180221_1_L2A"), wide("S2A_45QYE_20260209_1_L2A")
    packed = gr.pack(a)

    def compare():
        m = [gr.quality(s) for s in (a, b)]
        return gr.change(gr.index(a, "ndvi", m[0]), gr.index(b, "ndvi", m[1]), *(gr.upscale(gr.water(s, k), 2) for s, k in zip((a, b), m)))
    for name, work in (("open_stored_file", lambda: gr.unpack(packed)), ("true_colour_picture", lambda: gl.encode(gl.picture(a, "true_colour"), True)), ("ndvi_picture", lambda: gl.encode(gl.picture(a, "ndvi"))), ("change", compare)):
        times = []
        for _ in range(5):
            t = time.perf_counter()
            work()
            times.append((time.perf_counter() - t) * 1000)
        out[name] = spread(times)
    return {**out, "stored_mb": round(len(packed) / 1e6, 1), "in_memory_mb": round(sum(b.nbytes for b in a.bands.values()) / 1e6, 1), "pixels": 1400 * 1400}


if __name__ == "__main__":
    out = {"machine": f"{platform.machine()}, {os.cpu_count()} CPUs", "load_at_start": round(os.getloadavg()[0], 1), "database": sys.argv[1].split(":")[0],
           "commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(), "largest_site": largest_site()}
    web = subprocess.Popen([sys.executable, "-W", "ignore", "-m", "uvicorn", "esg_app:app", "--host", "127.0.0.1", "--port", "8192"], cwd=ROOT / "inference", env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        t = time.perf_counter()
        while True:
            try:
                urllib.request.urlopen(BASE + "/openapi.json", timeout=2)
                break
            except OSError:
                if web.poll() is not None or time.perf_counter() - t > 60:
                    raise SystemExit("the web service did not start; does the database exist?")
                time.sleep(0.05)
        opened = [call("/api/esg/demo/session", body={}) for _ in range(4)]
        out["open_a_demonstration_workspace"] = {"first_ms": round(opened[0][1]), "next": spread([o[1] for o in opened[1:]])}
        who = {k: v["token"] for k, v in opened[0][0]["personas"].items()}
        me = who["contributor"]
        out["memory_before_mb"] = memory(web.pid)
        overview = call(f"{GEO}/overview", me)[0]
        site = f"{GEO}/sites/{overview['sites'][0]['site_id']}"
        found = call(f"{site}/scenes", me)[0]
        scenes = [s for s in (found["items"] if isinstance(found, dict) else found) if s["source"] == "sentinel-2"]
        by_day = {s["observed_on"]: s["id"] for s in scenes}
        first, last, middle = by_day["2018-02-21"], by_day["2026-02-09"], by_day["2024-02-10"]
        layer = lambda scene, name: call(f"{site}/layer?scene_id={scene}&name={name}", me)
        out["first_picture_of_each_scene"] = spread([layer(s, "true_colour")[1] for s in by_day.values()])
        for name in ("true_colour", "false_colour", "ndvi", "mndwi", "quality"):
            answers = [layer(last, name) for _ in range(15)]
            out[f"layer_{name}"] = {**spread([a[1] for a in answers]), "kb": round(answers[0][2] / 1024)}
        two = f"before_id={first}&after_id={last}"
        for name, path, n in (("overview", f"{GEO}/overview", 15), ("scenes", f"{site}/scenes", 15), ("series", f"{site}/series", 6), ("point", f"{site}/point?lon=89.80&lat=21.86", 15), ("change", f"{site}/change?{two}", 10),
                              ("change_confirmed", f"{site}/change?{two}&confirm_id={middle}", 10), ("change_layer", f"{site}/change-layer?{two}", 10), ("assessment", f"{site}/assessment", 15), ("gate", f"{site}/gate", 15)):
            answers = [call(path, me) for _ in range(n)]
            out[name] = {**spread([a[1] for a in answers]), "kb": round(answers[0][2] / 1024, 1)}
        visit = lambda key: call(f"{site}/field", me, {"client_key": key, "record": {"type": "VISIT", "observed_on": "2026-02-10", "surveyor": "Team 1"}})
        saved = [visit(f"measure-{i:04d}") for i in range(20)]
        out["save_a_field_record"] = spread([s[1] for s in saved])
        out["ask_for_a_review"] = spread([call(f"{GEO}/records/{s[0]['id']}/review", me, {"decision": "REVIEW_REQUESTED", "comment": "Please read"})[1] for s in saved])
        report = [call(f"{site}/reports", me, {}) for _ in range(3)]
        out["make_a_summary"] = spread([r[1] for r in report])
        out["work_a_summary_out_again"] = spread([call(f"{GEO}/records/{report[-1][0]['id']}/check", me)[1] for _ in range(3)])
        with ThreadPoolExecutor(8) as pool:
            same = list(pool.map(lambda _: visit("the-same-draft")[0]["id"], range(8)))
        assert len(set(same)) == 1, same
        out["the_same_draft_8_times_at_once"] = {"records": 1, "answers": 8}
        for people in (4, 10, 20):
            t = time.perf_counter()
            with ThreadPoolExecutor(people) as pool:
                times = list(pool.map(lambda i: layer(list(by_day.values())[i % len(by_day)], ("true_colour", "ndvi")[i % 2])[1], range(100)))
            out[f"layers_{people}_at_once"] = {**spread(times), "per_second": round(100 / (time.perf_counter() - t))}
        out["memory_after_mb"] = memory(web.pid)
    finally:
        os.killpg(web.pid, signal.SIGTERM)
        web.wait(20)
    print(json.dumps(out, indent=1))

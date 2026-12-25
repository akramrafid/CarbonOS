"""
Delivery and load, against a real service process and a real PostgreSQL that this program stops and starts.

    python tests/validation/meter_reliability.py faults out.json --database URL --cluster DATA_DIR --pg-ctl PATH
        100,000 readings in messages that arrive twice, out of order and overlapping, while the service is killed (SIGKILL) and the database is
        stopped without warning. A message counts as delivered only when the gateway has read an answer; until then it is sent again.
    python tests/validation/meter_reliability.py load out.json --database URL [--seconds 600] [--rate 50]
        One reading in each message, `rate` messages a second from 50 gateways, on a fixed timetable: a slow answer does not slow the next message
        down, and waiting counts as part of the time. Meanwhile ordinary pages are read, before and during.
    python tests/validation/meter_reliability.py offline out.json --database URL
        A gateway that was cut off for 24 hours sends everything it kept: 200 points, one reading a minute.

The database is emptied first. Give it one that holds nothing.
"""
import argparse
import datetime as dt
import json
import os
import platform
import random
import signal
import statistics
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
import sqlalchemy as sa

ROOT, PORT, UTC = Path(__file__).resolve().parents[2], 8155, dt.timezone.utc
API = ENTRANCE = f"http://127.0.0.1:{PORT}/api/esg"
stamp = lambda: dt.datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


class Service:
    def __init__(self, url, port=PORT):
        self.port = port
        self.env = {**os.environ, "DATABASE_URL": url, "ESG_AUTH_JWT_SECRET": "reliability-only-secret-0123456789abcdef", "ESG_ACCESS_MODE": "isolated_demo", "ESG_DEMO_RUNTIME": "offline_local",
                    "ESG_RATE_READINGS_PER_MIN": "1000000", "ESG_RATE_READINGS_ORG_PER_MIN": "1000000", "ESG_RATE_MAP_PER_MIN": "1000000", "LOG_LEVEL": "WARNING"}
        self.start()

    def start(self):
        self.process = subprocess.Popen([sys.executable, "-W", "ignore", "-m", "uvicorn", "esg_app:app", "--host", "127.0.0.1", "--port", str(self.port), "--log-level", "error", "--timeout-keep-alive", "75"],
                                        cwd=ROOT / "inference", env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def ready(self):
        for _ in range(240):
            try:
                if requests.get(f"http://127.0.0.1:{self.port}/openapi.json", timeout=2).ok:
                    return
            except requests.RequestException:
                time.sleep(0.25)
        raise RuntimeError("the service does not answer")

    def kill(self):
        self.process.send_signal(signal.SIGKILL)
        self.process.wait()


def empty(url):
    engine = sa.create_engine(url)
    with engine.begin() as c:
        c.execute(sa.text("DROP SCHEMA public CASCADE"))
        c.execute(sa.text("CREATE SCHEMA public"))
    engine.dispose()


def workspace(gateways, points_each, every_s):
    """A demonstration workspace with simulated gateways: [(key, [codes])], the way people would set it up."""
    session = requests.post(f"{API}/demo/session", timeout=120).json()
    who = {p: {"Authorization": f"Bearer {v['token']}"} for p, v in session["personas"].items()}

    def go(person, path, body):
        r = requests.post(f"{API}/{path}", json=body, headers=who[person], timeout=60)
        assert r.ok, (path, r.text)
        return r.json()
    site = requests.get(f"{API}/facilities", headers=who["contributor"], timeout=60).json()["items"][0]["id"]
    out = []
    for g in range(gateways):
        common = {"facility_id": site, "origin": "SIMULATED"}
        gateway = go("contributor", "meters/devices", {**common, "role": "GATEWAY", "name": f"G{g}", "maker": "TEST", "model": "T", "serial": f"G{g}"})["id"]
        go("reviewer", f"meters/devices/{gateway}/state", {"state": "IN_SERVICE", "reason": "test"})
        codes = []
        for p in range(points_each):
            code = f"G{g}-P{p}"
            point = go("contributor", "meters/points", {**common, "code": code, "name": code, "kind": "voltage", "unit": "V"})["id"]
            setting = go("contributor", f"meters/points/{point}/settings", {"valid_from": "2020-01-01T00:00:00Z", "device_id": gateway, "reason": "test", "content": {"every_s": every_s}})["id"]
            go("reviewer", f"meters/settings/{setting}/decision", {"approve": True, "comment": "test"})
            codes.append(code)
        out.append((go("owner", f"meters/devices/{gateway}/keys", {})["key"], codes))
    return who, out


local = threading.local()


def send(key, batch, body, timeout=10):
    if not hasattr(local, "s"):
        local.s = requests.Session()
    return local.s.post(f"{ENTRANCE}/meters/readings", data=body, timeout=timeout, headers={"Authorization": f"Bearer {key}", "X-Batch": batch, "X-Sent-At": stamp(), "Content-Type": "application/json"})


def message(rows):
    return json.dumps({"readings": [{"point": c, "at": t.isoformat(), "value": v, "unit": "V"} for c, t, v in rows]}).encode()


def stored(url):
    engine = sa.create_engine(url)
    with engine.connect() as c:
        rows = c.execute(sa.text("SELECT p.code, r.at, r.value FROM esg_reading r JOIN esg_meter_point p ON p.id = r.point_id")).all()
        batches = c.execute(sa.text("SELECT count(*), sum(stored), sum(repeated), sum(refused) FROM esg_reading_batch")).one()
    engine.dispose()
    return rows, [int(x or 0) for x in batches]


def faults(args):
    r, (_, ((key, codes),)) = random.Random(9), workspace(1, 10, 240)
    begin = dt.datetime.now(UTC).replace(second=0, microsecond=0) - dt.timedelta(minutes=4 * 10_000)
    rows = [(c, begin + dt.timedelta(minutes=4 * i), f"{r.randrange(200000, 250000) / 1000:.3f}") for c in codes for i in range(10_000)]
    truth = {(c, t): v for c, t, v in rows}
    r.shuffle(rows)  # the order of the readings
    batches = [rows[i:i + 200] for i in range(0, len(rows), 200)]
    batches += [r.sample(rows, 200) for _ in range(100)]                                            # messages that overlap others
    jobs = [(f"b{n}", message(b)) for n, b in enumerate(batches)]
    jobs += r.sample(jobs, 150)                                                                      # whole messages a second time
    r.shuffle(jobs)
    count, lock, trouble = {"answers": 0, "attempts": 0, "no_answer": 0, "503": 0, "other": []}, threading.Lock(), []

    def deliver(job):
        batch, body = job
        lost = random.Random(batch).random() < 0.1  # the gateway does not hear one answer in ten and sends again
        for _ in range(600):
            with lock:
                count["attempts"] += 1
            try:
                a = send(key, batch, body)
            except requests.RequestException:
                with lock:
                    count["no_answer"] += 1
                time.sleep(0.2)
                continue
            if a.status_code == 200:
                if lost:
                    lost = False
                    continue
                with lock:
                    count["answers"] += 1
                return a.json()
            with lock:
                if a.status_code == 503:
                    count["503"] += 1
                else:
                    count["other"].append((a.status_code, a.text[:200]))
            time.sleep(0.2)
        raise RuntimeError(f"{batch} was never delivered")
    service, pg = args.service, [args.pg_ctl, "-D", args.cluster]

    def disturb():
        for step in ("service", "database", "service", "database", "service", "database", "service", "service"):
            target = count["answers"] + 60
            while count["answers"] < min(target, len(jobs) - 20):
                time.sleep(0.02)
            if step == "service":
                service.kill()
                time.sleep(0.5)
                service.start()
            else:
                subprocess.run([*pg, "-m", "immediate", "stop"], check=True, stdout=subprocess.DEVNULL)
                time.sleep(1.5)
                subprocess.run([*pg, "-o", f"-p {sa.engine.make_url(args.database).port}", "-l", os.devnull, "-w", "start"], check=True, stdout=subprocess.DEVNULL)
            trouble.append(step)
    t0, troublemaker = time.time(), threading.Thread(target=disturb)
    troublemaker.start()
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(deliver, jobs))
    troublemaker.join()
    service.ready()
    rows, (n, kept, repeated, refused) = stored(args.database)
    from collections import Counter
    seen = Counter((c, t) for c, t, _ in rows)
    return {"readings": len(truth), "messages": len(jobs), "different_messages": len(batches), "service_killed": trouble.count("service"), "database_stopped": trouble.count("database"),
            **count, "seconds": round(time.time() - t0, 1), "stored": len(rows), "lost": len(set(truth) - set(seen)), "twice": sum(v > 1 for v in seen.values()),
            "wrong_value": sum(truth.get((c, t)) != v for c, t, v in rows), "batches_recorded": n, "sum_of_stored_in_batches": kept, "repeated": repeated, "refused": refused,
            "passes": len(rows) == len(truth) == kept and not set(truth) ^ set(seen) and n == len(batches) and not refused and not count["other"] and len(trouble) == 8}


def numbers(ms):
    ms = sorted(ms)
    at = lambda q: round(ms[min(len(ms) - 1, int(q * len(ms)))], 1)
    return {"n": len(ms), "median_ms": round(statistics.median(ms), 1), "p95_ms": at(0.95), "p99_ms": at(0.99), "worst_ms": round(ms[-1], 1)}


def pages(who, stop, loaded):
    """Ordinary pages, one after another without a pause: {loaded or not: {page: [ms]}}. With pauses the processor falls asleep and
    the quiet time looks slower than it is."""
    out, s = {True: {}, False: {}}, requests.Session()
    period = s.get(f"{API}/periods", headers=who["contributor"]).json()["items"][0]["id"]
    while not stop.is_set():
        for path in ("facilities", "activities?limit=50", f"periods/{period}/coverage", "climate/alerts"):
            before, t = loaded.is_set(), time.perf_counter()
            r = s.get(f"{API}/{path}", headers=who["contributor"])
            assert r.ok, (path, r.status_code)
            if loaded.is_set() == before:  # not across a change
                out[before].setdefault(path.split("?")[0].replace(period, "{id}"), []).append(1000 * (time.perf_counter() - t))
    return out


def load(args):
    """Messages at a steady rate for the wanted time, cut into turns with quiet time between them, so that everything else that
    changes on the machine and in the tables meets both sides of the comparison."""
    who, gateways = workspace(50, 1, 1)
    turns = max(2, args.seconds // 30)
    each = args.rate * args.seconds // turns
    n, times, wrong = each * turns, [], []
    origin = dt.datetime.now(UTC).replace(microsecond=0) - dt.timedelta(seconds=n // len(gateways) + 60)
    stop, loaded, seen = threading.Event(), threading.Event(), {}

    def one(i, begin):
        due = begin + (i % each) / args.rate
        time.sleep(max(0, due - time.perf_counter()))
        key, (code,) = gateways[i % len(gateways)]
        try:
            a = send(key, f"m{i}", message([(code, origin + dt.timedelta(seconds=i // len(gateways)), "230.1")]))
            if a.status_code != 200 or a.json()["stored"] != 1:
                wrong.append((i, a.status_code, a.text[:200]))
        except requests.RequestException as e:
            wrong.append((i, type(e).__name__))
        times.append(1000 * (time.perf_counter() - due))
    reader = threading.Thread(target=lambda: seen.update(pages(who, stop, loaded)))
    reader.start()
    took = 0
    with ThreadPoolExecutor(64) as pool:
        for turn in range(turns):
            time.sleep(10)
            loaded.set()
            begin = time.perf_counter()
            list(pool.map(lambda i: one(i, begin), range(turn * each, (turn + 1) * each)))
            loaded.clear()
            took += time.perf_counter() - begin
        time.sleep(10)
    stop.set()
    reader.join()
    rows, _ = stored(args.database)
    result, quiet, during = numbers(times), seen[False], seen[True]
    beside = {k: {"quiet": numbers(quiet[k]), "during": numbers(during[k]), "median_slower_pct": round(100 * (statistics.median(during[k]) / statistics.median(quiet[k]) - 1), 1)} for k in quiet}
    whole = 100 * (sum(statistics.median(during[k]) for k in quiet) / sum(statistics.median(quiet[k]) for k in quiet) - 1)
    return {"messages": n, "rate_per_s": args.rate, "seconds_of_load": round(took, 1), "turns": turns, "entrance": result, "errors": wrong[:20], "error_count": len(wrong), "stored": len(rows), "pages": beside,
            "pages_slower_pct": round(whole, 1), "passes_entrance": result["p95_ms"] < 300 and result["p99_ms"] < 1000 and not wrong and len(rows) == n, "passes_pages": whole <= 10}


def offline(args):
    _, ((key, codes),) = workspace(1, 200, 60)
    start = dt.datetime.now(UTC).replace(second=0, microsecond=0) - dt.timedelta(days=1)
    rows = [(c, start + dt.timedelta(minutes=i), "230.1") for i in range(1440) for c in codes]
    t0 = time.time()
    for n in range(0, len(rows), 1000):  # one connection, one message after the other, as a small gateway does
        a = send(key, f"o{n}", message(rows[n:n + 1000]), 60)
        assert a.json()["stored"] == 1000, a.text
    took = time.time() - t0
    messages = len(rows) // 1000
    # In service the entrance takes 240 messages a minute from one key.
    return {"readings": len(rows), "messages": messages, "seconds": round(took, 1), "stored": len(stored(args.database)[0]), "least_minutes_with_the_rate_limit": round(messages / 240, 2),
            "passes": max(took / 60, messages / 240) < 30}


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("mode", choices=("faults", "load", "offline"))
    a.add_argument("out")
    a.add_argument("--database", required=True)
    a.add_argument("--cluster")
    a.add_argument("--pg-ctl")
    a.add_argument("--seconds", type=int, default=600)
    a.add_argument("--rate", type=int, default=50)
    a.add_argument("--own-process", action="store_true", help="the entrance runs in a second process of the same program, as a proxy would route it")
    args = a.parse_args()
    empty(args.database)
    args.service, second = Service(args.database), None
    try:
        args.service.ready()
        if args.own_process:
            second = Service(args.database, PORT + 1)
            second.ready()
            ENTRANCE = f"http://127.0.0.1:{PORT + 1}/api/esg"
        result = {"mode": args.mode, "at": stamp(), "entrance_in_own_process": args.own_process, "machine": f"{platform.machine()} {platform.system()} {platform.release()}, {os.cpu_count()} processors", **globals()[args.mode](args)}
    finally:
        args.service.kill()
        if second:
            second.kill()
    Path(args.out).write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))

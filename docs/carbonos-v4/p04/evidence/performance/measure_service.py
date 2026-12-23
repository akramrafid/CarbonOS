"""Measures the document service and the Copilot as separate processes, on fictional documents.

    .venv/bin/python docs/carbonos-v4/p04/evidence/performance/measure_service.py <database url> [workers] > result.json

It starts its own web service (port 8190) and reading service on an empty database and stops them again.
"""
import io
import json
import os
import platform
import signal
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[5]
BILLS = ROOT / "inference/esg_rag/demo_fixture/bills"
BASE = "http://127.0.0.1:8190"
WORKERS = int(sys.argv[2]) if len(sys.argv) > 2 else 1
data = tempfile.mkdtemp(prefix="p04-perf-")
env = {**os.environ, "DATABASE_URL": sys.argv[1], "ESG_AUTH_JWT_SECRET": "measure-only-secret-0123456789-0123456789", "ESG_ACCESS_MODE": "isolated_demo",
       "ESG_RETAIN_SOURCE_DOCUMENTS": "true", "ESG_UPLOADS_DIR": data + "/up", "CHROMA_PERSIST_DIR": data + "/ix", "GEMINI_API_KEY": "", "HF_HUB_OFFLINE": "1",
       "ESG_RATE_AI_PER_MIN": "100000", "ESG_RATE_UPLOAD_PER_MIN": "1000", "ESG_DEMO_PREPARE_NEXT": "false", "ESG_DEMO_SESSION_RATE_LIMIT": "100"}


def start(*args):
    return subprocess.Popen([sys.executable, "-W", "ignore", "-m", *args], cwd=ROOT / "inference", env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def tree_rss():
    """{pid: (parent, MB, command)} of everything that runs now."""
    out = subprocess.run(["ps", "-axo", "pid=,ppid=,rss=,comm="], capture_output=True, text=True).stdout
    rows = (l.split(None, 3) for l in out.splitlines())
    return {int(p): (int(q), int(r) / 1024, c) for p, q, r, c in rows}


def below(pid, table):
    kids = [p for p, (q, _, _) in table.items() if q == pid]
    return sum(table[k][1] + below(k, table) for k in kids)


class Memory(threading.Thread):
    def __init__(self, **pids):
        super().__init__(daemon=True)
        self.pids, self.peak, self.on = pids, {}, True

    def run(self):
        while self.on:
            t = tree_rss()
            for name, pid in self.pids.items():
                if pid in t:
                    for key, mb in ((name, t[pid][1]), (name + "_children", below(pid, t))):
                        self.peak[key] = max(self.peak.get(key, 0), mb)
            time.sleep(0.1)


def call(path, token=None, body=None, raw=None, content_type="application/json", method=None):
    req = urllib.request.Request(BASE + path, data=raw if raw is not None else (json.dumps(body).encode() if body is not None else None),
                                 method=method, headers={"Content-Type": content_type, **({"Authorization": "Bearer " + token} if token else {})})
    t = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            content = r.read()
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{path}: {e.code} {e.read()[:300]}")
    ms = (time.perf_counter() - t) * 1000
    return (json.loads(content) if content[:1] in b"[{" else content), ms


def spread(values):
    v = sorted(values)
    return {"n": len(v), "median_ms": round(statistics.median(v)), "p95_ms": round(v[min(len(v) - 1, int(len(v) * 0.95))]), "max_ms": round(v[-1])}


def upload(token, facility, name, content, mime):
    doc, _ = call("/api/esg/evidence-documents", token, {"document_type": "electricity_bill", "facility_id": facility})
    b = "x" * 24
    raw = f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\nContent-Type: {mime}\r\n\r\n'.encode() + content + f"\r\n--{b}--\r\n".encode()
    _, ms = call(f"/api/esg/evidence-documents/{doc['id']}/file", token, raw=raw, content_type=f"multipart/form-data; boundary={b}")
    return doc["id"], ms, time.perf_counter()


def wait_read(token, ids):  # {document: token} or one token for all
    tokens = token if isinstance(token, dict) else dict.fromkeys(ids, token)
    done = {}
    while len(done) < len(ids):
        for i in ids:
            if i not in done:
                d, _ = call(f"/api/esg/evidence-documents/{i}", tokens[i])
                if d["document"]["status"] not in ("UPLOADED", "PROCESSING"):
                    done[i] = (d["document"]["status"], time.perf_counter())
        time.sleep(0.1)
    return done


def variant(n):
    """The same fictional scan with other bytes: an identical file would be refused as a duplicate."""
    img = Image.open(BILLS / "electricity-dyeing-2026-06-bn-scan.jpg").convert("RGB")
    img.putpixel((n, 0), (n % 256, 0, 0))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=88)
    return out.getvalue()


out = {"machine": f"{platform.machine()}, {os.cpu_count()} CPUs", "database": sys.argv[1].split(":")[0], "reading_processes": WORKERS,
       "commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()}
web, readers = None, []
try:
    t = time.perf_counter()
    web = start("uvicorn", "esg_app:app", "--host", "127.0.0.1", "--port", "8190")
    while True:
        try:
            urllib.request.urlopen(BASE + "/openapi.json", timeout=2)
            break
        except OSError:
            if web.poll() is not None or time.perf_counter() - t > 60:
                raise SystemExit("the web service did not start; does the database exist?")
            time.sleep(0.05)
    out["web_service_ready_s"] = round(time.perf_counter() - t, 2)
    out["web_service_idle_mb"] = round(tree_rss()[web.pid][1])
    memory = Memory(web_service=web.pid)
    memory.start()
    demo, ms = call("/api/esg/demo/session", body={})
    out["demo_workspace_ms"] = round(ms)
    who = {k: v["token"] for k, v in demo["personas"].items()}
    facility, c = demo["seed_summary"]["live_bill"]["facility_id"], who["contributor"]

    # The Copilot: the first question builds the index; then one after another, then several people at once.
    questions = ["What CO2 emission factor does Table 2.2 give for Natural Gas?", "প্রাকৃতিক গ্যাসের ডিফল্ট নিট ক্যালোরিফিক মান কত?", "Why did Scope 2 emissions change this month?",
                 "এই মাসে Scope 2 emission কেন পরিবর্তন হয়েছে?", "What are waste oils in the 2006 IPCC fuel definitions?", "What free allocation does CBAM grant to spinning mills?"]
    ask = lambda q: call("/api/esg/copilot/ask", who["auditor"], {"query": q})[1]
    out["copilot_first_question_ms"] = round(ask(questions[0]))
    out["copilot_first_question_on_a_second_table_ms"] = round(ask("What is the net calorific value of Jet Kerosene?"))
    out["copilot_one_person"] = spread([ask(q) for _ in range(10) for q in questions])
    for people in (4, 10, 20):
        t = time.perf_counter()
        with ThreadPoolExecutor(people) as pool:
            times = list(pool.map(ask, questions * 20))
        out[f"copilot_{people}_at_once"] = {**spread(times), "per_second": round(len(times) / (time.perf_counter() - t), 1)}

    # Documents: a digital PDF and a photographed page, then a queue of scans.
    t = time.perf_counter()
    readers = [start("esg_rag.document_worker") for _ in range(WORKERS)]
    memory.pids.update({f"reading_service_{i + 1}": r.pid for i, r in enumerate(readers)})
    one, up_ms, sent = upload(c, facility, "scan-0.jpg", variant(0), "image/jpeg")
    at = wait_read(c, [one])[one]
    out["reading_service_start_to_first_result_s"] = round(at[1] - t, 2)
    pdf = next(p for p in sorted(BILLS.glob("*.pdf")) if "-bn" not in p.name)
    one, ms, sent = upload(c, facility, pdf.name, pdf.read_bytes() + b"\n%perf\n", "application/pdf")
    at = wait_read(c, [one])[one]
    out["digital_pdf"] = {"upload_ms": round(ms), "until_ready_for_review_s": round(at[1] - sent, 2), "status": at[0]}
    pages = [Image.open(io.BytesIO(variant(100 + i))) for i in range(20)]
    big = io.BytesIO()
    pages[0].save(big, "PDF", save_all=True, append_images=pages[1:], resolution=150)
    others = [call("/api/esg/demo/session", body={})[0] for _ in range(2)]  # a demonstration workspace takes five files
    tokens, ids = {}, []
    for i in range(1, 9):
        o = others[i % 2]
        ids.append(upload(o["personas"]["contributor"]["token"], o["seed_summary"]["live_bill"]["facility_id"], f"scan-{i}.jpg", variant(i), "image/jpeg"))
        tokens[ids[-1][0]] = o["personas"]["contributor"]["token"]
    begin = min(i[2] for i in ids)
    with ThreadPoolExecutor(1) as pool:  # does the Copilot stay quick while documents are read?
        during = pool.submit(lambda: spread([ask(q) for _ in range(5) for q in questions]))
        done = wait_read(tokens, [i[0] for i in ids])
        out["copilot_while_documents_are_read"] = during.result()
    out["scan"] = {"kilobytes": round(len(variant(1)) / 1024), "upload": spread([i[1] for i in ids]), "queue_of": len(ids),
                   "all_ready_for_review_s": round(max(d[1] for d in done.values()) - begin, 1), "statuses": sorted({d[0] for d in done.values()})}
    out["scan"]["seconds_per_page"] = round(out["scan"]["all_ready_for_review_s"] / len(ids), 2)
    one, ms, sent = upload(c, facility, "scan-20-pages.pdf", big.getvalue(), "application/pdf")
    at = wait_read(c, [one])[one]
    out["scan_of_20_pages"] = {"kilobytes": round(len(big.getvalue()) / 1024), "upload_ms": round(ms), "until_ready_for_review_s": round(at[1] - sent, 1), "status": at[0]}
    memory.on = False
    memory.join()
    out["peak_memory_mb"] = {k: round(v) for k, v in sorted(memory.peak.items())}
finally:
    for p in [web, *readers]:
        if p:
            os.killpg(p.pid, signal.SIGTERM)
print(json.dumps(out, indent=1, ensure_ascii=False))

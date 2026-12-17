"""
Phase 04B-R Gate E: resource benchmark of the Copilot service per retrieval tier.

Each tier runs in a fresh Python process that loads the full FastAPI app (`esg_app`) and serves requests through
the real `/api/esg/copilot/*` endpoints with authentication, rate limiting, tenant checks, table lookup and
citation validation. Reported: cold start (app import, first readiness call, first answer with table parsing),
total process RSS at each stage, peak RSS under concurrency, warm end-to-end latency p50/p95, index rebuild time
and whether any dense-model module was imported.

Local single-machine evidence only: it is not a load test of the target hosting plan, and process RSS here does
not include container or OS overhead. Uses a throwaway SQLite database and a throwaway JWT secret.

Usage: python -m esg_rag.rag_resource_benchmark --tiers sparse r2 --output report.json
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, List

INFERENCE_DIR = Path(__file__).resolve().parents[1]
QUERIES = [
    "What is the default NCV of Lignite in Table 1.2?",
    "What default CH4 emission factor does Table 2.5 give for Natural Gas?",
    "What is the upper NCV limit for Gas Works Gas in Table 1.2?",
    "How does Table 1.1 define Orimulsion?",
    "What EU ReFuelEU blending mandate applies in 2045?",
    "টেবিল ১.২ অনুযায়ী লিগনাইট (Lignite) এর ডিফল্ট NCV কত?",
    "What is the default CH4 emission factor for natural gas?",
    "What N2O emission factor does Table 2.7 give for Large Stationary Diesel Oil Engines?",
]


def _pct(values: List[float], q: float) -> float:
    ordered = sorted(values)
    return round(ordered[min(len(ordered) - 1, int(round(q * (len(ordered) - 1))))], 2)


def _run_tier(tier: str, workers: int, requests: int) -> Dict[str, object]:
    import psutil

    proc = psutil.Process()
    rss = lambda: round(proc.memory_info().rss / 2**20, 1)  # noqa: E731
    out: Dict[str, object] = {"tier": tier, "python": sys.version.split()[0], "cpu_count": os.cpu_count(),
                              "rss_interpreter_mib": rss()}
    t0 = time.perf_counter()
    import esg_app  # full service: FastAPI app, routers, auth, DB, middleware
    from fastapi.testclient import TestClient
    from esg_rag.auth import mint_token
    from esg_rag.database import SessionLocal, init_db
    from esg_rag.models import ESGMembership, ESGOrganization

    init_db()
    out["cold_app_import_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    out["rss_after_app_import_mib"] = rss()
    sub, org_id = f"bench-{uuid.uuid4().hex[:8]}", f"org-bench-{uuid.uuid4().hex[:8]}"
    db = SessionLocal()
    try:
        db.add(ESGOrganization(id=org_id, name="Benchmark Org", is_demo=False, created_by_sub=sub))
        db.flush()
        db.add(ESGMembership(organization_id=org_id, user_sub=sub, role="auditor"))
        db.commit()
    finally:
        db.close()
    headers = {"Authorization": f"Bearer {mint_token(sub)}"}
    client = TestClient(esg_app.app)

    t1 = time.perf_counter()
    status = client.get("/api/esg/copilot/status", headers=headers).json()
    out["cold_first_status_ms"] = round((time.perf_counter() - t1) * 1000, 1)
    out["active_method"] = status.get("active_retrieval_method")
    out["retrieval_notice"] = status.get("retrieval_notice")
    out["rss_after_index_mib"] = rss()

    def ask(q: str) -> float:
        s = time.perf_counter()
        r = client.post("/api/esg/copilot/ask", headers=headers, json={"query": q, "official_only": True})
        r.raise_for_status()
        return (time.perf_counter() - s) * 1000

    out["cold_first_numeric_answer_ms"] = round(ask(QUERIES[0]), 1)  # includes first table extraction
    for q in QUERIES:  # parse the remaining table pages once before timing warm requests
        ask(q)
    out["rss_after_warmup_mib"] = rss()
    warm = [ask(q) for _ in range(5) for q in QUERIES]
    out["warm_e2e_p50_ms"], out["warm_e2e_p95_ms"] = _pct(warm, 0.5), _pct(warm, 0.95)

    peak = {"rss": rss()}
    stop = threading.Event()

    def sampler() -> None:
        while not stop.is_set():
            peak["rss"] = max(peak["rss"], rss())
            time.sleep(0.01)

    th = threading.Thread(target=sampler, daemon=True)
    th.start()
    t2 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        lat = list(pool.map(ask, [QUERIES[i % len(QUERIES)] for i in range(requests)]))
    wall = (time.perf_counter() - t2) * 1000
    stop.set()
    th.join()
    out["concurrency"] = {"workers": workers, "requests": requests, "wall_ms": round(wall, 1),
                          "p50_ms": _pct(lat, 0.5), "p95_ms": _pct(lat, 0.95), "peak_rss_mib": peak["rss"]}

    from esg_rag.bilingual_retrieval import BilingualCorpusRetriever
    from esg_rag.corpus_ingestion import build_default_registry

    t3 = time.perf_counter()
    reg, _ = build_default_registry(include_official=True, include_demo=True)
    rebuilt = BilingualCorpusRetriever(reg, use_dense_model=(tier == "r2"))
    rebuilt.warm_index()
    out["index_rebuild_ms"] = round((time.perf_counter() - t3) * 1000, 1)
    out["rss_final_mib"] = rss()
    out["dense_modules_loaded"] = sorted(m for m in ("torch", "sentence_transformers", "transformers") if m in sys.modules)
    out["statistics_note"] = f"{len(warm)} warm requests, {requests} concurrent requests; single local machine"
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase 04B-R Copilot resource benchmark")
    parser.add_argument("--tiers", nargs="+", default=["sparse", "r2"])
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--requests", type=int, default=64)
    parser.add_argument("--single", choices=["sparse", "r2"], help=argparse.SUPPRESS)
    parser.add_argument("--output", type=str)
    args = parser.parse_args()
    if args.single:
        print(json.dumps(_run_tier(args.single, args.workers, args.requests)))
        return 0
    results = []
    for tier in args.tiers:
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, "ESG_COPILOT_RETRIEVAL_TIER": tier, "ESG_ENV": "development",
                   "ESG_ACCESS_MODE": "protected", "ESG_AUTH_JWT_SECRET": uuid.uuid4().hex * 2,
                   "DATABASE_URL": f"sqlite:///{Path(tmp) / 'bench.sqlite3'}", "ESG_RATE_AI_PER_MIN": "100000",
                   "HF_HUB_OFFLINE": "1", "TRANSFORMERS_NO_TF": "1", "USE_TF": "0", "GEMINI_API_KEY": "",
                   "ESG_FAST_EMBEDDING": "", "PYTHONIOENCODING": "utf-8"}
            proc = subprocess.run([sys.executable, "-m", "esg_rag.rag_resource_benchmark", "--single", tier,
                                   "--workers", str(args.workers), "--requests", str(args.requests)],
                                  cwd=INFERENCE_DIR, env=env, capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", timeout=1800)
            if proc.returncode != 0:
                results.append({"tier": tier, "error": proc.stderr[-2000:]})
                continue
            results.append(json.loads(proc.stdout.strip().splitlines()[-1]))
    report = {"schema_version": "carbonos.rag_resource_benchmark/04br.1", "results": results}
    text = json.dumps(report, indent=2)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

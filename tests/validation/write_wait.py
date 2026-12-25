"""How long an ordinary save waits on SQLite while other visitors load their demonstrations.

    .venv/bin/python tests/validation/write_wait.py [seconds] [workspaces]     (30 by default; an own database in a temporary folder)

Four visitors open a workspace and load the simulated factory again and again; with the word `workspaces` they only open workspaces, as
most browser tests do. A fifth saves one small record after another.
SQLite has one writer. This is the cause of the browser tests that needed a second try: a save took longer than the test waits.
"""
import json
import logging
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

folder = tempfile.mkdtemp()
os.environ.update(DATABASE_URL=f"sqlite:///{folder}/x.sqlite3", ESG_AUTH_JWT_SECRET="x" * 40, ESG_ACCESS_MODE="isolated_demo", CHROMA_PERSIST_DIR=f"{folder}/index",
                  HF_HUB_OFFLINE="1", ESG_DEMO_SESSION_RATE_LIMIT="100000", ESG_DEMO_PREPARE_NEXT="true")
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "inference"))
from fastapi.testclient import TestClient  # noqa: E402
import esg_app  # noqa: E402

logging.disable(logging.CRITICAL)
SECONDS = float(sys.argv[1]) if len(sys.argv) > 1 else 30


def visitor(client):
    s = client.post("/api/esg/demo/session").json()
    head = {"Authorization": "Bearer " + s["personas"]["contributor"]["token"], "X-Organization-Id": s["tenant_id"]}
    return head, client.get("/api/esg/facilities?limit=5", headers=head).json()["items"][0]["id"]


def main():
    with TestClient(esg_app.app) as client:
        head, _ = visitor(client)
        until, loads, waits, failed = time.monotonic() + SECONDS, [], [], []

        def load():
            while time.monotonic() < until:
                other, facility = visitor(client)
                if "workspaces" in sys.argv:
                    loads.append(201)
                    continue
                r = client.post("/api/esg/meters/simulation", headers=other, json={"facility_id": facility})
                loads.append(r.status_code)

        threads = [threading.Thread(target=load) for _ in range(4)]
        for t in threads:
            t.start()
        time.sleep(1)
        n = 0
        while time.monotonic() < until:
            n += 1
            start = time.monotonic()
            r = client.post("/api/esg/carbon/projects", headers=head, json={"name": f"P{n}", "summary": "", "category": "OTHER", "start_date": "2026-01-01", "end_date": None,
                                                                            "participants": [{"name": "A", "role": "OWNER"}], "location": None, "site_id": None, "facility_id": None, "client_key": f"wait-{n:08d}"})
            waits.append(time.monotonic() - start)
            if r.status_code != 201:
                failed.append(r.status_code)
            time.sleep(0.05)
        for t in threads:
            t.join()
    waits.sort()
    at = lambda share: round(waits[min(len(waits) - 1, int(len(waits) * share))], 2)
    print(json.dumps({"seconds": SECONDS, "loads": len(loads), "loads_refused": sum(x != 201 for x in loads), "saves": len(waits), "saves_failed": failed,
                      "wait_s": {"middle": at(0.5), "95 %": at(0.95), "worst": round(waits[-1], 2)}}))


if __name__ == "__main__":
    main()

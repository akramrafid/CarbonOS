"""20 people read one demonstration workspace at the same time for 30 s. Prints the times per address."""
import json, statistics, sys, threading, time, urllib.request
BASE = sys.argv[1]; USERS = 20; SECONDS = 30
def call(path, token=None, org=None, data=None):
    req = urllib.request.Request(BASE + path, data=data, headers={"Content-Type": "application/json", "Accept-Encoding": "gzip", **({"Authorization": f"Bearer {token}"} if token else {}), **({"X-Organization-Id": org} if org else {})})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
        if r.headers.get("content-encoding") == "gzip":
            import gzip; body = gzip.decompress(body)
        return json.loads(body)
s = call("/api/esg/demo/session", data=b"{}")
tok = s.get("access_token") or s.get("token"); org = s.get("tenant_id")
per = call("/api/esg/periods?limit=200", tok, org)["items"]; pid = next(p["id"] for p in per if p["status"] == "OPEN")
run = call(f"/api/esg/periods/{pid}/calculations?limit=1", tok, org)["items"][0]["id"]
paths = {"organisations": "/api/esg/organizations", "periods": "/api/esg/periods?limit=200", "coverage": f"/api/esg/periods/{pid}/coverage", "records (200)": f"/api/esg/activities?period_id={pid}&limit=200", "calculation": f"/api/esg/calculations/{run}", "scope 3": f"/api/esg/scope3-records?period_id={pid}&limit=200"}
times = {k: [] for k in paths}; errors = []; end = time.time() + SECONDS; lock = threading.Lock()
def user():
    while time.time() < end:
        for k, p in paths.items():
            t = time.perf_counter()
            try: call(p, tok, org)
            except Exception as e:
                with lock: errors.append(f"{k}: {e}")
                continue
            with lock: times[k].append((time.perf_counter() - t) * 1000)
        time.sleep(1)  # a person looks at a page before opening the next one
ts = [threading.Thread(target=user) for _ in range(USERS)]; [t.start() for t in ts]; [t.join() for t in ts]
q = lambda v, p: sorted(v)[min(len(v) - 1, int(len(v) * p))]
everything = [x for v in times.values() for x in v]
for k, v in [*times.items(), ("all", everything)]: print(f"{k:16} n={len(v):5} median={statistics.median(v):6.0f} ms  p95={q(v,.95):6.0f} ms  max={max(v):6.0f} ms")
print("errors", len(errors), errors[:3])

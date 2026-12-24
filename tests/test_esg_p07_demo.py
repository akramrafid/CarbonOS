"""The ten steps of the supplier segment of the demonstration, carried out for real, and the edges of the fictional supplier."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
from esg_harness import ESGApiTestCase  # noqa: E402  (configures the environment first)

from sqlalchemy import text  # noqa: E402
from esg_rag import compliance_demo, demo, document_store  # noqa: E402
from esg_rag.ratelimit import SlidingWindow  # noqa: E402

API = "/api/esg"
KEEP = os.environ.get("ESG_P07_SAMPLES")  # a folder: keeps the answers, for building and checking the screens


class SupplierSegment(ESGApiTestCase):
    def setUp(self):
        super().setUp()
        for patch in (mock.patch.dict(os.environ, {"ESG_ACCESS_MODE": "isolated_demo", "ESG_RETAIN_SOURCE_DOCUMENTS": "true", "ESG_DEMO_RUNTIME": "offline_local"}),
                      mock.patch.object(document_store, "UPLOADS_DIR", Path(tempfile.mkdtemp(prefix="p07-demo-"))),
                      mock.patch.object(demo, "_demo_session_limiter", SlidingWindow(limit=100, seconds=60.0))):
            patch.start()
            self.addCleanup(patch.stop)
        self.s = self.client.post(f"{API}/demo/session").json()

    def call(self, who, method, path, body=None, status=200, session=None, name=None):
        token = (session or self.s)["personas"][who]["token"]
        res = self.client.request(method, API + path, json=body, headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(res.status_code, status, f"{method} {path} as {who}: {res.text[:500]}")
        out = res.json() if status < 400 and "json" in res.headers.get("content-type", "") else res.headers.get("x-error-code") or res.content
        if KEEP and name:
            Path(KEEP, f"{name}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        return out

    def period(self):
        return next(p["id"] for p in self.call("viewer" if "viewer" in self.s["personas"] else "auditor", "GET", "/periods?limit=50")["items"] if p["status"] == "OPEN")

    def test_ten_steps(self):
        p = self.period()
        overview = self.call("contributor", "GET", f"/compliance/overview?period_id={p}", name="overview")                                      # 1
        self.assertEqual(overview["data_origin"], "FICTIONAL_DEMONSTRATION")
        self.assertEqual(overview["profile"]["state"], "REVIEWED")
        matrix = lambda name=None: self.call("contributor", "GET", f"/compliance/frameworks/gri-climate-2025?period_id={p}", name=name)           # 2
        self.assertEqual(matrix("matrix")["timing"]["state"], "IN_FORCE")
        before = matrix()["summary"]["classes"]                                                                                                 # 3
        gap = next(r for r in matrix()["requirements"] if r["id"] == "gri-102-7")                                                                # 4
        self.assertNotEqual(gap["class"], "SUPPORTED")
        ex = self.call("contributor", "GET", "/compliance/demo-examples", name="examples")
        network = self.call("contributor", "GET", "/suppliers", name="network-buyer")
        link = network["suppliers"][0]
        self.assertEqual((link["status"], "Demonstration Only" in link["supplier_name"]), ("ACTIVE", True))
        request = self.call("contributor", "POST", f"/suppliers/links/{link['id']}/requests", {**ex["request"], "period_id": p}, 201)["id"]         # 5
        self.call("supplier", "GET", "/suppliers", name="network-supplier")
        documents = self.call("supplier", "GET", "/evidence-documents", name="supplier-documents")["items"]                                       # 6
        doc = next(d for d in documents if "2025-26" in d["filename"])
        share = self.call("supplier", "POST", "/suppliers/shares", {"link_id": link["id"], "document_id": doc["id"]}, 201)
        lines = [{**{k: v for k, v in line.items() if k != "document"}, "documents": [doc["id"]]} for line in ex["answer"]["lines"]]
        content = {"lines": lines, "note": ex["answer"]["note"]}
        self.call("supplier", "PUT", f"/suppliers/requests/{request}/draft", {"content": content}, 201)
        self.call("supplier", "GET", f"/suppliers/requests/{request}", name="request-supplier")
        sent = self.call("supplier", "POST", f"/suppliers/requests/{request}/submissions", {"content": content, "idempotency_key": "demo-segment-1"}, 201)["id"]
        seen = self.call("reviewer", "GET", f"/suppliers/requests/{request}", name="request-buyer")                                                # 7
        self.assertFalse([f for f in seen["versions"][0]["findings"] if f["blocking"]])
        self.assertTrue(self.call("reviewer", "GET", f"/suppliers/shares/{share['id']}/file").startswith(b"%PDF"))
        self.call("contributor", "POST", f"/suppliers/submissions/{sent}/decision", {"decision": "ACCEPTED", "comment": "Checked"}, 403)
        decision = self.call("reviewer", "POST", f"/suppliers/submissions/{sent}/decision", {"decision": "ACCEPTED", "comment": "Quantities match the statement"}, 201)["id"]
        self.call("reviewer", "GET", f"/suppliers/requests/{request}", name="request-decided")
        drafts = [self.call("contributor", "POST", f"/suppliers/decisions/{decision}/scope3", {"line": n}, 201) for n in (1, 2)]
        self.assertEqual([(d["status"], d["emissions_kg"]) for d in drafts], [("DRAFT", 252000.0), ("DRAFT", 171000.0)])
        text_ = "Purchased yarn and dyes, spend and supplier data, category by category (fictional)"                                              # 8
        entry = self.call("contributor", "PUT", "/compliance/answers/gri-102-7", {"period_id": p, "fields": {"scope3_basis": text_}, "documents": []}, 201)["id"]
        self.call("reviewer", "POST", f"/compliance/records/{entry}/review", {"decision": "REVIEWED", "comment": "Read and compared"}, 201)
        after = next(r for r in matrix("matrix-after")["requirements"] if r["id"] == "gri-102-7")
        self.assertGreater(len(gap["missing"]), len(after["missing"]))
        self.assertEqual(before["SOURCE_NOT_VERIFIED"], matrix()["summary"]["classes"]["SOURCE_NOT_VERIFIED"])
        pack = self.call("contributor", "POST", "/compliance/packages", {"framework": "gri-climate-2025", "period_id": p, "title": "Draft for GRI 102 and 103"}, 201)["id"]     # 9
        got = self.call("auditor", "GET", f"/compliance/records/{pack}", name="package")["content"]
        self.assertIn("FICTIONAL", got["demonstration"])
        self.assertEqual((got["status"], len(got["supplier_data"]["lines"])), ("DRAFT_WITH_OPEN_POINTS", 2))
        self.assertTrue(got["unresolved"] and got["limitations"])                                                                                # 10
        self.call("auditor", "GET", "/compliance/history", name="history")
        self.call("auditor", "GET", "/compliance/sources", name="sources")
        self.call("auditor", "GET", f"/compliance/scope3-quality?period_id={p}", name="scope3-quality")

    def test_the_examples_for_cbam_and_the_product_work(self):
        ex, p = self.call("contributor", "GET", "/compliance/demo-examples"), self.period()
        out = self.call("contributor", "POST", "/compliance/cbam/calculate", ex["cbam"]["inputs"], name="cbam")
        self.assertEqual((out["status"], len(out["goods"])), ("CALCULATED", 2))
        self.assertGreater(min(g["default_share_pct"] for g in out["goods"]), 90)
        facility = next(f["id"] for f in self.call("contributor", "GET", "/facilities?limit=50")["items"] if f["name"] == ex["footprint"]["facility"])
        out = self.call("contributor", "POST", "/compliance/footprints/calculate", {**ex["footprint"]["inputs"], "facility_id": facility, "period_id": p}, name="footprint")
        self.assertEqual(out["status"], "CALCULATED", out["problems"])

    def test_the_supplier_belongs_to_its_visitor_alone(self):
        other = self.client.post(f"{API}/demo/session").json()
        mine = self.call("owner", "GET", "/suppliers")["suppliers"][0]["id"]
        self.assertNotEqual(self.s["personas"]["supplier"]["organization_id"], other["personas"]["supplier"]["organization_id"])
        for who in ("owner", "supplier"):
            self.assertNotIn(mine, json.dumps(self.call(who, "GET", "/suppliers", session=other)))
        self.call("supplier", "GET", f"/periods/{self.period()}", status=404)
        self.call("supplier", "POST", "/demo/reset", status=403)

    def test_reset_puts_the_supplier_back_and_keeps_its_identity(self):
        self.test_ten_steps()
        res = self.client.post(f"{API}/demo/reset", headers={"Authorization": f"Bearer {self.s['personas']['owner']['token']}"})
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["personas"]["supplier"]["organization_id"], self.s["personas"]["supplier"]["organization_id"])
        self.s = res.json()
        self.assertEqual(self.call("contributor", "GET", "/suppliers/requests")["sent"], [])
        self.assertEqual(self.call("supplier", "GET", "/suppliers/requests")["received"], [])
        self.assertEqual(len(self.call("supplier", "GET", "/evidence-documents")["items"]), 2)
        self.assertEqual(len(self.call("owner", "GET", "/suppliers")["suppliers"]), 1)

    def test_purge_removes_both_organizations(self):
        buyer, supplier = self.s["organization_id"] if "organization_id" in self.s else self.s["tenant_id"], self.s["personas"]["supplier"]["organization_id"]
        self.assertEqual(supplier, compliance_demo.supplier_id(buyer))
        from esg_rag import demo_seed
        import datetime as dt
        with self.Session() as db:
            db.execute(text("UPDATE esg_organization SET created_at = :t"), {"t": dt.datetime(2020, 1, 1, tzinfo=dt.timezone.utc)})
            db.commit()
            demo_seed.purge_expired(db, dt.timedelta(days=1), 50)
            left = db.execute(text("SELECT count(*) FROM esg_organization WHERE id IN (:a, :b)"), {"a": buyer, "b": supplier}).scalar()
        self.assertEqual(left, 0)


if __name__ == "__main__":
    unittest.main()

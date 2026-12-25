"""
The demonstration dataset: totals equal a separately written calculation at every step of the demonstration, the live
bill is read exactly, reset restores the starting state, missing data stays missing, and nothing looks like real data.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
from esg_harness import ESGApiTestCase  # noqa: E402
from sqlalchemy import func, select  # noqa: E402

from esg_rag import demo, demo_seed, document_store  # noqa: E402
from esg_rag.database import EsgBase  # noqa: E402
from esg_rag.ratelimit import SlidingWindow  # noqa: E402
from esg_rag.models import ESGOrganization  # noqa: E402

API = "/api/esg"
ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/demo/independent_totals.py"
EXPECTED = json.loads((demo_seed.FIXTURE_DIR / "expected_totals.json").read_text(encoding="utf-8"))
TOLERANCE = Decimal(EXPECTED["tolerance_kg"])


class TestDemoFixture(ESGApiTestCase):
    def setUp(self):
        super().setUp()
        patch = mock.patch.dict(os.environ, {"ESG_ACCESS_MODE": "isolated_demo", "ESG_RETAIN_SOURCE_DOCUMENTS": "true",
                                             "ESG_DEMO_RUNTIME": "offline_local"})
        patch.start()
        self.addCleanup(patch.stop)
        store = mock.patch.object(document_store, "UPLOADS_DIR", Path(tempfile.mkdtemp(prefix="demo-up-")))
        store.start()
        self.addCleanup(store.stop)
        limiter = mock.patch.object(demo, "_demo_session_limiter", SlidingWindow(limit=100, seconds=60.0))
        limiter.start()
        self.addCleanup(limiter.stop)
        res = self.client.post(f"{API}/demo/session")
        self.assertEqual(res.status_code, 200, res.text)
        self.demo = res.json()
        self.seed = self.demo["seed_summary"]

    def as_(self, person):
        return {"Authorization": f"Bearer {self.demo['personas'][person]['token']}"}

    def ok(self, res, status=200):
        self.assertEqual(res.status_code, status, res.text)
        return res.json()

    def assert_totals(self, period, stage, calculate=True):
        pid = self.seed["periods"][period]
        if calculate:
            run = self.ok(self.client.post(f"{API}/periods/{pid}/calculate", headers=self.as_("contributor")), 201)
        else:
            run = self.ok(self.client.get(f"{API}/periods/{pid}/calculations", headers=self.as_("auditor")))["items"][0]
        want = EXPECTED["stages"][stage]
        for key in ("scope1_kg", "scope2_location_kg", "scope2_market_kg"):
            self.assertLessEqual(abs(Decimal(run[key]) - Decimal(want[key])), TOLERANCE, f"{stage} {key}")
        stated = run["uncertainty"]
        for key, pct in want["uncertainty_pct"].items():
            self.assertEqual(stated[key]["status"], "KNOWN", f"{stage} {key}")
            self.assertAlmostEqual(Decimal(stated[key]["uncertainty_pct"]), Decimal(pct), delta=Decimal("0.0051"), msg=f"{stage} {key}")
        self.assertFalse(run["blocking"])
        detail = self.ok(self.client.get(f"{API}/calculations/{run['id']}", headers=self.as_("auditor")))
        names = {v: k for k, v in self.seed["facilities"].items()}
        sites, kinds = {}, {}
        activities = {a["id"]: a for a in self.activities()}
        for line in detail["lines"]:
            scope = {"1": "scope1_kg", "2": "scope2_location_kg"}.get(str(line["scope"])[:1])
            if scope is None or line["method"] == "market":
                continue
            rec, kg = activities[line["activity_id"]], Decimal(line["emissions_kg"])
            site = sites.setdefault(names[rec["facility_id"]], {})
            site[scope] = site.get(scope, Decimal(0)) + kg
            kinds[rec["activity_type"]] = kinds.get(rec["activity_type"], Decimal(0)) + kg
        for kind, kg in want["by_activity"].items():
            self.assertLessEqual(abs(kinds[kind] - Decimal(kg)), TOLERANCE, f"{stage} {kind}")
        for name, values in want["by_facility"].items():
            for key, kg in values.items():
                self.assertLessEqual(abs(sites[name][key] - Decimal(kg)), TOLERANCE, f"{stage} {name} {key}")
        return run

    def activities(self, **params):
        return self.ok(self.client.get(f"{API}/activities", params={"limit": 200, **params}, headers=self.as_("auditor")))["items"]

    def upload_live(self, person="contributor"):
        pdf = self.client.get(f"{API}/demo/sample-bill", headers=self.as_(person))
        self.assertEqual(pdf.status_code, 200)
        return self.client.post(f"{API}/bills/upload", headers=self.as_(person),
                                data={"facility_id": self.seed["live_bill"]["facility_id"]},
                                files={"file": (self.seed["live_bill"]["filename"], pdf.content, "application/pdf")})

    def test_independent_script_shares_no_code_and_is_current(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("esg_rag import", source)
        self.assertNotIn("import accounting", source)
        # -I: isolated mode, so nothing from this repository can be imported
        out = subprocess.run([sys.executable, "-I", str(SCRIPT), "--check"], capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)

    def test_locked_report_names_the_unit_it_holds(self):
        # Report schema 2 labelled tonnes as kg per facility: a reader of the export was wrong by a factor of 1,000.
        snaps = self.ok(self.client.get(f"{API}/periods/{self.seed['periods']['fy2425']}/snapshots", headers=self.as_("auditor")))
        snap = (snaps if isinstance(snaps, list) else snaps["items"])[0]
        report = self.ok(self.client.get(f"{API}/snapshots/{snap['id']}/export?format=json", headers=self.as_("auditor")))
        want = EXPECTED["stages"]["fy2425_locked"]["by_facility"]
        for site in report["by_facility"]:
            self.assertFalse([k for k in site if k.endswith("_kg")])
            name = next(k for k, v in self.seed["facilities"].items() if v == site["facility_id"])
            self.assertAlmostEqual(Decimal(site["scope1_tco2e"]) * 1000, Decimal(want[name]["scope1_kg"]), delta=Decimal("0.5"))

    def test_totals_match_the_independent_calculation_through_the_demonstration(self):
        self.assert_totals("fy2425", "fy2425_locked", calculate=False)
        self.assert_totals("fy2526", "fy2526_start", calculate=False)

        bill = self.ok(self.upload_live(), 201)
        want = {"account.number": "7700-2202", "bill.number": "DEMO-E-2202-2606", "period.start": "2026-06-01",
                "period.end": "2026-06-30", "energy.kwh.total": "158400", "cost.total": "1900800"}
        self.assertEqual(bill["profile_key"], "demonstration-grid-co")
        self.assertEqual({v["parameter_key"]: v["value_text"] for v in bill["values"]}, want)
        for v in bill["values"]:
            self.assertTrue(v["bbox"] and v["page"], f"{v['parameter_key']} has no place on the page")
        self.assertIn("১,৫৮,৪০০", next(v["raw_text"] for v in bill["values"] if v["parameter_key"] == "energy.kwh.total"))
        for v in bill["values"]:
            self.ok(self.client.post(f"{API}/bill-values/{v['id']}/confirm", json={}, headers=self.as_("contributor")))
        [rec] = self.ok(self.client.post(f"{API}/bills/{bill['id']}/post", json={"period_id": self.seed["periods"]["fy2526"]},
                                         headers=self.as_("contributor")), 201)
        self.ok(self.client.post(f"{API}/activities/{rec['id']}/submit", headers=self.as_("contributor")))
        own = self.client.post(f"{API}/activities/{rec['id']}/approve", headers=self.as_("contributor"))
        self.assertEqual(own.status_code, 403)
        self.assert_totals("fy2526", "fy2526_start")  # a pending record changes nothing
        self.ok(self.client.post(f"{API}/activities/{rec['id']}/approve", headers=self.as_("reviewer")))
        self.assert_totals("fy2526", "fy2526_after_live_bill")

        for a in self.activities(status="SUBMITTED"):
            self.ok(self.client.post(f"{API}/activities/{a['id']}/approve", headers=self.as_("reviewer")))
        self.assert_totals("fy2526", "fy2526_all_pending_approved")

    def test_the_live_bill_completes_the_history_that_a_forecast_needs(self):
        def ask(target, site=None, months=3):
            return self.ok(self.client.get(f"{API}/climate/forecast", headers=self.as_("auditor"), params={
                "target": target, "horizon": months, **({"facility_id": self.seed["facilities"][site]} if site else {})}))

        ready = ask("scope2_location", "spinning", 6)
        self.assertEqual((ready["status"], ready["data"]["origin"], ready["data"]["usable_months"]), ("FORECAST", "FICTIONAL_DEMONSTRATION", 24))
        self.assertIn("FICTIONAL_DATA", [x["code"] for x in ready["limitations"]])
        self.assertEqual(ask("scope2_location")["reasons"][0]["have"], 23)
        self.assertEqual({r["code"] for r in ask("scope1")["reasons"]}, {"NOT_MONTHLY", "TOO_FEW_MONTHS_IN_PART"})
        check = lambda: self.ok(self.client.post(f"{API}/climate/alerts/check", headers=self.as_("contributor")))
        alerts = lambda: self.ok(self.client.get(f"{API}/climate/alerts", headers=self.as_("auditor")))["items"]
        self.assertEqual(check()["new"], 3)
        gap = next(a for a in alerts() if a["activity_type"] == "natural_gas" and a["month"] == "2026-02-01")
        self.assertEqual((gap["rule"], gap["observed"], gap["severity"]), ("MISSING_MONTH", None, "medium"))
        self.assertTrue(gap["expected_low"] < gap["expected"] < gap["expected_high"])

        bill = self.ok(self.upload_live(), 201)
        self.assertEqual(ask("scope2_location")["reasons"][0]["have"], 23)  # a value read from a bill is not a record yet
        for v in bill["values"]:
            self.ok(self.client.post(f"{API}/bill-values/{v['id']}/confirm", json={}, headers=self.as_("contributor")))
        pid = self.seed["periods"]["fy2526"]
        [rec] = self.ok(self.client.post(f"{API}/bills/{bill['id']}/post", json={"period_id": pid}, headers=self.as_("contributor")), 201)
        self.ok(self.client.post(f"{API}/activities/{rec['id']}/submit", headers=self.as_("contributor")))
        self.assertEqual(ask("scope2_location")["reasons"][0]["months"], [{"month": "2026-06-01", "status": "waiting"}])
        self.ok(self.client.post(f"{API}/activities/{rec['id']}/approve", headers=self.as_("reviewer")))
        self.assertEqual({r["code"] for r in ask("scope2_location")["reasons"]}, {"CALCULATION_OUT_OF_DATE"})
        self.assert_totals("fy2526", "fy2526_after_live_bill")
        whole = ask("scope2_location")
        self.assertEqual((whole["status"], whole["data"]["records"]), ("FORECAST", 48))
        self.assertEqual(check()["gone"], 1)
        self.assertEqual([a["present"] for a in alerts()].count(False), 1)

    def test_scope3_total_matches_and_names_its_factors_as_invented(self):
        for period in ("fy2425", "fy2526"):
            items = self.ok(self.client.get(f"{API}/scope3-records", params={"period_id": self.seed["periods"][period]},
                                            headers=self.as_("auditor")))["items"]
            total = sum(Decimal(i["emissions_kg"]) for i in items if i["status"] == "APPROVED")
            stage = "fy2425_locked" if period == "fy2425" else "fy2526_start"
            self.assertEqual(total, Decimal(EXPECTED["stages"][stage]["scope3_kg"]))
            self.assertTrue(all("Not a published factor" in i["factor_source"] for i in items))

    def test_missing_month_is_missing_not_zero(self):
        cov = self.ok(self.client.get(f"{API}/periods/{self.seed['periods']['fy2526']}/coverage", headers=self.as_("auditor")))
        cells = {(s["facility_id"], s["activity_type"], m["month"]): m["status"] for s in cov["series"] for m in s["months"]}
        dyeing, spinning = self.seed["facilities"]["dyeing"], self.seed["facilities"]["spinning"]
        self.assertEqual(cells[dyeing, "natural_gas", "2026-02"], "missing")
        self.assertEqual(cells[dyeing, "electricity", "2026-06"], "missing")  # the bill the presenter uploads
        self.assertEqual(cells[dyeing, "diesel", "2026-02"], "rejected")
        self.assertEqual(cells[spinning, "natural_gas", "2026-06"], "pending")
        self.assertEqual(cells[spinning, "electricity", "2026-02"], "approved")
        self.assertFalse([a for a in self.activities() if Decimal(a["quantity"]) == 0])
        locked = self.ok(self.client.get(f"{API}/periods/{self.seed['periods']['fy2425']}/coverage", headers=self.as_("auditor")))
        self.assertEqual(locked["missing"], 0)

    def test_reset_restores_the_starting_state_quickly(self):
        self.ok(self.upload_live(), 201)
        pending = self.activities(status="SUBMITTED")
        self.ok(self.client.post(f"{API}/activities/{pending[0]['id']}/approve", headers=self.as_("reviewer")))
        denied = self.client.post(f"{API}/demo/reset", headers=self.as_("contributor"))
        self.assertEqual(denied.status_code, 403)
        began = time.monotonic()
        again = self.ok(self.client.post(f"{API}/demo/reset", headers=self.as_("owner")))
        self.assertLess(time.monotonic() - began, 10)
        self.assertEqual(again["seed_summary"]["state_sha256"], self.seed["state_sha256"])
        self.assertEqual(again["tenant_id"], self.demo["tenant_id"])
        self.assertEqual(again["dataset"], self.demo["dataset"])
        self.demo, self.seed = again, again["seed_summary"]
        self.assert_totals("fy2526", "fy2526_start", calculate=False)

    def test_a_reset_that_fails_keeps_the_workspace(self):
        self.ok(self.upload_live(), 201)
        db = self.Session()
        self.addCleanup(db.close)
        org = self.demo["tenant_id"]
        before = demo_seed.state_sha256(db, org)
        files = sorted(p.name for p in Path(demo_seed.document_store.get_tenant_dir(org)).rglob("*"))
        with mock.patch.object(demo_seed.ledger, "lock_period", side_effect=RuntimeError("stop")), self.assertRaises(RuntimeError):
            self.client.post(f"{API}/demo/reset", headers=self.as_("owner"))
        db.expire_all()
        self.assertEqual(demo_seed.state_sha256(db, org), before)
        self.assertEqual(sorted(p.name for p in Path(demo_seed.document_store.get_tenant_dir(org)).rglob("*")), files)
        self.ok(self.client.get(f"{API}/periods", headers=self.as_("owner")))  # still a member

    def test_locked_period_audit_trail_and_evidence(self):
        periods = {p["id"]: p for p in self.ok(self.client.get(f"{API}/periods", headers=self.as_("auditor")))["items"]}
        self.assertEqual(periods[self.seed["periods"]["fy2425"]]["status"], "LOCKED")
        self.assertEqual(periods[self.seed["periods"]["fy2526"]]["status"], "OPEN")
        self.assertTrue(self.ok(self.client.get(f"{API}/audit-events/verify", headers=self.as_("auditor")))["valid"])
        bills = self.ok(self.client.get(f"{API}/bills", headers=self.as_("auditor")))["items"]
        self.assertEqual(len(bills), demo_seed.seeded_bill_count())
        doc = self.client.get(f"{API}/bills/{bills[0]['id']}/document", headers=self.as_("auditor"))
        self.assertEqual(doc.status_code, 200)
        self.assertTrue(doc.content.startswith(b"%PDF-"))
        self.assertEqual(self.demo["runtime"], "offline_local")

    def test_people_have_the_four_roles_and_no_more(self):
        roles = {k: v["role"] for k, v in self.demo["personas"].items() if "organization_id" not in v}  # the supplier (P07) works in an organization of its own
        self.assertEqual(roles, {"contributor": "data_contributor", "reviewer": "sustainability_controller",
                                 "owner": "org_owner", "auditor": "auditor"})
        facility = self.seed["facilities"]["dyeing"]
        body = {"facility_id": facility, "period_id": self.seed["periods"]["fy2526"], "activity_type": "diesel", "quantity": "1",
                "unit": "L", "activity_start": "2026-01-01", "activity_end": "2026-01-02"}
        self.assertEqual(self.client.post(f"{API}/activities", json=body, headers=self.as_("auditor")).status_code, 403)

    def test_everything_is_marked_fictional(self):
        fx = demo_seed.fixture()
        self.assertIn("Demonstration Only", fx["organization"])
        for f in fx["facilities"] + [fx["legal_entity"]]:
            self.assertIn("fictional", f["name"])
        for b in fx["bills"]:
            _, doc = demo_seed._bill_document(b["file"])
            text = " ".join(w.text for w in doc.pages[0].words)
            self.assertIn("NOT A REAL BILL", text, b["file"])
            self.assertIn("No utility issued it", text, b["file"])

    def test_changed_dataset_file_stops_the_demonstration(self):
        demo_seed.fixture.cache_clear()
        self.addCleanup(demo_seed.fixture.cache_clear)
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(demo_seed, "FIXTURE_DIR", Path(tmp)):
            (Path(tmp) / "fixture.json").write_text("{}", encoding="utf-8")
            (Path(tmp) / "SHA256SUMS").write_text("0" * 64 + "  fixture.json\n", encoding="utf-8")
            with self.assertRaises(demo_seed.FixtureError):
                demo_seed.fixture()

    def test_failed_load_leaves_nothing_behind(self):
        db = self.Session()
        self.addCleanup(db.close)
        before = db.query(ESGOrganization).count()
        with mock.patch.object(demo_seed.ledger, "lock_period", side_effect=RuntimeError("stop")):
            with self.assertRaises(RuntimeError):
                demo_seed.seed_demo_organization(db, sub="demo-broken")
        self.assertEqual(db.query(ESGOrganization).count(), before)

    def test_a_load_in_pieces_gives_the_same_workspace_and_leaves_nothing_when_it_fails(self):
        """SQLite has one writer, so a new workspace is stored in pieces. Here after every single step, the hardest case for a failure."""
        db, pieces, in_pieces = self.Session(), [], demo_seed._in_pieces
        self.addCleanup(db.close)
        if db.get_bind().dialect.name != "sqlite":
            self.skipTest("PostgreSQL lets everybody write at once and stores a workspace in one piece")

        def every_step(session):
            commit = in_pieces(session, hold=-1, gap=0)
            return lambda: (commit(), pieces.append(1))
        with mock.patch.object(demo_seed, "_in_pieces", every_step):
            loaded = demo_seed.seed_demo_organization(db, sub="demo-in-pieces")
            self.assertGreater(len(pieces), 100)
            self.assertEqual(loaded["state_sha256"], self.seed["state_sha256"])
            tables = [t for t in EsgBase.metadata.sorted_tables]
            rows = lambda: {t.name: db.execute(select(func.count()).select_from(t)).scalar() for t in tables}
            before = rows()
            folders = lambda: {p.name for p in document_store.UPLOADS_DIR.iterdir()}
            kept = folders()
            for where, step in ((demo_seed.ledger, "lock_period"), (demo_seed.compliance_demo.compliance_service, "review")):  # the second is the last step, with the supplier stored
                with self.subTest(step), mock.patch.object(where, step, side_effect=RuntimeError("stop")), self.assertRaises(RuntimeError):
                    demo_seed.seed_demo_organization(db, sub=f"demo-broken-{step}")
                self.assertEqual((rows(), folders()), (before, kept), step)
            pieces.clear()
            demo_seed.seed_demo_organization(db, sub="demo-in-pieces", org_id=loaded["organization_id"])
            self.assertEqual(pieces, [])  # a reset has readers, so it stays in one piece

    def test_never_loads_into_or_deletes_a_real_organization(self):
        db = self.Session()
        self.addCleanup(db.close)
        org = ESGOrganization(name="Real", is_demo=False, created_by_sub="someone")
        db.add(org)
        db.commit()
        with self.assertRaises(demo_seed.FixtureError):
            demo_seed.seed_demo_organization(db, sub="demo-x", org_id=org.id)
        demo_seed.clean_demo_organization(db, org.id)
        self.assertIsNotNone(db.get(ESGOrganization, org.id))


if __name__ == "__main__":
    unittest.main()

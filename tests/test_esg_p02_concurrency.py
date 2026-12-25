"""
Requests at the same moment (P02, brief section 8). PostgreSQL only: these need transactions that overlap.
Each test states what must hold afterwards, whichever request came first.
"""
import sys
import threading
import unittest
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from esg_harness import TEST_DB  # noqa: E402
from test_esg_p02_governance import P02Case as _Base  # noqa: E402

from esg_rag.ledger_models import ActivityRecord, CalculationLine, EmissionFactor, Scope3Record  # noqa: E402


@unittest.skipUnless(TEST_DB, "needs concurrent transactions: PostgreSQL only")
class ConcurrencyTest(_Base):
    def together(self, *requests):
        """[(method, person, path, body)] sent at the same moment; the answers in the same order."""
        gate = threading.Barrier(len(requests))

        def send(r):
            gate.wait()
            return self.call(*r)
        with ThreadPoolExecutor(len(requests)) as pool:
            return list(pool.map(send, requests))

    def codes_of(self, answers):
        found = Counter(a.status_code for a in answers)
        self.assertFalse([a.text for a in answers if a.status_code >= 500])
        return found

    def body(self, **kw):
        return {"facility_id": self.fac, "period_id": self.period, "activity_type": "electricity", "quantity": "100",
                "unit": "kWh", "activity_start": "2025-01-01", "activity_end": "2025-01-31", **kw}

    def tearDown(self):
        out = self.call("GET", "user-a", "/audit-events/verify", status=200).json()
        self.assertTrue(out["valid"], out)

    def test_one_meter_month_is_entered_once(self):
        for n in range(1, 5):
            days = {"activity_start": f"2025-{n:02d}-01", "activity_end": f"2025-{n:02d}-28", "meter_ref": "M"}
            answers = self.together(*[("POST", "contrib-a", "/activities", self.body(**days))] * 8)
            self.assertEqual(self.codes_of(answers), {200: 1, 409: 7})

    def test_bought_and_own_supply_cannot_both_take_a_meter(self):
        answers = self.together(*[("POST", "contrib-a", "/activities", self.body(meter_ref="M", activity_type=t))
                                  for t in ("electricity", "onsite_renewable_generation") * 3])
        self.assertEqual(self.codes_of(answers), {200: 1, 409: 5})

    def test_a_repeated_request_makes_one_record(self):
        answers = self.together(*[("POST", "contrib-a", "/activities", self.body(idempotency_key="k1"))] * 8)
        self.assertEqual(self.codes_of(answers), {200: 8})
        self.assertEqual(len({a.json()["id"] for a in answers}), 1)
        self.assertEqual(sum(a.json()["created"] for a in answers), 1)

    def test_two_reviewers_give_one_decision(self):
        rec = self.activity().json()
        self.post("contrib-a", f"/activities/{rec['id']}/submit")
        answers = self.together(*[("POST", who, f"/activities/{rec['id']}/{what}", {"comment": "c"})
                                  for who in ("user-a", "admin-a") for what in ("approve", "reject")] * 2)
        self.assertEqual(self.codes_of(answers), {200: 1, 409: 7})

    def test_an_edit_never_lands_on_an_approved_record(self):
        for n in range(6):
            rec = self.activity(meter_ref=f"P{n}", quantity="100", separate_supply=True).json()
            patch, submit = self.together(("PATCH", "contrib-a", f"/activities/{rec['id']}", {"quantity": "999"}),
                                          ("POST", "contrib-a", f"/activities/{rec['id']}/submit", None))
            self.assertEqual(submit.status_code, 200)
            self.assertIn(patch.status_code, (200, 409))
            approve, late = self.together(("POST", "user-a", f"/activities/{rec['id']}/approve", {}),
                                          ("PATCH", "contrib-a", f"/activities/{rec['id']}", {"quantity": "5"}))
            self.assertEqual((approve.status_code, late.status_code), (200, 409))
            self.assertEqual(D(approve.json()["quantity"]), 999 if patch.status_code == 200 else 100)

    def test_two_corrections_of_one_record_do_not_both_count(self):
        old = self.approved(quantity="100")
        fixes = [self.activity(quantity=q, supersedes_id=old["id"]).json() for q in ("110",)]
        res = self.activity(quantity="120", supersedes_id=old["id"], meter_ref="other")
        if res.status_code == 200:
            fixes.append(res.json())
        for f in fixes:
            self.post("contrib-a", f"/activities/{f['id']}/submit")
        answers = self.together(*[("POST", "user-a", f"/activities/{f['id']}/approve", {}) for f in fixes])
        self.assertEqual(sum(a.status_code == 200 for a in answers), 1)

    def test_a_period_is_locked_once(self):
        self.approved()
        run = self.calc()
        answers = self.together(*[("POST", who, f"/periods/{self.period}/lock", {"calculation_run_id": run["id"]})
                                  for who in ("user-a", "admin-a") * 4])
        self.assertEqual(self.codes_of(answers), {201: 1, 409: 7})
        self.assertEqual(len(self.call("GET", "user-a", f"/periods/{self.period}/snapshots").json()), 1)

    def test_nothing_enters_a_period_that_is_being_locked(self):
        self.approved()
        run = self.calc()
        answers = self.together(("POST", "user-a", f"/periods/{self.period}/lock", {"calculation_run_id": run["id"]}),
                                *[("POST", "contrib-a", "/activities", self.body(meter_ref=f"L{n}")) for n in range(6)],
                                ("POST", "contrib-a", f"/periods/{self.period}/calculate", None))
        self.codes_of(answers)
        lock, entered = answers[0].status_code, [a.status_code for a in answers[1:7]]
        if lock == 201:
            self.assertEqual(set(entered), {409})
        else:
            self.assertIn(200, entered)

    def test_stale_run_cannot_be_locked_whatever_changes_beside_it(self):
        self.approved()
        for path, body, who in (
            (f"/facilities/{self.fac}/ownership", {"effective_from": "2024-01-01", "effective_to": "2025-06-30"}, "user-a"),
            (f"/factors/{self.grid}/retirement/approve", {}, "admin-a"),
        ):
            if "retirement" in path:
                self.post("user-a", f"/factors/{self.grid}/retirement", {"reason": "withdrawn"})
            run = self.calc()
            change, lock = self.together(("POST", who, path, body),
                                         ("POST", "user-a", f"/periods/{self.period}/lock", {"calculation_run_id": run["id"]}))
            self.assertLess(change.status_code, 300, change.text)
            if lock.status_code == 201:  # the lock came first: the report states the old data, and the change came after it
                rep = self.report(lock.json()).json()
                self.assertEqual(rep["calculation"]["run_id"] if "calculation" in rep else run["id"], run["id"])
                break
            self.assertIn("changed since", lock.json()["detail"])

    def test_every_run_uses_one_version_of_a_factor(self):
        for n in range(1, 7):
            self.month(n, quantity="1000")
        new = self.post("user-a", "/factors", {
            "family": "grid", "activity_type": "electricity", "unit": "kWh", "kgco2e_per_unit": "0.6", "region": "TEST-GRID",
            "gwp_basis": "AR6", "method": "location", "factor_kind": "grid_average", "valid_from": "2024-01-01",
            "source_publisher": "T", "source_document": "T", "source_year": 2025, "source_file_sha256": "1" * 64,
            "source_page_number": 1, "source_url": "https://example.org/2"})["id"]
        answers = self.together(*[("POST", "contrib-a", f"/periods/{self.period}/calculate", None)] * 6,
                                ("POST", "admin-a", f"/factors/{new}/approve", {}))
        self.assertEqual(self.codes_of(answers), {201: 6, 200: 1})
        with self.Session() as db:
            for a in answers[:6]:
                used = {f for f, in db.query(CalculationLine.factor_id).filter_by(run_id=a.json()["id"], method="location")}
                self.assertEqual(len(used), 1)
                self.assertIn(a.json()["scope2_location_kg"], ("3000.000000", "3600.000000"))

    def test_ownership_entries_never_overlap(self):
        answers = self.together(*[("POST", "user-a", f"/facilities/{self.fac}/ownership",
                                   {"effective_from": f"2025-0{n}-01", "equity_share_pct": str(n * 10)}) for n in range(1, 7)])
        self.assertEqual(self.codes_of(answers), {201: 1, 409: 5})

    def test_one_restatement_request_and_one_decision(self):
        self.approved()
        self.lock(self.calc())
        answers = self.together(*[("POST", "admin-a", f"/periods/{self.period}/restatement-requests", {"reason": "r"})] * 6)
        self.assertEqual(self.codes_of(answers), {201: 1, 409: 5})
        rid = next(a.json()["id"] for a in answers if a.status_code == 201)
        answers = self.together(*[("POST", "user-a", f"/restatement-requests/{rid}/approve", {})] * 6)
        self.assertEqual(self.codes_of(answers), {200: 1, 409: 5})
        self.assertEqual(self.call("GET", "user-a", "/periods").json()["items"][0]["revision"], 2)

    def test_factor_versions_and_decisions_are_single(self):
        body = {"family": "race", "activity_type": "diesel", "unit": "L", "kgco2e_per_unit": "2.7", "region": "TEST-GRID",
                "gwp_basis": "AR6", "method": "direct", "valid_from": "2024-01-01", "source_publisher": "T",
                "source_document": "T", "source_year": 2024}
        answers = self.together(*[("POST", "user-a", "/factors", body)] * 6)
        self.assertEqual(self.codes_of(answers), {201: 6})
        self.assertEqual(sorted(a.json()["version"] for a in answers), [1, 2, 3, 4, 5, 6])
        fid = answers[0].json()["id"]
        answers = self.together(*[("POST", "admin-a", f"/factors/{fid}/{what}", {"comment": "c"}) for what in ("approve", "reject") * 3])
        self.assertEqual(self.codes_of(answers), {200: 1, 409: 5})
        newest = [a for a in self.call("GET", "user-a", "/factors?limit=200").json()["items"] if a["family"].endswith(":race")]
        self.together(*[("POST", "admin-a", f"/factors/{f['id']}/approve", {}) for f in newest])
        with self.Session() as db:
            live = db.query(EmissionFactor).filter(EmissionFactor.family.like("%:race"), EmissionFactor.status == "APPROVED").all()
            newest = max(v for v, in db.query(EmissionFactor.version).filter(EmissionFactor.family.like("%:race"),
                                                                             EmissionFactor.status != "REJECTED"))
        # The race above may have rejected any version, also 6. Of the others exactly the newest is in use.
        self.assertEqual([f.version for f in live], [newest])

    def test_scope3_double_submission(self):
        body = {"period_id": self.period, "category": "cat_6_business_travel", "calculation_method": "average_data",
                "activity_description": "flights", "quantity": "1", "unit": "km", "factor_kgco2e_per_unit": "1", "factor_source": "s"}
        answers = self.together(*[("POST", "contrib-a", "/scope3-records", body)] * 8)
        self.assertEqual(self.codes_of(answers), {201: 1, 409: 7})

    def test_base_year_decisions_are_single(self):
        body = {"base_year_period_id": self.period, "base_year_scope1_tco2e": "1", "base_year_scope2_tco2e": "1", "evidence": "e"}
        answers = self.together(*[("PUT", "user-a", "/base-year-policy", body)] * 5)
        self.assertEqual(self.codes_of(answers), {200: 1, 409: 4})
        pid = next(a.json()["id"] for a in answers if a.status_code == 200)
        answers = self.together(*[("POST", "admin-a", f"/base-year-policy/versions/{pid}/{w}", {"comment": "c"}) for w in ("approve", "reject") * 3])
        self.assertEqual(self.codes_of(answers), {200: 1, 409: 5})

    def test_mixed_load_keeps_the_ledger_whole(self):
        """Eight people enter, submit, approve and calculate at the same time. Afterwards: no meter month twice, and the
        total is exactly the approved kWh x 0.5."""
        def person(n):
            seen = Counter()
            for month in range(1, 7):
                rec = self.call("POST", "contrib-a", "/activities", self.body(
                    meter_ref=f"X{n % 4}", separate_supply=True, quantity=str(100 + n), activity_start=f"2025-{month:02d}-01", activity_end=f"2025-{month:02d}-28"))
                seen[rec.status_code] += 1
                if rec.status_code == 200:
                    seen[self.call("POST", "contrib-a", f"/activities/{rec.json()['id']}/submit").status_code] += 1
                    seen[self.call("POST", ("user-a", "admin-a")[n % 2], f"/activities/{rec.json()['id']}/approve", {}).status_code] += 1
                seen[self.call("GET", "viewer-a", f"/periods/{self.period}/coverage").status_code] += 1
                if month % 3 == 0:
                    seen[self.call("POST", "contrib-a", f"/periods/{self.period}/calculate").status_code] += 1
            return seen
        with ThreadPoolExecutor(8) as pool:
            seen = sum(pool.map(person, range(8)), Counter())
        self.assertEqual(set(seen) - {200, 201, 409}, set(), seen)
        with self.Session() as db:
            recs = db.query(ActivityRecord).filter(ActivityRecord.status == "APPROVED").all()
            self.assertEqual(db.query(Scope3Record).count(), 0)
        self.assertEqual(len(recs), 24)  # 4 meters x 6 months
        self.assertEqual(len({(r.meter_ref, r.activity_start) for r in recs}), 24)
        self.assertEqual(D(self.calc()["scope2_location_kg"]), sum(r.quantity for r in recs) / 2)


del _Base
if __name__ == "__main__":
    unittest.main()

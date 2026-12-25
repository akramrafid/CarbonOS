"""P09-R00: a bill and a meter behind it never both count. The first test is the defect as it was found."""
import datetime as dt
import os
import sys
import threading
import unittest
from decimal import Decimal

sys.path.insert(0, os.path.dirname(__file__))
from esg_harness import TEST_DB, auth  # noqa: E402
from test_esg_ledger import API, LedgerTestCase as _Ledger  # noqa: E402
from esg_rag import meter_time  # noqa: E402
from esg_rag.ledger_models import ActivityRecord  # noqa: E402


class OneSupplyIsCountedOnce(_Ledger):
    def approve(self, response):
        i = response.json()["id"]
        self.post("contrib-a", f"/activities/{i}/submit")
        return self.call("POST", "admin-a", f"/activities/{i}/approve")

    def total(self):
        run = self.post("contrib-a", f"/periods/{self.period}/calculate")
        return Decimal(run["scope2_location_kg"]), {e["code"] for e in run["exceptions"] if e["blocking"]}

    def test_the_defect_of_the_audit_8500_instead_of_6000(self):
        self.approve(self.activity(quantity="12000", meter_ref="MAIN-BILL", data_quality="billed"))
        second = self.activity(quantity="5000", meter_ref="SUB-METER-HALL-2", data_quality="metered")
        self.assertEqual((second.status_code, second.headers["X-Error-Code"]), (409, "OTHER_METER_SAME_DAYS"))
        self.assertIn("double counting", second.json()["detail"])
        total, blocking = self.total()
        self.assertEqual(total, Decimal(6000))
        self.assertNotIn("METERS_NOT_EXPLAINED", blocking)

    def test_the_order_does_not_matter_and_neither_does_a_missing_name(self):
        self.activity(meter_ref="HALL-2")
        self.assertEqual(self.activity(meter_ref="MAIN").status_code, 409)
        self.assertEqual(self.activity(meter_ref=None).status_code, 409)
        self.assertEqual(self.activity(meter_ref=None, activity_start="2025-03-01", activity_end="2025-03-31").status_code, 200)
        self.assertEqual(self.activity(meter_ref="HALL-2", activity_start="2025-03-10", activity_end="2025-03-12").status_code, 409)

    def test_one_shared_day_is_an_overlap_and_the_next_day_is_not(self):
        self.activity(meter_ref="MAIN")
        self.assertEqual(self.activity(meter_ref="HALL-2", activity_start="2025-01-31", activity_end="2025-02-27").status_code, 409)
        self.assertEqual(self.activity(meter_ref="HALL-2", activity_start="2025-02-01", activity_end="2025-02-28").status_code, 200)

    def test_two_real_connections_add_up_after_a_statement_that_is_kept(self):
        self.approve(self.activity(quantity="12000", meter_ref="GRID-1"))
        self.approve(self.activity(quantity="5000", meter_ref="GRID-2", separate_supply=True))
        self.assertEqual(self.total(), (Decimal(8500), set()))
        self.assertEqual(self.activity(quantity="1", meter_ref="HALL-3").status_code, 409)  # an older statement does not speak for a new meter
        event = next(e for e in self.call("GET", "user-a", "/audit-events").json()["items"] if (e.get("data") or {}).get("meter_ref") == "GRID-2")
        self.assertIs(event["data"]["separate_supply"], True)

    def test_other_facilities_other_supplies_and_own_generation_are_no_clash(self):
        self.activity(meter_ref="MAIN")
        other = self.post("user-a", "/facilities", {"legal_entity_id": self.le, "name": "Other", "country": "BD", "grid_region": "TEST-GRID"})["id"]
        self.assertEqual(self.activity(meter_ref="X", facility_id=other).status_code, 200)
        self.assertEqual(self.activity(meter_ref="GAS", activity_type="natural_gas", unit="m3").status_code, 200)
        self.assertEqual(self.activity(meter_ref="PV", activity_type="onsite_renewable_generation").status_code, 200)
        self.assertEqual(self.activity(meter_ref="GAS-HALL", activity_type="natural_gas", unit="m3").status_code, 409)

    def test_editing_and_correcting_cannot_go_around_the_rule(self):
        self.approve(self.activity(meter_ref="MAIN"))
        later = self.activity(meter_ref="HALL-2", activity_start="2025-02-01", activity_end="2025-02-28").json()["id"]
        self.assertEqual(self.call("PATCH", "contrib-a", f"/activities/{later}", {"activity_start": "2025-01-31"}).status_code, 409)
        self.assertEqual(self.call("PATCH", "contrib-a", f"/activities/{later}", {"activity_start": "2025-01-31", "separate_supply": True}).status_code, 200)
        self.assertEqual(self.call("PATCH", "contrib-a", f"/activities/{later}", {"separate_supply": False}).status_code, 409)

    def old_pair(self, status):
        """Two records from before the rule, written past the service."""
        with self.Session() as db:
            for i, (meter, kwh) in enumerate((("MAIN", 12000), ("HALL-2", 5000))):
                db.add(ActivityRecord(id=f"old-{i}", organization_id=self.org_a, facility_id=self.fac, period_id=self.period, activity_type="electricity",
                                      quantity_raw=kwh, unit_raw="kWh", quantity=kwh, unit="kWh", activity_start=dt.date(2025, 1, 1), activity_end=dt.date(2025, 1, 31),
                                      meter_ref=meter, source_type="manual", status=status[i], created_by="contrib-a",
                                      created_at=dt.datetime(2025, 2, 1 + i, tzinfo=dt.timezone.utc)))
            db.commit()

    def test_old_approved_pairs_stop_the_lock_until_a_person_decides(self):
        self.old_pair(("APPROVED", "APPROVED"))
        total, blocking = self.total()
        self.assertEqual((total, "METERS_NOT_EXPLAINED" in blocking), (Decimal(8500), True))
        run = self.post("contrib-a", f"/periods/{self.period}/calculate")
        self.assertEqual(self.call("POST", "admin-a", f"/periods/{self.period}/lock", {"calculation_run_id": run["id"]}).status_code, 409)
        self.approve(self.activity(quantity="0", meter_ref="HALL-2", supersedes_id="old-1", notes="behind MAIN: 5,000 kWh, comparison only"))
        self.assertEqual(self.total(), (Decimal(6000), set()))

    def test_old_submitted_pairs_are_caught_by_the_second_approval(self):
        self.old_pair(("SUBMITTED", "SUBMITTED"))
        self.assertEqual(self.call("POST", "admin-a", "/activities/old-0/approve").status_code, 200)
        refused = self.call("POST", "admin-a", "/activities/old-1/approve")
        self.assertEqual((refused.status_code, refused.headers["X-Error-Code"]), (409, "OTHER_METER_SAME_DAYS"))
        self.assertEqual(self.total()[0], Decimal(6000))

    @unittest.skipUnless(TEST_DB, "needs concurrent transactions: PostgreSQL only")
    def test_people_at_the_same_moment(self):
        """Entered together, or approved together: one of them wins, the total holds one supply."""
        def together(calls):
            gate, out = threading.Barrier(len(calls)), []

            def go(call):
                gate.wait()
                out.append(call().status_code)
            threads = [threading.Thread(target=go, args=(c,)) for c in calls]
            [t.start() for t in threads], [t.join() for t in threads]
            return sorted(out)
        self.assertEqual(together([lambda m=m: self.activity(meter_ref=m) for m in ("MAIN", "HALL-1", "HALL-2", "HALL-3")]), [200, 409, 409, 409])
        with self.Session() as db:
            db.query(ActivityRecord).delete()
            db.commit()
        self.old_pair(("SUBMITTED", "SUBMITTED"))
        self.assertEqual(together([lambda i=i: self.client.post(f"{API}/activities/old-{i}/approve", headers=auth("admin-a")) for i in (0, 1)]), [200, 409])


class Times(unittest.TestCase):
    def test_a_time_needs_a_zone_and_becomes_utc(self):
        dhaka = dt.datetime.fromisoformat("2026-03-01T12:00:00+06:00")
        self.assertEqual(meter_time.to_utc(dhaka).isoformat(), "2026-03-01T06:00:00+00:00")
        self.assertEqual(meter_time.to_utc(dt.datetime.fromisoformat("2026-03-01T00:30:00-05:30")).isoformat(), "2026-03-01T06:00:00+00:00")
        with self.assertRaisesRegex(ValueError, "TIME_WITHOUT_ZONE"):
            meter_time.to_utc(dt.datetime(2026, 3, 1, 12))

    def test_the_day_of_the_factory_is_not_the_day_of_the_server(self):
        late = dt.datetime(2026, 3, 1, 18, 30, tzinfo=dt.timezone.utc)
        self.assertEqual(meter_time.local(late, "Asia/Dhaka").isoformat(), "2026-03-02T00:30:00+06:00")
        self.assertEqual(meter_time.local(late.replace(tzinfo=None), "UTC").day, 1)  # as SQLite returns it
        start, end = meter_time.local_day(dt.date(2026, 3, 2), "Asia/Dhaka")
        self.assertEqual((start.isoformat(), end.isoformat()), ("2026-03-01T18:00:00+00:00", "2026-03-02T18:00:00+00:00"))
        start, end = meter_time.local_day(dt.date(2026, 3, 29), "Europe/Berlin")  # the clocks change
        self.assertEqual(end - start, dt.timedelta(hours=23))

    def test_the_zone_of_a_facility(self):
        class F:
            time_zone, country = None, "BD"
        self.assertEqual(meter_time.zone_of(F), "Asia/Dhaka")
        F.country = "US"
        self.assertEqual(meter_time.zone_of(F), "UTC")  # several zones: not guessed, and the page names it
        F.time_zone = "America/Chicago"
        self.assertEqual(meter_time.zone_of(F), "America/Chicago")
        self.assertFalse(meter_time.known("Asia/Atlantis"))


del _Ledger

if __name__ == "__main__":
    unittest.main()

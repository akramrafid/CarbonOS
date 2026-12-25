"""P09-R00-B, C and D: readings of a solar meter keep their time, are stored once, and carry no signature nobody checked."""
import datetime as dt
import os
import sys
import threading
import unittest
from pathlib import Path

import sqlalchemy as sa

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1] / "scripts"), str(Path(__file__).parents[1] / "inference")]
from esg_harness import TEST_DB  # noqa: E402  (first: it points DATABASE_URL at a throwaway file)
import inspect_old_readings  # noqa: E402
from carbon_monitoring.database import Base  # noqa: E402
from carbon_monitoring.rate_limiter import rate_limit_upload  # noqa: E402
from carbon_monitoring.solar_models import SolarFactoryInstance, SolarGenerationInterval as Interval, overlap_guard_ddl  # noqa: E402
from test_dmrv_grouped_solar import TestGroupedFactorySolar as _Solar  # noqa: E402

SCHEMA = "p09_solar"


class SolarReadings(_Solar):
    test_01_tool07_cm_enforcement_inclusion_qa_merkle_and_exact_decimal_math = None  # runs in its own module

    def make_engine(self):
        if not TEST_DB:
            return super().make_engine()
        engine = sa.create_engine(TEST_DB, connect_args={"options": f"-csearch_path={SCHEMA}"})
        with engine.begin() as c:
            c.execute(sa.text(f"DROP SCHEMA IF EXISTS {SCHEMA} CASCADE"))
            c.execute(sa.text(f"CREATE SCHEMA {SCHEMA}"))

        def leave_nothing():  # other modules look at every table of this database by its name
            engine.dispose()
            with engine.begin() as c:
                c.execute(sa.text(f"DROP SCHEMA {SCHEMA} CASCADE"))
            engine.dispose()
        self.addCleanup(leave_nothing)
        Base.metadata.create_all(engine)
        return engine

    def setUp(self):
        rate_limit_upload._windows.clear()  # one limiter per process: without this, a test pays for earlier ones
        super().setUp()
        base = f"/api/dmrv/v2/solar/projects/{self.project_id}"
        self.client.post(f"{base}/program", headers=self._h(), json={"ef_grid_cm_tco2e_mwh": 0.6, "grid_factor_source_ref": "TEST", "max_instance_kwp": 15000.0,
                                                                     "earliest_commissioning_date": "2025-01-01", "requires_prior_consideration": True})
        made = self.client.post(f"{base}/instances", headers=self._h(), json={
            "cpa_code": "C1", "factory_legal_name": "TEST factory", "installed_kwp": 500.0, "commissioning_date": "2025-06-01", "inverter_model": "TEST",
            "meter_serial": "TEST-1", "calibration_expiry_date": "2099-01-01", "prior_consideration_artifact_id": self.prior_proof_id, "carbon_rights_assigned": True,
            "no_irec_or_rec_declaration": True, "no_buyer_scope3_double_claim": True, "no_other_carbon_registry": True})
        self.assertEqual(made.json()["inclusion_status"], "INCLUDED", made.text)
        self.meter = made.json()["id"]
        with self.engine.begin() as c:  # it was valid when the factory joined
            c.execute(sa.update(SolarFactoryInstance).values(calibration_expiry_date=dt.date(2026, 3, 31)))

    def one(self, start, end, mwh=0.2, **more):
        return {"interval_start_utc": start, "interval_end_utc": end, "net_mwh": mwh, **more}

    def send(self, *records, **body):
        return self.client.post(f"/api/dmrv/v2/solar/instances/{self.meter}/intervals", headers=self._h(), json={"records": list(records), **body})

    def rows(self):
        with self.SessionLocal() as db:
            return db.query(Interval).order_by(Interval.interval_start_utc).all()

    def summary(self):
        return self.client.get(f"/api/dmrv/v2/solar/projects/{self.project_id}/calculate", headers=self._h()).json()

    # B: time ------------------------------------------------------------------------------------------------------------

    def test_a_time_is_converted_and_kept_as_it_was_sent(self):
        """Before: 12:00+06:00 was stored as 12:00 UTC, six hours too late."""
        self.assertEqual(self.send(self.one("2026-03-01T12:00:00+06:00", "2026-03-01T13:00:00+06:00")).status_code, 201)
        self.assertEqual(self.send(self.one("2026-03-01T03:30:00-05:30", "2026-03-01T10:00:00Z", 0.1)).status_code, 201)  # any offset: 09:00 to 10:00 UTC
        a, b = self.rows()
        self.assertEqual((a.interval_start_utc, a.reported_start, a.reported_end),
                         (dt.datetime(2026, 3, 1, 6), "2026-03-01T12:00:00+06:00", "2026-03-01T13:00:00+06:00"))
        self.assertEqual((b.interval_start_utc, b.interval_end_utc), (dt.datetime(2026, 3, 1, 9), dt.datetime(2026, 3, 1, 10)))

    def test_a_time_without_a_zone_or_outside_the_calendar_is_refused(self):
        for start, end in (("2026-03-01T12:00:00", "2026-03-01T13:00:00"), ("2026-03-01T12:00:00Z", "2026-03-01T13:00:00"),
                           ("0001-01-01T00:00:00+06:00", "0001-01-01T01:00:00+06:00"), ("9999-12-31T22:00:00-06:00", "9999-12-31T23:59:59-06:00"),
                           ("2026-03-01T13:00:00+06:00", "2026-03-01T12:00:00+06:00"), ("2026-03-01T13:00:00+06:00", "2026-03-01T07:00:00Z")):
            self.assertEqual(self.send(self.one(start, end)).status_code, 422, start)
        for bad in ("NaN", "Infinity", "-Infinity", -1):
            self.assertEqual(self.send(self.one("2026-03-01T06:00:00Z", "2026-03-01T07:00:00Z", bad)).status_code, 422, bad)
        self.assertEqual(self.rows(), [])

    def test_night_and_the_last_day_of_a_calibration_are_those_of_the_factory(self):
        flags = lambda r: r.json()["qa_flag_counts"]  # noqa: E731
        self.assertEqual(flags(self.send(self.one("2026-03-01T23:00:00Z", "2026-03-02T00:00:00Z", 0.01))), {"OK": 1})  # 05:00 in Dhaka
        self.assertEqual(flags(self.send(self.one("2026-03-02T14:00:00Z", "2026-03-02T15:00:00Z", 0.01))), {"NIGHTTIME_GEN": 1})  # 20:00 in Dhaka
        self.assertEqual(flags(self.send(self.one("2026-03-31T17:00:00Z", "2026-03-31T18:00:00Z", 0))), {"OK": 1})  # ends at midnight of the last day
        self.assertEqual(flags(self.send(self.one("2026-03-31T18:00:00Z", "2026-03-31T19:00:00Z", 0))), {"CALIBRATION_EXPIRED": 1})  # 1 April in Dhaka

    # C: once ------------------------------------------------------------------------------------------------------------

    def test_the_same_batch_again_has_no_effect_and_the_same_root(self):
        batch = [self.one("2026-03-01T06:00:00Z", "2026-03-01T07:00:00Z", cumulative_meter_kwh=1200), self.one("2026-03-01T07:00:00Z", "2026-03-01T08:00:00Z", cumulative_meter_kwh=1400)]
        first = self.send(*batch, period_id=self.period_id).json()
        later = self.send(self.one("2026-03-01T08:00:00Z", "2026-03-01T09:00:00Z", cumulative_meter_kwh=1600)).json()
        again = self.send(*reversed(batch), period_id=self.period_id)
        self.assertEqual((again.status_code, again.json()["ingested_count"], again.json()["already_stored_count"]), (201, 0, 2))
        self.assertEqual((again.json()["batch_merkle_root_sha256"], again.json()["vvb_risk_tier"]), (first["batch_merkle_root_sha256"], later["vvb_risk_tier"]))
        # The same instant in another zone is the same reading.
        self.assertEqual(self.send(self.one("2026-03-01T14:00:00+06:00", "2026-03-01T15:00:00+06:00", cumulative_meter_kwh=1600)).json()["already_stored_count"], 1)
        self.assertEqual(len(self.rows()), 3)
        self.assertEqual(self.summary()["generation_summary"]["metered_mwh"], "0.6000")

    def test_other_content_for_the_same_time_or_part_of_it_is_refused_whole(self):
        self.send(self.one("2026-03-01T06:00:00Z", "2026-03-01T07:00:00Z"))
        fine = self.one("2026-03-01T10:00:00Z", "2026-03-01T11:00:00Z")
        for bad in (self.one("2026-03-01T06:00:00Z", "2026-03-01T07:00:00Z", 0.3), self.one("2026-03-01T06:00:00Z", "2026-03-01T07:00:00Z", irradiance_wm2=5),
                    self.one("2026-03-01T06:30:00Z", "2026-03-01T07:30:00Z"), self.one("2026-03-01T05:00:00Z", "2026-03-01T08:00:00Z"),
                    self.one("2026-03-01T06:15:00Z", "2026-03-01T06:30:00Z"), self.one("2026-03-01T05:30:00Z", "2026-03-01T06:00:00.000001Z")):
            self.assertEqual(self.send(fine, bad).status_code, 409, bad)
        self.assertEqual(self.send(fine, self.one("2026-03-01T10:30:00Z", "2026-03-01T11:30:00Z")).status_code, 409)  # inside one batch
        self.assertEqual(len(self.rows()), 1)
        self.assertEqual(self.send(self.one("2026-03-01T07:00:00Z", "2026-03-01T08:00:00Z")).status_code, 201)  # touching is no overlap

    def test_a_late_batch_is_compared_with_the_reading_before_it(self):
        self.send(self.one("2026-03-05T06:00:00Z", "2026-03-05T07:00:00Z", cumulative_meter_kwh=9000))
        self.assertEqual(self.send(self.one("2026-03-01T06:00:00Z", "2026-03-01T07:00:00Z", cumulative_meter_kwh=1000)).json()["qa_flag_counts"], {"OK": 1})

    def raw(self, start, end, i="x"):
        with self.SessionLocal() as db:
            inst = db.get(SolarFactoryInstance, self.meter)
            db.add(Interval(id=i, organization_id=inst.organization_id, project_id=inst.project_id, instance_id=inst.id, interval_start_utc=start, interval_end_utc=end,
                            net_mwh=0.2, raw_payload_sha256="0" * 64, recorded_by="x"))
            db.commit()

    def test_the_database_itself_refuses_an_overlap(self):
        t = lambda h, m=0: dt.datetime(2026, 3, 1, h, m)  # noqa: E731
        self.raw(t(6), t(7), "a")
        self.raw(t(7), t(8), "b")
        for start, end in ((t(6, 30), t(6, 45)), (t(5), t(9)), (t(7), t(8)), (t(10), t(10)), (t(11), t(10))):
            with self.assertRaises(sa.exc.IntegrityError):
                self.raw(start, end)
        with self.assertRaises(sa.exc.IntegrityError), self.engine.begin() as c:
            c.execute(sa.update(Interval).where(Interval.id == "b").values(interval_start_utc=t(6, 59)))
        with self.engine.begin() as c:
            c.execute(sa.update(Interval).where(Interval.id == "b").values(qa_detail="other columns stay free"))

    @unittest.skipUnless(TEST_DB, "needs concurrent transactions: PostgreSQL only")
    def test_writers_at_the_same_moment(self):
        def together(calls):
            gate, out = threading.Barrier(len(calls)), []

            def go(call):
                gate.wait()
                out.append(call())
            threads = [threading.Thread(target=go, args=(c,)) for c in calls]
            [t.start() for t in threads], [t.join() for t in threads]
            return out
        same = self.one("2026-03-01T06:00:00Z", "2026-03-01T07:00:00Z")
        answers = together([lambda: self.send(same)] * 8)
        self.assertEqual([a.status_code for a in answers], [201] * 8)
        self.assertEqual(sorted(a.json()["ingested_count"] for a in answers), [0] * 7 + [1])
        shifted = [self.one(f"2026-03-02T06:{m:02d}:00Z", f"2026-03-02T07:{m:02d}:00Z") for m in range(0, 48, 6)]
        self.assertEqual(sorted(a.status_code for a in together([lambda r=r: self.send(r) for r in shifted])), [201] + [409] * 7)

        def past_the_service(i):
            try:
                self.raw(dt.datetime(2026, 3, 3, 6, i), dt.datetime(2026, 3, 3, 7, i), f"raw-{i}")
                return 1
            except sa.exc.IntegrityError:
                return 0
        self.assertEqual(sum(together([lambda i=i: past_the_service(i) for i in range(6)])), 1)

    def old_rows(self, *spans):
        """As they could be stored before the trigger existed."""
        drop = ["DROP TRIGGER trg_solar_interval_overlap ON solar_generation_interval"] if TEST_DB else [f"DROP TRIGGER trg_solar_interval_overlap_{e}" for e in ("insert", "update")]
        with self.engine.begin() as c:
            [c.exec_driver_sql(s) for s in drop]
        for i, (start, end) in enumerate(spans):
            self.raw(start, end, f"old-{i}")
        with self.engine.begin() as c:
            [c.exec_driver_sql(s) for s in overlap_guard_ddl(self.engine.dialect.name)]

    def test_old_rows_that_share_a_time_stay_and_count_once(self):
        t = lambda d, h, m=0: dt.datetime(2026, 3, d, h, m)  # noqa: E731
        self.old_rows((t(1, 6), t(1, 7)), (t(1, 6, 30), t(1, 7, 30)), (t(1, 12), t(1, 13)), (t(1, 18), t(1, 19)))
        out = self.summary()
        self.assertEqual((out["generation_summary"]["metered_mwh"], out["generation_summary"]["excluded_or_flagged_mwh"]), ("0.6000", "0.2000"))
        self.assertEqual(out["cpa_instances"][0]["qa_flag_counts"], {"OK": 3, "OVERLAPS_COUNTED_INTERVAL": 1})
        with self.engine.connect() as c:
            found = inspect_old_readings.solar([dict(r) for r in c.execute(sa.select(Interval.__table__)).mappings()])
        self.assertEqual(found, {"zone was never kept": ["old-0", "old-1", "old-2", "old-3"], "shares time with another interval of the same meter": ["old-1"],
                                 "generation at night in Bangladesh: perhaps local time stored as UTC": ["old-3"],
                                 "the same value stands 6 hours later too: perhaps one reading stored twice": ["old-0", "old-2"]})
        self.assertEqual(len(self.rows()), 4)

    def test_a_period_of_another_project_cannot_be_named(self):
        self.assertEqual(self.send(self.one("2026-03-01T06:00:00Z", "2026-03-01T07:00:00Z"), period_id="nobody").status_code, 404)

    # D: signature -------------------------------------------------------------------------------------------------------

    def test_a_signature_nobody_checks_is_refused_and_every_reading_is_unverified(self):
        """Before: any text was stored as device_signature_hex."""
        r = self.send(self.one("2026-03-01T06:00:00Z", "2026-03-01T07:00:00Z", device_signature_hex="not-a-signature"))
        self.assertEqual(r.status_code, 422)
        self.assertIn("cannot check", r.text)
        self.assertEqual(self.send(self.one("2026-03-01T06:00:00Z", "2026-03-01T07:00:00Z")).json()["evidence_grade"], "UNVERIFIED")


del _Solar

if __name__ == "__main__":
    unittest.main()

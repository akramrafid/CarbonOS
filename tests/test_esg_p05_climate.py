"""P05 through the API: approved records to series, forecasts and refusals, saved forecasts, alerts and who may do what."""
import datetime as dt
import hashlib
import json
import re
import sys
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
from esg_harness import EsgBase, TEST_DB  # noqa: E402
from test_esg_p02_governance import P02Case  # noqa: E402

from sqlalchemy import select, text  # noqa: E402
from sqlalchemy.exc import DBAPIError  # noqa: E402
from esg_rag import climate_alerts, climate_series as cs, climate_service  # noqa: E402
from esg_rag.auth import ROLE_PERMISSIONS  # noqa: E402
from esg_rag.climate_tables import ClimateAlert, ClimateForecast  # noqa: E402
from esg_rag.ledger_models import ActivityRecord, Equipment, ReportSnapshot  # noqa: E402

CLIMATE = ("esg_climate_forecast", "esg_climate_alert", "esg_audit_event")
NOW = dt.datetime(2026, 1, 5, tzinfo=dt.timezone.utc)


def wave(n, base=1000):
    """A made-up season with a little irregularity: 1000 to 1360 a month."""
    return [base * (1 + 0.03 * ((t % 12) + (t * 7) % 3)) + 20 * (t // 12) for t in range(n)]


class ClimateCase(P02Case):
    """Two years: FY2024 and FY2025. Records are written as the approval workflow leaves them."""

    def setUp(self):
        super().setUp()
        self.first = self.post("user-a", "/periods", {"name": "FY2024", "start_date": "2024-01-01", "end_date": "2024-12-31",
                                                      "boundary_method": "operational_control"})["id"]
        self.add_member(self.org_a, "auditor-a", "auditor")

    def record(self, month, quantity, **kw):
        start = cs.add_months(dt.date(2024, 1, 1), month)
        row = {"organization_id": self.org_a, "facility_id": self.fac, "period_id": self.first if start.year == 2024 else self.period,
               "activity_type": "electricity", "quantity": D(str(quantity)), "quantity_raw": D(str(quantity)), "unit": "kWh", "unit_raw": "kWh",
               "activity_start": start, "activity_end": cs.add_months(start, 1) - dt.timedelta(days=1), "source_type": "manual",
               "source_ref": "bill", "status": "APPROVED", "created_by": "contrib-a", "reviewed_by": "user-a",
               "reviewed_at": NOW + dt.timedelta(minutes=month), "data_quality": "billed", "meter_ref": "M1", **kw}
        if row["status"] not in ("APPROVED", "SUPERSEDED"):
            row.update(reviewed_by=None, reviewed_at=None)
        return ActivityRecord(**row)

    def fill(self, values=None, skip=(), **kw):
        self.add(*(self.record(t, v, **kw) for t, v in enumerate(wave(24) if values is None else values) if t not in skip))

    def add(self, *rows):
        with self.Session() as db:
            db.add_all(rows)
            db.commit()
            return [r.id for r in rows]

    def calculate(self):
        for p in (self.first, self.period):
            self.assertFalse(self.calc(p)["blocking"])

    def forecast(self, target="activity:electricity", horizon=3, who="viewer-a", status=200, **kw):
        query = "&".join(f"{k}={v}" for k, v in {"target": target, "horizon": horizon, **kw}.items())
        return self.call("GET", who, f"/climate/forecast?{query}", status=status).json()

    def declined(self, *codes, **kw):
        out = self.forecast(**kw)
        self.assertEqual((out["status"], out["points"], out["model"]), ("DECLINED", [], None))
        self.assertEqual({r["code"] for r in out["reasons"]}, set(codes))
        return out

    def check(self, who="contrib-a"):
        return self.post(who, "/climate/alerts/check")

    def alerts(self, **filters):
        query = "&".join(f"{k}={v}" for k, v in {"limit": 200, **filters}.items())
        return self.call("GET", "viewer-a", f"/climate/alerts?{query}", status=200).json()["items"]

    def rules(self):
        return sorted((a["rule"], a["month"][:7]) for a in self.alerts(present="true"))

    def ledger(self):
        """Every row outside the two climate tables and the audit trail."""
        with self.Session() as db:
            return {t.name: sorted(str(tuple(r)) for r in db.execute(select(t))) for t in EsgBase.metadata.sorted_tables if t.name not in CLIMATE}


class SeriesTest(ClimateCase):
    def test_two_complete_years_give_a_forecast_with_its_whole_context(self):
        self.fill()
        self.calculate()
        out = self.forecast("scope2_location", 6)
        self.assertEqual((out["status"], out["kind"], out["unit"], len(out["points"])), ("FORECAST", "MODEL_ESTIMATE", "kg CO2e", 6))
        self.assertEqual([p["month"][:7] for p in out["points"]], [f"2026-{m:02d}" for m in range(1, 7)])
        for p in out["points"]:
            self.assertLessEqual(p["low"], p["value"])
            self.assertLessEqual(p["value"], p["high"])
        for key in ("target", "scope", "organization_id", "facility_id", "horizon", "generated_at", "limitations", "comparison"):
            self.assertIn(key, out)
        self.assertEqual(out["model"]["version"].split("/")[0], "carbonos-forecast-1")
        self.assertEqual((out["data"]["origin"], out["data"]["usable_months"], out["data"]["records"]), ("APPROVED_RECORDS", 24, 24))
        self.assertEqual(len(out["data"]["sha256"]), 64)
        self.assertEqual(out["uncertainty"]["model"]["status"], "PROVISIONAL")
        self.assertIsNone(out["uncertainty"]["combined"])
        self.assertEqual(out["evaluation"]["real_factory_data"], "NOT_EVALUATED")
        self.assertIn("NOT_TESTED_ON_BANGLADESHI_FACTORIES", [x["code"] for x in out["limitations"]])
        self.assertAlmostEqual(out["history"][0]["value"], 500.0)  # 1,000 kWh x 0.5
        self.assertEqual([h["value"] for h in out["history"]], [h["reported"] for h in out["history"]])
        self.assertEqual(self.forecast("scope2_location", 6, facility_id=self.fac)["points"], out["points"])

    def test_a_missing_month_is_missing_and_never_zero(self):
        self.fill(skip={13})
        out = self.declined("TOO_FEW_MONTHS_IN_PART")
        self.assertEqual((out["reasons"][0]["have"], out["reasons"][0]["need"]), (10, 24))
        self.assertEqual(out["reasons"][0]["months"], [{"month": "2025-02-01", "status": "missing"}])
        self.assertEqual(out["history"][13], {"month": "2025-02-01", "status": "missing", "value": None, "reported": None})
        self.assertEqual(out["uncertainty"]["missing_data"], "NOT_ESTIMATED")

    def test_only_approved_records_count(self):
        for status in ("DRAFT", "SUBMITTED", "REJECTED"):
            with self.subTest(status):
                with self.Session() as db:
                    db.query(ActivityRecord).delete()
                    db.commit()
                self.fill(skip={23})
                self.add(self.record(23, 999999, status=status))
                out = self.declined("TOO_FEW_MONTHS_IN_PART")
                self.assertNotIn("999999", json.dumps(out))
                self.assertEqual(out["reasons"][0]["have"], 23)

    def test_a_quarterly_record_is_not_divided(self):
        self.fill()
        self.add(*(self.record(q, 300, activity_type="diesel", unit="L", unit_raw="L", meter_ref="T",
                               activity_end=cs.add_months(dt.date(2024, 1, 1), q + 3) - dt.timedelta(days=1)) for q in range(0, 24, 3)))
        self.calculate()
        self.declined("NOT_MONTHLY", target="scope1")
        self.declined("NOT_MONTHLY", target="activity:diesel")
        self.assertEqual(self.forecast("scope2_location")["status"], "FORECAST")

    def test_a_month_counts_only_with_all_its_days_and_meters(self):
        self.fill(skip={23})
        half = self.add(self.record(23, 500, activity_end=dt.date(2025, 12, 15)))
        self.assertEqual(self.declined("TOO_FEW_MONTHS_IN_PART")["reasons"][0]["months"][0]["status"], "partial")
        self.add(self.record(23, 480, activity_start=dt.date(2025, 12, 16)))
        self.assertEqual(self.forecast()["history"][-1]["value"], 980.0)
        self.assertTrue(half)
        # A second meter that is read in every month but the newest makes that month's sum too small.
        self.fill([100.0] * 23, meter_ref="M2")
        self.assertEqual(self.declined("TOO_FEW_MONTHS_IN_PART")["history"][-1]["status"], "partial")
        self.add(self.record(23, 100, meter_ref="M2"))
        self.assertEqual(self.forecast()["history"][-1]["value"], 1080.0)

    def test_no_records_zero_history_scope3_and_long_horizons_are_refused_with_a_reason(self):
        self.declined("NO_RECORDS")
        self.declined("SCOPE3_NOT_MONTHLY", target="scope3")
        self.fill([0] * 24)
        out = self.declined("ZERO_HISTORY")
        self.assertNotIn("NaN", json.dumps(out))
        self.call("GET", "viewer-a", "/climate/forecast?target=activity:electricity&horizon=5", status=422)
        self.call("GET", "viewer-a", "/climate/forecast?target=revenue&horizon=3", status=422)
        self.fill(meter_ref="M2")
        self.assertEqual(self.declined("HORIZON_TOO_LONG", horizon=12)["reasons"][0]["longest"], 6)

    def test_emissions_use_a_valid_calculation_only(self):
        self.fill()
        self.declined("NO_CALCULATION", target="scope2_location")
        self.assertEqual(self.forecast()["status"], "FORECAST")  # kWh needs none
        self.calculate()
        self.assertEqual(self.forecast("scope2_location")["status"], "FORECAST")
        self.fill([10] * 24, meter_ref="M2")
        self.declined("CALCULATION_OUT_OF_DATE", target="scope2_location")

    def test_a_new_factor_is_not_a_change_in_the_factory(self):
        self.fill()
        before = self.forecast()["points"]
        new = self.factor("grid", "electricity", "kWh", "0.6", "location", valid_from="2025-01-01")
        self.assertTrue(new)
        self.calculate()
        out = self.forecast("scope2_location")
        self.assertIn("FACTOR_CHANGED", [x["code"] for x in out["limitations"]])
        self.assertAlmostEqual(out["history"][0]["value"], 600.0)     # what the model sees: today's rate
        self.assertAlmostEqual(out["history"][0]["reported"], 500.0)  # what the ledger says: unchanged
        for p, q in zip(before, out["points"]):
            self.assertAlmostEqual(p["value"] * 0.6, q["value"], places=6)
        self.check()
        self.assertEqual(self.rules(), [("RATE_JUMP", "2025-01")])

    def test_a_change_of_ownership_is_named_and_a_sold_plant_leaves_the_total(self):
        self.fill()
        for frm, to, control in (("2024-01-01", "2024-12-31", False), ("2025-01-01", None, True)):
            self.post("user-a", f"/facilities/{self.fac}/ownership", {"effective_from": frm, "effective_to": to, "operational_control": control})
        self.calculate()
        out = self.forecast("scope2_location")
        self.assertEqual(out["status"], "FORECAST")
        self.assertIsNone(out["history"][0]["reported"])  # not ours then
        self.assertAlmostEqual(out["history"][0]["value"], 500.0)

    def test_a_total_is_the_sum_of_its_plants_and_waits_for_all_of_them(self):
        other = self.post("user-a", "/facilities", {"legal_entity_id": self.le, "name": "Second", "country": "BD", "grid_region": "TEST-GRID"})["id"]
        self.fill()
        self.fill([v * 2 for v in wave(24)], facility_id=other)
        self.calculate()
        whole, one, two = (self.forecast("scope2_location", **kw) for kw in ({}, {"facility_id": self.fac}, {"facility_id": other}))
        for h, a, b in zip(whole["history"], one["history"], two["history"]):
            self.assertAlmostEqual(h["value"], a["value"] + b["value"], places=6)
        with self.Session() as db:
            db.query(ActivityRecord).filter(ActivityRecord.facility_id == other, ActivityRecord.activity_start == dt.date(2025, 12, 1)).update(
                {"status": "REJECTED"})
            db.commit()
        self.calculate()
        out = self.declined("TOO_FEW_MONTHS_IN_PART", target="scope2_location")
        self.assertEqual([r["facility_id"] for r in out["reasons"]], [other])
        self.assertEqual((out["suggested_facility_id"], out["available"]), (self.fac, ["electricity"]))
        self.assertEqual(self.forecast("scope2_location", facility_id=self.fac)["status"], "FORECAST")

    def test_a_correction_changes_the_past_tests_only_from_its_approval_on(self):
        self.fill(skip={14})
        old, = self.add(self.record(14, 9000, status="SUPERSEDED"))
        self.add(self.record(14, wave(24)[14], supersedes_id=old, reviewed_at=NOW + dt.timedelta(minutes=20)))
        db = self.Session()
        self.addCleanup(db.close)
        p = mock.Mock(organization_id=self.org_a)
        built = cs.build(db, p, "activity:electricity")
        self.assertEqual(float(built["known"](18)[14]), 9000.0)
        self.assertEqual(float(built["known"](22)[14]), round(wave(24)[14], 10))
        self.assertIn("CORRECTED_VALUES", [x["code"] for x in built["limitations"]])
        self.assertAlmostEqual(self.forecast()["history"][14]["value"], wave(24)[14])

    def test_another_engine_than_the_evaluated_one_is_refused(self):
        self.fill()
        with mock.patch.dict(climate_service.MODELS[climate_service.CANDIDATE], {"engine_sha256": "0" * 64}):
            res = self.call("GET", "viewer-a", "/climate/forecast?target=activity:electricity&horizon=3", status=503)
        self.assertEqual(res.headers["X-Error-Code"], "MODEL_VERSION_MISMATCH")


class SavedForecastTest(ClimateCase):
    BODY = {"target": "activity:electricity", "horizon": 3}

    def test_saving_twice_gives_one_unchangeable_row(self):
        self.fill()
        shown = self.forecast()
        self.assertIsNone(shown["saved_id"])
        first = self.post("contrib-a", "/climate/forecasts", {**self.BODY, "data_sha256": shown["data"]["sha256"]}, 201)
        again = self.post("user-a", "/climate/forecasts", self.BODY, 200)
        self.assertEqual((first["id"], again["created"]), (again["id"], False))
        self.assertEqual(self.forecast()["saved_id"], first["id"])
        for sql in ("UPDATE esg_climate_forecast SET horizon = 6", "DELETE FROM esg_climate_forecast"):
            with self.assertRaises(DBAPIError), self.engine.begin() as c:
                c.execute(text(sql))
        full = self.call("GET", "viewer-a", f"/climate/forecasts/{first['id']}", status=200).json()
        self.assertEqual(full["points"], shown["points"])
        with self.Session() as db:
            row = db.query(ClimateForecast).one()
            self.assertEqual(hashlib.sha256(climate_service.canonical_json(row.content).encode()).hexdigest(), row.content_sha256)

    def test_a_forecast_of_other_data_is_not_saved_unseen(self):
        self.fill()
        shown = self.forecast()["data"]["sha256"]
        self.fill([5] * 24, meter_ref="M2")
        res = self.call("POST", "contrib-a", "/climate/forecasts", {**self.BODY, "data_sha256": shown}, 409)
        self.assertEqual(res.headers["X-Error-Code"], "FORECAST_DATA_CHANGED")
        self.assertEqual(self.post("contrib-a", "/climate/forecasts", self.BODY, 201)["created"], True)
        res = self.call("POST", "contrib-a", "/climate/forecasts", {**self.BODY, "horizon": 12}, 409)
        self.assertEqual(res.headers["X-Error-Code"], "FORECAST_DECLINED")

    def test_later_records_are_compared_with_what_was_said(self):
        self.fill(wave(26)[:24])
        saved = self.post("contrib-a", "/climate/forecasts", self.BODY)
        nxt = self.post("user-a", "/periods", {"name": "FY2026", "start_date": "2026-01-01", "end_date": "2026-12-31",
                                               "boundary_method": "operational_control"})["id"]
        points = self.forecast()["points"]
        self.add(self.record(24, points[0]["value"] + 1, period_id=nxt), self.record(25, points[1]["high"] * 3, period_id=nxt))
        later = self.call("GET", "viewer-a", f"/climate/forecasts/{saved['id']}", status=200).json()["later"]
        self.assertEqual([p["inside"] for p in later["points"]], [True, False, None])
        self.assertEqual((later["compared"], later["inside"], later["data_changed"]), (2, 1, True))
        out = self.call("GET", "viewer-a", "/climate/review", status=200).json()
        self.assertEqual((out["mode"], out["coverage"]["compared"], out["coverage"]["pct"]), ("ON_REQUEST", 2, None))  # two say nothing
        self.assertTrue(out["engine"]["matches_registry"])
        self.assertEqual(out["series"][0]["usable_months"], 26)

    @unittest.skipUnless(TEST_DB, "needs concurrent transactions: PostgreSQL only")
    def test_eight_requests_at_once_save_one_row(self):
        from concurrent.futures import ThreadPoolExecutor
        self.fill()
        with ThreadPoolExecutor(8) as pool:
            answers = list(pool.map(lambda _: self.call("POST", "contrib-a", "/climate/forecasts", self.BODY), range(8)))
            checks = list(pool.map(lambda _: self.call("POST", "contrib-a", "/climate/alerts/check"), range(8)))
        self.assertEqual(sorted(a.status_code for a in answers), [200] * 7 + [201])
        self.assertEqual({c.status_code for c in checks}, {200})
        self.assertEqual(len({a.json()["id"] for a in answers}), 1)


class AlertTest(ClimateCase):
    def test_each_planted_fault_is_found_and_explained(self):
        values = wave(24)
        values[20] = round(values[20] * 10, 4)
        self.fill(values, skip={9})
        twin = self.record(5, values[5], meter_ref="M9")
        self.add(twin, self.record(2, 3000, activity_type="petrol", unit="L", unit_raw="L", source_ref=None, meter_ref="P"),
                 Equipment(organization_id=self.org_a, facility_id=self.fac, equipment_ref="G1", kind="generator", rated_kw=100, created_by="user-a"),
                 self.record(3, 80000, activity_type="captive_generation_output", generator_ref="G1", meter_ref="GEN"))
        self.assertEqual(self.check()["new"], len(self.alerts()))
        found = {a["rule"]: a for a in self.alerts()}
        for rule, month, severity in (("MISSING_MONTH", "2024-10", "medium"), ("SCALE_JUMP", "2025-09", "high"), ("POSSIBLE_DUPLICATE", "2024-06", "high"),
                                      ("NO_EVIDENCE", "2024-03", "low"), ("ABOVE_CAPACITY", "2024-04", "high")):
            self.assertIn(rule, found)
            self.assertIn((rule, month), self.rules())
            self.assertEqual(found[rule]["severity"], severity)
        self.assertAlmostEqual(found["ABOVE_CAPACITY"]["expected_high"], 100 * 24 * 30)
        full = self.call("GET", "viewer-a", f"/climate/alerts/{found['SCALE_JUMP']['id']}", status=200).json()
        self.assertEqual([r["quantity"][:7] for r in full["records"]], [str(values[20])[:7]])
        self.assertGreater(full["alert"]["observed"], 5 * full["alert"]["expected"])
        self.assertTrue(full["alert"]["rules_version"] and full["alert"]["data_sha256"] and full["series"])

    def test_a_changed_unit_is_named_and_the_quantity_stays_comparable(self):
        self.fill(skip={12})
        self.add(self.record(12, wave(24)[12], unit_raw="MWh", quantity_raw=D("1")))
        self.check()
        self.assertEqual(self.rules(), [("UNIT_CHANGED", "2025-01"), ("UNIT_CHANGED", "2025-02")])

    def test_quiet_data_raise_no_alert_and_a_second_check_adds_nothing(self):
        self.fill()
        self.assertEqual((self.check()["new"], self.alerts()), (0, []))
        with self.Session() as db:
            db.query(ActivityRecord).filter(ActivityRecord.activity_start == dt.date(2024, 7, 1)).delete()
            db.commit()
        self.assertEqual((self.check()["new"], self.check()["new"], len(self.alerts())), (1, 0, 1))

    def step(self, who, alert, action, status=200, **body):
        return self.call("POST", who, f"/climate/alerts/{alert}/{action}", body, status)

    def flagged(self):
        values = wave(24)
        values[20] = values[20] * 10
        self.fill(values)
        self.check()
        return self.alerts()[0]["id"]

    def test_from_detection_to_a_decision_with_its_history(self):
        alert, before = self.flagged(), self.ledger()
        self.assertEqual(self.alerts()[0]["status"], "DETECTED")
        self.assertEqual(self.step("contrib-a", alert, "acknowledge").json()["status"], "OPEN")
        self.assertEqual(self.step("contrib-a", alert, "acknowledge", 409).headers["X-Error-Code"], "ALERT_MOVED_ON")
        taken = self.step("contrib-a", alert, "investigate", assigned_to="auditor-a").json()
        self.assertEqual((taken["status"], taken["assigned_to"], taken["acknowledged_by"]), ("INVESTIGATING", "auditor-a", "contrib-a"))
        self.assertEqual(self.step("contrib-a", alert, "comment", 422).headers["X-Error-Code"], "ALERT_REASON_NEEDED")
        self.step("contrib-a", alert, "comment", comment="Asked the utility for a copy of the bill")
        self.assertEqual(self.step("auditor-a", alert, "resolve", 422).headers["X-Error-Code"], "ALERT_REASON_NEEDED")
        done = self.step("auditor-a", alert, "resolve", comment="Decimal point; a correction was submitted").json()
        self.assertEqual((done["status"], done["closed_by"]), ("RESOLVED", "auditor-a"))
        self.step("auditor-a", alert, "reopen", comment="The correction was rejected")
        events = self.call("GET", "viewer-a", f"/climate/alerts/{alert}", status=200).json()["history"]
        self.assertEqual([e["action"].split(".")[1] for e in events], ["acknowledge", "investigate", "comment", "resolve", "reopen"])
        self.assertTrue(self.call("GET", "user-a", "/audit-events/verify", status=200).json()["valid"])
        self.assertEqual(self.ledger(), before, "no step of an alert may change a ledger row")

    def test_a_dismissed_flag_stays_away_until_the_value_changes(self):
        alert = self.flagged()
        self.step("auditor-a", alert, "dismiss", comment="Two bills in one month, checked")
        self.assertEqual(self.check()["new"], 0)
        self.assertEqual([a["status"] for a in self.alerts()], ["DISMISSED"])
        with self.Session() as db:
            db.query(ActivityRecord).filter(ActivityRecord.activity_start == dt.date(2025, 9, 1)).update({"quantity": D(20000)})
            db.commit()
        out = self.check()
        self.assertEqual((out["new"], out["gone"]), (1, 1))
        self.assertEqual({(a["status"], a["present"]) for a in self.alerts()}, {("DISMISSED", False), ("DETECTED", True)})

    def test_who_may_do_what(self):
        alert = self.flagged()
        self.call("POST", "viewer-a", "/climate/alerts/check", status=403)
        self.call("POST", "viewer-a", "/climate/forecasts", SavedForecastTest.BODY, 403)
        for action in ("acknowledge", "investigate", "comment", "resolve", "dismiss"):
            self.step("viewer-a", alert, action, 403, comment="x")
            self.step("stranger", alert, action, 403, comment="x")
            self.step("user-b", alert, action, 404, comment="x")
        self.step("contrib-a", alert, "resolve", 403, comment="my own record")
        self.assertEqual(self.step("contrib-a", alert, "investigate", 422, assigned_to="user-b").headers["X-Error-Code"], "NOT_A_MEMBER")
        self.step("contrib-a", alert, "comment", 404, comment="x", evidence_document_id="0" * 36)
        with self.Session() as db:  # the owner typed the record in: the owner cannot wave it through
            db.query(ActivityRecord).filter(ActivityRecord.activity_start == dt.date(2025, 9, 1)).update({"created_by": "user-a", "reviewed_by": "admin-a"})
            db.commit()
        self.step("user-a", alert, "dismiss", 403, comment="fine")
        self.step("auditor-a", alert, "dismiss", comment="fine")
        self.assertNotIn("write", ROLE_PERMISSIONS["auditor"])


class LedgerIsNeverTouched(ClimateCase):
    def test_locked_report_and_ledger_stay_the_same(self):
        self.fill(skip={9})
        self.calc(self.first)
        snap = self.lock(self.calc(self.period))
        report, before = self.report(snap).content, self.ledger()
        for target in cs.TARGETS:
            self.forecast(target, 1)
        self.check()
        self.post("contrib-a", "/climate/forecasts", {"target": "activity:electricity", "horizon": 1}, 409)
        self.call("GET", "viewer-a", "/climate/review", status=200)
        self.assertEqual(self.ledger(), before)
        self.assertEqual(self.report(snap).content, report)
        with self.Session() as db:
            self.assertEqual(db.query(ReportSnapshot).count(), 1)
            self.assertEqual(db.query(ClimateAlert).count(), 1)

    def test_the_ledger_does_not_know_the_climate_engine(self):
        package = Path(climate_alerts.__file__).parent
        users = sorted(p.name for p in package.glob("*.py") if not p.name.startswith(("climate_", "decarb_", "compliance_", "supplier_", "geo_", "carbon_"))
                       and re.search(r"climate_(series|service|alerts|anomalies|forecast|tables|router)|esg_climate", p.read_text(encoding="utf-8")))
        self.assertEqual(users, ["router.py", "tenancy.py"])
        # The Studio (P06) and compliance work (P07) find the valid calculation through climate_series. Forecasts and alerts are no input of either.
        for name, allowed in (("decarb_*", {"climate_series", "climate_tables"}), ("compliance_*", {"climate_series", "climate_tables"}), ("supplier_*", {"climate_series"}),
                              ("geo_*", {"climate_series", "climate_tables"}),  # the Observatory (P08) reads no forecast and no alert either
                              ("carbon_*", {"climate_series", "climate_tables"})):  # Carbon Projects (P10) can point at a saved forecast, which never counts as evidence
            self.assertEqual({m for p in package.glob(f"{name}.py") for m in re.findall(r"climate_\w+", p.read_text(encoding="utf-8"))} - {"climate_material"}, allowed)  # climate_material is a fact of the profile


if __name__ == "__main__":
    unittest.main()

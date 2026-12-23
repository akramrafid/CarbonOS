"""
P02 through the API: factor lifecycle, base year, Scope 3, energy and uncertainty, from entry to the locked report.
Expected numbers are worked out by hand in the comments. Factor values are TEST fixtures, not published factors.
"""
import json
import sys
import unittest
from decimal import Decimal as D
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sqlalchemy import text  # noqa: E402
from sqlalchemy.exc import DBAPIError  # noqa: E402
from test_esg_ledger import LedgerTestCase as _Base  # noqa: E402
from esg_rag.accounting import METHODOLOGY_VERSION  # noqa: E402

GOOD = {"scope1_tco2e": "100", "scope2_tco2e": "100"}


class P02Case(_Base):
    def calc(self, period=None):
        return self.post("contrib-a", f"/periods/{period or self.period}/calculate")

    def lock(self, run, status=201):
        return self.call("POST", "user-a", f"/periods/{run['period_id']}/lock", {"calculation_run_id": run["id"]}, status).json()

    def report(self, snap):
        return self.call("GET", "viewer-a", f"/snapshots/{snap['id']}/export?format=json", status=200)

    def codes(self, run, blocking=True):
        return sorted({e["code"] for e in run["exceptions"] if e["blocking"] == blocking})

    def month(self, n, **kw):
        last = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)[n - 1]
        return self.approved(activity_start=f"2025-{n:02d}-01", activity_end=f"2025-{n:02d}-{last}", **kw)

    def scope3(self, status="approve", **kw):
        rec = self.post("contrib-a", "/scope3-records", {
            "period_id": self.period, "category": "cat_1_purchased_goods", "calculation_method": "average_data",
            "activity_description": "cotton yarn", "quantity": "10", "unit": "t", "factor_kgco2e_per_unit": "3000",
            "factor_source": "Test sheet", "gwp_basis": "AR6", "facility_id": self.fac, **kw})
        if status:
            self.post("contrib-a", f"/scope3-records/{rec['id']}/submit")
            self.post("user-a", f"/scope3-records/{rec['id']}/{status}", {"comment": "checked", "reason": "checked"})
        return rec


class FactorLifecycleTest(P02Case):
    def draft(self, value="0.6", **extra):
        body = {"family": "grid", "activity_type": "electricity", "unit": "kWh", "kgco2e_per_unit": value, "region": "TEST-GRID",
                "gwp_basis": "AR6", "method": "location", "factor_kind": "grid_average", "valid_from": "2024-01-01",
                "source_publisher": "TEST FIXTURE", "source_document": "Second edition", "source_year": 2025,
                "source_version": "2", "source_file_sha256": "1" * 64, "source_page_number": 3,
                "source_url": "https://example.org/2", **extra}
        return self.post("user-a", "/factors", body)

    def status(self, fid):
        rows = self.call("GET", "viewer-a", "/factors?limit=200", status=200).json()["items"]
        return next(f["status"] for f in rows if f["id"] == fid)

    def test_new_version_supersedes_the_old_one_and_a_locked_report_keeps_it(self):
        self.approved()
        first = self.report(self.lock(self.calc()))
        new = self.draft()
        # Before anybody decides: nothing open changes, because the only period is locked.
        look = self.call("GET", "viewer-a", f"/factors/{new['id']}/impact?action=approve", status=200).json()
        self.assertEqual((look["supersedes"], look["open_periods"], len(look["locked_reports_unchanged"])), ([self.grid], [], 0))
        self.call("POST", "user-a", f"/factors/{new['id']}/approve", status=403)
        self.post("admin-a", f"/factors/{new['id']}/approve", {"comment": "page 3 checked"})
        self.assertEqual((self.status(self.grid), self.status(new["id"])), ("SUPERSEDED", "APPROVED"))
        snap = first.json()["period"]
        self.assertEqual(self.call("GET", "viewer-a", f"/periods/{snap['id']}/snapshots", status=200).json()[0]["content_sha256"],
                         first.headers["x-content-sha256"])
        used = self.call("GET", "viewer-a", f"/factors/{self.grid}/where-used", status=200).json()
        self.assertEqual([r["revision"] for r in used["locked_reports"]], [1])

    def test_version_for_later_dates_leaves_the_older_one_in_use(self):
        new = self.draft(valid_from="2025-07-01")
        self.post("admin-a", f"/factors/{new['id']}/approve")
        self.assertEqual(self.status(self.grid), "APPROVED")
        self.month(1, quantity="1000")
        self.month(8, quantity="1000")
        self.assertEqual(self.calc()["scope2_location_kg"], "1100.000000")  # 1000 x 0.5 + 1000 x 0.6

    def test_retirement_takes_two_people_and_never_brings_an_old_value_back(self):
        self.approved()
        snap = self.lock(self.calc())
        first = self.report(snap)
        nxt = self.post("user-a", "/periods", {"name": "FY2026", "start_date": "2026-01-01", "end_date": "2026-12-31",
                                               "boundary_method": "operational_control"})["id"]
        self.approved(period_id=nxt, activity_start="2026-01-01", activity_end="2026-01-31", quantity="1000")
        self.assertFalse(self.calc(nxt)["blocking"])

        look = self.call("GET", "user-a", f"/factors/{self.grid}/impact?action=retire", status=200).json()
        self.assertEqual([(p["period"], p["blocking_before"], p["blocking_after"]) for p in look["open_periods"]],
                         [("FY2026", False, True)])
        self.assertEqual(look["open_periods"][0]["new_blocking_issues"][0]["code"], "FACTOR_RETIRED")
        self.assertEqual(look["locked_reports_to_consider"], 1)

        self.call("POST", "contrib-a", f"/factors/{self.grid}/retirement", {"reason": "withdrawn"}, 403)
        self.post("user-a", f"/factors/{self.grid}/retirement", {"reason": "withdrawn by the publisher"})
        self.assertFalse(self.calc(nxt)["blocking"])  # a request alone changes nothing
        self.call("POST", "user-a", f"/factors/{self.grid}/retirement/approve", {}, 403)
        self.post("admin-a", f"/factors/{self.grid}/retirement/approve", {})
        self.call("POST", "admin-a", f"/factors/{self.grid}/retirement/approve", {}, 409)
        run = self.calc(nxt)
        self.assertEqual(self.codes(run), ["FACTOR_RETIRED"])
        self.assertIn("blocking", self.lock(run, 409)["detail"])
        self.assertEqual(self.report(snap).content, first.content)

    def test_refused_retirement_leaves_the_factor_in_use(self):
        self.post("user-a", f"/factors/{self.grid}/retirement", {"reason": "mistake"})
        out = self.post("admin-a", f"/factors/{self.grid}/retirement/reject", {"comment": "still valid"})
        self.assertEqual((out["status"], out["retire_requested_by"]), ("APPROVED", None))

    def test_rejected_draft_is_kept_and_never_used(self):
        new = self.draft("9")
        self.call("POST", "admin-a", f"/factors/{new['id']}/reject", {"comment": ""}, 422)
        self.post("admin-a", f"/factors/{new['id']}/reject", {"comment": "wrong page"})
        self.call("POST", "admin-a", f"/factors/{new['id']}/approve", status=409)
        self.approved(quantity="1000")
        self.assertEqual(self.calc()["scope2_location_kg"], "500.000000")
        self.assertEqual(self.draft("0.6")["version"], 3)  # the rejected number is not used again

    def test_a_draft_that_is_already_replaced_cannot_be_approved(self):
        older, newer = self.draft("0.6"), self.draft("0.7")
        self.post("admin-a", f"/factors/{newer['id']}/approve")
        self.call("POST", "admin-a", f"/factors/{older['id']}/approve", status=409)

    def test_factor_change_after_calculation_blocks_the_lock(self):
        self.approved()
        run = self.calc()
        self.post("admin-a", f"/factors/{self.draft()['id']}/approve")
        self.assertIn("recalculate", self.lock(run, 409)["detail"])

    def test_a_family_keeps_its_meaning(self):
        self.assertIn("region", self.call("POST", "user-a", "/factors", {
            "family": "grid", "activity_type": "electricity", "unit": "kWh", "kgco2e_per_unit": "1", "region": "OTHER",
            "method": "location", "factor_kind": "grid_average", "valid_from": "2024-01-01", "source_publisher": "T",
            "source_document": "T", "source_year": 2024}, 422).json()["detail"])

    def test_bangladesh_grid_factor_without_its_document_blocks_a_real_report(self):
        bare = self.draft(source_file_sha256=None, source_page_number=None, source_url=None)
        self.post("admin-a", f"/factors/{bare['id']}/approve")
        self.approved()
        run = self.calc()
        self.assertEqual(self.codes(run), ["FACTOR_EVIDENCE_MISSING"])
        self.lock(run, 409)

    def test_synthetic_factor_is_refused_and_missing_factor_fails_closed(self):
        fake = self.draft(provenance_class="SYNTHETIC", family="made-up")
        self.call("POST", "admin-a", f"/factors/{fake['id']}/approve", status=422)
        self.approved(activity_type="furnace_oil", unit="L", quantity="5")
        run = self.calc()
        self.assertEqual(self.codes(run), ["MISSING_FACTOR"])
        self.lock(run, 409)

    def test_factor_of_another_gwp_basis_blocks(self):
        old = self.draft(gwp_basis="AR5", family="grid-ar5", region="TEST-GRID")
        self.post("user-a", f"/factors/{self.grid}/retirement", {"reason": "use the AR5 one"})
        self.post("admin-a", f"/factors/{self.grid}/retirement/approve", {})
        self.post("admin-a", f"/factors/{old['id']}/approve")
        self.approved()
        self.assertIn("MIXED_GWP_BASIS", self.codes(self.calc()))

    def test_correlation_needs_a_known_family_and_a_reason(self):
        for bad in ({"family": "nothing", "r": "0.5", "reason": "x"}, {"family": "diesel", "r": "1.5", "reason": "x"},
                    {"family": "diesel", "r": "0.5", "reason": ""}, {"family": "grid", "r": "0.5", "reason": "itself"}):
            with self.subTest(bad):
                self.call("POST", "user-a", "/factors", {
                    "family": "grid", "activity_type": "electricity", "unit": "kWh", "kgco2e_per_unit": "1",
                    "region": "TEST-GRID", "method": "location", "factor_kind": "grid_average", "valid_from": "2024-01-01",
                    "source_publisher": "T", "source_document": "T", "source_year": 2024, "correlations": [bad]}, 422)
        good = self.draft(correlations=[{"family": "diesel", "r": "0.5", "reason": "same laboratory"}])
        self.assertEqual(good["correlations"][0]["family"], f"{self.org_a}:diesel")

    def test_database_itself_fixes_a_decided_factor(self):
        for sql in ("UPDATE esg_emission_factor SET kgco2e_per_unit = 9 WHERE id = :f",
                    "UPDATE esg_emission_factor SET status = 'DRAFT' WHERE id = :f", "DELETE FROM esg_emission_factor WHERE id = :f"):
            with self.subTest(sql), self.engine.connect() as c, self.assertRaises(DBAPIError):
                c.execute(text(sql), {"f": self.grid})


class UncertaintyTest(P02Case):
    def test_twelve_months_with_one_factor(self):
        """Factor 10 %, readings exact: the year is 10 %, not 10 / sqrt(12) = 2.9 %."""
        self.post("user-a", f"/factors/{self.grid}/retirement", {"reason": "test"})
        self.post("admin-a", f"/factors/{self.grid}/retirement/approve", {})
        self.factor("grid-u", "electricity", "kWh", "0.5", "location", uncertainty_pct="10")
        for n in range(1, 13):
            self.month(n, quantity="1000", uncertainty_pct="0")
        run = self.calc()
        self.assertEqual(run["scope2_location_kg"], "6000.000000")
        total = run["uncertainty"]["scope2_location"]
        self.assertEqual((total["status"], D(total["uncertainty_pct"])), ("KNOWN", D(10)))
        again = self.calc()
        self.assertEqual((again["scope2_location_kg"], again["uncertainty"]), (run["scope2_location_kg"], run["uncertainty"]))

    def test_unknown_uncertainty_reaches_the_report_as_unknown(self):
        self.approved()  # the grid factor states no uncertainty
        rep = self.report(self.lock(self.calc())).json()
        total = rep["uncertainty"]["scope2_location"]
        self.assertEqual((total["status"], total["uncertainty_pct"]), ("UNKNOWN", None))
        self.assertTrue(total["unknown_sources"])
        self.assertIsNone(rep["combined_uncertainty_scope123"]["combined_uncertainty_pct"])

    def test_impossible_uncertainty_is_refused(self):
        self.assertEqual(self.activity(uncertainty_pct="-1").status_code, 422)
        self.assertEqual(self.activity(uncertainty_pct="1001").status_code, 422)


class EnergyTest(P02Case):
    def test_one_hundred_plus_fifty_minus_ten(self):
        """100 MWh bought + 50 MWh from the roof - 10 MWh sold = 140 MWh used. Emissions come from the 100 MWh only."""
        self.approved(quantity="100", unit="MWh", meter_ref="grid")
        self.approved(activity_type="onsite_renewable_generation", quantity="50", unit="MWh", meter_ref="roof")
        self.approved(activity_type="electricity_export", quantity="10", unit="MWh", meter_ref="export")
        run = self.calc()
        self.assertEqual(D(run["energy"]["electricity"]["used_kwh"]), D(140000))
        self.assertEqual(run["scope2_location_kg"], "50000.000000")
        rep = self.report(self.lock(run)).json()
        self.assertEqual(D(rep["energy_consumption"]["electricity"]["used_kwh"]), D(140000))
        self.assertEqual(len(rep["energy_consumption"]["records"]), 3)

    def test_more_exported_than_available_blocks_the_lock(self):
        self.approved(quantity="100", unit="kWh", meter_ref="grid")
        self.approved(activity_type="electricity_export", quantity="500", unit="kWh", meter_ref="export")
        run = self.calc()
        self.assertTrue(run["blocking"], run["energy"]["status"])
        self.assertEqual(run["energy"]["status"], "INCONSISTENT")
        self.lock(run, 409)

    def test_solar_meter_cannot_also_be_a_grid_meter(self):
        self.approved(activity_type="onsite_renewable_generation", quantity="50", unit="kWh", meter_ref="M1")
        res = self.activity(quantity="50", meter_ref="M1")
        self.assertEqual(res.status_code, 409)
        self.assertIn("never also bought", res.json()["detail"])


class Scope3Test(P02Case):
    def chain_factor(self, family, activity_type, unit, value, kind):
        return self.factor(family, activity_type, unit, value, "scope3", factor_kind=kind)

    def test_categories_add_up_and_the_gaps_are_named(self):
        """yarn 10 t x 3000 = 30,000 kg; category 3: 1000 L x 0.6 = 600 kg upstream diesel. The grid has no approved upstream
        or loss factor, so category 3 is PARTIAL and names both."""
        self.approved(quantity="1000", meter_ref="g")
        self.approved(activity_type="diesel", quantity="1000", unit="L", meter_ref="d")
        self.chain_factor("diesel-up", "diesel", "L", "0.6", "upstream_fuel")
        self.scope3()
        self.scope3(status=None, activity_description="buttons")
        run = self.calc()
        self.assertEqual(run["scope3_kg"], "30600.000000")
        cats = {c["category"]: c for c in run["scope3"]["categories"]}
        self.assertEqual(sum(D(c["emissions_kg"]) for c in cats.values() if c["emissions_kg"]), D(run["scope3_kg"]))
        self.assertEqual((cats["cat_1_purchased_goods"]["status"], cats["cat_1_purchased_goods"]["pending"]), ("PARTIAL", 1))
        self.assertEqual(cats["cat_3_fuel_energy_related"]["status"], "PARTIAL")
        self.assertEqual([(g["activity_type"], g["factor_kind"]) for g in run["scope3"]["category3"]["gaps"]],
                         [("electricity", "td_loss"), ("electricity", "upstream_energy")])
        self.assertEqual((cats["cat_6_business_travel"]["status"], cats["cat_6_business_travel"]["emissions_kg"]), ("NOT_RECORDED", None))
        self.lock(run, 409)  # the pending record must be decided first

    def test_typing_category_3_as_well_blocks(self):
        self.approved(activity_type="diesel", quantity="1000", unit="L", meter_ref="d")
        self.chain_factor("diesel-up", "diesel", "L", "0.6", "upstream_fuel")
        self.scope3(category="cat_3_fuel_energy_related")
        self.assertIn("CATEGORY3_COUNTED_TWICE", self.codes(self.calc()))

    def test_duplicates_are_refused_also_after_a_rejection(self):
        rec = self.scope3(status="reject")
        self.scope3()
        self.assertEqual(self.call("POST", "contrib-a", f"/scope3-records/{rec['id']}/submit").status_code, 409)
        self.call("POST", "contrib-a", "/scope3-records", {
            "period_id": self.period, "category": "cat_1_purchased_goods", "calculation_method": "average_data",
            "activity_description": "Cotton  YARN", "quantity": "1", "unit": "t", "factor_kgco2e_per_unit": "1",
            "factor_source": "x", "facility_id": self.fac}, 409)

    def test_registered_factor_its_unit_and_its_withdrawal(self):
        f = self.chain_factor("yarn", "scope3_activity", "kg", "3", "scope3_activity")
        body = {"factor_id": f, "factor_kgco2e_per_unit": None, "factor_source": None}
        self.scope3(**body)
        run = self.calc()
        self.assertEqual(run["scope3_kg"], "30000.000000")  # 10 t = 10,000 kg x 3
        self.post("user-a", f"/factors/{f}/retirement", {"reason": "withdrawn"})
        self.post("admin-a", f"/factors/{f}/retirement/approve", {})
        self.assertIn("SELECTED_FACTOR_NOT_APPROVED", self.codes(self.calc()))

    def test_dates_units_and_sources_are_required(self):
        base = {"period_id": self.period, "category": "cat_1_purchased_goods", "calculation_method": "average_data",
                "activity_description": "x", "quantity": "1", "unit": "t"}
        for bad in ({}, {"factor_kgco2e_per_unit": "1"}, {"factor_kgco2e_per_unit": "1", "factor_source": "  "},
                    {"factor_kgco2e_per_unit": "1", "factor_source": "s", "activity_start": "2024-12-01"},
                    {"factor_kgco2e_per_unit": "1", "factor_source": "s", "activity_end": "2026-01-01"},
                    {"factor_id": self.diesel}):
            with self.subTest(bad):
                self.call("POST", "contrib-a", "/scope3-records", {**base, **bad}, 422)

    def test_equity_share_needs_a_facility_or_a_statement(self):
        p = self.post("user-a", "/periods", {"name": "Equity", "start_date": "2025-01-01", "end_date": "2025-12-31",
                                             "boundary_method": "equity_share"})["id"]
        half = self.post("user-a", "/facilities", {"legal_entity_id": self.le, "name": "Joint", "country": "BD",
                                                   "grid_region": "TEST-GRID", "equity_share_pct": "40"})["id"]
        self.scope3(period_id=p, facility_id=half)
        self.scope3(period_id=p, facility_id=None, category="cat_6_business_travel")
        run = self.calc(p)
        self.assertEqual(self.codes(run), ["SCOPE3_SHARE_NOT_STATED"])
        self.assertEqual(run["scope3_kg"], "12000.000000")  # 30,000 kg x 40 %


class BaseYearTest(P02Case):
    def propose(self, **kw):
        return self.call("PUT", "user-a", "/base-year-policy", {"base_year_period_id": self.period, **kw})

    def policy(self, **kw):
        row = self.propose(base_year_scope1_tco2e="600", base_year_scope2_tco2e="400", evidence="2025 audit file", **kw).json()
        return self.post("admin-a", f"/base-year-policy/versions/{row['id']}/approve")

    def own(self, fac=None, **kw):
        return self.post("user-a", f"/facilities/{fac or self.fac}/ownership", {"equity_share_pct": "100", **kw})["id"]

    def change(self, status=None, **kw):
        return self.call("POST", "user-a", "/base-year-changes", {"reason": "contract", "evidence_ref": "deed 12", **GOOD, **kw}, status)

    def assessment(self):
        return self.call("GET", "viewer-a", "/base-year-policy/assessment", status=200).json()

    def test_policy_from_the_locked_report_needs_a_second_person(self):
        self.assertEqual(self.propose().status_code, 422)  # nothing locked, no figures
        self.assertEqual(self.propose(base_year_scope1_tco2e="1", base_year_scope2_tco2e="1").status_code, 422)  # no evidence
        self.approved()
        snap = self.lock(self.calc())
        row = self.propose().json()
        self.assertEqual((row["status"], row["source"], row["snapshot_id"], row["base_year_scope2_tco2e"]),
                         ("PENDING", "SNAPSHOT", snap["id"], "6.173000"))
        self.assertIsNone(self.call("GET", "viewer-a", "/base-year-policy", status=200).json())
        self.assertEqual(self.assessment()["status"], "NOT_SET")
        self.call("POST", "user-a", f"/base-year-policy/versions/{row['id']}/approve", status=403)
        self.assertEqual(self.propose().status_code, 409)
        self.post("admin-a", f"/base-year-policy/versions/{row['id']}/approve")
        self.assertEqual(self.assessment()["status"], "NO_CHANGES")
        shown = self.call("GET", "viewer-a", "/base-year-policy/versions", status=200).json()["items"][0]
        self.assertEqual(shown["methodology_version"], METHODOLOGY_VERSION)  # taken from the locked report's calculation

    def test_acquisition_to_restated_base_year(self):
        """Base 1000 t. A plant with 200 t in the base year is bought: 200 / 1000 = 20 %, over 5 %. New base 1200 t."""
        self.policy()
        self.assertEqual(self.assessment()["status"], "NO_CHANGES")
        bought = self.post("user-a", "/facilities", {"legal_entity_id": self.le, "name": "Bought", "country": "BD",
                                                     "grid_region": "TEST-GRID"})["id"]
        entry = self.own(bought, effective_from="2026-01-01")
        look = self.assessment()
        self.assertEqual((look["status"], [t["ownership_id"] for t in look["ownership_changes_not_assessed"]]), ("UNKNOWN", [entry]))

        self.change(422, kind="acquisition")  # must name the entry
        self.change(422, kind="divestment", ownership_id=entry)
        ch = self.change(201, kind="acquisition", ownership_id=entry).json()
        self.assertEqual((D(ch["share_before"]), D(ch["share_after"]), ch["effective_date"]), (0, 1, "2026-01-01"))
        self.change(409, kind="acquisition", ownership_id=entry)
        self.call("POST", "user-a", f"/facility-ownership/{entry}/void", {"reason": "x"}, 409)
        self.call("POST", "user-a", f"/base-year-changes/{ch['id']}/approve", {}, 403)
        self.call("POST", "user-a", "/base-year-restatements", {"reason": "too early"}, 409)
        self.post("admin-a", f"/base-year-changes/{ch['id']}/approve", {})
        look = self.assessment()
        self.assertEqual((look["status"], look["cumulative_pct"], look["recalculated_total_tco2e"]),
                         ("RECALCULATION_REQUIRED", "20.000", "1200.000"))

        req = self.post("user-a", "/base-year-restatements", {"reason": "Plant bought"})
        self.call("POST", "user-a", "/base-year-restatements", {"reason": "again"}, 409)
        self.call("POST", "user-a", f"/base-year-restatements/{req['id']}/approve", {}, 403)
        self.post("admin-a", f"/base-year-restatements/{req['id']}/approve", {"comment": "checked"})
        now = self.call("GET", "viewer-a", "/base-year-policy", status=200).json()
        self.assertEqual((now["version"], now["source"], D(now["base_year_scope1_tco2e"]), D(now["base_year_scope2_tco2e"])),
                         (2, "RESTATEMENT", 700, 500))
        old = self.call("GET", "viewer-a", "/base-year-policy/versions", status=200).json()["items"]
        self.assertEqual([(v["version"], v["status"], D(v["base_year_scope1_tco2e"])) for v in old],
                         [(2, "APPROVED", 700), (1, "SUPERSEDED", 600)])
        self.assertEqual({v["methodology_version"] for v in old}, {None})  # typed-in figures do not claim a method
        self.assertEqual(self.assessment()["status"], "NO_CHANGES")  # applied once, not again

    def test_small_changes_add_up_and_opposite_ones_do_not_hide(self):
        """+3 % and -3 %: each is under 5 %. Together they move 6 % gross, 0 % net."""
        self.policy()
        for n, v in enumerate(("30", "-30")):
            ch = self.change(201, kind="data_correction", effective_date=f"2026-0{n + 1}-01", scope1_tco2e=v, scope2_tco2e="0").json()
            self.post("admin-a", f"/base-year-changes/{ch['id']}/approve", {})
        look = self.assessment()
        self.assertEqual((look["status"], look["gross_pct"], look["net_pct"]), ("RECALCULATION_REQUIRED", "6.000", "0.000"))

    def test_unknown_emissions_stay_unknown(self):
        self.policy()
        ch = self.change(201, kind="insourcing", effective_date="2026-01-01", scope1_tco2e="1", scope2_tco2e=None).json()
        self.post("admin-a", f"/base-year-changes/{ch['id']}/approve", {})
        self.assertEqual(self.assessment()["status"], "UNKNOWN")
        self.call("POST", "user-a", "/base-year-restatements", {"reason": "r"}, 409)

    def test_several_ownership_changes_and_a_sale(self):
        """Equity share 40 -> 55 % in 2026, sold in 2027. Base-year emissions 200 t: +30 t, then -110 t."""
        p = self.post("user-a", "/periods", {"name": "EQ", "start_date": "2025-01-01", "end_date": "2025-12-31",
                                             "boundary_method": "equity_share"})["id"]
        self.policy(base_year_period_id=p)
        self.own(effective_from="2024-01-01", effective_to="2025-12-31", equity_share_pct="40")
        second = self.own(effective_from="2026-01-01", effective_to="2026-12-31", equity_share_pct="55")
        found = self.assessment()["ownership_changes_not_assessed"]
        self.assertEqual([(t["effective_date"], D(t["share_before"]), D(t["share_after"])) for t in found],
                         [("2026-01-01", D("0.4"), D("0.55")), ("2027-01-01", D("0.55"), D(0))])
        for kind in ("equity_share_change", "divestment"):
            ch = self.change(201, kind=kind, ownership_id=second).json()
            self.post("admin-a", f"/base-year-changes/{ch['id']}/approve", {})
        look = self.assessment()
        self.assertEqual((look["net_change_tco2e"], look["gross_pct"], look["ownership_changes_not_assessed"]), ("-80.000", "14.000", []))

    def test_new_figures_cannot_hide_an_open_change(self):
        self.policy()
        self.change(201, kind="data_correction", effective_date="2026-01-01")
        self.assertEqual(self.propose(base_year_scope1_tco2e="700", base_year_scope2_tco2e="500", evidence="x").status_code, 409)
        # The threshold may still change: the figures stay the same.
        self.assertEqual(self.propose(base_year_scope1_tco2e="600", base_year_scope2_tco2e="400", evidence="x",
                                      significance_threshold_pct="10").status_code, 200)

    def test_restatement_request_goes_stale_when_a_change_is_added(self):
        self.policy()
        first = self.change(201, kind="data_correction", effective_date="2026-01-01").json()
        self.post("admin-a", f"/base-year-changes/{first['id']}/approve", {})
        req = self.post("user-a", "/base-year-restatements", {"reason": "r"})
        second = self.change(201, kind="methodology_change", effective_date="2026-02-01").json()
        self.post("admin-a", f"/base-year-changes/{second['id']}/approve", {})
        self.call("POST", "admin-a", f"/base-year-restatements/{req['id']}/approve", {}, 409)
        self.post("admin-a", f"/base-year-restatements/{req['id']}/reject", {"comment": "ask again"})

    def test_report_states_the_base_year_and_a_change_makes_the_run_stale(self):
        self.policy()
        self.approved()
        run = self.calc()
        self.assertEqual(run["base_year"]["status"], "NO_CHANGES")
        self.change(201, kind="data_correction", effective_date="2026-01-01")
        self.lock(run, 409)
        rep = self.report(self.lock(self.calc())).json()
        self.assertEqual((rep["base_year"]["policy"]["version"], rep["base_year"]["pending_changes"]), (1, 1))

    def test_other_organization_sees_and_decides_nothing(self):
        row = self.propose(base_year_scope1_tco2e="1", base_year_scope2_tco2e="1", evidence="e").json()
        self.call("POST", "user-b", f"/base-year-policy/versions/{row['id']}/approve", {}, 404)
        self.assertEqual(self.call("GET", "user-b", "/base-year-policy/versions", status=200).json()["total"], 0)


class BoundaryAndHistoryTest(P02Case):
    def test_joint_financial_control_consolidates_the_share(self):
        p = self.post("user-a", "/periods", {"name": "FC", "start_date": "2025-01-01", "end_date": "2025-12-31",
                                             "boundary_method": "financial_control"})["id"]
        fac = self.post("user-a", "/facilities", {"legal_entity_id": self.le, "name": "JV", "country": "BD",
                                                  "grid_region": "TEST-GRID", "equity_share_pct": "30",
                                                  "joint_financial_share_pct": "50"})["id"]
        self.approved(period_id=p, facility_id=fac, quantity="1000")
        self.assertEqual(self.calc(p)["scope2_location_kg"], "250.000000")

    def test_verify_recalculates_the_locked_report_from_its_own_lines(self):
        self.approved()
        self.scope3()
        self.lock(self.calc())
        out = self.call("GET", "user-a", "/audit-events/verify", status=200).json()
        rep = out["locked_reports"][0]
        self.assertEqual((out["valid"], rep["figures_reproduced"], rep["figures_that_differ"]), (True, True, []))
        self.assertGreater(rep["figures_checked"], 5)

    def test_rejected_record_cannot_come_back_beside_its_replacement(self):
        """P02 defect: a rejected record does not block others, and submitting it again was not checked."""
        rec = self.activity().json()
        self.post("contrib-a", f"/activities/{rec['id']}/submit")
        self.post("user-a", f"/activities/{rec['id']}/reject", {"comment": "wrong bill"})
        self.approved()
        self.call("POST", "contrib-a", f"/activities/{rec['id']}/submit", status=409)

    def test_idempotency_key_is_for_one_entry(self):
        a = self.activity(idempotency_key="k").json()
        self.assertEqual(self.activity(idempotency_key="k").json()["id"], a["id"])
        self.assertEqual(self.activity(idempotency_key="k", quantity="1").status_code, 409)

    def test_revision_comparison_shows_energy(self):
        self.approved()
        self.lock(self.calc())
        req = self.post("admin-a", f"/periods/{self.period}/restatement-requests", {"reason": "February was missing"})
        self.post("user-a", f"/restatement-requests/{req['id']}/approve", {})
        self.month(2, quantity="1000")
        self.lock(self.calc())
        cmp_ = self.call("GET", "viewer-a", f"/periods/{self.period}/revisions/compare", status=200).json()
        energy = next(v for k, v in cmp_["deltas"].items() if "energy" in k or "mwh" in k)
        self.assertEqual((D(energy["from"]), D(energy["to"])), (D("12.345"), D("13.345")))


del _Base
if __name__ == "__main__":
    unittest.main()

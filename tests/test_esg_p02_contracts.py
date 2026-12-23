"""Whole results of the P02 engines, worked out by hand. The other engine tests look at single figures; here every field
that a report, an export or an auditor reads is compared. The working is next to each expected value. Pure: no database."""
import copy
import datetime as dt
import sys
import unittest
from decimal import Decimal as D
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_esg_p02_engines import END, FAC, START, acc, act, base_year, codes, energy, factor, replay, run, scope3, unc  # noqa: E402

IPCC = "IPCC 2006 Guidelines Vol. 2 Ch. 1 Table 1.2"
HALF = acc.Facility("H", "R", True, True, D(50))


class Contract(unittest.TestCase):
    def same(self, got, want):
        """Field by field: a diff of two whole results takes seconds and hides the field that differs."""
        self.assertEqual(sorted(got), sorted(want))
        for key in want:
            if got[key] != want[key]:
                self.fail(f"{key}: got {got[key]!r}, want {want[key]!r}")


class UncertaintyContract(Contract):
    def lines(self):
        s = unc.source
        return [(D(1000), [s("a", "activity_data", D(1000), D(5), "x"), s("F", "emission_factor", D(1000), D(10), "x")]),
                (D(500), [s("d", "activity_data", D(500), D(2), "x"), s("F", "emission_factor", D(500), D(10), "x")]),
                (D(500), [s("b", "activity_data", D(500), D(2), "x")])]

    def test_known(self):
        # a 50; d 10; b 10; F 100 + 50 = 150 kg. sqrt(150^2 + 50^2 + 10^2 + 10^2) = 158.745079 kg of 2000 kg
        self.same(unc.propagate(self.lines()), {
            "status": "KNOWN", "uncertainty_pct": D("7.94"), "known_sources_pct": D("7.94"), "upper_bound_pct": D("11.00"),
            "interval": {"low_kg": D("1841.254921"), "high_kg": D("2158.745079"), "distribution": "normal"},
            "coverage_pct": D("100.00"), "lines_without_uncertainty": 0, "unknown_sources": [],
            "largest_sources": [{"source": "F", "kind": "emission_factor", "effect_pct": D("7.50")},
                                {"source": "a", "kind": "activity_data", "effect_pct": D("2.50")},
                                {"source": "b", "kind": "activity_data", "effect_pct": D("0.50")}]})

    def test_unknown(self):
        # 2000 of 3000 kg have every source: 66.67 %. The known part is 158.745079 / 3000 = 5.29 %
        lines = self.lines() + [(D(600), [unc.source("c", "heating_value", D(600), None, "not known")]), (D(400), [])]
        got = unc.propagate(lines)
        self.same(got, {
            "status": "UNKNOWN", "uncertainty_pct": None, "known_sources_pct": D("5.29"), "upper_bound_pct": None,
            "interval": None, "coverage_pct": D("66.67"), "lines_without_uncertainty": 2,
            "unknown_sources": [{"source": "c", "kind": "heating_value"}],
            "largest_sources": [{"source": "F", "kind": "emission_factor", "effect_pct": D("5.00")},
                                {"source": "a", "kind": "activity_data", "effect_pct": D("1.67")},
                                {"source": "b", "kind": "activity_data", "effect_pct": D("0.33")}]})

    def test_nothing_to_assess(self):
        for lines in ([], [(D(0), [])]):
            self.assertEqual(unc.propagate(lines), {
                "status": "NOT_APPLICABLE", "uncertainty_pct": None, "known_sources_pct": None, "upper_bound_pct": None,
                "interval": None, "coverage_pct": None, "lines_without_uncertainty": 0, "unknown_sources": [],
                "largest_sources": []})

    def test_a_source_and_its_rounding(self):
        # 0.00001 kg x 25 % = 0.0000025 kg, rounded half up
        self.assertEqual(unc.source("k", "activity_data", D("0.00001"), D(25), "stated"), {
            "source": "k", "kind": "activity_data", "pct": D(25), "basis": "stated", "effect_kg": D("0.000003")})
        self.assertEqual(unc.propagate([(D(2000), [unc.source("k", "x", D(2000), D("0.125"), "")])])["uncertainty_pct"], D("0.13"))
        self.assertEqual(unc.interval(D("0.000005"), D(50))["low_kg"], D("0.000003"))  # 0.0000025
        self.assertEqual(unc.interval(D("0.00001"), D(25))["high_kg"], D("0.000013"))  # 0.0000125

    def test_messages_say_what_is_wrong(self):
        with self.assertRaisesRegex(unc.UncertaintyError, "^Uncertainty must be between 0 and 1000 %, not -1$"):
            unc.check_pct(D(-1))
        with self.assertRaisesRegex(unc.UncertaintyError, "^Correlation of a and b must be between -1 and 1, not 2$"):
            unc.combine({"a": D(1), "b": D(1)}, {("a", "b"): D(2)})
        with self.assertRaisesRegex(unc.UncertaintyError, "^The stated correlations contradict each other$"):
            unc.combine({k: D(1) for k in "abc"}, {p: D(-1) for p in (("a", "b"), ("b", "c"), ("a", "c"))})


class BaseYearContract(Contract):
    BASE = {"scope1": D(600), "scope2": D(400), "scope3": None}

    def test_three_changes(self):
        """+50.0025 (bought), -20 (sold), +15 (equity 40 -> 55 % of 100 t). Gross 85.0025 t = 8.5 %, net 45.0025 t = 4.5 %."""
        changes = [base_year.Change("a", "acquisition", {"scope1": D("40.0025"), "scope2": D(10)}),
                   base_year.Change("b", "divestment", {"scope1": D(20), "scope2": D(0)}, D(1), D(0)),
                   base_year.Change("c", "equity_share_change", {"scope1": D(100), "scope2": D(0)}, D("0.4"), D("0.55"))]
        want = {
            "standard": "GHG Protocol Corporate Standard, chapter 5", "status": "RECALCULATION_REQUIRED",
            "recalculation_required": True, "cumulative_basis": "gross", "threshold_pct": D(5),
            "base_year_tco2e": D(1000), "cumulative_tco2e": D("85.003"), "cumulative_pct": D("8.500"),
            "gross_pct": D("8.500"), "net_pct": D("4.500"), "net_change_tco2e": D("45.003"),
            "changes": [{"change_id": "a", "kind": "acquisition", "by_scope": {"scope1": D("40.003"), "scope2": D(10)}, "delta_tco2e": D("50.003")},
                        {"change_id": "b", "kind": "divestment", "by_scope": {"scope1": D(-20), "scope2": D(0)}, "delta_tco2e": D(-20)},
                        {"change_id": "c", "kind": "equity_share_change", "by_scope": {"scope1": D(15), "scope2": D(0)}, "delta_tco2e": D(15)}],
            "unknown": [], "recalculated": {"scope1": D("635.003"), "scope2": D(410)}, "recalculated_total_tco2e": D("1045.003")}
        self.same(base_year.assess(self.BASE, changes, D(5)), want)
        self.same(base_year.assess(self.BASE, changes, D(5), "net"), {
            **want, "status": "BELOW_THRESHOLD", "recalculation_required": False, "cumulative_basis": "net",
            "cumulative_tco2e": D("45.003"), "cumulative_pct": D("4.500")})

    def test_limits_and_messages(self):
        self.assertEqual(base_year.assess(self.BASE, [], D("0.5"))["status"], "NO_CHANGES")
        small = base_year.assess({"scope1": D("0.5")}, [base_year.Change("a", "merger", {"scope1": D("0.01")})], D(5))
        self.assertEqual((small["status"], small["cumulative_pct"]), ("BELOW_THRESHOLD", D(2)))
        empty = base_year.assess({}, [], D(5))
        self.assertEqual((empty["status"], empty["base_year_tco2e"], empty["cumulative_pct"]), ("NO_CHANGES", D(0), None))
        with self.assertRaisesRegex(ValueError, "^The significance threshold must be above 0 %$"):
            base_year.assess(self.BASE, [], D(0))
        with self.assertRaisesRegex(ValueError, "^Unknown cumulative basis 'sum'$"):
            base_year.assess(self.BASE, [], D(5), "sum")
        with self.assertRaisesRegex(ValueError, "^Unknown change 'party'$"):
            base_year.assess(self.BASE, [base_year.Change("a", "party", {})], D(5))


def issue(code, kind, detail, status="INCOMPLETE", fid="F1"):
    return {"code": code, "facility_id": fid, "activity_type": kind, "detail": detail, "status": status,
            "blocking": status == "INCONSISTENT"}


class EnergyContract(Contract):
    def balance(self, rows, method="operational_control", facs=(FAC, HALF), **kw):
        return energy.balance(list(rows), {f.id: f for f in facs}, method, START, END, **kw)

    def test_two_sites(self):
        """Site H is held at 50 %. Site F1 burns gas without a heating value, so the total energy is not known.
        H, electricity: (1000.005 + 3000) x 0.5 = 2000.0025 bought + 200 solar + 400 generated - 50 sold = 2550.0025 kWh
        H, diesel: 200 L x 43.0 MJ/kg x 0.845 kg/L = 7.267 GJ x 0.5 = 3.6335 GJ; generator output 400 kWh = 1.44 GJ
        H, energy: 3.6335 + 15 steam - 2 heat sold + (2000.0025 + 200 - 50) x 0.0036 = 24.373509 GJ = 6.770419 MWh"""
        on_h = dict(fac="H")
        summer = dt.date(2025, 6, 30)
        rows = [act("e1", q="1000.005", end=summer, meter_ref="M", **on_h), act("e2", q="3000", start=dt.date(2025, 7, 1), meter_ref="M", **on_h),
                act("s1", "onsite_renewable_generation", "400", meter_ref="PV", **on_h),
                act("x1", "electricity_export", "100", meter_ref="X", **on_h),
                act("d1", "diesel", "100", generator_ref="G1", **on_h), act("d2", "diesel", "100", generator_ref="G1", **on_h),
                act("o1", "captive_generation_output", "300", generator_ref="G1", meter_ref="O", end=summer, **on_h),
                act("o2", "captive_generation_output", "500", generator_ref="G1", meter_ref="O", start=dt.date(2025, 7, 1), **on_h),
                act("st1", "purchased_steam", "10", **on_h), act("st2", "purchased_steam", "20", **on_h), act("h1", "heat_export", "4", **on_h),
                act("c1", "storage_charge", "40", meter_ref="B1", **on_h), act("c2", "storage_discharge", "30", meter_ref="B2", **on_h),
                act("g", "natural_gas", "100"),
                act("a0", fac="nowhere"), act("a1", q="7", generator_ref="G1", **on_h), act("a2", "refrigerant", "1")]
        certificates = [acc.Instrument(i, "H", "energy_attribute_certificate", f"REC-{i}", "R", D(1), D(0), START, END) for i in "zy"]
        kwh = {"purchased_kwh": D("2000.003"), "onsite_renewable_kwh": D(200), "captive_output_kwh": D(400), "export_kwh": D(50),
               "storage_charge_kwh": D(20), "storage_discharge_kwh": D(15), "used_kwh": D("2550.003"), "storage_net_kwh": D(5)}
        everything = ["captive_output_kwh", "export_kwh", "onsite_renewable_kwh", "purchased_kwh", "storage_charge_kwh", "storage_discharge_kwh"]
        on_site = {"electricity": kwh, "electricity_recorded": everything, "non_renewable_fuel_gj": D("3.634"),
                   "renewable_biomass_gj": D(0), "steam_purchased_gj": D(15), "heat_purchased_gj": D(0), "heat_export_gj": D(2),
                   "electricity_purchased_gj": D("7.200"), "onsite_renewable_generation_gj": D("0.720"), "electricity_export_gj": D("0.180"),
                   "total_energy_gj": D("24.374"), "total_energy_mwh": D("6.770"), "known_energy_gj": D("24.374")}
        nothing = {**{k: D(0) for k in on_site}, "electricity": {k: D(0) for k in kwh}, "electricity_recorded": [],
                   "total_energy_gj": None, "total_energy_mwh": None}
        self.same(self.balance(rows, "equity_share", instruments=tuple(certificates)), {
            "version": "carbonos-energy-2", "standard": "GRI 302-1 (net calorific value basis)", "status": "INCOMPLETE",
            "source_citation": f"{IPCC} (net calorific values); approved gas heating-value certificates",
            **on_site, "total_energy_gj": None, "total_energy_mwh": None,
            "equation": "2000.003 bought + 200.000 on-site renewable + 400.000 own generators - 50.000 exported = 2550.003 kWh used",
            "by_facility": [{"facility_id": "F1", "status": "INCOMPLETE", **nothing}, {"facility_id": "H", "status": "COMPLETE", **on_site}],
            "generators": [{"facility_id": "H", "generator_ref": "G1", "output_kwh": D(400), "fuel_gj": D("3.634"),
                            "conversion_loss_gj": D("2.194"), "efficiency_pct": D("39.631")}],
            "attributes": [{"instrument_id": i, "facility_id": "H", "type": "energy_attribute_certificate", "ref": f"REC-{i}", "mwh": D(1)} for i in "yz"],
            "issues": [issue("MISSING_HEATING_VALUE", "natural_gas", "Record g: gas volume without a heating value, so its energy is not known"),
                       issue("NO_PURCHASED_ELECTRICITY_RECORD", "electricity", "No bought electricity is recorded. If the site has a grid connection, its bills are missing")],
            "assumptions": [{"fuel": "diesel", "ncv_mj_per_kg": D("43.0"), "density_kg_per_l": D("0.845"), "source": IPCC}],
            "records": ["a2", "c1", "c2", "d1", "d2", "e1", "e2", "g", "h1", "o1", "o2", "s1", "st1", "st2", "x1"],
            "uses_default_gas_ncv": False})

    def test_what_each_issue_says(self):
        day = lambda m, d: dt.date(2025, m, d)
        bought = act("a", q="10", meter_ref="M")
        solar = lambda q: act("s", "onsite_renewable_generation", q, meter_ref="PV")
        hv = acc.HeatingValue(D(40), D("0.9"), "15 C", "Table 9", is_default=True)
        loss = "Generator {}: fuel and output are not both recorded, so its loss is not known"
        for rows, want in (
            ([bought, act("x", "electricity_export", "30", meter_ref="X")],
             [issue("EXPORT_EXCEEDS_SUPPLY", "electricity_export", "30.000 kWh exported, but only 10.000 kWh bought and generated", "INCONSISTENT")]),
            ([bought, act("x", "electricity_export", "10", meter_ref="X")], []),
            ([bought, solar("0.5"), act("x", "electricity_export", "10", meter_ref="X")], []),
            ([bought, act("c", "storage_charge", "30", meter_ref="B")],
             [issue("STORAGE_EXCEEDS_SUPPLY", "storage_charge", "Storage keeps 30.000 kWh, more than the 10.000 kWh the site uses", "INCONSISTENT")]),
            ([bought, act("c", "storage_charge", "10", meter_ref="B")], []),
            ([bought, act("c", "storage_charge", "2", meter_ref="B"), act("d", "storage_discharge", "5", meter_ref="C")],
             [issue("STORAGE_DISCHARGE_EXCEEDS_CHARGE", "storage_discharge",
                    "3.000 kWh more discharged than charged: true only if the storage was fuller at the start")]),
            ([bought, act("f", "diesel", "1", generator_ref="G1"), act("o", "captive_generation_output", "100", generator_ref="G1", meter_ref="O")],
             [issue("GENERATION_EXCEEDS_FUEL", "captive_generation_output",
                    "Generator G1: 0.360 GJ of electricity from 0.036 GJ of fuel", "INCONSISTENT")]),
            ([bought, act("f", "diesel", "1", generator_ref="G1")], [issue("GENERATION_LOSS_UNKNOWN", "captive_generation_output", loss.format("G1"))]),
            ([bought, act("o", "captive_generation_output", "1", meter_ref="O")],
             [issue("GENERATION_LOSS_UNKNOWN", "captive_generation_output", loss.format("not named"))]),
            ([bought, act("g", "natural_gas", "1", heating_value=hv)],
             [issue("DEFAULT_HEATING_VALUE", "natural_gas", "Record g uses a declared default (Table 9)", "COMPLETE")]),
            ([act("a", meter_ref="M", start=day(1, 2), end=day(3, 31)), act("b", meter_ref="M", start=day(5, 1), end=day(12, 30))],
             [issue("METERING_GAP", "electricity", "Meter M: no record for 2025-01-01 to 2025-01-01, 2025-04-01 to 2025-04-30, 2025-12-31 to 2025-12-31")]),
            ([act("a", end=day(11, 30))], [issue("METERING_GAP", "electricity", "Meter not named: no record for 2025-12-01 to 2025-12-31")]),
            ([bought, act("u", start=day(1, 1), end=day(1, 31))],
             [issue("POSSIBLE_DOUBLE_COUNT", "electricity", "Record u names no meter and overlaps meter M (1 overlap(s)): "
                                                            "state the meter so that both can be checked")]),
        ):
            with self.subTest([r.id + " " + r.activity_type for r in rows]):
                out = self.balance(rows)
                self.assertEqual(out["issues"], want)
                worst = {i["status"] for i in want}
                self.assertEqual(out["status"], next((s for s in ("INCONSISTENT", "INCOMPLETE") if s in worst), "COMPLETE"))
        # A shared day is an overlap; the next day is not.
        with_meter = act("m", meter_ref="M", start=day(1, 31))
        for last, clash in ((31, True), (30, False)):
            found = codes(self.balance([act("u", end=day(1, last)), with_meter])["issues"])
            self.assertEqual("POSSIBLE_DOUBLE_COUNT" in found, clash)

    def test_ownership_on_the_edge_of_the_year(self):
        held = lambda a, b: acc.FacilityOwnershipPeriod("F1", a, b, True, True, D(100))
        last_day = self.balance([act("a", start=END, meter_ref="M")], ownership=(held(END, None),))
        self.assertEqual(last_day["issues"], [])
        first_day = self.balance([act("a", end=START, meter_ref="M")], ownership=(held(dt.date(2024, 1, 1), START),))
        self.assertEqual(first_day["issues"], [])
        with self.assertRaisesRegex(ValueError, "^Unknown boundary method 'x'$"):
            self.balance([], "x")


class ScopeThreeContract(Contract):
    FACS = {"F1": FAC, "JV": acc.Facility("JV", "R", False, False, D(40)), "NONE": acc.Facility("NONE", "R", False, False, D(0))}

    def rec(self, id, category="cat_1_purchased_goods", q="100", **kw):
        base = dict(method="average_data", description=id, unit="kg", start=START, end=END, factor_value=D("2.5"),
                    factor_source="Report X", gwp_basis="AR6", uncertainty_pct=D(20), share_note="Stated")
        return scope3.Record(id=id, category=category, quantity=D(q), **{**base, **kw})

    def chain(self, id, kind, activity, value, unit=None, **kw):
        return acc.Factor(id, 1, id, activity, unit or acc.canonical_unit(activity), D(value), "R", kw.pop("gwp", "AR6"), "scope3",
                          dt.date(2020, 1, 1), kind=kind, uncertainty_pct=kw.pop("pct", D(10)), **kw)

    STEEL = acc.Factor("st", 3, "steel", "scope3", "t", D(2000), "GLOBAL", "AR6", "scope3", START, END, kind="scope3_activity",
                       uncertainty_pct=D(10))

    def calc(self, records, activities=(), factors=(), method="equity_share", **kw):
        return scope3.calculate(list(records), list(activities), self.FACS, list(factors), method, "AR6", **kw)

    def test_a_whole_result(self):
        """a 1000 kg x 2.5 x 40 % = 1000; b 500 kg = 0.5 t x 2000 = 1000; c 400 x 0.2 = 80; d has no equity: outside.
        Category 3 from electricity 1000 kWh and 100 kWh x 40 %: x 0.1 = 100 + 4, x 0.05 = 50 + 2. Diesel (50 + 50 x 40 % = 70 L)
        has no approved factor. Total 2236 kg."""
        records = [self.rec("d", facility_id="NONE"), self.rec("a", q="1000", facility_id="JV", method="supplier_specific"),
                   self.rec("b", q="500", factor_id="st", factor_value=None, uncertainty_pct=D(3)),
                   self.rec("c", "cat_6_business_travel", "400", factor_value=D("0.2"), factor_source="Km table", uncertainty_pct=None, gwp_basis=None)]
        activities = [act("e", meter_ref="M"), act("j", q="100", fac="JV"), act("f", "diesel", "50"), act("g", "diesel", "50", fac="JV"),
                      act("a0", fac="nowhere"), act("a1", q="5", generator_ref="G"), act("a2", "refrigerant", "1")]
        up, td = self.chain("up", "upstream_energy", "electricity", "0.1"), self.chain("td", "td_loss", "electricity", "0.05")
        out = self.calc(records, activities, [self.STEEL, up, td, factor()], pending={"cat_6_business_travel": 1}, excluded={"cat_5_waste_generated": 2})
        self.assertEqual((out["status"], out["total_kg"], out["blocking"]), ("INCLUDED", D(2236), False))
        self.assertEqual(out["by_method_kg"], {"supplier_specific": D(1000), "average_data": D(1236)})
        self.assertEqual(out["by_facility_kg"], {"JV": D(1006), "organization": D(1080), "F1": D(150)})
        self.assertEqual(out["supplier_specific_share_pct"], D("44.72"))
        self.assertEqual(out["category3"], {"derived": True, "gaps": [
            {"activity_type": "diesel", "factor_kind": "upstream_fuel", "quantity": D(70), "unit": "L"}]})
        self.assertEqual(out["outside_boundary"], [{"record_id": "d", "category": "cat_1_purchased_goods", "facility_id": "NONE",
                                                    "reason": "Facility outside equity_share boundary"}])
        self.assertEqual(out["exceptions"], [{"code": "SCOPE3_GWP_BASIS_NOT_STATED", "record_id": "c", "scope": "3", "blocking": False,
                                              "detail": "The factor's GWP basis is not stated; the report uses AR6"}])
        cats = {c["category"]: c for c in out["categories"]}
        spread = {k: cats[k].pop("uncertainty") for k in cats}
        # Category 1: typed factor 200, register factor 100, quantity of b 30 kg: sqrt(200^2 + 100^2 + 30^2) = 225.61 of 2000 kg
        self.assertEqual(spread["cat_1_purchased_goods"]["uncertainty_pct"], D("11.28"))
        # Category 3: records 3 and 0.12, factors 10.4 and 5.2: sqrt(144.2144) = 12.009 of 156 kg
        self.assertEqual(spread["cat_3_fuel_energy_related"]["uncertainty_pct"], D("7.70"))
        self.assertEqual((spread["cat_6_business_travel"]["status"], spread["cat_5_waste_generated"]), ("UNKNOWN", None))
        self.assertEqual(out["uncertainty"]["status"], "UNKNOWN")
        row = lambda name, status, kg, approved=0, pending=0, excluded=0: {
            "category": name, "title": scope3.CATEGORIES[name], "approved": approved, "pending": pending, "excluded": excluded,
            "status": status, "emissions_kg": kg}
        self.assertEqual(cats["cat_1_purchased_goods"], row("cat_1_purchased_goods", "CALCULATED", D(2000), 2))
        self.assertEqual(cats["cat_3_fuel_energy_related"], row("cat_3_fuel_energy_related", "PARTIAL", D(156), 4))
        self.assertEqual(cats["cat_5_waste_generated"], row("cat_5_waste_generated", "EXCLUDED", None, excluded=2))
        self.assertEqual(cats["cat_6_business_travel"], row("cat_6_business_travel", "PARTIAL", D(80), 1, 1))
        self.assertEqual(cats["cat_7_employee_commuting"], row("cat_7_employee_commuting", "NOT_RECORDED", None))

        lines = {l["record_id"] or l["factor_ref"] + l["activity_id"]: l for l in out["lines"]}
        self.assertEqual(sorted(lines), ["a", "b", "c", "td v1 (td_loss)e", "td v1 (td_loss)j", "up v1 (upstream_energy)e", "up v1 (upstream_energy)j"])
        self.same(lines["a"], {
            "category": "cat_1_purchased_goods", "record_id": "a", "activity_id": None, "facility_id": "JV", "method": "supplier_specific",
            "factor_id": None, "factor_ref": "Report X", "quantity": D(1000), "unit": "kg", "factor_value": D("2.5"), "inclusion_share": D("0.4"),
            "emissions_kg": D(1000), "formula": "1000 kg × 2.5 kgCO2e/kg × 0.4 share = 1000.000000 kgCO2e",
            "uncertainty_sources": [{"source": "scope3_factor:reportx/2.5/kg", "kind": "scope3_record", "pct": D(20), "basis": "Report X", "effect_kg": D(200)}]})
        b = lines["b"]
        self.assertEqual((b["factor_id"], b["factor_ref"], b["factor_value"], b["facility_id"], b["inclusion_share"]), ("st", "steel v3", D(2), None, D(1)))
        self.assertEqual(b["uncertainty_sources"], [
            {"source": "factor:steel", "kind": "emission_factor", "pct": D(10), "basis": "steel v3", "effect_kg": D(100)},
            {"source": "activity:b", "kind": "activity_data", "pct": D(3), "basis": "stated on the record", "effect_kg": D(30)}])
        self.assertEqual(lines["c"]["uncertainty_sources"][0] | {"source": ""}, {"source": "", "kind": "scope3_record", "pct": None, "basis": "not known", "effect_kg": None})
        j = lines["td v1 (td_loss)j"]
        self.same({k: v for k, v in j.items() if k != "uncertainty_sources"}, {
            "category": "cat_3_fuel_energy_related", "record_id": None, "activity_id": "j", "facility_id": "JV", "method": "average_data",
            "factor_id": "td", "factor_ref": "td v1 (td_loss)", "quantity": D(100), "unit": "kWh", "factor_value": D("0.05"),
            "inclusion_share": D("0.4"), "emissions_kg": D(2), "formula": "100 kWh × 0.05 kgCO2e/kWh × 0.4 share = 2.000000 kgCO2e"})
        self.assertEqual(j["uncertainty_sources"], [
            {"source": "activity:j", "kind": "activity_data", "pct": D(2), "basis": "CarbonOS default for metered data", "effect_kg": D("0.04")},
            {"source": "factor:td", "kind": "emission_factor", "pct": D(10), "basis": "approved factor td v1", "effect_kg": D("0.2")}])

    def test_a_refused_record_stops_nothing_and_is_explained(self):
        ex = lambda code, rid, detail: {"code": code, "record_id": rid, "scope": "3", "blocking": True, "detail": detail}
        first = self.rec("a", source_ref="INV", description="yarn", end=dt.date(2025, 6, 30))
        records = [first, acc.replace(first, id="b", start=dt.date(2025, 6, 30), end=END),  # one shared day
                   self.rec("c", category="cat_99"), self.rec("d", method="guess"), self.rec("e", facility_id="F1", category="cat_14_franchises"),
                   self.rec("f", factor_id="st", end=dt.date(2026, 1, 1)), self.rec("g", factor_id="st", unit="km"),
                   self.rec("h", factor_id="gone"), self.rec("i", share_note=None), self.rec("k", uncertainty_pct=D(-1), description="k", factor_source="Y"),
                   self.rec("z", "cat_6_business_travel")]
        out = self.calc(records, factors=[self.STEEL])
        self.assertEqual(out["total_kg"], D(750))  # a, k and z: 250 kg each
        found = {e["record_id"]: e for e in out["exceptions"]}
        self.assertEqual(len(found), len(out["exceptions"]))
        self.assertEqual(found["b"], ex("DUPLICATE_SCOPE3_RECORD", "b", "Same activity, facility, source and dates as a"))
        self.assertEqual(found["c"], ex("UNKNOWN_SCOPE3_CATEGORY", "c", "cat_99 / average_data"))
        self.assertEqual(found["d"], ex("UNKNOWN_SCOPE3_METHOD", "d", "cat_1_purchased_goods / guess"))
        self.assertEqual(found["e"], ex("SCOPE3_FACILITY_INSIDE_BOUNDARY", "e", "This facility is in the organizational boundary, so its "
                                        "emissions are Scope 1 and 2, not this category"))
        self.assertEqual(found["f"], ex("SELECTED_FACTOR_NOT_APPLICABLE", "f", "steel v3 is valid from 2025-01-01 to 2025-12-31"))
        self.assertEqual((found["g"]["code"], "km" in found["g"]["detail"]), ("SCOPE3_UNIT_MISMATCH", True))
        self.assertEqual(found["h"], ex("SELECTED_FACTOR_NOT_APPROVED", "h", "Factor gone is not approved now"))
        self.assertEqual(found["i"]["code"], "SCOPE3_SHARE_NOT_STATED")
        self.assertEqual(found["k"], ex("INVALID_UNCERTAINTY", "k", "scope3_factor:y/2.5/kg: Uncertainty must be between 0 and 1000 %, not -1"))
        k = next(l for l in out["lines"] if l["record_id"] == "k")["uncertainty_sources"]
        self.assertEqual(k, [{"source": "scope3_factor:y/2.5/kg", "kind": "scope3_record", "pct": None, "basis": "Y", "effect_kg": None}])

    def test_the_share_is_the_one_on_the_records_dates(self):
        own = tuple(acc.FacilityOwnershipPeriod(f, a, b, op, op, D(pct)) for f, a, b, op, pct in (
            ("JV", START, dt.date(2025, 6, 30), False, 40), ("JV", dt.date(2025, 7, 1), None, False, 60)))
        late = dict(facility_id="JV", start=dt.date(2025, 7, 1))
        out = self.calc([self.rec("a", **late), self.rec("i", "cat_15_investments", **late)], ownership=own)
        self.assertEqual([(l["record_id"], l["inclusion_share"]) for l in out["lines"]], [("a", D("0.6"))])
        # Category 15 needs a facility outside the boundary. Under equity share the JV is inside, under operational control not.
        self.assertEqual([(e["code"], e["record_id"]) for e in out["exceptions"]], [("SCOPE3_FACILITY_INSIDE_BOUNDARY", "i")])
        out = self.calc([self.rec("i", "cat_15_investments", **late)], ownership=own, method="operational_control")
        self.assertEqual((out["total_kg"], out["exceptions"]), (D(150), []))
        both = self.calc([self.rec("a", facility_id="JV")], ownership=own)
        self.assertEqual([(e["code"], e["record_id"]) for e in both["exceptions"]], [("OWNERSHIP_CHANGES_WITHIN_RECORD", "a")])
        up = [self.chain("up", "upstream_energy", "electricity", "0.1")]
        out = self.calc([], [act("j", fac="JV", start=dt.date(2025, 7, 1))], up, ownership=own)
        self.assertEqual(sum(l["emissions_kg"] for l in out["lines"]), D(60))
        none = self.calc([self.rec("n", "cat_15_investments", facility_id="NONE")], method="operational_control")
        self.assertEqual(none["outside_boundary"][0]["reason"], "No equity in this facility on the record's dates")
        self.assertEqual((none["status"], none["supplier_specific_share_pct"]), ("NOT_INCLUDED", None))

    def test_category_3_of_gas_and_its_refusals(self):
        hv = acc.HeatingValue(D(40), D("0.9"), "15 C", "Cert 7", uncertainty_pct=D(2))
        gas = act("g", "natural_gas", "1000", heating_value=hv, volume_correction=D("1.1"))  # 1000 x 1.1 x 40 x 0.9 / 1000 = 39.6 GJ
        up = self.chain("gas-up", "upstream_fuel", "natural_gas", "5", unit="GJ", pct=None)
        power = self.chain("up", "upstream_energy", "electricity", "0.1")
        e = act("z")
        out = self.calc([], [act("b", "natural_gas", "10"), gas, e], [up, power])
        self.assertEqual([(l["activity_id"], l["quantity"], l["unit"], l["emissions_kg"]) for l in out["lines"]][0], ("g", D("39.6"), "GJ", D(198)))
        self.assertEqual(out["lines"][0]["uncertainty_sources"], [
            {"source": "activity:g", "kind": "activity_data", "pct": D(2), "basis": "CarbonOS default for metered data", "effect_kg": D("3.96")},
            {"source": "factor:gas-up", "kind": "emission_factor", "pct": None, "basis": "not known", "effect_kg": None},
            {"source": "heating_value:cert7", "kind": "heating_value", "pct": D(2), "basis": "Cert 7", "effect_kg": D("3.96")}])
        self.assertEqual(out["total_kg"], D(298))  # the electricity after the refused gas record is still counted
        self.assertEqual(out["exceptions"], [{"code": "MISSING_HEATING_VALUE", "record_id": "b", "scope": "3", "blocking": True,
                                              "detail": "Category 3, upstream_fuel"}])
        # Volume factors do not need the heating value, so its error is not one of their sources.
        per_m3 = self.calc([], [gas], [self.chain("gas-m3", "upstream_fuel", "natural_gas", "0.2")])
        self.assertEqual([s["kind"] for s in per_m3["lines"][0]["uncertainty_sources"]], ["activity_data", "emission_factor"])
        two = self.calc([], [act("e"), gas], [power, self.chain("up2", "upstream_energy", "electricity", "0.2"), up])
        self.assertEqual([(x["code"], x["record_id"], x["detail"]) for x in two["exceptions"]],
                         [("AMBIGUOUS_FACTOR", "e", "Category 3, upstream_energy for electricity")])
        self.assertEqual(two["total_kg"], D(198))
        other = self.calc([], [act("e"), gas], [self.chain("up", "upstream_energy", "electricity", "0.1", gwp="AR5"), up])
        self.assertEqual({(x["code"], x["record_id"], x["detail"]) for x in other["exceptions"]}, {("MIXED_GWP_BASIS", "e", "up: AR5; the report uses AR6")})
        self.assertEqual(other["total_kg"], D(198))
        twice = self.calc([self.rec("hand", scope3.CAT3)], [act("e")], [power])
        self.assertEqual([(x["code"], x["record_id"], x["detail"]) for x in twice["exceptions"]], [
            ("CATEGORY3_COUNTED_TWICE", "hand", "Category 3 is calculated from the approved fuel and energy records; exclude the record entered by hand")])

    def test_stated_correlation_reaches_scope_3_and_the_total_of_all_scopes(self):
        """Grid 500 kg and upstream 500 kg, 10 % each, r = 1: 10 % of the total. Independent would be 7.07 %."""
        grid = factor(correlations=(("up", D(1)),))
        up = self.chain("up", "upstream_energy", "electricity", "0.5")
        td = self.chain("td", "td_loss", "electricity", "0.5", correlations=(("up", D(1)),))
        a = act("e", uncertainty_pct=D(0))
        self.assertEqual(self.calc([], [a], [grid, up, td])["uncertainty"]["uncertainty_pct"], D("10.00"))
        both = scope3.combined_uncertainty(run([a], [grid]), self.calc([], [a], [grid, up]))
        self.assertEqual((both["combined_uncertainty_pct"], both["approach"]), (D("10.00"), unc.APPROACH))


class ReplayContract(Contract):
    """A small locked report in the format of methodology 1.5, written by hand.
    Scope 1: 36 GJ gas x 7.5 = 270 kg; errors 5.4 and 8.1: sqrt(94.77) = 9.735 = 3.61 %
    Scope 2: 500 kg at F1 and 500 x 50 % = 250 kg at F2; errors 10, 5 and, shared, 50 + 25: sqrt(5750) = 75.829 = 10.11 %
    Scope 3: 100 kg typed (20) and 100 kg category 3 (2 from the same bill as F1, 10): sqrt(504) = 22.450 = 11.22 %
    All: the bill counts once, 10 + 2 = 12; grid and upstream correlate with 0.5: 2 x 0.5 x 75 x 10 = 750.
         sqrt(29.16 + 65.61 + 144 + 25 + 5625 + 400 + 100 + 750) = 84.491 of 1220 kg = 6.93 %"""

    def report(self):
        s = lambda key, effect: {"source": key, "kind": "x", "pct": "1", "basis": "", "effect_kg": effect}
        line = lambda scope, method, fac, q, f, share, kg, sources, **details: {
            "scope": scope, "method": method, "facility_id": fac, "quantity": q, "factor_value": f, "inclusion_share": share,
            "emissions_kg": kg, "details": {**details, "uncertainty_sources": sources}}
        at1, at2 = [s("activity:e", "10"), s("factor:grid", "50")], [s("activity:f", "5"), s("factor:grid", "25")]
        pct = lambda p: {"uncertainty_pct": p}
        site = lambda fac, one, two: {"facility_id": fac, "scope1_tco2e": one, "scope2_location_tco2e": two, "scope2_market_tco2e": two}
        return {
            "methodology_version": "carbonos-ghg-scope12-1.5",
            "lines": [line("1", "direct", "F1", "1000", "7.5", "1", "270", [s("activity:d", "5.4"), s("factor:gas", "8.1")], energy_gj_ncv="36")]
                     + [line("2", m, "F1", "1000", "0.5", "1", "500", at1) for m in ("location", "market")]
                     + [line("2", m, "F2", "1000", "0.5", "0.5", "250", at2) for m in ("location", "market")],
            "totals_tco2e": {"scope1": "0.270", "scope2_location_based": "0.750", "scope2_market_based": "0.750", "scope3": "0.200"},
            "uncertainty": {"scope1": pct("3.61"), "scope2_location": pct("10.11"), "scope2_market": pct("10.11"),
                            "correlations": [{"between": ["factor:grid", "factor:up"], "r": "0.5"}]},
            "by_facility": [site("F1", "0.270", "0.500"), site("F2", "0.000", "0.250")],
            "scope3": {"lines": [{"category": "cat_1", "emissions_kg": "100", "uncertainty_sources": [s("scope3_factor:x", "20")]},
                                 {"category": "cat_3", "emissions_kg": "100", "uncertainty_sources": [s("activity:e", "2"), s("factor:up", "10")]}],
                       "categories": [{"category": "cat_1", "emissions_kg": "100"}, {"category": "cat_3", "emissions_kg": "100"},
                                      {"category": "cat_6", "emissions_kg": None}]},
            "scope3_uncertainty_pct": "11.22", "combined_uncertainty_scope123": {"combined_uncertainty_pct": "6.93"}}

    def test_the_day_weighted_share_of_methodology_1_3(self):
        # 2025 has 365 days. 90 days at 25 %, 31 days held by nobody, 244 days at 75 %: (22.5 + 183) / 365 = 0.56301370
        span = lambda first, last, pct, fac="F1": acc.FacilityOwnershipPeriod(fac, first, last, pct > 50, pct < 50, D(pct))
        spans = [span(dt.date(2024, 1, 1), dt.date(2024, 12, 31), 90), span(dt.date(2024, 6, 1), dt.date(2025, 3, 31), 25),
                 span(dt.date(2025, 5, 2), None, 75), span(START, None, 90, "F9")]
        share = lambda method, history=spans, start=START, end=END: replay.time_weighted_inclusion_share(FAC, method, start, end, history)
        self.assertEqual(share("equity_share"), D("0.56301370"))
        self.assertEqual(share("operational_control"), D("0.66849315"))  # 244 / 365
        self.assertEqual(share("financial_control"), D("0.24657534"))  # 90 / 365
        self.assertEqual(share("equity_share", spans[1:2], dt.date(2025, 3, 31), dt.date(2025, 4, 2)), D("0.08333333"))  # 0.25 / 3
        self.assertEqual(share("equity_share", spans[1:2], dt.date(2025, 3, 31), dt.date(2025, 3, 31)), D("0.25000000"))
        self.assertEqual(share("equity_share", spans + [span(START, None, 80)]), 1)  # overlapping entries never exceed the whole
        self.assertEqual(share("equity_share", spans, END, START), 0)
        self.assertEqual((share("equity_share", spans[3:]), share("operational_control", ())), (1, 1))  # no dated entry: the site itself

    FIGURES = ["lines that do not equal quantity x factor x share", "scope1", "scope1 uncertainty %", "scope2_location_based",
               "scope2_location uncertainty %", "scope2_market_based", "scope2_market uncertainty %", "facility F1 scope1",
               "facility F1 scope2_location", "facility F1 scope2_market", "facility F2 scope1", "facility F2 scope2_location",
               "facility F2 scope2_market", "scope3", "scope3 uncertainty %", "cat_1", "cat_3", "cat_6", "scope 1 + 2 + 3 uncertainty %"]

    def test_a_whole_replay(self):
        out = replay.replay(self.report())
        self.assertEqual([c["figure"] for c in out["checks"]], self.FIGURES)
        self.assertEqual([c for c in out["checks"] if not c["match"]], [])
        self.assertEqual((out["methodology_version"], out["reproduced"], out["detail"]),
                         ("carbonos-ghg-scope12-1.5", True, "Recalculated from the lines stored in the report"))
        self.assertEqual(out["checks"][1], {"figure": "scope1", "reported": "0.270", "recalculated": "0.270", "match": True})
        self.assertEqual(out["checks"][17], {"figure": "cat_6", "reported": None, "recalculated": None, "match": True})

    def test_every_altered_figure_is_named(self):
        cases = {"scope1": ("totals_tco2e", "scope1"), "scope2_location_based": ("totals_tco2e", "scope2_location_based"),
                 "scope2_market_based": ("totals_tco2e", "scope2_market_based"), "scope3": ("totals_tco2e", "scope3"),
                 "scope1 uncertainty %": ("uncertainty", "scope1", "uncertainty_pct"),
                 "scope2_location uncertainty %": ("uncertainty", "scope2_location", "uncertainty_pct"),
                 "scope2_market uncertainty %": ("uncertainty", "scope2_market", "uncertainty_pct"),
                 "facility F2 scope1": ("by_facility", 1, "scope1_tco2e"), "facility F1 scope2_location": ("by_facility", 0, "scope2_location_tco2e"),
                 "facility F2 scope2_market": ("by_facility", 1, "scope2_market_tco2e"),
                 "scope3 uncertainty %": ("scope3_uncertainty_pct",), "cat_3": ("scope3", "categories", 1, "emissions_kg"),
                 "cat_6": ("scope3", "categories", 2, "emissions_kg"),
                 "scope 1 + 2 + 3 uncertainty %": ("combined_uncertainty_scope123", "combined_uncertainty_pct")}
        for figure, path in cases.items():
            report = self.report()
            place = report
            for step in path[:-1]:
                place = place[step]
            place[path[-1]] = "0.001"
            out = replay.replay(report)
            self.assertEqual(([c["figure"] for c in out["checks"] if not c["match"]], out["reproduced"]), ([figure], False), figure)
            self.assertEqual(next(c["reported"] for c in out["checks"] if not c["match"]), "0.001")

    def test_line_tolerance_and_missing_parts(self):
        off = self.report()
        off["lines"][1]["quantity"] = "1000.00001"  # 0.000005 kg on 500 kg: more than rounding
        self.assertEqual([c["figure"] for c in replay.replay(off)["checks"] if not c["match"]], [self.FIGURES[0]])
        near = self.report()
        near["lines"][1]["quantity"] = "1000.000002"  # 0.000001 kg: rounding
        self.assertTrue(replay.replay(near)["reproduced"])
        no_market = self.report()
        no_market["totals_tco2e"]["scope2_market_based"] = None
        for site in no_market["by_facility"]:
            site["scope2_market_tco2e"] = None
        figures = [c["figure"] for c in replay.replay(no_market)["checks"]]
        self.assertEqual(figures, [f for f in self.FIGURES if "market" not in f])
        empty = self.report()
        empty["scope3"] = {"lines": [], "categories": []}
        empty["totals_tco2e"]["scope3"] = empty["scope3_uncertainty_pct"] = None
        checks = {c["figure"]: c for c in replay.replay(empty)["checks"]}
        self.assertTrue(checks["scope3"]["match"] and checks["scope3 uncertainty %"]["match"])
        unknown = self.report()
        unknown["lines"][0]["details"]["uncertainty_sources"][0]["effect_kg"] = None
        self.assertEqual([c["figure"] for c in replay.replay(unknown)["checks"] if not c["match"]], ["scope1 uncertainty %", "scope 1 + 2 + 3 uncertainty %"])

    def test_the_rules_of_1_4_leave_out_what_was_unknown_then(self):
        """Up to 1.4 every line was independent: sqrt((500 x 4 %)^2 + (500 x 3 %)^2) = 25 of 1000 kg = 2.50 %."""
        line = lambda pct: {"scope": "2", "method": "location", "facility_id": "F1", "quantity": "1000", "factor_value": "0.5",
                            "inclusion_share": "1", "emissions_kg": "500", "uncertainty_pct": pct}
        report = {"methodology_version": "carbonos-ghg-scope12-1.4", "lines": [line("4"), line("3"), {**line(None), "emissions_kg": "0", "quantity": "0"}],
                  "totals_tco2e": {"scope1": "0", "scope2_location_based": "1", "scope2_market_based": None}, "uncertainty": {"scope2_location": {"uncertainty_pct": "2.50"}},
                  "scope3": {"lines": []}}
        out = replay.replay(copy.deepcopy(report))
        self.assertEqual([c for c in out["checks"] if not c["match"]], [])
        self.assertEqual(len(out["checks"]), 5)
        self.assertEqual(out["detail"], "Recalculated from the lines stored in the report; this methodology treated every line's error "
                                        "as independent, so its uncertainty is too narrow where lines share a factor")
        self.assertEqual(replay.replay({**report, "methodology_version": "x"}), {
            "methodology_version": "x", "reproduced": None, "checks": [],
            "detail": "This version of CarbonOS does not hold the rules of that methodology"})
        self.assertEqual((replay.combine_product(D(3), D(4)), replay.combine_product(D(3), None)), (D(5), None))
        self.assertEqual((replay.combine_sum([]), replay.combine_sum([(D(1), None)])), (None, None))


if __name__ == "__main__":
    unittest.main()

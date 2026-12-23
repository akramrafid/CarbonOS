"""P02 engines against tests/validation (published examples, hand calculations, an independent implementation) and the
cases that must fail or stay unknown. Pure: no database."""
import ast
import datetime as dt
import hashlib
import json
import sys
import unittest
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "inference"), str(ROOT / "tests" / "validation")]

import reference  # noqa: E402
from esg_rag import accounting as acc, base_year, energy, replay, scope3, uncertainty as unc  # noqa: E402

CASES = {c["id"]: c for c in json.loads(reference.CASES.read_text(encoding="utf-8"))["cases"]}
START, END = dt.date(2025, 1, 1), dt.date(2025, 12, 31)
FAC = acc.Facility("F1", "R", True, True, D(100))


def month(m):
    first = dt.date(2025, m, 1)
    return first, (first + dt.timedelta(days=32)).replace(day=1) - dt.timedelta(days=1)


def act(id="a", kind="electricity", q="1000", fac="F1", start=START, end=END, unit=None, **kw):
    kw.setdefault("data_quality", "metered")
    return acc.Activity(id, fac, kind, D(q), unit or acc.canonical_unit(kind), start, end, **kw)


def factor(family="grid", kind="electricity", value="0.5", pct="10", method=None, **kw):
    scope = acc.ACTIVITY_TYPES.get(kind, ("3", None))[0]
    method = method or ("direct" if scope == "1" else "location")
    kw.setdefault("kind", "grid_average" if kind == "electricity" and method == "location" else None)
    kw.setdefault("unit", acc.ACTIVITY_TYPES.get(kind, ("3", "kg"))[1])
    return acc.Factor(id=kw.pop("id", family), version=kw.pop("version", 1), family=family, activity_type=kind,
                      kgco2e_per_unit=D(value), region=kw.pop("region", "R"), gwp_basis=kw.pop("gwp_basis", "AR6"),
                      method=method, valid_from=kw.pop("valid_from", dt.date(2020, 1, 1)),
                      uncertainty_pct=None if pct is None else D(pct), **kw)


def run(acts, factors, method="operational_control", facs=(FAC,), **kw):
    return acc.calculate(acts, {f.id: f for f in facs}, factors, method, **kw)


def codes(rows):
    return {e["code"] for e in rows}


class IndependentReference(unittest.TestCase):
    def near(self, case, name, got):
        c = CASES[case]
        # CarbonOS prints percentages with two decimals and quantities with three.
        self.assertLessEqual(abs(D(str(got)) - D(str(c["expected"][name]))), D("0.0051"), f"{case} {name}: {got}")

    def test_the_reference_shares_no_code_with_carbonos(self):
        tree = ast.parse(Path(reference.__file__).read_text(encoding="utf-8"))
        names = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        names |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertEqual(names, {"json", "math", "random", "fractions", "pathlib"})

    def test_the_reference_reproduces_every_expected_value(self):
        for case in CASES.values():
            for figure, want, got, ok in reference.check(case):
                self.assertTrue(ok, f"{case['id']} {figure}: expected {want}, found {got}")

    def test_uncertainty_of_shared_and_independent_factors(self):
        bills = lambda pct: [act(f"m{m:02}", start=month(m)[0], end=month(m)[1], uncertainty_pct=D(pct)) for m in range(1, 13)]
        for case, pct in (("U01-shared-factor", "0"), ("U02-activity-and-shared-factor", "2")):
            res = run(bills(pct), [factor()])
            got = res.uncertainty["scope2_location"]
            self.near(case, "u95_pct", got["uncertainty_pct"])
            self.assertEqual(res.scope2_location_kg, D(6000))
            self.assertEqual(got["status"], "KNOWN")
        fuels = [act("a", "diesel", uncertainty_pct=D(0)), act("b", "petrol", uncertainty_pct=D(0))]
        for case, r in (("U03-independent-factors", None), ("U04-fully-correlated-factors", "1"),
                        ("U05-partly-correlated-factors", "0.5")):
            pair = (("petrol", D(r)),) if r else ()
            res = run(fuels, [factor("diesel", "diesel", correlations=pair), factor("petrol", "petrol")])
            self.near(case, "u95_pct", res.uncertainty["scope1"]["uncertainty_pct"])
            self.assertEqual(res.uncertainty["scope1"]["upper_bound_pct"], D("10.00"))
            self.assertEqual(len(res.uncertainty["correlations"]), 1 if r else 0)

    def test_published_gum_example(self):
        got = unc.propagate([(D(1000), [unc.source("standard", "k", D(1000), D("0.01"), "")])] * 10)
        self.near("U06-gum-ten-resistors", "u95_pct", got["uncertainty_pct"])
        self.assertEqual(got["uncertainty_pct"], D("0.01"))

    def test_gas_level_factor_and_refrigerant_balance(self):
        gases = tuple(acc.GasComponent(g, D(k), D(u)) for g, k, u in (
            ("CO2", "2.6", 3), ("CH4_fossil", D("0.004") / acc.gwp.GWP100["AR6"]["CH4_fossil"], 100),
            ("N2O", D("0.006") / acc.gwp.GWP100["AR6"]["N2O"], 100)))
        res = run([act(kind="diesel", uncertainty_pct=D(2))], [factor("diesel", "diesel", pct=None, gases=gases)])
        self.assertAlmostEqual(res.scope1_kg, D(2610), places=5)
        self.near("U07-gas-level-diesel", "u95_pct", res.uncertainty["scope1"]["uncertainty_pct"])
        mb = acc.MassBalance(D(100), D(80), D(30), D(10))
        res = run([act(kind="refrigerant", q="0", refrigerant="HFC-134a", mass_balance=mb, uncertainty_pct=D(2))], [])
        self.near("U08-refrigerant-balance", "u95_pct", res.uncertainty["scope1"]["uncertainty_pct"])
        # Found by scripts/demo/independent_totals.py: 120 kg that stay in the chillers add no error; 10 kg filled in do.
        def with_charge(start, end):
            mb = acc.MassBalance(D(100), D(80), D(30), D(10), D(start), D(end))
            return run([act(kind="refrigerant", q="0", refrigerant="HFC-134a", mass_balance=mb, uncertainty_pct=D(2))],
                       []).uncertainty["scope1"]["uncertainty_pct"]
        self.near("U08-refrigerant-balance", "u95_pct", with_charge(120, 120))
        self.assertAlmostEqual(float(with_charge(120, 130)), 2 * (100**2 + 80**2 + 30**2 + 10**2 + 10**2) ** 0.5 / 30, delta=0.0051)

    def test_large_uncertainty_and_its_interval(self):
        res = run([act(uncertainty_pct=D(30))], [factor(pct="100")])
        got = res.uncertainty["scope2_location"]
        self.near("U09-large-uncertainty", "u95_pct", got["uncertainty_pct"])
        self.assertEqual(got["interval"]["distribution"], "lognormal")
        for pct in (101, 150, 300):
            low, high = reference.lognormal_interval(500.0, pct)
            mine = unc.interval(D(500), D(pct))
            self.assertAlmostEqual(float(mine["low_kg"]), low, places=4)
            self.assertAlmostEqual(float(mine["high_kg"]), high, places=4)
            self.assertGreater(mine["low_kg"], 0)
        self.assertEqual(unc.interval(D(500), D(100)), {"low_kg": D(0), "high_kg": D(1000), "distribution": "normal"})

    def test_energy_cases(self):
        kinds = {"bought": "electricity", "solar": "onsite_renewable_generation", "sold": "electricity_export",
                 "generator": "captive_generation_output", "charge": "storage_charge", "discharge": "storage_discharge",
                 "steam": "purchased_steam", "heat": "purchased_heat", "heat_sold": "heat_export", "fuel": "diesel"}
        for cid in ("E01-bought-generated-exported", "E02-own-generator", "E03-two-sites-heat-storage-share"):
            case, acts, facs = CASES[cid], [], {}
            for i, row in enumerate(case["rows"]):
                f = row["facility"]
                facs[f] = acc.Facility(f, "R", True, True, D(str(row.get("share", 1))) * 100)
                gen = "G1" if row["kind"] in ("generator", "fuel") else None
                acts.append(act(f"r{i}", kinds[row["kind"]], str(row["quantity"]), f, meter_ref=f"M{i}", generator_ref=gen))
            out = energy.balance(acts, facs, "equity_share", START, END)
            self.near(cid, "used_kwh", out["electricity"]["used_kwh"])
            self.near(cid, "total_gj", out["total_energy_gj"])
            self.assertEqual(sum(f["total_energy_gj"] for f in out["by_facility"]), out["total_energy_gj"])
            self.assertEqual(out["records"], sorted(a.id for a in acts))

    def test_base_year_cases(self):
        for cid in [c for c in CASES if CASES[c]["type"] == "base_year"]:
            case = CASES[cid]
            changes = [base_year.Change(str(i), c["kind"], {"scope1": D(str(c["emissions_tco2e"]))}, D(str(c["before"])),
                                        D(str(c["after"]))) for i, c in enumerate(case["changes"])]
            out = base_year.assess({"scope1": D(case["base_tco2e"])}, changes, D(case["threshold_pct"]))
            self.near(cid, "recalculated_tco2e", out["recalculated_total_tco2e"])
            self.near(cid, "gross_pct", out["gross_pct"])
            self.near(cid, "net_pct", out["net_pct"])
            self.assertIs(out["recalculation_required"], case["expected"]["required"])

    def test_published_boundary_table(self):
        case = CASES["O01-holland-industries"]
        facs = [acc.Facility(e["name"], "R", bool(e["operational_control"]), e["financial_control"] == 1,
                             D(str(e["equity_share"])) * 100,
                             joint_financial_share_pct=D(str(e["joint_financial_share_pct"])) if e["joint_financial_share_pct"] else None)
                for e in case["entities"]]
        acts = [act(f.id, q="2000", fac=f.id) for f in facs]
        for way in acc.BOUNDARY_METHODS:
            res = run(acts, [factor()], way, facs)
            self.near("O01-holland-industries", way, res.scope2_location_kg)

    def test_published_category_3_example(self):
        case = CASES["S01-category-3-company-a"]
        acts, factors, facs = [], [], {}
        for i, row in enumerate(case["rows"]):
            facs[row["region"]] = acc.Facility(row["region"], row["region"], True, True, D(100))
            kind = "electricity" if row["energy"] == "electricity" else "purchased_heat"
            value = D(1)
            for m in row["multiply"]:
                value *= D(str(m))
            if row["category"].startswith("upstream"):
                acts.append(act(f"{row['region']}-{kind}", kind, str(row["quantity"]), row["region"]))
            factors.append(acc.Factor(
                str(i), 1, str(i), kind, acc.canonical_unit(kind), value, row["region"], "AR6", "scope3",
                dt.date(2020, 1, 1), kind="td_loss" if row["category"] == "td_losses" else "upstream_energy",
                uncertainty_pct=D(10)))
        out = scope3.calculate([], acts, facs, factors, "operational_control", "AR6")
        self.near("S01-category-3-company-a", "total", out["total_kg"])
        by = {k: sum(l["emissions_kg"] for l in out["lines"] if k in l["factor_ref"]) for k in ("td_loss", "upstream_energy")}
        self.near("S01-category-3-company-a", "td_losses", by["td_loss"])
        self.assertEqual(by["upstream_energy"], D(742500))
        self.assertEqual(out["category3"], {"derived": True, "gaps": []})
        self.assertFalse(out["blocking"])


class UnknownIsNotZero(unittest.TestCase):
    def test_a_missing_uncertainty_makes_the_total_unknown(self):
        res = run([act("a", start=month(1)[0], end=month(1)[1]), act("b", "diesel", "1000")],
                  [factor(), factor("diesel", "diesel", pct=None)])
        got = res.uncertainty["scope1"]
        self.assertEqual((got["status"], got["uncertainty_pct"], got["interval"], got["upper_bound_pct"]),
                         ("UNKNOWN", None, None, None))
        self.assertEqual(got["known_sources_pct"], D("2.00"))
        self.assertEqual((got["coverage_pct"], got["lines_without_uncertainty"]), (D("0.00"), 1))
        self.assertEqual(got["unknown_sources"], [{"source": "factor:diesel", "kind": "emission_factor"}])
        self.assertEqual(res.uncertainty["scope2_location"]["status"], "KNOWN")
        s3 = scope3.calculate([], [], {}, [], "operational_control", "AR6")
        both = scope3.combined_uncertainty(res, s3)
        self.assertEqual((both["status"], both["combined_uncertainty_pct"]), ("UNKNOWN", None))
        self.assertEqual(both["scopes_included"], ["scope1", "scope2_location"])
        self.assertEqual(both["coverage_pct"], D("50.00"))

    def test_zero_emissions_add_nothing_and_hide_nothing(self):
        res = run([act("a", q="0", data_quality=None), act("b", q="1000", uncertainty_pct=D(0))], [factor()])
        self.assertEqual(res.uncertainty["scope2_location"]["uncertainty_pct"], D("10.00"))
        only = run([act(q="0")], [factor()]).uncertainty["scope2_location"]
        self.assertEqual((only["status"], only["uncertainty_pct"]), ("NOT_APPLICABLE", None))

    def test_invalid_uncertainty_blocks(self):
        for bad in ("-1", "1001", "NaN", "Infinity"):
            res = run([act(uncertainty_pct=D(bad))], [factor()])
            self.assertIn("INVALID_UNCERTAINTY", codes(res.exceptions), bad)
            self.assertTrue(res.blocking)
            self.assertEqual(res.uncertainty["scope2_location"]["status"], "UNKNOWN")
            self.assertEqual(res.scope2_location_kg, D(500))
        self.assertTrue(run([act()], [factor(pct="-5")]).blocking)
        self.assertEqual(unc.check_pct(D(1000)), D(1000))
        self.assertEqual(unc.check_pct(D(0)), D(0))

    def test_correlations_are_checked(self):
        e = {"a": D(3), "b": D(4)}
        self.assertEqual(unc.combine(e), D(5))
        self.assertEqual(unc.combine(e, {("a", "b"): D(1)}), D(7))
        self.assertEqual(unc.combine(e, {("a", "b"): D(-1)}), D(1))
        self.assertEqual(unc.combine(e, {("a", "a"): D(1), ("a", "c"): D(1)}), D(5))
        for r in ("1.01", "-1.01"):
            with self.assertRaises(unc.UncertaintyError):
                unc.combine(e, {("a", "b"): D(r)})
        with self.assertRaises(unc.UncertaintyError):
            unc.combine({k: D(1) for k in "abc"}, {("a", "b"): D(-1), ("b", "c"): D(-1), ("a", "c"): D(-1)})
        # a family stands for all of its gases
        self.assertEqual(unc.combine({"factor:x|CO2": D(3), "factor:y": D(4), "factor:xy": D(0)},
                                     {("factor:x", "factor:y"): D(1)}), D(7))

    def test_the_same_record_and_versions_of_one_factor_are_wrong_together(self):
        old = factor(id="v1", version=1, valid_to=dt.date(2025, 6, 30))
        new = factor(id="v2", version=2, valid_from=dt.date(2025, 7, 1))
        res = run([act(uncertainty_pct=D(3))], [old, new])  # one record, split by month over both versions
        self.assertEqual(len(res.lines), 24)
        self.assertEqual(res.uncertainty["scope2_location"]["uncertainty_pct"], D("10.44"))  # sqrt(3^2 + 10^2)

    def test_central_values_do_not_depend_on_uncertainty(self):
        with_u, without = run([act(uncertainty_pct=D(50))], [factor(pct="90")]), run([act(data_quality=None)], [factor(pct=None)])
        self.assertEqual([l.emissions_kg for l in with_u.lines], [l.emissions_kg for l in without.lines])
        self.assertEqual(run([act()], [factor()]), run([act()], [factor()]))

    def test_gwp_mismatch_and_mixed_units_block(self):
        res = run([act(), act("b", "diesel")], [factor(), factor("diesel", "diesel", gwp_basis="AR5")])
        self.assertIn("MIXED_GWP_BASIS", codes(res.exceptions))
        self.assertIn("NON_CANONICAL_UNIT", codes(run([act(unit="MWh")], [factor()]).exceptions))
        self.assertTrue(res.blocking)

    def test_an_instrument_with_an_unknown_rate_uncertainty(self):
        inst = lambda rate, pct=None: acc.Instrument("i", "F1", "energy_attribute_certificate", "X1", "R", D(1), D(rate),
                                                     START, END, acc.QUALITY_CRITERIA, pct)
        self.assertEqual(run([act()], [factor()], instruments=[inst("0")]).uncertainty["scope2_market"]["status"], "NOT_APPLICABLE")
        self.assertEqual(run([act()], [factor()], instruments=[inst("0.1")]).uncertainty["scope2_market"]["status"], "UNKNOWN")
        self.assertEqual(run([act()], [factor()], instruments=[inst("0.1", D(5))]).uncertainty["scope2_market"]["uncertainty_pct"],
                         D("5.39"))

    def test_per_facility(self):
        facs = [FAC, acc.Facility("F2", "R", True, True, D(100))]
        res = run([act("a", uncertainty_pct=D(0)), act("b", fac="F2", uncertainty_pct=D(24))], [factor()], facs=facs)
        by = res.uncertainty["by_facility"]
        self.assertEqual(by["F1"]["scope2_location"]["uncertainty_pct"], D("10.00"))
        self.assertEqual(by["F2"]["scope2_location"]["uncertainty_pct"], D("26.00"))


class EnergyBalance(unittest.TestCase):
    def balance(self, acts, method="operational_control", facs=(FAC,), **kw):
        return energy.balance(acts, {f.id: f for f in facs}, method, START, END, **kw)

    def test_required_case_with_trace(self):
        out = self.balance([act("a", q="100000", meter_ref="G"), act("b", "onsite_renewable_generation", "50000", meter_ref="S"),
                            act("c", "electricity_export", "10000", meter_ref="X")])
        self.assertEqual(out["electricity"]["used_kwh"], D(140000))
        self.assertEqual(out["total_energy_mwh"], D(140))
        self.assertEqual((out["status"], out["records"], out["issues"]), ("COMPLETE", ["a", "b", "c"], []))
        self.assertEqual(out["equation"], "100000.000 bought + 50000.000 on-site renewable + 0.000 own generators - "
                                          "10000.000 exported = 140000.000 kWh used")

    def test_missing_months_are_named(self):
        out = self.balance([act("a", start=dt.date(2025, 2, 1), end=dt.date(2025, 11, 30), meter_ref="G")])
        self.assertEqual(out["status"], "INCOMPLETE")
        self.assertEqual([i["code"] for i in out["issues"]], ["METERING_GAP"])
        self.assertIn("2025-01-01 to 2025-01-31, 2025-12-01 to 2025-12-31", out["issues"][0]["detail"])
        self.assertEqual(energy._missing_days([(START, dt.date(2025, 3, 31)), (dt.date(2025, 4, 2), END)], START, END),
                         [(dt.date(2025, 4, 1), dt.date(2025, 4, 1))])
        self.assertEqual(energy._missing_days([], START, END), [(START, END)])

    def test_only_the_days_the_site_was_held_are_needed(self):
        half = act("a", start=dt.date(2025, 7, 1), meter_ref="G")
        own = (acc.FacilityOwnershipPeriod("F1", dt.date(2025, 7, 1), None, True, True, D(100)),)
        self.assertEqual(self.balance([half], ownership=own)["status"], "COMPLETE")
        self.assertEqual(self.balance([half])["status"], "INCOMPLETE")

    def test_no_double_counting(self):
        bought, sun = act("a", meter_ref="M"), act("b", "onsite_renewable_generation", "400", meter_ref="M")
        self.assertEqual(self.balance([bought, sun])["electricity"]["purchased_kwh"], D(0))
        self.assertIn("DOUBLE_COUNTED_ELECTRICITY", codes(run([bought, sun], [factor()]).exceptions))
        battery = act("c", "storage_discharge", "400", meter_ref="M")
        self.assertIn("DOUBLE_COUNTED_ELECTRICITY", codes(run([bought, battery], [factor()]).exceptions))
        out = self.balance([act("a", meter_ref="G"), act("c", "storage_charge", "500"), act("d", "storage_discharge", "400")])
        self.assertEqual((out["electricity"]["used_kwh"], out["electricity"]["storage_net_kwh"]), (D(1000), D(100)))

    def test_conflicting_evidence(self):
        out = self.balance([act("a", meter_ref="G"), act("b", start=month(3)[0], end=month(3)[1])])
        self.assertEqual([i["code"] for i in out["issues"]], ["POSSIBLE_DOUBLE_COUNT"])
        out = self.balance([act("a"), act("b", "electricity_export", "1001")])
        self.assertEqual(out["status"], "INCONSISTENT")
        self.assertTrue(any(i["blocking"] and i["code"] == "EXPORT_EXCEEDS_SUPPLY" for i in out["issues"]))
        out = self.balance([act("a"), act("b", "storage_charge", "1001")])
        self.assertIn("STORAGE_EXCEEDS_SUPPLY", codes(out["issues"]))
        out = self.balance([act("a"), act("b", "storage_discharge", "1")])
        self.assertEqual((out["status"], codes(out["issues"])), ("INCOMPLETE", {"STORAGE_DISCHARGE_EXCEEDS_CHARGE"}))

    def test_own_generator_loss(self):
        fuel = act("a", "diesel", "300", generator_ref="G1")
        out = self.balance([act("e", meter_ref="G"), fuel, act("b", "captive_generation_output", generator_ref="G1")])
        gen = out["generators"][0]
        self.assertEqual((gen["fuel_gj"], gen["conversion_loss_gj"], gen["efficiency_pct"]), (D("10.901"), D("7.301"), D("33.026")))
        self.assertEqual(out["status"], "COMPLETE")
        out = self.balance([act("e", meter_ref="G"), fuel])
        self.assertEqual((out["generators"][0]["conversion_loss_gj"], out["status"]), (None, "INCOMPLETE"))
        out = self.balance([fuel, act("b", "captive_generation_output", "4000", generator_ref="G1")])
        self.assertIn("GENERATION_EXCEEDS_FUEL", codes(i for i in out["issues"] if i["blocking"]))

    def test_gas_without_a_heating_value_is_unknown(self):
        hv = acc.HeatingValue(D(40), D("0.9"), "15 C", "cert", is_default=True)
        gas = act("g", "natural_gas", "1000")
        out = self.balance([act("a", meter_ref="G"), gas])
        self.assertEqual((out["total_energy_gj"], out["total_energy_mwh"], out["known_energy_gj"]), (None, None, D("3.600")))
        self.assertIsNone(out["by_facility"][0]["total_energy_gj"])
        out = self.balance([act("a", meter_ref="G"), acc.replace(gas, heating_value=hv, volume_correction=D("1.1"))])
        self.assertEqual((out["total_energy_gj"], out["non_renewable_fuel_gj"]), (D("43.200"), D("39.600")))
        self.assertTrue(out["uses_default_gas_ncv"])
        self.assertEqual(out["status"], "COMPLETE")

    def test_certificates_are_claims_not_energy(self):
        inst = acc.Instrument("i", "F1", "energy_attribute_certificate", "X1", "R", D(1), D(0), START, END)
        a = act("a", meter_ref="G")
        plain, claimed = self.balance([a]), self.balance([a], instruments=(inst,))
        self.assertEqual(claimed["attributes"][0]["mwh"], D(1))
        self.assertEqual({**plain, "attributes": 0}, {**claimed, "attributes": 0})

    def test_boundary(self):
        facs = [FAC, acc.Facility("F2", "R", False, False, D(25))]
        rows = [act("a", meter_ref="G"), act("b", fac="F2", meter_ref="G"), act("x", fac="nowhere")]
        self.assertEqual(self.balance(rows, facs=facs)["electricity"]["used_kwh"], D(1000))
        self.assertEqual(self.balance(rows, "equity_share", facs)["electricity"]["used_kwh"], D(1250))
        self.assertEqual(self.balance([])["status"], "NO_DATA")
        # A flow without a record is told apart from a recorded zero.
        self.assertEqual(self.balance([])["electricity_recorded"], [])
        self.assertEqual(self.balance(rows, facs=facs)["electricity_recorded"], ["purchased_kwh"])
        with self.assertRaises(ValueError):
            self.balance([], "bogus")

    def test_fuels_and_heat_and_stated_assumptions(self):
        out = self.balance([act("a", meter_ref="G", q="0"), act("b", "wood", "1000"), act("c", "lpg", "100"),
                            act("d", "furnace_oil", "100"), act("e", "petrol", "100"), act("f", "purchased_heat", "7"),
                            act("g", "heat_export", "2"), act("h", "refrigerant", "1")])
        self.assertEqual((out["renewable_biomass_gj"], out["non_renewable_fuel_gj"]), (D("15.600"), D("11.909")))
        self.assertEqual(out["total_energy_gj"], D("32.509"))
        self.assertEqual([a["fuel"] for a in out["assumptions"]], ["furnace_oil", "lpg", "petrol", "wood"])
        self.assertEqual(out["assumptions"][0]["density_kg_per_l"], D("0.960"))


class BaseYear(unittest.TestCase):
    BASE = {"scope1": D(600), "scope2": D(400), "scope3": None}

    def change(self, t, kind="acquisition", **kw):
        return base_year.Change("c", kind, {"scope1": D(str(t)), **kw})

    def test_the_exact_ratio_decides(self):
        # 49.999 t of 1000 t is 4.9999 %; rounded to two decimals it would look like 5.00 %
        self.assertFalse(base_year.assess(self.BASE, [self.change("49.999", scope2=D(0))], D(5))["recalculation_required"])
        out = base_year.assess(self.BASE, [self.change(50, scope2=D(0))], D(5))
        self.assertEqual((out["status"], out["recalculated"]), ("RECALCULATION_REQUIRED", {"scope1": D("650.000"), "scope2": D("400.000")}))

    def test_small_changes_add_up(self):
        one = self.change(20, scope2=D(0))
        self.assertEqual([base_year.assess(self.BASE, [one] * n, D(5))["recalculation_required"] for n in (1, 2, 3)],
                         [False, False, True])

    def test_gross_and_net(self):
        moves = [self.change(40, scope2=D(0)), base_year.Change("d", "divestment", {"scope1": D(40), "scope2": D(0)}, D(1), D(0))]
        self.assertTrue(base_year.assess(self.BASE, moves, D(5))["recalculation_required"])
        net = base_year.assess(self.BASE, moves, D(5), "net")
        self.assertEqual((net["status"], net["gross_pct"], net["net_pct"]), ("BELOW_THRESHOLD", D(8), D(0)))

    def test_unknown_emissions_stay_unknown(self):
        out = base_year.assess(self.BASE, [self.change(1)], D(5))
        self.assertEqual((out["status"], out["recalculated"], out["recalculated_total_tco2e"]), ("UNKNOWN", None, None))
        self.assertEqual(out["unknown"], [{"change_id": "c", "scopes": ["scope2"]}])
        self.assertEqual(base_year.assess(self.BASE, [self.change(500)], D(5))["status"], "RECALCULATION_REQUIRED")

    def test_empty_zero_and_invalid(self):
        self.assertEqual(base_year.assess(self.BASE, [], D(5))["status"], "NO_CHANGES")
        zero = base_year.assess({"scope1": D(0)}, [self.change(1)], D(5))
        self.assertEqual((zero["recalculation_required"], zero["cumulative_pct"]), (True, None))
        for args in ((self.BASE, [], D(0)), (self.BASE, [], D(5), "sum"), (self.BASE, [self.change(1, "party")], D(5))):
            with self.assertRaises(ValueError):
                base_year.assess(*args)


class ScopeThree(unittest.TestCase):
    FACS = {"F1": FAC, "JV": acc.Facility("JV", "R", False, False, D(40))}

    def rec(self, id="r", category="cat_1_purchased_goods", q="100", value="2", **kw):
        base = dict(method="average_data", description=id, unit="kg", start=START, end=END, factor_value=D(value),
                    factor_source="Report X", gwp_basis="AR6", uncertainty_pct=D(20))
        return scope3.Record(id=id, category=category, quantity=D(q), **{**base, **kw})

    def calc(self, records, method="operational_control", activities=(), factors=(), **kw):
        return scope3.calculate(list(records), list(activities), self.FACS, list(factors), method, "AR6", **kw)

    def test_shares_and_totals(self):
        case = CASES["S02-shares-and-categories"]["expected"]
        rows = [self.rec("a", q="1000", value="2.5", facility_id="JV"), self.rec("b", q="500", value="2.5", facility_id="JV"),
                self.rec("c", "cat_6_business_travel", "400", "0.2", share_note="Only our own staff")]
        out = self.calc(rows, "equity_share")
        self.assertEqual(out["total_kg"], D(case["total"]))
        got = {c["category"]: c["emissions_kg"] for c in out["categories"] if c["emissions_kg"] is not None}
        self.assertEqual(got, {k: D(v) for k, v in case.items() if k != "total"})
        self.assertEqual(sum(got.values()), out["total_kg"])
        self.assertEqual(sum(out["by_facility_kg"].values()), out["total_kg"])
        self.assertEqual(self.calc(rows)["total_kg"], D(80))  # JV is outside operational control
        self.assertEqual(len(self.calc(rows)["outside_boundary"]), 2)
        self.assertEqual(codes(self.calc([self.rec()], "equity_share")["exceptions"]), {"SCOPE3_SHARE_NOT_STATED"})

    def test_every_category_has_a_status(self):
        out = self.calc([self.rec(), self.rec("t", "cat_6_business_travel")], pending={"cat_6_business_travel": 1, "cat_4_upstream_transport": 2},
                        excluded={"cat_5_waste_generated": 1})
        status = {c["category"]: c["status"] for c in out["categories"]}
        self.assertEqual(len(status), 15)
        self.assertEqual([status[k] for k in ("cat_1_purchased_goods", "cat_6_business_travel", "cat_4_upstream_transport",
                                              "cat_5_waste_generated", "cat_15_investments")],
                         ["CALCULATED", "PARTIAL", "PENDING", "EXCLUDED", "NOT_RECORDED"])
        empty = self.calc([])
        self.assertEqual((empty["status"], empty["total_kg"], empty["uncertainty"]), ("NOT_INCLUDED", None, None))

    def test_inside_the_boundary_is_scope_1_and_2(self):
        for cat in scope3.OUTSIDE_ONLY:
            self.assertEqual(codes(self.calc([self.rec(category=cat, facility_id="F1")])["exceptions"]), {"SCOPE3_FACILITY_INSIDE_BOUNDARY"})
        self.assertEqual(self.calc([self.rec(category="cat_15_investments", facility_id="JV")])["total_kg"], D(80))
        self.assertEqual(self.calc([self.rec(category="cat_14_franchises", facility_id="JV")])["total_kg"], D(200))
        self.assertIn("UNKNOWN_FACILITY", codes(self.calc([self.rec(facility_id="zz")])["exceptions"]))

    def test_factors_fail_closed(self):
        reg = acc.Factor("f1", 1, "steel", "scope3", "t", D(2000), "GLOBAL", "AR6", "scope3", START, END,
                         kind="scope3_activity", uncertainty_pct=D(10))
        ok = self.calc([self.rec(factor_id="f1", uncertainty_pct=D(0))], factors=[reg])
        self.assertEqual((ok["total_kg"], ok["uncertainty"]["uncertainty_pct"]), (D(200), D("10.00")))
        bad = lambda rec, f=(reg,): codes(self.calc([rec], factors=f)["exceptions"])
        self.assertEqual(bad(self.rec(factor_value=None)), {"MISSING_SCOPE3_FACTOR"})
        self.assertEqual(bad(self.rec(factor_source=" ")), {"MISSING_SCOPE3_FACTOR"})
        self.assertEqual(bad(self.rec(factor_id="f1"), ()), {"SELECTED_FACTOR_NOT_APPROVED"})
        self.assertEqual(bad(self.rec(factor_id="f1", unit="km")), {"SCOPE3_UNIT_MISMATCH"})
        self.assertEqual(bad(self.rec(factor_id="f1", end=dt.date(2026, 1, 1))), {"SELECTED_FACTOR_NOT_APPLICABLE"})
        self.assertEqual(bad(self.rec(factor_id="f1"), [acc.replace(reg, gwp_basis="AR5")]), {"MIXED_GWP_BASIS"})
        self.assertEqual(bad(self.rec(factor_id="f1"), [acc.replace(reg, kind="td_loss")]), {"SELECTED_FACTOR_NOT_APPLICABLE"})
        self.assertEqual(bad(self.rec(gwp_basis="AR5")), {"MIXED_GWP_BASIS"})
        self.assertEqual(bad(self.rec(category="cat_99")), {"UNKNOWN_SCOPE3_CATEGORY"})
        self.assertEqual(bad(self.rec(method="guess")), {"UNKNOWN_SCOPE3_METHOD"})
        noted = self.calc([self.rec(gwp_basis=None)])
        self.assertEqual((codes(noted["exceptions"]), noted["blocking"]), ({"SCOPE3_GWP_BASIS_NOT_STATED"}, False))

    def test_duplicates(self):
        a = self.rec("a", description="Steel  coil", source_ref="INV-1", end=dt.date(2025, 6, 30))
        twin = acc.replace(a, id="b", description="steel COIL")
        self.assertEqual(codes(self.calc([a, twin])["exceptions"]), {"DUPLICATE_SCOPE3_RECORD"})
        self.assertFalse(self.calc([a, acc.replace(twin, start=dt.date(2025, 7, 1), end=END)])["blocking"])
        self.assertFalse(self.calc([a, acc.replace(twin, source_ref="INV-2")])["blocking"])

    def test_uncertainty_is_stated_or_unknown(self):
        out = self.calc([self.rec("a"), self.rec("b")])  # one typed factor used twice: wrong together
        self.assertEqual(out["uncertainty"]["uncertainty_pct"], D("20.00"))
        out = self.calc([self.rec("a"), self.rec("b", factor_source="Report Y")])
        self.assertEqual(out["uncertainty"]["uncertainty_pct"], D("14.14"))
        out = self.calc([self.rec("a"), self.rec("b", uncertainty_pct=None)])
        self.assertEqual((out["uncertainty"]["status"], out["uncertainty"]["uncertainty_pct"]), ("UNKNOWN", None))
        self.assertIn("INVALID_UNCERTAINTY", codes(self.calc([self.rec(uncertainty_pct=D(-1))])["exceptions"]))

    def chain(self, id, kind, activity, value, **kw):
        return acc.Factor(id, 1, id, activity, acc.canonical_unit(activity), D(value), "R", "AR6", "scope3",
                          dt.date(2020, 1, 1), kind=kind, uncertainty_pct=D(10), **kw)

    def test_category_3_needs_factors_and_is_counted_once(self):
        acts = [act("e", uncertainty_pct=D(3)), act("d", "diesel", "50"), act("j", fac="JV"),
                act("g", generator_ref="G1"), act("s", "onsite_renewable_generation", "9")]
        up = [self.chain("up", "upstream_energy", "electricity", "0.1"), self.chain("td", "td_loss", "electricity", "0.05")]
        out = self.calc([], activities=acts, factors=up)
        self.assertEqual(out["total_kg"], D(150))  # the JV, the generator and the solar output are not bought by us
        self.assertEqual(out["category3"]["gaps"], [{"activity_type": "diesel", "factor_kind": "upstream_fuel", "quantity": D(50), "unit": "L"}])
        self.assertEqual(next(c["status"] for c in out["categories"] if c["category"] == scope3.CAT3), "PARTIAL")
        manual = self.rec(category=scope3.CAT3)
        self.assertEqual(codes(self.calc([manual], activities=acts, factors=up)["exceptions"]), {"CATEGORY3_COUNTED_TWICE"})
        self.assertFalse(self.calc([manual], activities=acts)["blocking"])
        self.assertEqual(self.calc([], activities=acts)["total_kg"], None)
        self.assertIn("MIXED_GWP_BASIS", codes(self.calc([], activities=acts, factors=[acc.replace(up[0], gwp_basis="AR5")])["exceptions"]))
        two = up + [self.chain("up2", "upstream_energy", "electricity", "0.2")]
        self.assertIn("AMBIGUOUS_FACTOR", codes(self.calc([], activities=acts, factors=two)["exceptions"]))

    def test_an_error_shared_by_two_scopes_is_counted_once(self):
        a = act("e", uncertainty_pct=D(10))
        up = [acc.replace(self.chain("up", "upstream_energy", "electricity", "0.5"), uncertainty_pct=D(0))]
        res = run([a], [factor(pct="0")])
        s3 = self.calc([], activities=[a], factors=up)
        both = scope3.combined_uncertainty(res, s3)
        self.assertEqual(both["combined_uncertainty_pct"], D("10.00"))  # same kWh error in both; independent would be 7.07
        self.assertEqual(both["scopes_included"], ["scope2_location", "scope3"])

    def test_value_chain_factors_never_reach_scope_1_or_2(self):
        res = run([act()], [self.chain("up", "upstream_energy", "electricity", "0.1")])
        self.assertIn("MISSING_FACTOR", codes(res.exceptions))
        self.assertEqual(res.scope2_location_kg, D(0))


class Replay(unittest.TestCase):
    def report(self, version):
        path = ROOT / "tests" / "fixtures" / "esg" / f"locked_snapshot_v1_{version}.json"
        return json.loads(json.loads(path.read_text(encoding="utf-8"))["content"])

    def test_old_reports_are_reproduced_by_their_own_rules(self):
        frozen = {3: (7, "71fe4792e6d224dbd04d2143fda2e2155f98012b5347eeae55d265797300f81e"),
                  4: (13, "f03f05b595b3afd636f26a630c07c715222b0aad3a4e28bff77c08459df85c52"),
                  5: (31, "13b33bd497318ce3fca489f868bca1823e161b75607a56f1b5ee19f37487b2a5")}
        for version, (checks, digest) in frozen.items():
            path = ROOT / "tests" / "fixtures" / "esg" / f"locked_snapshot_v1_{version}.json"
            content = json.loads(path.read_text(encoding="utf-8"))["content"]
            self.assertEqual(hashlib.sha256(content.encode("utf-8")).hexdigest(), digest)  # never regenerate these files
            out = replay.replay(self.report(version))
            self.assertTrue(out["reproduced"], [c for c in out["checks"] if not c["match"]])
            self.assertEqual(len(out["checks"]), checks)

    def test_a_changed_figure_is_found(self):
        for change in (lambda r: r["totals_tco2e"].update(scope1="42.712"), lambda r: r["lines"][0].update(quantity="1"),
                       lambda r: r["uncertainty"]["scope1"].update(uncertainty_pct="9.00"),
                       lambda r: r["by_facility"][0].update(scope1_tco2e="0.001")):
            report = self.report(4)
            change(report)
            self.assertFalse(replay.replay(report)["reproduced"])

    def test_an_unknown_methodology_is_not_guessed(self):
        out = replay.replay({**self.report(4), "methodology_version": "carbonos-ghg-scope12-9.9"})
        self.assertEqual((out["reproduced"], out["checks"]), (None, []))


if __name__ == "__main__":
    unittest.main()

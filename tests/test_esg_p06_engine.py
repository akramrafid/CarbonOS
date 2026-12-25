"""P06 calculation: energy, emissions, money and the best portfolio. Expected values are worked out by hand in the test, or by a
second program (tests/validation/decarb_reference.py) that shares no code with the engine and tries every combination."""
import copy
import math
import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent / "validation"), str(Path(__file__).parents[1] / "inference")]
from decarb_cases import SURVEY, TYPICAL, a, base, measure, plan, random_case, site  # noqa: E402
from decarb_reference import Reference  # noqa: E402

from esg_rag import decarb_economics as money, decarb_model as dm, decarb_optimizer as opt, decarb_plan as dp  # noqa: E402

RATE, GAS_RATE, KWH, M3 = 0.6, 1.9, 1_200_000, 600_000  # of the made-up site s1


def run(measures, sites=None, **kw):
    sites = sites or [site()]
    return dp.run(base(*sites), plan(measures, [s["id"] for s in sites], **kw))


def forced(*measures, **kw):
    """All of these measures, whatever they cost."""
    return run([{**m, "use": "required"} for m in measures], **kw)


class PlanCase(unittest.TestCase):
    def optimal(self, r):
        self.assertEqual((r["status"], r["reasons"]), ("OPTIMAL", []), [c for c in r["candidates"] if not c["eligible"]])
        self.assertLess(r["portfolio"]["balance_error"], 1e-9)
        return r["portfolio"]

    def year(self, *measures, n=0, **kw):
        return self.optimal(forced(*measures, **kw))["path"][n]

    def refused(self, r, *codes, status="REFUSED"):
        self.assertEqual((r["status"], r["portfolio"]), (status, None))
        self.assertEqual([x["code"] for x in r["reasons"]], list(codes))
        return r["reasons"]

    def not_eligible(self, m, code, sites=None, **kw):
        r = run([m], sites, **kw)
        c, = r["candidates"]
        self.assertFalse(c["eligible"])
        self.assertIn(code, [x["code"] for x in c["reasons"]])
        self.assertEqual(r["portfolio"] and r["portfolio"]["measures"], [] if r["portfolio"] else None)
        return next(x for x in c["reasons"] if x["code"] == code)


class EnergyAndEmissions(PlanCase):
    def test_without_measures_every_year_repeats_the_base_year(self):
        r = run([])
        for y in self.optimal(r)["path"]:
            self.assertEqual((y["scenario_kg"], y["avoided"] if "avoided" in y else 0), (r["base_year_kg"], 0))
        self.assertAlmostEqual(r["base_year_kg"], KWH * RATE + M3 * GAS_RATE + 1000, places=6)

    def test_one_measure(self):
        y = self.year(measure("led_lighting"))
        self.assertAlmostEqual(y["purchased"], KWH * (1 - 0.10 * 0.50), places=3)
        self.assertAlmostEqual(y["reference_kg"] - y["scenario_kg"], KWH * 0.05 * RATE, places=3)
        self.assertEqual(y["scope1_kg"], y["reference_scope1_kg"])

    def test_two_measures_on_different_uses_add_up(self):
        y = self.year(measure("led_lighting"), measure("compressed_air_leaks"))
        self.assertAlmostEqual(y["use"], KWH * (1 - 0.05 - 0.10 * 0.25 * 0.60), places=3)

    def test_two_measures_on_the_same_use_do_not_add_up(self):
        r = forced(measure("efficient_motors"), measure("variable_speed_drives"))
        y = self.optimal(r)["path"][0]
        motors, drives = 0.4 * (1 - 88 / 94), 0.2 * 0.4
        self.assertAlmostEqual(y["use"], KWH * (1 - 0.5 * (1 - (1 - motors) * (1 - drives))), places=3)
        pair, = r["curve"]["interactions"]
        self.assertAlmostEqual(pair["overlap_kg"], 5 * KWH * RATE * 0.5 * motors * drives, places=3)
        self.assertAlmostEqual(r["curve"]["sum_alone_kg"] - r["curve"]["together_kg"], pair["overlap_kg"], places=3)
        self.assertAlmostEqual(r["curve"]["together_kg"], r["portfolio"]["avoided_kg"], places=3)

    def test_boiler_efficiency_acts_on_what_the_other_measures_left(self):
        y = self.year(measure("steam_insulation"), measure("boiler_tuning"))
        fuel = M3 * 0.034 * 0.9
        steam = fuel * 0.78
        need = steam - steam * 0.10 * 0.6
        self.assertAlmostEqual(y["boiler_gj"], need / (1 - 0.18 * 0.9 - 0.04), places=4)
        self.assertAlmostEqual(y["gas_m3"], M3 * 0.1 + M3 * 0.9 * y["boiler_gj"] / fuel, places=3)
        self.assertAlmostEqual(y["scope1_kg"], 1000 + y["gas_m3"] * GAS_RATE, places=3)

    def test_heat_recovery_comes_before_solar_heat_and_heat_pump(self):
        y = self.year(measure("wastewater_heat_recovery"), measure("solar_thermal"), measure("heat_pump", heat_pump_covered_pct=100))
        hot = M3 * 0.034 * 0.9 * 0.78 * (1 - 0.23) * 0.4
        self.assertAlmostEqual(y["solar_heat_gj"] + y["heat_pump_gj"], hot * 0.65, places=4)  # the heat pump takes what is left, not more
        self.assertAlmostEqual(y["solar_heat_gj"], 1000 * 600 * 0.0036, places=4)

    def test_heat_pump_moves_emissions_from_scope_1_to_scope_2(self):
        y = self.year(measure("heat_pump"))
        heat = M3 * 0.034 * 0.9 * 0.78 * 0.77 * 0.4 * 0.4
        self.assertAlmostEqual(y["heat_pump_kwh"], heat / 3.5 / 0.0036, places=3)
        self.assertAlmostEqual(y["scope2_location_kg"], (KWH + y["heat_pump_kwh"]) * RATE, places=3)
        self.assertAlmostEqual(y["reference_scope1_kg"] - y["scope1_kg"], heat / 0.78 / 0.034 * GAS_RATE, places=3)
        self.assertGreater(y["scope2_location_kg"], y["reference_scope2_location_kg"])

    def test_electrification_on_a_dirty_grid_is_not_chosen_for_reduction(self):
        r = run([measure("heat_pump", cop=1.2)], [site(rate_location=1.5)])
        self.assertEqual(self.optimal(r)["measures"], [])
        alone, = r["curve"]["alone"]
        self.assertLess(alone["avoided_kg"], 0)
        self.assertEqual(alone["cost_per_tonne"], {"value": None, "reason": "EMISSIONS_RISE"})

    def test_solar_power_conserves_energy_and_export_is_not_a_reduction(self):
        small = [site(kwh=60_000)]
        for export in (0, 1):
            y = self.year(measure("rooftop_pv", degradation_pct=0, export_allowed=export), sites=small)
            self.assertAlmostEqual(y["generation"], 500 * 1300, places=3)
            self.assertAlmostEqual(y["generation"], y["self_used"] + y["exported"] + y["lost"], places=3)
            self.assertAlmostEqual(y["use"], 60_000, places=6)
            self.assertAlmostEqual(y["reference_kg"] - y["scenario_kg"], y["self_used"] * RATE, places=3)
            self.assertLessEqual(y["self_used"], 30_000 + 1e-6)  # half of a day's use falls between 6 and 18 h
        self.assertEqual((export, y["lost"]), (1, 0))
        self.assertGreater(y["exported"], 600_000)

    def test_solar_power_all_used_when_the_site_is_large(self):
        y = self.year(measure("rooftop_pv", degradation_pct=0, capacity_kwp=100))
        self.assertAlmostEqual(y["self_used"], 130_000, places=3)
        self.assertAlmostEqual(y["purchased"], KWH - 130_000, places=3)

    def test_panels_already_there_are_served_first(self):
        y = self.year(measure("rooftop_pv", degradation_pct=0), sites=[site(kwh=40_000, solar=20_000)])
        self.assertAlmostEqual(y["own_solar"] + y["self_used"] + y["purchased"], 60_000, places=3)
        self.assertGreater(y["own_solar"], 0)

    def test_sold_certificates_reduce_nothing(self):
        p = self.optimal(forced(measure("rooftop_pv", attributes_kept=0)))
        self.assertEqual((p["avoided_kg"], p["avoided_scope2_market_kg"]), (0, 0))
        self.assertEqual(p["cost_per_tonne"]["reason"], "NO_ABATEMENT")
        self.assertGreater(p["path"][0]["energy_saving"], 0)

    def test_heat_pump_load_is_there_before_the_panels(self):
        alone = self.year(measure("rooftop_pv", degradation_pct=0), sites=[site(kwh=60_000)])
        both = self.year(measure("rooftop_pv", degradation_pct=0), measure("heat_pump"), sites=[site(kwh=60_000)])
        self.assertGreater(both["self_used"], alone["self_used"])

    def test_refrigerants(self):
        cold = [site(refrigerants={"R-134a": [10.0, 15300.0]})]
        y = self.year(measure("refrigerant_leaks"), measure("refrigerant_replacement"), sites=cold)
        self.assertAlmostEqual(y["scope1_kg"], 1000 + M3 * GAS_RATE + 10 * 5 * 0.4, places=4)

    def test_location_and_market_figures_stay_apart(self):
        sites = [site(rate_location=0.6, rate_market=0.2)]
        for basis, rate in (("location", 0.6), ("market", 0.2)):
            p = self.optimal(forced(measure("led_lighting"), sites=sites, basis=basis))
            self.assertAlmostEqual(p["avoided_kg"], 5 * KWH * 0.05 * rate, places=2)
            self.assertAlmostEqual(p["avoided_scope2_location_kg"], 5 * KWH * 0.05 * 0.6, places=2)
            self.assertAlmostEqual(p["avoided_scope2_market_kg"], 5 * KWH * 0.05 * 0.2, places=2)

    def test_growth_grid_and_ageing(self):
        p = self.optimal(forced(measure("rooftop_pv", degradation_pct=1, capacity_kwp=100, life_years=3), economy={"growth_pct": 10, "grid_change_pct": -5}))
        third = p["path"][2]
        self.assertAlmostEqual(third["use"], KWH * 1.1 ** 3, places=2)
        self.assertAlmostEqual(third["generation"], 130_000 * 0.99 ** 2, places=3)
        self.assertAlmostEqual(third["scope2_location_kg"], (KWH * 1.1 ** 3 - 130_000 * 0.99 ** 2) * RATE * 0.95 ** 3, places=2)
        self.assertAlmostEqual(p["path"][3]["generation"], 130_000, places=3)  # new panels after three years

    def test_waste_heat_cannot_exceed_what_the_process_uses(self):
        y = self.year(measure("wastewater_heat_recovery", hot_water_covered_pct=90), measure("solar_thermal", collector_m2=9000), measure("heat_pump", heat_pump_covered_pct=100),
                      survey={"hot_water_pct": 100, "distribution_loss_pct": 0, "trap_loss_pct": 0, "condensate_loss_pct": 0})
        self.assertAlmostEqual(y["boiler_gj"], 0, places=6)
        self.assertGreaterEqual(y["boiler_gj"], 0)

    def test_measures_scaled_down_and_rebound(self):
        s, m = site(), measure("led_lighting")
        r = dp.sensitivity(base(s), plan([m]))
        rows = {(c["name"], c["side"]): c["avoided_kg"] for c in r["cases"]}
        full = rows["central", "central"]
        self.assertAlmostEqual(rows["saving", "low"], 0.75 * full, places=3)
        self.assertAlmostEqual(rows["rebound", "high"], 0.9 * full, places=3)
        self.assertAlmostEqual(rows["delay_years", "high"], 0.8 * full, places=3)


class Money(PlanCase):
    def test_present_value_payback_and_rate_of_return_by_hand(self):
        flows = [-1000.0, 400.0, 400.0, 400.0]
        self.assertAlmostEqual(money.npv(flows, 0.1), -1000 + 400 / 1.1 + 400 / 1.21 + 400 / 1.331, places=12)
        self.assertEqual(money.payback(flows)["value"], 2.5)
        rate = money.irr(flows)["value"]
        self.assertAlmostEqual(sum(f / (1 + rate) ** t for t, f in enumerate(flows)), 0, places=9)
        self.assertAlmostEqual(money.irr([-100, 110])["value"], 0.10, places=12)
        self.assertAlmostEqual(money.payback([-1000, 500, 500, 500], 0.1)["value"], 2 + (1000 - 500 / 1.1 - 500 / 1.21) / (500 / 1.331), places=12)

    def test_undefined_figures_say_why(self):
        for flows, reason in (([-1, -1], "NO_CHANGE_OF_SIGN"), ([1, 1], "NO_CHANGE_OF_SIGN"), ([-1, 3, -2.1], "SEVERAL_CHANGES_OF_SIGN"), ([-1e-8, 1e9], "ABOVE_ANY_SENSIBLE_RATE")):
            self.assertEqual(money.irr(flows), {"value": None, "reason": reason})
        self.assertEqual(money.payback([-10, 1, 1])["reason"], "NOT_WITHIN_THE_HORIZON")
        self.assertEqual(money.payback([0, 1])["reason"], "NO_INVESTMENT")
        self.assertEqual(money.payback([0, 5, -3, 5])["reason"], "NEVER_BELOW_ZERO")
        self.assertAlmostEqual(money.payback([-10, 12, -5, 9])["value"], 2 + 3 / 9)  # paid back, lost again, and paid back for good

    def test_flows_of_one_measure(self):
        p = self.optimal(forced(measure("led_lighting", opex_change=5000, life_years=2, replacement_cost=300_000)))
        yearly = KWH * 0.05 * 10 - 5000
        self.assertEqual([c["net"] for c in p["cash"]], [-1_000_000, yearly, yearly - 300_000, yearly, yearly - 300_000, yearly])
        self.assertAlmostEqual(p["npv"], sum(c["net"] / 1.08 ** c["moment"] for c in p["cash"]), places=4)
        self.assertEqual((p["capex"], p["replacements"]), (1_000_000, 600_000))

    def test_savings_start_after_the_lead_time_and_never_early(self):
        p = self.optimal(forced(measure("led_lighting", year=2, lead_months=3)))
        self.assertEqual([round(y["reference_kg"] - y["scenario_kg"]) > 0 for y in p["path"]], [False, False, True, True, True])
        self.assertEqual([c["investment"] for c in p["cash"]], [0, -1_000_000, 0, 0, 0, 0])

    def test_nominal_and_real_rates_give_the_same_value(self):
        real = self.optimal(forced(measure("led_lighting"), economy={"discount_pct": 5}))
        nominal = self.optimal(forced(measure("led_lighting"), rate_basis="nominal", economy={"discount_pct": 100 * (1.05 * 1.07 - 1), "inflation_pct": 7}))
        self.assertAlmostEqual(real["npv"], nominal["npv"], places=2)
        flows = [c["net"] for c in real["cash"]]
        self.assertAlmostEqual(money.npv(money.nominal(flows, 0.07), 1.05 * 1.07 - 1), real["npv"], places=2)

    def test_inflation_must_be_stated_for_a_nominal_rate(self):
        self.assertEqual(self.refused(run([], rate_basis="nominal"), "MISSING_INPUT")[0]["key"], "inflation_pct")

    def test_other_currency_needs_a_dated_and_sourced_rate(self):
        usd = measure("led_lighting")
        usd["values"]["capex"] = a(10_000, currency="USD")
        self.not_eligible(usd, "CURRENCY_WITHOUT_RATE")
        for partial in ({"rate": 100}, {"rate": 100, "date": "2026-12-01"}, {"rate": 100, "source": "bank"}):
            self.not_eligible(usd, "CURRENCY_WITHOUT_RATE", currencies={"USD": partial})
        p = self.optimal(forced(usd, currencies={"USD": {"rate": 120, "date": "2026-12-01", "source": "bank"}}))
        self.assertEqual(p["capex"], 1_200_000)

    def test_negative_cost_per_tonne_and_no_abatement(self):
        self.assertLess(self.optimal(forced(measure("led_lighting", capex=100_000)))["cost_per_tonne"]["value"], 0)
        p = self.optimal(forced(measure("power_factor")))
        self.assertEqual((p["avoided_kg"], p["cost_per_tonne"]["reason"]), (0, "NO_ABATEMENT"))
        self.assertEqual(p["cash"][1]["net"], 200_000)

    def test_dearer_energy_and_later_capex(self):
        p = self.optimal(forced(measure("led_lighting", year=3), economy={"price_change_pct": 10}))
        self.assertAlmostEqual(p["path"][2]["energy_saving"], KWH * 0.05 * 10 * 1.1 ** 3, places=3)
        self.assertEqual(p["cash"][2]["investment"], -1_000_000)


class Refusals(PlanCase):
    def test_every_missing_value_or_source_makes_a_measure_ineligible(self):
        for kind, values in TYPICAL.items():
            for key in {**values, "capex": 0, "life_years": 0}:
                m = measure(kind)
                del m["values"][key]
                with self.subTest(kind=kind, key=key):
                    cold = [site(refrigerants={"R-134a": [10.0, 15300.0]})]
                    self.assertEqual(self.not_eligible(m, "MISSING_INPUT", cold)["key"], key)
        for broken in ({"value": 50}, {"value": 50, "class": "ENGINEER"}, {"value": 50, "class": "ENGINEER", "source": " "}, {"value": 50, "class": "SURE", "source": "x"}):
            m = measure("led_lighting")
            m["values"]["lighting_saving_pct"] = broken
            self.not_eligible(m, "NO_SOURCE")

    def test_impossible_values(self):
        self.not_eligible(measure("led_lighting", lighting_saving_pct=95), "OUT_OF_RANGE")
        self.not_eligible(measure("led_lighting", lighting_saving_pct=-1), "OUT_OF_RANGE")
        self.not_eligible(measure("led_lighting", lighting_saving_pct=float("nan")), "OUT_OF_RANGE")
        self.not_eligible(measure("led_lighting", capex=float("inf")), "OUT_OF_RANGE")
        self.not_eligible(measure("led_lighting", year=9), "OUT_OF_RANGE")
        self.not_eligible(measure("efficient_motors", efficiency_new_pct=80), "NOT_AN_IMPROVEMENT")
        self.not_eligible(measure("variable_speed_drives", drive_saving_pct=60), "ABOVE_THE_PHYSICAL_LIMIT")
        self.not_eligible(measure("boiler_replacement", new_stack_loss_pct=30), "NOT_AN_IMPROVEMENT")
        self.not_eligible(measure("refrigerant_replacement", new_gwp=1900), "NOT_AN_IMPROVEMENT", [site(refrigerants={"R-134a": [10.0, 15300.0]})])
        self.refused(run([], survey={"lighting_pct": 60, "motors_pct": 60}), "SHARES_ABOVE_100")
        self.refused(run([], economy={"discount_pct": 99}), "OUT_OF_RANGE")

    def test_missing_factor_survey_heating_value_price_or_use(self):
        self.not_eligible(measure("led_lighting"), "NO_APPROVED_FACTOR", [site(rate_location=None)])
        self.not_eligible(measure("boiler_tuning"), "NO_APPROVED_FACTOR", [site(rate_gas=None)])
        self.not_eligible(measure("boiler_tuning"), "NO_HEATING_VALUE", [site(gas_gj=None)])
        self.not_eligible(measure("boiler_tuning"), "NO_SUCH_ENERGY_USE", [site(gas=0)])
        self.not_eligible(measure("refrigerant_leaks"), "NO_SUCH_ENERGY_USE")
        self.assertEqual(self.not_eligible(measure("led_lighting"), "MISSING_SURVEY", survey={"hvac_pct": None})["key"], "hvac_pct")
        self.assertEqual(self.refused(run([measure("led_lighting")], survey={"price_electricity": None}), "MISSING_INPUT")[0]["key"], "price_electricity")
        self.refused(run([], [site(rate_market=None)], basis="market"), "MARKET_BASIS_NOT_AVAILABLE")

    def test_described_unknown_and_foreign_measures(self):
        for kind, code in (("battery_storage", "NOT_MODELLED"), ("perpetual_motion", "UNKNOWN_MEASURE")):
            self.not_eligible({"id": "x", "kind": kind, "facility_id": "s1", "order_year": 1, "use": "optional", "values": {}}, code)
        self.refused(run([measure("led_lighting", facility="other")]), "UNKNOWN_FACILITY")
        self.refused(run([measure("led_lighting"), measure("steam_traps", "led_lighting")]), "SAME_ID_TWICE")

    def test_an_open_or_incomplete_base_year_is_refused(self):
        r = dp.run(base(site(), problems=[{"code": "BASE_PERIOD_INCOMPLETE", "count": 1}]), plan([measure("led_lighting")]))
        self.refused(r, "BASE_PERIOD_INCOMPLETE")

    def test_required_measure_that_cannot_be_judged_stops_the_plan(self):
        m = measure("led_lighting", use="required", capex=None)
        self.refused(run([m]), "REQUIRED_NOT_ELIGIBLE")

    def test_too_many_measures_are_refused_and_not_approximated(self):
        self.refused(run([measure("steam_traps", f"m{i}") for i in range(15)]), "PLAN_TOO_LARGE")


class Choosing(PlanCase):
    def chosen(self, r):
        return set(self.optimal(r)["measures"])

    def test_only_one_of_two_that_exclude_each_other(self):
        two = [measure("boiler_replacement"), measure("boiler_tuning")]
        self.assertEqual(self.chosen(run(two)), {"boiler_replacement"})
        self.assertEqual(self.refused(forced(*two), "REQUIRED_MEASURES_CONFLICT", status="INFEASIBLE")[0]["facility_id"], "s1")
        self.assertEqual(self.chosen(run([measure("led_lighting", "a", lighting_saving_pct=30), measure("led_lighting", "b")])), {"b"})

    def test_prerequisite_must_be_there_and_in_time(self):
        em, meters = measure("energy_management", year=2), measure("metering")
        self.assertEqual(self.chosen(run([em])), set())
        self.assertEqual(self.chosen(run([em, meters])), {"energy_management", "metering"})
        self.assertEqual(self.chosen(run([em, measure("metering", year=3)])), set())

    def test_shared_roof_grid_connection_and_downtime(self):
        pv, heat = measure("rooftop_pv"), measure("solar_thermal")
        self.assertEqual(len(self.chosen(run([pv, heat], survey={"roof_m2": 3999}))), 1)
        self.assertEqual(len(self.chosen(run([pv, heat], survey={"roof_m2": 4000}))), 2)
        self.assertEqual(self.chosen(run([pv], survey={"pv_limit_kw": 499})), set())
        stops = [measure("led_lighting", downtime_days=3), measure("steam_traps", downtime_days=3)]
        self.assertEqual(len(self.chosen(run(stops, survey={"max_downtime_days": 5}))), 1)
        self.assertEqual(len(self.chosen(run([stops[0], measure("steam_traps", year=2, downtime_days=3)], survey={"max_downtime_days": 5}))), 2)

    def test_budget_to_the_last_unit(self):
        two = [measure("led_lighting", capex=100), measure("steam_traps", capex=200.01)]
        self.assertEqual(len(self.chosen(run(two, budget=300.01))), 2)
        self.assertEqual(len(self.chosen(run(two, budget=300))), 1)
        self.assertEqual(self.chosen(run(two, budget=0)), set())
        self.assertEqual(self.refused(forced(*two, budget=300), "BUDGET_BELOW_REQUIRED_MEASURES", status="INFEASIBLE")[0]["needed"], 300.01)

    def test_money_that_adds_up_exactly_in_hundredths(self):
        ten = [measure(k, capex=0.1) for k in ("led_lighting", "steam_traps", "steam_insulation")]  # 0.1 + 0.1 + 0.1 > 0.3 with floats
        self.assertEqual(len(self.chosen(run(ten, budget=0.3))), 3)

    def test_yearly_budgets(self):
        two = [measure("led_lighting"), measure("steam_traps")]
        self.assertEqual(len(self.chosen(run(two, yearly=[1_000_000]))), 1)
        self.assertEqual(len(self.chosen(run([two[0], measure("steam_traps", year=2)], yearly=[1_000_000]))), 2)

    def test_the_greedy_choice_is_not_the_best_choice(self):
        """Taking the best value for money first (LED) leaves room for nothing else; the best pair does without it."""
        three = [measure("led_lighting", capex=600, lighting_saving_pct=90), measure("compressed_air_leaks", capex=500, leak_share_pct=60, leak_repaired_pct=100),
                 measure("hvac_optimization", capex=500, hvac_saving_pct=60)]
        r = run(three, budget=1000)
        self.assertEqual(self.chosen(r), {"compressed_air_leaks", "hvac_optimization"})
        self.assertEqual(r["curve"]["alone"][0]["id"], "led_lighting")

    def test_target(self):
        led = measure("led_lighting", capex=5e6)
        r = run([led, measure("steam_traps", capex=9e6)], objective="reach_target", target=1)
        self.assertEqual(self.chosen(r), {"led_lighting"})
        far, = self.refused(run([led], objective="reach_target", target=50), "TARGET_OUT_OF_REACH", status="INFEASIBLE")
        self.assertAlmostEqual(far["largest_pct"], 100 * KWH * 0.05 * RATE / (KWH * RATE + M3 * GAS_RATE + 1000), places=6)
        poor, = self.refused(run([led], objective="reach_target", target=1, budget=4e6), "TARGET_NEEDS_MORE_MONEY", status="INFEASIBLE")
        self.assertEqual((poor["needed"], poor["within_budget_pct"]), (5e6, 0))
        self.refused(run([led], objective="reach_target"), "TARGET_MISSING")
        shown = run([led], budget=4e6, target=1)["target"]  # beside another goal it is shown and does not limit
        self.assertEqual((shown["reached"], shown["needed"]), (False, 5e6))
        self.assertAlmostEqual(-shown["largest_change_pct"], far["largest_pct"], places=6)
        exact = 100 * KWH * 0.05 * RATE / (KWH * RATE + M3 * GAS_RATE + 1000)
        self.assertEqual(self.chosen(run([led], objective="reach_target", target=exact)), {"led_lighting"})

    def test_ties_are_decided_the_same_way_every_time(self):
        same = [measure("led_lighting", i, capex=1000) for i in ("first", "second", "third")]
        for order in (same, same[::-1]):
            self.assertEqual(self.chosen(run(order)), {order[0]["id"]})
        self.assertEqual(self.chosen(run([same[0], measure("led_lighting", "cheaper", capex=999)])), {"cheaper"})
        self.assertEqual(self.chosen(run([measure("metering", capex=0)])), set())  # adds nothing: not chosen

    def test_a_larger_budget_is_never_worse_and_the_steps_match_the_solver(self):
        b, p = random_case(1007, 12)
        p["objective"], p["limits"]["yearly_budgets"] = "max_reduction", None
        steps = dp.run(b, p)["frontier"]
        self.assertGreater(len(steps), 3)
        for x, y in zip(steps, steps[1:]):
            self.assertLess((x["capex"], x["avoided_kg"]), (y["capex"], y["avoided_kg"]))
            self.assertLess(x["avoided_kg"], y["avoided_kg"])
        for x in steps[:: max(1, len(steps) // 8)]:
            p["limits"]["budget"] = x["capex"]
            best = self.optimal(dp.run(b, p))
            self.assertEqual(best["measures"], x["measures"])
            for mine, step in ((best["avoided_kg"], x["avoided_kg"]), (best["npv"], x["npv"]), (best["target_year"]["change_on_base_pct"], x["change_on_base_pct"])):
                self.assertAlmostEqual(mine, step, places=1)

    def test_sites_share_only_money(self):
        sites = [site("s1"), site("s2", kwh=2_400_000)]
        two = [measure("led_lighting", "x"), measure("led_lighting", "y", "s2")]
        r = run(two, sites, budget=1_000_000)
        self.assertEqual(self.chosen(r), {"y"})
        self.assertAlmostEqual(run(two, sites)["portfolio"]["avoided_kg"], 5 * 3 * KWH * 0.05 * RATE, places=3)

    def test_sensitivity_equals_a_plan_with_those_assumptions(self):
        ms = [measure("led_lighting"), measure("steam_traps", capex=2e6), measure("heat_pump", capex=5e6)]
        p = plan(ms, budget=6e6)
        s = dp.sensitivity(base(site()), p)
        rows = {(c["name"], c["side"]): c for c in s["cases"]}
        dearer = copy.deepcopy(p)
        for m in dearer["measures"]:
            m["values"]["capex"]["value"] *= 1.3
        cheaper = copy.deepcopy(p)
        for k in ("price_electricity", "price_gas", "price_export"):
            cheaper["sites"]["s1"][k]["value"] *= 0.8
        for key, changed in ((("capex", "high"), dearer), (("price", "low"), cheaper)):
            best = dp.run(base(site()), changed)["portfolio"]
            self.assertEqual(rows[key]["best_measures"], best["measures"])
            if rows[key]["same_choice"]:
                self.assertAlmostEqual(rows[key]["npv"], best["npv"], places=2)
        self.assertEqual((s["probabilities"], {x["of"] for x in s["stability"]}), ("NONE", {len(s["cases"])}))
        self.assertGreaterEqual(s["robust"]["worst_regret"], 0)

    def test_a_balance_that_does_not_close_gives_no_plan(self):
        b, p = random_case(5, 12)
        self.optimal(dp.run(b, p))
        for error in (1e-3, float("nan")):
            with mock.patch.object(dp.dm, "imbalance", return_value=error), self.assertRaises(ArithmeticError):
                dp.run(b, p)
        s = dm.Site("x", (1.0,) * 12, (0.0,) * 12, (0.0,) * 12, None, {}, 0.0, 0.5, None, None, {}, {})
        e = dm.base(s, dm.Case(1))
        self.assertLess(dm.imbalance(s, e), 1e-12)
        e.lost[:] = np.nan
        self.assertTrue(math.isnan(dm.imbalance(s, e)))

    def test_the_same_input_gives_the_same_bytes(self):
        b, p = random_case(3, 12)
        one, two = dp.run(b, p), dp.run(copy.deepcopy(b), copy.deepcopy(p))
        self.assertEqual(dp.sha(one), dp.sha(two))
        p["measures"][0]["values"]["capex"]["value"] += 1
        self.assertNotEqual(dp.run(b, p)["fingerprints"]["scenario"], one["fingerprints"]["scenario"])

    def test_inputs_are_not_changed(self):
        b, p = random_case(5, 12)
        before = dp.sha([b, p])
        dp.run(b, p)
        dp.sensitivity(b, p)
        self.assertEqual(dp.sha([b, p]), before)


class SecondProgram(PlanCase):
    """Every combination of up to 12 measures, tried one by one by code that was written separately."""
    CASES, PART = 240, 0  # each part takes every fourth case

    def test_the_reference_shares_no_code(self):
        text = (Path(__file__).parent / "validation" / "decarb_reference.py").read_text(encoding="utf-8")
        self.assertEqual([x for x in text.splitlines() if x.startswith(("import", "from"))], ["import itertools", "import math"])

    def test_choice_and_figures_equal_full_enumeration(self):
        seen, sizes = {}, []
        for seed in range(self.PART, self.CASES, 4):
            with self.subTest(seed=seed):
                b, p = random_case(seed, 12)
                r, ref = dp.run(b, p), Reference(b, p)
                ids, v = ref.best()
                seen[r["status"]] = seen.get(r["status"], 0) + 1
                sizes.append(len(ref.measures))
                self.assertEqual(r["status"], "INFEASIBLE" if ids is None else "OPTIMAL", r["reasons"])
                if ids is None:
                    continue
                got = self.optimal(r)
                self.assertEqual(tuple(got["measures"]), ids)
                near = lambda x, y, unit: self.assertLessEqual(abs(x - y), max(unit, 1e-9 * abs(y)))
                near(got["avoided_kg"], -v["emissions"] / 1000, 0.01)
                near(got["target_year"]["avoided_kg"], -v["target"] / 1000, 0.01)
                near(got["npv"], -v["cost"] / 100, 0.05)
                near(got["capex"], v["capex"] / 100, 0.01)
                last = ref.year(ids, p["years"])
                for mine, theirs in (("purchased", "grid"), ("use", "kwh"), ("generation", "made"), ("self_used", "used"), ("exported", "sold"), ("gas_m3", "m3"),
                                     ("scope1_kg", "scope1"), ("scope2_location_kg", "scope2_location"), ("scope2_market_kg", "scope2_market"), ("boiler_gj", "boiler_gj")):
                    near(got["path"][-1][mine], last[theirs], 1e-3)
                for mine, theirs in zip(got["cash"], ref.flows(ids)):
                    near(mine["net"], theirs, 0.01)
        self.assertGreater(seen["OPTIMAL"], self.CASES / 4 * 0.5)
        self.assertGreaterEqual(sizes.count(12), 3)

    def test_every_single_combination_has_the_same_value(self):
        for seed in (11, 12, 13):
            b, p = random_case(seed, 9)
            p["limits"].update(budget=None, yearly_budgets=None)
            pl, ref = dp.Plan(b, p), Reference(b, p)
            for t, s in zip(pl.tables(), pl.sites):
                for i in range(len(t.mask)):
                    ids = pl.ids(int(t.mask[i]))
                    v = ref.value(ids)
                    self.assertTrue(math.isclose(t.columns["emissions"][i], v["emissions"], abs_tol=2, rel_tol=1e-11))
                    self.assertTrue(math.isclose(t.columns["cost"][i], v["cost"], abs_tol=2, rel_tol=1e-10))
                    self.assertEqual(t.columns["capex"][i], v["capex"])
                allowed = {tuple(pl.ids(int(m))) for m in t.mask}
                every = {tuple(m.id for j, m in enumerate(s.measures) if n >> j & 1) for n in range(1 << len(s.measures))}
                from decarb_reference import ways
                own = [m for m in ref.measures if m.site == s.id]
                rule = {x for x in every if ways([m for m in own if m.id in x], ref.survey[s.id]) and all(m.id in x for m in own if m.required)}
                self.assertEqual(allowed, rule)


class SecondProgram1(SecondProgram):
    PART = 1


class SecondProgram2(SecondProgram):
    PART = 2


class SecondProgram3(SecondProgram):
    PART = 3


if __name__ == "__main__":
    unittest.main()

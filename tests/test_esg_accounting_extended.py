"""
Comprehensive deterministic unit tests for extended GHG Protocol / GRI 302-1 / IPCC 2006
functions in inference/esg_rag/accounting.py:
- energy_consumption_summary (GRI 302-1)
- calculate_scope3 (GHG Protocol Scope 3 Cat 1–15)
- time_weighted_inclusion_share (GHG Protocol Ch. 5 dated ownership)
- evaluate_base_year_recalculation (GHG Protocol Ch. 5 significance test)
- combine_scope123_uncertainty (IPCC 2006 Approach 1 quadrature)
- Boundary & exception branches in normalize, _generator_checks, uncertainty_summary, calculate
"""
import datetime as dt
import os
import sys
import unittest
from decimal import Decimal as D

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inference"))
from esg_rag import accounting as acc  # noqa: E402
from esg_rag.accounting import (  # noqa: E402
    Activity,
    Facility,
    FacilityOwnershipPeriod,
    Factor,
    HeatingValue,
    Scope3Activity,
    UnitError,
    calculate,
    calculate_scope3,
    combine_scope123_uncertainty,
    combine_sum,
    energy_consumption_summary,
    evaluate_base_year_recalculation,
    normalize,
    time_weighted_inclusion_share,
)


def _act(
    id,
    facility_id="f1",
    activity_type="electricity",
    quantity="1000",
    unit=None,
    start=dt.date(2025, 1, 1),
    end=dt.date(2025, 1, 31),
    **kw,
):
    u = unit if unit is not None else (acc.canonical_unit(activity_type) if activity_type in acc.ACTIVITY_TYPES else "unit")
    return Activity(
        id=id,
        facility_id=facility_id,
        activity_type=activity_type,
        quantity=D(quantity),
        unit=u,
        period_start=start,
        period_end=end,
        **kw,
    )


def _fac(id="f1", region="BD", op=True, fin=True, eq="100"):
    return Facility(id=id, region=region, operational_control=op, financial_control=fin, equity_share_pct=D(eq))


def _factor(id, activity_type, unit, value, method="direct", region="BD", gwp="AR6", kind=None, unc="5"):
    return Factor(
        id=id,
        version=1,
        family=id,
        activity_type=activity_type,
        unit=unit,
        kgco2e_per_unit=D(value),
        region=region,
        gwp_basis=gwp,
        method=method,
        valid_from=dt.date(2024, 1, 1),
        kind=kind,
        uncertainty_pct=D(unc) if unc is not None else None,
    )


class EnergyConsumptionSummaryTest(unittest.TestCase):
    def test_unknown_boundary_method_raises(self):
        with self.assertRaisesRegex(ValueError, "Unknown boundary_method 'bogus'"):
            energy_consumption_summary([], {}, "bogus")

    def test_all_energy_buckets_and_equity_share(self):
        facs = {
            "f1": _fac("f1", op=True, fin=True, eq="100"),
            "f2": _fac("f2", op=False, fin=True, eq="50"),
            "f3": _fac("f3", op=False, fin=False, eq="0"),
        }
        cert_hv = HeatingValue(
            gcv_mj_per_m3=D("40"),
            ncv_to_gcv=D("0.9"),
            reference_conditions="15 C",
            source="CERT-1",
            is_default=False,
        )
        acts = [
            _act("missing", facility_id="unknown", activity_type="diesel", quantity="100"),
            _act("zero", facility_id="f3", activity_type="diesel", quantity="100"),
            _act("gas-cert", facility_id="f1", activity_type="natural_gas", quantity="1000", heating_value=cert_hv, volume_correction=D("1.05")),
            _act("diesel", facility_id="f1", activity_type="diesel", quantity="1000"),
            _act("petrol", facility_id="f2", activity_type="petrol", quantity="200"),
            _act("lpg", facility_id="f1", activity_type="lpg", quantity="100"),
            _act("fo", facility_id="f1", activity_type="furnace_oil", quantity="50"),
            _act("wood", facility_id="f1", activity_type="wood", quantity="1000"),
            _act("bio", facility_id="f2", activity_type="solid_biomass", quantity="400"),
            _act("elec", facility_id="f1", activity_type="electricity", quantity="10000"),
            _act("steam", facility_id="f1", activity_type="purchased_steam", quantity="25"),
            _act("solar", facility_id="f1", activity_type="onsite_renewable_generation", quantity="5000"),
            _act("export", facility_id="f1", activity_type="electricity_export", quantity="2000"),
        ]
        res = energy_consumption_summary(acts, facs, "equity_share")
        # gas-cert: 1000 * 1.05 * 40 * 0.9 / 1000 = 37.800
        # diesel: 1000 * 36.335 / 1000 = 36.335
        # petrol (50%): 100 * 33.0035 / 1000 = 3.30035
        # lpg: 100 * 47.3 / 1000 = 4.730
        # fo: 50 * 38.784 / 1000 = 1.9392
        expected_non_ren = D("37.8") + D("36.335") + D("3.30035") + D("4.73") + D("1.9392")
        # wood: 1000 * 15.6 / 1000 = 15.6; bio (50%): 200 * 15.6 / 1000 = 3.12 -> 18.720
        expected_ren = D("18.720")
        expected_elec = D("36.000")
        expected_steam = D("25.000")
        expected_total_gj = expected_non_ren + expected_ren + expected_elec + expected_steam

        self.assertEqual(res["standard"], "GRI 302-1 (Net Calorific Value basis)")
        self.assertIn("IPCC 2006", res["source_citation"])
        self.assertEqual(res["non_renewable_fuel_gj"], expected_non_ren.quantize(D("0.001")))
        self.assertEqual(res["renewable_biomass_gj"], D("18.720"))
        self.assertEqual(res["electricity_purchased_gj"], D("36.000"))
        self.assertEqual(res["steam_purchased_gj"], D("25.000"))
        self.assertEqual(res["total_energy_gj"], expected_total_gj.quantize(D("0.001")))
        self.assertEqual(res["total_energy_mwh"], (expected_total_gj / D("3.6")).quantize(D("0.001")))
        # Memo items reported separately, excluded from total_energy_gj
        self.assertEqual(res["onsite_renewable_generation_gj"], D("18.000"))
        self.assertEqual(res["electricity_export_gj"], D("7.200"))
        self.assertFalse(res["uses_default_gas_ncv"])

    def test_gas_default_ncv_flags_true_both_when_missing_and_when_default_hv(self):
        facs = {"f1": _fac("f1")}
        # Missing heating_value -> uses DEFAULT_GAS_NCV_MJ_PER_M3 (38.0)
        res_none = energy_consumption_summary(
            [_act("g1", activity_type="natural_gas", quantity="1000", volume_correction=D("1.1"))],
            facs,
            "operational_control",
        )
        self.assertEqual(res_none["non_renewable_fuel_gj"], D("41.800"))
        self.assertTrue(res_none["uses_default_gas_ncv"])

        # Explicit default heating_value
        default_hv = HeatingValue(D("40"), D("0.9"), "15 C", "DEFAULT", is_default=True)
        res_def = energy_consumption_summary(
            [_act("g2", activity_type="natural_gas", quantity="1000", heating_value=default_hv)],
            facs,
            "operational_control",
        )
        self.assertEqual(res_def["non_renewable_fuel_gj"], D("36.000"))
        self.assertTrue(res_def["uses_default_gas_ncv"])


class TimeWeightedOwnershipTest(unittest.TestCase):
    def test_fallback_when_no_matching_spans(self):
        fac = _fac("f1", op=True, fin=False, eq="60")
        other_span = FacilityOwnershipPeriod("f2", dt.date(2025, 1, 1), dt.date(2025, 12, 31), False, False, D("0"))
        self.assertEqual(
            time_weighted_inclusion_share(fac, "equity_share", dt.date(2025, 1, 1), dt.date(2025, 12, 31), [other_span]),
            D("0.6"),
        )

    def test_invalid_period_returns_zero(self):
        fac = _fac("f1")
        span = FacilityOwnershipPeriod("f1", dt.date(2025, 1, 1), None, True, True, D("100"))
        self.assertEqual(
            time_weighted_inclusion_share(fac, "operational_control", dt.date(2025, 6, 1), dt.date(2025, 5, 1), [span]),
            D("0"),
        )

    def test_mid_period_divestment_and_disjoint_spans_and_cap(self):
        fac = _fac("f1", op=True, fin=True, eq="100")
        spans = [
            # Disjoint before period -> ignored
            FacilityOwnershipPeriod("f1", dt.date(2024, 1, 1), dt.date(2024, 12, 31), True, True, D("100")),
            # First 10 days of 30-day period at 60% equity
            FacilityOwnershipPeriod("f1", dt.date(2025, 4, 1), dt.date(2025, 4, 10), True, True, D("60")),
            # Remaining 20 days open-ended (effective_to=None) at 30% equity, financial_control=False
            FacilityOwnershipPeriod("f1", dt.date(2025, 4, 11), None, True, False, D("30")),
            # Disjoint after period -> ignored
            FacilityOwnershipPeriod("f1", dt.date(2025, 6, 1), dt.date(2025, 6, 30), True, True, D("100")),
        ]
        # Equity: (10*0.6 + 20*0.3) / 30 = 12 / 30 = 0.40000000
        self.assertEqual(
            time_weighted_inclusion_share(fac, "equity_share", dt.date(2025, 4, 1), dt.date(2025, 4, 30), spans),
            D("0.40000000"),
        )
        # Financial control: 10 / 30 = 0.33333333
        self.assertEqual(
            time_weighted_inclusion_share(fac, "financial_control", dt.date(2025, 4, 1), dt.date(2025, 4, 30), spans),
            D("0.33333333"),
        )
        # Overlapping spans capped at 1
        overlapping = [
            FacilityOwnershipPeriod("f1", dt.date(2025, 4, 1), dt.date(2025, 4, 30), True, True, D("80")),
            FacilityOwnershipPeriod("f1", dt.date(2025, 4, 1), dt.date(2025, 4, 30), True, True, D("80")),
        ]
        self.assertEqual(
            time_weighted_inclusion_share(fac, "equity_share", dt.date(2025, 4, 1), dt.date(2025, 4, 30), overlapping),
            D("1"),
        )


class BaseYearRecalculationTest(unittest.TestCase):
    def test_above_at_and_below_threshold(self):
        # Exactly at 5.00% threshold -> triggered
        at_thresh = evaluate_base_year_recalculation(D("1000"), D("50"), "Plant acquisition")
        self.assertTrue(at_thresh["recalculation_required"])
        self.assertEqual(at_thresh["status"], "BASE_YEAR_SIGNIFICANT_STRUCTURAL_CHANGE")
        self.assertEqual(at_thresh["pct_change"], D("5.00"))
        self.assertEqual(at_thresh["recalculated_base_year_tco2e"], D("1050.000"))
        self.assertEqual(at_thresh["original_base_year_tco2e"], D("1000"))
        self.assertEqual(at_thresh["structural_change_delta_tco2e"], D("50"))
        self.assertEqual(at_thresh["significance_threshold_pct"], D("5.0"))
        self.assertEqual(at_thresh["reason"], "Plant acquisition")
        self.assertIn("Ch. 5", at_thresh["standard"])

        # Below threshold (4.99%) -> not triggered, base unchanged
        below = evaluate_base_year_recalculation(D("1000"), D("49.9"), "Minor tweak")
        self.assertFalse(below["recalculation_required"])
        self.assertEqual(below["status"], "BELOW_SIGNIFICANCE_THRESHOLD")
        self.assertEqual(below["pct_change"], D("4.99"))
        self.assertEqual(below["recalculated_base_year_tco2e"], D("1000"))

        # Negative delta (divestment) uses abs(delta)
        divest = evaluate_base_year_recalculation(D("1000"), D("-100"), "Divestment", significance_threshold_pct=D("8.0"))
        self.assertTrue(divest["recalculation_required"])
        self.assertEqual(divest["pct_change"], D("10.00"))
        self.assertEqual(divest["recalculated_base_year_tco2e"], D("900.000"))

    def test_zero_base_year_handling(self):
        nonzero = evaluate_base_year_recalculation(D("0"), D("12.5"), "Initial inventory")
        self.assertEqual(nonzero["pct_change"], D("100"))
        self.assertTrue(nonzero["recalculation_required"])
        self.assertEqual(nonzero["recalculated_base_year_tco2e"], D("12.500"))

        zero = evaluate_base_year_recalculation(D("0"), D("0"), "No change")
        self.assertEqual(zero["pct_change"], D("0"))
        self.assertFalse(zero["recalculation_required"])
        self.assertEqual(zero["recalculated_base_year_tco2e"], D("0"))


class Scope3AndCombinedUncertaintyTest(unittest.TestCase):
    def test_empty_scope3_returns_zeroes_and_none_uncertainty(self):
        res = calculate_scope3([])
        self.assertEqual(res["total_kg"], D("0"))
        self.assertEqual(res["total_tco2e"], D("0.000"))
        self.assertEqual(res["by_category_kg"], {})
        self.assertEqual(res["by_category_tco2e"], {})
        self.assertEqual(res["by_method_kg"], {})
        self.assertEqual(res["supplier_specific_share_pct"], D("0.00"))
        self.assertIsNone(res["uncertainty_pct"])
        self.assertFalse(res["blocking"])
        self.assertEqual(res["exceptions"], [])

    def test_scope3_categories_methods_uncertainty_and_exceptions(self):
        records = [
            Scope3Activity("r2", "cat_4_upstream_transport", "average_data", D("500"), "t-km", D("0.2"), "DEFRA 2024"),
            Scope3Activity("r1", "cat_1_purchased_goods", "supplier_specific", D("100"), "kg", D("3.0"), "Supplier EPD", uncertainty_pct=D("8")),
            Scope3Activity("r0", "cat_6_business_travel", "spend_based", D("0"), "USD", D("1.0"), "EEIO"),
            Scope3Activity("bad-cat", "cat_99_bogus", "spend_based", D("10"), "USD", D("1.0"), "Src"),
            Scope3Activity("bad-method", "cat_1_purchased_goods", "guessed", D("10"), "kg", D("1.0"), "Src"),
            Scope3Activity("no-factor", "cat_1_purchased_goods", "hybrid", D("10"), "kg", None, "Src"),
            Scope3Activity("no-source", "cat_1_purchased_goods", "hybrid", D("10"), "kg", D("1.0"), "   "),
        ]
        res = calculate_scope3(records)
        # r1 = 300 kg (supplier_specific, u=8%), r2 = 100 kg (average_data, default u=35%), r0 = 0 kg
        self.assertEqual(res["total_kg"], D("400.000000"))
        self.assertEqual(res["total_tco2e"], D("0.400"))
        self.assertEqual(res["by_category_kg"], {"cat_1_purchased_goods": D("300.000000"), "cat_4_upstream_transport": D("100.000000")})
        self.assertEqual(res["by_category_tco2e"], {"cat_1_purchased_goods": D("0.300"), "cat_4_upstream_transport": D("0.100")})
        self.assertEqual(res["by_method_kg"], {"supplier_specific": D("300.000000"), "average_data": D("100.000000")})
        self.assertEqual(res["supplier_specific_share_pct"], D("75.00"))
        expected_u = combine_sum([(D("300"), D("8")), (D("100"), D("35")), (D("0"), D("50"))]).quantize(D("0.01"))
        self.assertEqual(res["uncertainty_pct"], expected_u)
        self.assertTrue(res["blocking"])
        codes = {e["record_id"]: e["code"] for e in res["exceptions"]}
        self.assertEqual(codes, {
            "bad-cat": "UNKNOWN_SCOPE3_CATEGORY",
            "bad-method": "UNKNOWN_SCOPE3_METHOD",
            "no-factor": "MISSING_SCOPE3_FACTOR",
            "no-source": "MISSING_SCOPE3_FACTOR",
        })
        self.assertTrue(all(e["blocking"] for e in res["exceptions"]))

    def test_combine_scope123_uncertainty_variants(self):
        full = combine_scope123_uncertainty(D("100"), D("10"), D("200"), D("5"), D("300"), D("20"))
        expected = combine_sum([(D("100"), D("10")), (D("200"), D("5")), (D("300"), D("20"))]).quantize(D("0.01"))
        self.assertEqual(full["combined_uncertainty_pct"], expected)
        self.assertEqual(full["scopes_included"], ["scope1", "scope2_location", "scope3"])
        self.assertIn("Quadrature", full["approach"])

        partial = combine_scope123_uncertainty(D("0"), D("10"), D("200"), None, D("300"), D("20"))
        self.assertEqual(partial["combined_uncertainty_pct"], D("20.00"))
        self.assertEqual(partial["scopes_included"], ["scope3"])

        empty = combine_scope123_uncertainty(D("0"), None, D("0"), None, D("0"), None)
        self.assertIsNone(empty["combined_uncertainty_pct"])
        self.assertEqual(empty["scopes_included"], [])


class AccountingEdgeAndBoundaryTest(unittest.TestCase):
    def test_normalize_exact_values_and_error_guards(self):
        self.assertEqual(normalize(D("0"), "MWh", "electricity"), D("0"))
        self.assertEqual(normalize(D("2"), "MWh", "electricity"), D("2000"))
        self.assertEqual(normalize(D("1"), "m3", "diesel"), D("1000"))
        self.assertEqual(normalize(D("1"), "t", "lpg"), D("1000"))
        self.assertEqual(normalize(D("1000"), "MJ", "purchased_steam"), D("1"))
        self.assertEqual(normalize(D("10"), "Sm3", "natural_gas"), D("10"))
        self.assertGreater(normalize(D("10"), "Nm3", "natural_gas"), D("10.5"))
        self.assertGreater(normalize(D("100"), "cft", "natural_gas"), D("2"))
        self.assertEqual(normalize(D("100"), "ft3", "natural_gas"), normalize(D("100"), "cft", "natural_gas"))
        with self.assertRaisesRegex(UnitError, "Unknown activity type 'not_a_real_type'"):
            normalize(D("1"), "kWh", "not_a_real_type")
        with self.assertRaisesRegex(UnitError, "Unknown unit 'furlong'"):
            normalize(D("1"), "furlong", "diesel")
        with self.assertRaisesRegex(UnitError, "cannot be converted"):
            normalize(D("10"), "GJ", "natural_gas")
        with self.assertRaisesRegex(UnitError, "Natural gas must be entered in m3, Sm3, Nm3, or cft"):
            normalize(D("10"), "L", "natural_gas")
        with self.assertRaisesRegex(UnitError, "must not be negative"):
            normalize(D("-0.01"), "kWh", "electricity")
        self.assertEqual(acc.convert(D("5"), "kWh", "kWh"), D("5"))
        with self.assertRaisesRegex(UnitError, "Unknown unit 'bogus'"):
            acc.convert(D("1"), "bogus", "kWh")
        with self.assertRaisesRegex(UnitError, "Unknown unit 'bogus'"):
            acc.convert(D("1"), "kWh", "bogus")
        with self.assertRaisesRegex(UnitError, "Cannot convert between"):
            acc.convert(D("1"), "kg", "kWh")
        with self.assertRaisesRegex(UnitError, "Unknown heating value unit 'bogus'"):
            acc.heating_value_mj_per_m3(D("40"), "bogus")

    def test_generator_plausibility_and_uncertainty_and_calculate_exceptions(self):
        facs = {"f1": _fac("f1", region="BD")}
        factors = [
            _factor("grid", "electricity", "kWh", "0.5", method="location", kind="grid_average", unc="5"),
            _factor("sup", "electricity", "kWh", "0.2", method="market", kind="supplier_specific", unc=None),
            _factor("steam", "purchased_steam", "GJ", "60", method="location", unc="10"),
            _factor("diesel", "diesel", "L", "2.7", method="direct", unc="5"),
            _factor("diesel-other", "diesel", "L", "2.8", method="direct", region="IN", gwp="AR5", unc=None),
            _factor("lpg", "lpg", "kg", "2.98", method="direct", unc="5"),
        ]
        acts = [
            # Unknown facility, unknown activity, non-canonical unit
            _act("u-fac", facility_id="nope", activity_type="diesel", quantity="10", data_quality="billed"),
            _act("u-act", activity_type="coal_bogus", quantity="10", unit="kg", data_quality="billed"),
            _act("bad-u", activity_type="diesel", quantity="10", unit="MWh", data_quality="billed"),
            # Other region factor + mixed GWP basis (AR5 vs AR6) + ungraded + unknown data_quality
            _act("other-reg", activity_type="diesel", quantity="10", factor_id="diesel-other", data_quality=None),
            _act("bad-dq", activity_type="diesel", quantity="10", data_quality="guessed"),
            # Double counted captive electricity
            _act("cap-elec", activity_type="electricity", quantity="100", generator_ref="G1", data_quality="metered"),
            # Generator G-nofuel: output without fuel
            _act("g-out-only", activity_type="captive_generation_output", quantity="500", generator_ref="G-nofuel", data_quality="metered"),
            # Generator G-noout: diesel without output
            _act("g-fuel-only", activity_type="diesel", quantity="100", generator_ref="G-noout", data_quality="billed"),
            # Generator G-band: unconfigured fuel type (lpg)
            _act("g-lpg", activity_type="lpg", quantity="50", generator_ref="G-band", data_quality="billed"),
            # Generator G-oob: ratio 0.80 L/kWh outside 0.22–0.50 -> blocking
            _act("g-oob-fuel", activity_type="diesel", quantity="80", generator_ref="G-oob", data_quality="billed"),
            _act("g-oob-out", activity_type="captive_generation_output", quantity="100", generator_ref="G-oob", data_quality="metered"),
            # Generator G-exact-low: ratio exactly 0.22 L/kWh -> inside band (not flagged!)
            _act("g-ok-fuel", activity_type="diesel", quantity="22", generator_ref="G-ok", data_quality="billed"),
            _act("g-ok-out", activity_type="captive_generation_output", quantity="100", generator_ref="G-ok", data_quality="metered"),
            # Electricity with unselected supplier rate + purchased steam market fallback
            _act("grid-e", activity_type="electricity", quantity="100", data_quality="billed"),
            _act("steam-1", activity_type="purchased_steam", quantity="5", data_quality="billed"),
        ]
        res = calculate(acts, facs, factors, "operational_control")
        codes = {e["code"] for e in res.exceptions}
        for expected_code in (
            "UNKNOWN_FACILITY",
            "UNKNOWN_ACTIVITY_TYPE",
            "NON_CANONICAL_UNIT",
            "SELECTED_FACTOR_OTHER_REGION",
            "MIXED_GWP_BASIS",
            "DATA_QUALITY_UNGRADED",
            "UNKNOWN_DATA_QUALITY",
            "DOUBLE_COUNTED_ELECTRICITY",
            "GENERATOR_FUEL_MISSING",
            "GENERATOR_OUTPUT_MISSING",
            "GENERATOR_BAND_NOT_CONFIGURED",
            "GENERATOR_EFFICIENCY_OUT_OF_BAND",
            "SUPPLIER_RATE_NOT_SELECTED",
            "MARKET_FALLBACK_LOCATION_RATE",
        ):
            self.assertIn(expected_code, codes, f"Missing expected exception {expected_code}")
        # G-ok must NOT trigger GENERATOR_EFFICIENCY_OUT_OF_BAND
        oob_details = [e["detail"] for e in res.exceptions if e["code"] == "GENERATOR_EFFICIENCY_OUT_OF_BAND"]
        self.assertEqual(len(oob_details), 1)
        self.assertIn("G-oob", oob_details[0])
        # Partial uncertainty coverage because diesel-other has unc=None
        self.assertGreater(res.uncertainty["scope1"]["lines_without_uncertainty"], 0)
        self.assertLess(res.uncertainty["scope1"]["coverage_pct"], D("100"))
        self.assertIsNotNone(res.uncertainty["scope2_market"])


if __name__ == "__main__":
    unittest.main()

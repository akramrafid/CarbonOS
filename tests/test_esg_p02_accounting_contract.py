"""Whole results of the Scope 1 and 2 calculation, worked out by hand: every field of a line, an exception and a memo
item that a report, an export or a verifier reads. The working is next to each value. Pure: no database."""
import datetime as dt
import sys
import unittest
from decimal import Decimal as D
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_esg_p02_contracts import HALF, Contract  # noqa: E402
from test_esg_p02_engines import END, FAC, START, acc, act, factor, run, unc  # noqa: E402

JAN = (dt.date(2025, 1, 1), dt.date(2025, 1, 31))
NOT_BOUGHT = ("Electricity from an own generator, solar system or battery is not bought: it is not Scope 2, and a "
              "generator's fuel is already the Scope 1 line")


def source(key, kind, pct, effect, basis="not known"):
    return {"source": key, "kind": kind, "pct": None if pct is None else D(pct), "basis": basis,
            "effect_kg": None if effect is None else D(effect)}


METERED = "CarbonOS default for metered data"


def gas(name, kg, pct=None):
    return acc.GasComponent(name, D(kg), None if pct is None else D(pct))


def heating(**kw):
    values = dict(gcv_mj_per_m3=D(38), ncv_to_gcv=D("0.9"), reference_conditions="15 °C, 101.325 kPa", source="Cert 7")
    return acc.HeatingValue(**{**values, **kw})


def instrument(id="i1", kind="energy_attribute_certificate", ref="REC 1", mwh="0.3", rate="0", **kw):
    values = dict(facility_id="F1", market="R", applies_from=START, applies_to=END, criteria=acc.QUALITY_CRITERIA + (
        acc.DIRECT_CONTRACT_CRITERIA if kind == "power_purchase_agreement" else ()))
    return acc.Instrument(id=id, instrument_type=kind, ref=ref, mwh=D(mwh), kg_per_kwh=D(rate), **{**values, **kw})


class AccountingContract(Contract):
    def equal(self, got, want):
        """assertEqual without the diff of long structures, which takes seconds."""
        if got != want:
            self.fail(f"got  {got!r}\nwant {want!r}")

    def line(self, line, **want):
        for key, value in want.items():
            if getattr(line, key) != value:
                self.fail(f"{key}: got {getattr(line, key)!r}, want {value!r}")

    def issues(self, res, *want):
        """All exceptions of a run, in order: (code, activity, facility, activity type, blocking, detail)."""
        self.equal([tuple(e[k] for k in ("code", "activity_id", "facility_id", "activity_type", "blocking", "detail"))
                    for e in res.exceptions], list(want))


class ScopeOne(AccountingContract):
    def test_gas_on_an_energy_basis(self):
        # 1000 m3 x 1.02 = 1020 m3; x 38 MJ x 0.9 / 1000 = 34.884 GJ
        # per GJ: 56.1 + 0.001 x 29.8 + 0.0001 x 273 = 56.1571 kg. 34.884 x 56.1571 x 50 % = 979.4921382 kg
        # effects: 2 % 19.589843; 3 % 29.384764; CO2 978.4962 x 5 % = 48.92481; CH4 0.5197716 x 50 % = 0.259886;
        # N2O 0.4761666 x 100 % = 0.476167. Root of the sum of squares 60.342 = 6.16 %
        f = factor("gas", "natural_gas", "999", unit="GJ", gases=(gas("CO2", "56.1", 5), gas("CH4_fossil", "0.001", 50),
                                                                  gas("N2O", "0.0001", 100)))
        res = run([act(kind="natural_gas", fac="H", volume_correction=D("1.02"), heating_value=heating(is_default=True, uncertainty_pct=D(3)))],
                  [f], "equity_share", (HALF,))
        self.assertEqual(len(res.lines), 1)
        self.line(res.lines[0], activity_id="a", facility_id="H", scope="1", method="direct", quantity=D(1000), unit="m3",
                  inclusion_share=D("0.5"), factor_id="gas", factor_version=1, factor_value=D("56.1571"),
                  emissions_kg=D("979.492138"), data_quality="metered", uncertainty_pct=D("6.16"), factor_ref=None,
                  formula="1000 m3 (34.8840 GJ NCV) × 56.1571 kgCO2e/GJ × 0.5 share = 979.492138 kgCO2e")
        self.same(res.lines[0].details, {
            "billed_m3": D(1000), "volume_correction": D("1.02"), "standard_m3": D(1020), "gcv_mj_per_m3": D(38),
            "ncv_to_gcv": D("0.9"), "energy_gj_ncv": D("34.884"), "heating_value_source": "Cert 7",
            "reference_conditions": "15 °C, 101.325 kPa", "heating_value_is_default": True,
            "gases_kg": {"CO2": D("978.496200"), "CH4_fossil": D("0.017442"), "N2O": D("0.001744")},
            "uncertainty_sources": [
                source("activity:a", "activity_data", 2, "19.589843", METERED),
                source("heating_value:cert7", "heating_value", 3, "29.384764", "Cert 7"),
                source("factor:gas|CO2", "emission_factor", 5, "48.924810", "approved factor gas v1"),
                source("factor:gas|CH4_fossil", "emission_factor", 50, "0.259886", "approved factor gas v1"),
                source("factor:gas|N2O", "emission_factor", 100, "0.476167", "approved factor gas v1")]})
        self.issues(res, ("HIGH_UNCERTAINTY", "a", "H", "natural_gas", False,
                          "Declared default heating value used (Cert 7); replace with a certificate"))
        self.equal(res.by_facility, {"H": {"scope1_kg": D("979.492138"), "scope2_location_kg": D(0), "scope2_market_kg": D(0)}})
        self.equal((res.scope1_kg, res.scope2_location_kg, res.scope2_market_kg, res.memo, res.excluded, res.gwp_basis,
                    res.boundary_method, res.methodology_version, res.blocking),
                   (D("979.492138"), D(0), None, {}, [], "AR6", "equity_share", "carbonos-ghg-scope12-1.5", False))

    def test_an_uncertified_heating_value_is_unknown(self):
        res = run([act(kind="natural_gas", heating_value=heating())], [factor("gas", "natural_gas", "56", unit="GJ")])
        self.equal(res.lines[0].details["uncertainty_sources"][1], source("heating_value:cert7", "heating_value", None, None))
        self.assertIsNone(res.lines[0].uncertainty_pct)
        self.issues(res)

    def test_biogenic_carbon_is_a_memo_item(self):
        # 200 kg x (0.003 x 27 + 0.0004 x 273 = 0.1902) x 50 % = 19.02 kg; biogenic CO2 200 x 1.8 x 50 % = 180 kg
        f = factor("wood", "wood", "1.99", gases=(gas("CO2_biogenic", "1.8"), gas("CH4_non_fossil", "0.003"), gas("N2O", "0.0004", 10)))
        acts = [act(i, "wood", "100", "H", data_quality="billed") for i in "ab"]
        res = run(acts, [f], "equity_share", (HALF,))
        self.equal((res.scope1_kg, res.memo), (D("19.020000"), {"biogenic_co2_kg": D("180.000000")}))
        self.line(res.lines[0], factor_value=D("0.1902"), emissions_kg=D("9.510000"), uncertainty_pct=None,
                  formula="100 kg × 0.1902 kgCO2e/kg × 0.5 share = 9.510000 kgCO2e")
        # CH4 100 x 0.081 x 0.5 = 4.05 (unknown); N2O 100 x 0.1092 x 0.5 = 5.46, 10 % = 0.546
        self.same(res.lines[0].details, {
            "gases_kg": {"CO2_biogenic": D("90.000000"), "CH4_non_fossil": D("0.150000"), "N2O": D("0.020000")},
            "uncertainty_sources": [source("activity:a", "activity_data", 2, "0.190200", "CarbonOS default for billed data"),
                                    source("factor:wood|CH4_non_fossil", "emission_factor", None, None),
                                    source("factor:wood|N2O", "emission_factor", 10, "0.546000", "approved factor wood v1")]})
        self.issues(res)

    def test_refrigerant_mass_balance(self):
        # (10 - 4) + (20 - 3) + (50 - 52) = 21 kg R-410A x (0.5 x 771 + 0.5 x 3740 = 2255.5) x 50 % = 23682.75 kg
        # 2 % of each term x 1127.75: 225.55; -90.22; 451.1; -67.665; 1127.5 and -1172.86, one source: -45.11
        # root of 225.55^2 + 90.22^2 + 451.1^2 + 67.665^2 + 45.11^2 = 519.017 = 2.19 %
        mb = acc.MassBalance(D(10), D(4), D(20), D(3), D(50), D(52), D(7), ("e1", "e2"))
        a = act(kind="refrigerant", q="0", fac="H", refrigerant="R-410A", mass_balance=mb)
        res = run([a], [], "equity_share", (HALF,))
        self.line(res.lines[0], activity_id="a", facility_id="H", scope="1", method="direct", quantity=D(21), unit="kg",
                  inclusion_share=D("0.5"), factor_id=None, factor_version=None, factor_value=D("2255.5"),
                  emissions_kg=D("23682.750000"), data_quality="metered", uncertainty_pct=D("2.19"),
                  factor_ref="IPCC AR6 GWP-100 R-410A",
                  formula="((10 − 4) + (20 − 3) + (50 − 52)) kg R-410A × GWP 2255.50 (AR6) × 0.5 share = 23682.750000 kgCO2e")
        term = lambda name, effect: source(f"activity:a|{name}", "activity_data", 2, effect, METERED)
        self.same(res.lines[0].details, {
            "refrigerant": "R-410A", "net_kg": D(21), "stored_start_kg": D(10), "stored_end_kg": D(4), "purchased_kg": D(20),
            "returned_or_sold_kg": D(3), "equipment_charge_start_kg": D(50), "equipment_charge_end_kg": D(52),
            "recharged_kg": D(7), "register_event_ids": ["e1", "e2"],
            "uncertainty_sources": [term("stored_start", "225.55"), term("stored_end", "-90.22"), term("purchased", "451.1"),
                                    term("returned_or_sold", "-67.665"), term("equipment_charge", "1127.75"),
                                    term("equipment_charge", "-1172.86")]})
        self.equal(res.scope1_kg, D("23682.750000"))
        self.issues(res)

    def test_refrigerants_that_give_no_scope_one_line(self):
        mb = lambda start, end="0": acc.MassBalance(D(start), D(end), D(0), D(0))
        gone = lambda id, **kw: act(id, "refrigerant", "0", **kw)
        res = run([gone("a", refrigerant="R-134a"), gone("b", refrigerant="R-134a", mass_balance=mb(1, 3)),
                   gone("c", refrigerant="R-999", mass_balance=mb(1)), gone("d", refrigerant="R-22", mass_balance=mb(2)),
                   gone("e", refrigerant="R-22", mass_balance=mb(1)), gone("f", mass_balance=mb(1)),
                   gone("g", refrigerant="R-134a", mass_balance=mb(0))], [])
        needs = "Refrigerant needs stored, purchased and returned/sold kg"
        self.issues(res, ("MISSING_MASS_BALANCE", "a", "F1", "refrigerant", True, needs),
                    ("DATA_INCONSISTENT", "b", "F1", "refrigerant", True,
                     "Mass balance ((1 − 3) + (0 − 0) + (0 − 0)) = -2 kg is negative: check stock counts, purchase and "
                     "return records and the equipment register"),
                    ("UNKNOWN_REFRIGERANT_OR_GWP_BASIS", "c", "F1", "refrigerant", True, "R-999 / AR6"),
                    ("MISSING_MASS_BALANCE", "f", "F1", "refrigerant", True, needs))
        why = "R-22 is a Montreal Protocol gas: reported separately"
        self.equal(res.excluded, [{"activity_id": i, "facility_id": "F1", "reason": why} for i in "de"])
        self.equal(res.memo, {"montreal_protocol_gases_kgco2e": D("5880.000000")})  # 3 kg x 1960
        self.equal([(l.activity_id, l.emissions_kg) for l in res.lines], [("g", D(0))])

    def test_records_that_cannot_be_calculated(self):
        diesel, other = factor("d", "diesel", "2.7"), factor("d2", "diesel", "2.7", region="X")
        acts = [act("a", "diesel", fac="?"), act("b", "coal", unit="kg"), act("c", "diesel", unit="kL"), act("d", "petrol"),
                act("e", "diesel", factor_id="d2"), act("f", "natural_gas"), act("g", "wood"), act("h", "lpg"),
                act("i", "diesel", data_quality=None), act("j", "diesel", data_quality="guess"),
                act("k", "diesel", uncertainty_pct=D(-1))]
        res = run(acts, [diesel, other, factor("gas", "natural_gas", "56", unit="GJ"), factor("wood", "wood", "1.9"),
                         factor("lpg", "lpg", "3", gwp_basis="AR9", gases=(gas("CO2", "3"),))])
        self.issues(res, ("UNKNOWN_FACILITY", "a", "?", "diesel", True, ""), ("UNKNOWN_ACTIVITY_TYPE", "b", "F1", "coal", True, ""),
                    ("NON_CANONICAL_UNIT", "c", "F1", "diesel", True, "kL"), ("MISSING_FACTOR", "d", "F1", "petrol", True, ""),
                    ("SELECTED_FACTOR_OTHER_REGION", "e", "F1", "diesel", False, "d2 is for region X; the facility is in R"),
                    ("MISSING_HEATING_VALUE", "f", "F1", "natural_gas", True,
                     "Gas on an energy basis needs a distributor/Petrobangla heating value"),
                    ("BIOMASS_FACTOR_NEEDS_GASES", "g", "F1", "wood", True, "wood is CO2e-only; biogenic CO2 would enter Scope 1"),
                    ("UNSUPPORTED_GWP_BASIS", "h", "F1", "lpg", True, "lpg: AR9"),
                    ("INVALID_UNCERTAINTY", "k", "F1", "diesel", True,
                     "activity:k: Uncertainty must be between 0 and 1000 %, not -1"),
                    ("DATA_QUALITY_UNGRADED", "i", "F1", "diesel", False, "Grade the record: metered/billed/estimated/default"),
                    ("UNKNOWN_DATA_QUALITY", "j", "F1", "diesel", True, "guess"))
        self.equal([l.activity_id for l in res.lines], ["e", "i", "j", "k"])
        self.equal(res.lines[3].details["uncertainty_sources"][0],
                   source("activity:k", "activity_data", None, None, "stated on the record"))
        self.assertTrue(res.blocking)

    def test_mixed_gwp_bases_block(self):
        res = run([act("a", "diesel"), act("b", "petrol")],
                  [factor("d", "diesel", "2.7"), factor("p", "petrol", "2.3", gwp_basis="AR5")])
        self.issues(res, ("MIXED_GWP_BASIS", None, None, None, True, "AR5, AR6"))
        res = run([act("a", "diesel")], [factor("d", "diesel", "2.7", gwp_basis="AR5")], gwp_basis="AR6")
        self.issues(res, ("MIXED_GWP_BASIS", None, None, None, True, "AR5, AR6"))
        # the basis of the line, not of a loaded factor that nothing uses
        res = run([act("a", "diesel")], [factor("d", "diesel", "2.7", gwp_basis="AR5"), factor("p", "petrol", "2.3")])
        self.equal((res.gwp_basis, res.exceptions), ("AR5", []))

    def test_ownership_and_memo_items(self):
        out = acc.Facility("O", "R", False, False, D(0))
        span = lambda first, last, control, fac="F1": acc.FacilityOwnershipPeriod(fac, first, last, control, control, D(100))
        july = dt.date(2025, 7, 1)
        acts = [act("a", "diesel", fac="O"), act("b", "diesel"), act("c", "storage_charge", "40", "H"), act("d", "storage_charge", "2", "H")]
        res = run(acts, [factor("d", "diesel", "2.7")], facs=(FAC, HALF, out),
                  ownership=(span(START, july - dt.timedelta(1), True), span(july, None, False)))
        self.issues(res, ("OWNERSHIP_CHANGES_WITHIN_RECORD", "b", "F1", "diesel", True,
                          "The operational_control share changes on 2025-07-01; split the record there using a meter "
                          "reading or bill for each part"))
        self.equal(res.excluded, [{"activity_id": "a", "facility_id": "O", "reason": "Facility outside operational_control boundary"}])
        self.equal(res.memo, {"storage_charge": D(42)})
        res = run([act("b", "diesel")], [], ownership=(span(START, None, True), span(july, None, False)))
        self.equal(res.exceptions[0]["detail"], "Two ownership entries disagree on 2025-07-01; void the wrong one")
        # spans that end the day before the record, start the day after it or belong to another site change nothing
        res = run([act("b", "diesel", start=JAN[0], end=JAN[1])], [factor("d", "diesel", "2.7")], ownership=(
            span(dt.date(2024, 1, 1), dt.date(2024, 12, 31), False), span(JAN[0], JAN[1], True),
            span(dt.date(2025, 2, 1), None, False), span(JAN[0], None, False, "X")))
        self.equal((res.exceptions, res.scope1_kg), ([], D("2700.000000")))

    def test_generators(self):
        out = lambda id, gen, q="1000", fac="F1": act(id, "captive_generation_output", q, fac, generator_ref=gen)
        fuel = lambda id, gen, q, kind="diesel", fac="F1", **kw: act(id, kind, q, fac, generator_ref=gen, **kw)
        gas_f = factor("gas", "natural_gas", "56", unit="GJ")
        acts = [out("a", "G1"), out("b", "G2"), fuel("c", "G2", "300"), fuel("d", "G2", "200.06"), out("e", "G3"),
                fuel("f", "G3", "300", "natural_gas", heating_value=heating()), out("g", "G4"), fuel("h", "G4", "10", "petrol"),
                fuel("i", "G5", "10"), out("j", "G6"), fuel("k", "G6", "200"), out("l", "G7"), fuel("m", "G7", "450"),
                out("n", "G2", fac="H"), act("o", generator_ref="G1")]
        res = run(acts, [factor("d", "diesel", "2.7"), factor("p", "petrol", "2.3"), gas_f], facs=(FAC, HALF))
        # G2: 500.06 L / 1000 kWh. G3: 300 m3 x 38 x 0.9 = 10260 MJ / 1000 kWh, inside. G6 and G7 are on the limits.
        # The electricity record on G1 is not its fuel.
        self.issues(res, ("DOUBLE_COUNTED_ELECTRICITY", "o", "F1", "electricity", True, NOT_BOUGHT),
                    ("GENERATOR_FUEL_MISSING", None, "F1", "captive_generation_output", False,
                          "Generator G1: 1000 kWh output but no fuel record; its Scope 1 fuel may be missing"),
                    ("GENERATOR_FUEL_MISSING", None, "H", "captive_generation_output", False,
                     "Generator G2: 1000 kWh output but no fuel record; its Scope 1 fuel may be missing"),
                    ("GENERATOR_EFFICIENCY_OUT_OF_BAND", None, "F1", "diesel", True,
                     "Generator G2: 0.5001 L/kWh outside 0.20–0.45 L/kWh"),
                    ("GENERATOR_BAND_NOT_CONFIGURED", None, "F1", "petrol", False, "Generator G4: no plausibility band for petrol"),
                    ("GENERATOR_OUTPUT_MISSING", None, "F1", "diesel", False,
                     "Generator G5: no captive_generation_output kWh to check L/kWh"))
        self.equal(res.memo, {"captive_generation_output": D(7000)})
        two = [out("a", "G", "100"), fuel("b", "G", "20", "natural_gas", heating_value=heating()),
               fuel("c", "G", "30", "natural_gas", heating_value=heating())]  # 50 m3 x 34.2 = 1710 MJ
        self.equal(run(two, [gas_f]).exceptions[0]["detail"], "Generator G: 17.1000 MJ/kWh outside 7.5–13.0 MJ/kWh")
        self.equal(run([out("a", "G"), fuel("b", "G", "100")], [factor("d", "diesel", "2.7")],
                       generator_bands={"diesel": (D(0), D(1), "L/kWh")}).exceptions, [])


class ScopeTwo(AccountingContract):
    def test_instruments_first_then_the_grid(self):
        # 1000 kWh: 300 at 0, 200 at 0.05 = 10 kg, 500 at the grid average 0.5 = 250 kg. Location: 500 kg.
        ppa = instrument("i2", "power_purchase_agreement", "PPA 9", "0.2", "0.05", uncertainty_pct=D(10))
        res = run([act()], [factor()], instruments=[ppa, instrument()])
        self.equal((res.scope2_location_kg, res.scope2_market_kg, res.scope1_kg), (D("500.000000"), D("260.000000"), D(0)))
        self.equal(res.by_facility, {"F1": {"scope1_kg": D(0), "scope2_location_kg": D(500), "scope2_market_kg": D(260)}})
        self.equal([(l.method, l.quantity) for l in res.lines], [("location", D(1000)), ("market", D(300)), ("market", D(200)), ("market", D(500))])
        self.line(res.lines[2], activity_id="a", facility_id="F1", scope="2", unit="kWh", inclusion_share=D(1), factor_id=None,
                  factor_version=None, factor_value=D("0.05"), emissions_kg=D("10.000000"), data_quality="metered",
                  uncertainty_pct=D("10.20"), factor_ref="power_purchase_agreement PPA 9",  # root of 2^2 + 10^2
                  formula="200.0 kWh × 0.05 kgCO2e/kWh (power_purchase_agreement PPA 9) × 1 share = 10.000000 kgCO2e")
        self.same(res.lines[2].details, {"market_level": "contractual_instrument", "instrument_id": "i2", "uncertainty_sources": [
            source("activity:a", "activity_data", 2, "0.200000", METERED),
            source("instrument:i2", "contractual_instrument", 10, "1.000000", "stated with the instrument")]})
        self.equal(res.lines[1].details["uncertainty_sources"][1], source("instrument:i1", "contractual_instrument", None, 0))
        self.line(res.lines[3], emissions_kg=D("250.000000"), factor_id="grid", scope="2", factor_ref=None,
                  formula="500.0 kWh × 0.5 kgCO2e/kWh × 1 share = 250.000000 kgCO2e")
        self.same(res.lines[3].details, {"market_level": "grid_average", "uncertainty_sources": [
            source("activity:a", "activity_data", 2, "5.000000", METERED),
            source("factor:grid", "emission_factor", 10, "25.000000", "approved factor grid v1")]})
        self.issues(res, ("MARKET_FALLBACK_GRID_AVERAGE", "a", "F1", "electricity", False,
                          "500.0 kWh: no qualifying contractual instrument, supplier-specific rate or residual mix applies, "
                          "so the grid-average rate is used and disclosed"))

    def test_instruments_that_cover_everything_or_nothing(self):
        rows = [instrument("i1", mwh="0.7"), instrument("i2", ref="rec 1"), instrument("i3", ref="REC 3", market="X", criteria=()),
                instrument("i4", "gift", "REC 4"), instrument("i5", ref="REC 5", mwh="0.8")]
        res = run([act()], [factor()], instruments=rows)
        self.issues(res, *[(code, None, "F1", "electricity", False, detail) for code, detail in (
            ("INSTRUMENT_FAILS_QUALITY_CRITERIA", "rec 1 is not used; not met: unique_claim (same reference as i1)"),
            ("INSTRUMENT_FAILS_QUALITY_CRITERIA", "REC 3 is not used; not met: conveys_emission_rate, unique_claim, "
                                                  "retired_for_entity, vintage_close_to_consumption, same_market"),
            ("INSTRUMENT_FAILS_QUALITY_CRITERIA", "REC 4 is not used; not met: instrument type 'gift'"),
            ("INSTRUMENT_KWH_UNUSED", "REC 5: 500.0 of 800.0 kWh not applied (no grid electricity at this facility "
                                      "inside its dates); they are not claimed"))])
        self.equal((res.scope2_market_kg, len(res.lines)), (D(0), 3))

    def test_own_supply_is_not_bought(self):
        acts = [act("a", generator_ref="G"), act("b", meter_ref="M"), act("c", meter_ref="N"), act("d", "onsite_renewable_generation", meter_ref="M"),
                act("e", "purchased_steam", "10", meter_ref="N")]
        steam = factor("steam", "purchased_steam", "60")
        res = run(acts, [factor(), steam], instruments=[instrument(mwh="9")])
        self.issues(res, *[("DOUBLE_COUNTED_ELECTRICITY", i, "F1", "electricity", True, NOT_BOUGHT) for i in "ab"],
                    ("MARKET_FALLBACK_LOCATION_RATE", "e", "F1", "purchased_steam", False,
                     "10 GJ: no supplier-specific rate is selected, so the location-based rate is used and disclosed"),
                    ("INSTRUMENT_KWH_UNUSED", None, "F1", "electricity", False,
                     "REC 1: 8000 of 9000 kWh not applied (no grid electricity at this facility inside its dates); "
                     "they are not claimed"))
        self.equal((res.scope2_location_kg, res.scope2_market_kg), (D(1100), D(600)))
        self.equal([l.details.get("market_level") for l in res.lines],
                   [None, "contractual_instrument", None, "location_rate"])

    def test_market_factor_errors(self):
        market = lambda family, kind, **kw: acc.replace(factor(family, value="0.4", method="market", **kw), kind=kind)
        supplier, residual = market("s", "supplier_specific"), market("r", "residual_mix")
        cases = [
            ([residual, supplier], "r", None),
            ([residual], "s", ("MISSING_MARKET_BASED_INPUT", False, "SELECTED_FACTOR_NOT_APPROVED: the selected market factor cannot be used")),
            ([residual, market("q", "residual_mix")], None, ("MISSING_MARKET_BASED_INPUT", False, "More than one approved residual_mix "
                                                             "factor applies; select one (market_factor_id)")),
            ([market("x", "supplier_specific", region="X")], "x", ("MARKET_FACTOR_OTHER_MARKET", True, acc.MARKET_ERROR_DETAILS["MARKET_FACTOR_OTHER_MARKET"])),
            ([market("m", "grid_combined_margin")], None, ("MARGIN_FACTOR_NOT_ALLOWED", True, "")),
            ([residual, market("g", "grid_average")], "g", ("MARKET_HIERARCHY_VIOLATION", True, "The selected factor ranks below an "
                                                            "available residual_mix rate (Scope 2 Guidance hierarchy)"))]
        for factors, chosen, want in cases:
            res = run([act(market_factor_id=chosen)], [factor()] + factors)
            if want is None:
                self.equal((res.exceptions, res.scope2_market_kg), ([], D(400)))
                continue
            code, blocking, detail = want
            self.issues(res, (code, "a", "F1", "electricity", blocking, detail))
            self.equal((res.scope2_market_kg, res.by_facility["F1"]["scope2_market_kg"]), (None, None))
        res = run([act()], [supplier])  # nothing for the location-based figure either
        self.issues(res, ("MISSING_FACTOR", "a", "F1", "electricity", True, ""), (
            "MISSING_MARKET_BASED_INPUT", "a", "F1", "electricity", False, acc.MARKET_ERROR_DETAILS["NO_GRID_AVERAGE_FALLBACK"]))
        self.equal(run([act()], [factor(), supplier]).exceptions[1], {
            "code": "SUPPLIER_RATE_NOT_SELECTED", "activity_id": "a", "facility_id": "F1", "activity_type": "electricity",
            "blocking": False, "detail": "An approved supplier-specific rate exists for this grid region; select it "
                                         "(market_factor_id) if this supply is bought under that contract"})

    def test_a_bill_across_two_factor_years(self):
        # 16 June to 15 July: 15 of 30 days in each month. 500 x 0.5 + 500 x 0.6 = 550 kg
        june, july = dt.date(2025, 6, 30), dt.date(2025, 7, 1)
        old, new = factor(valid_to=june), factor(value="0.6", id="grid2", version=2, valid_from=july)
        res = run([act(start=dt.date(2025, 6, 16), end=dt.date(2025, 7, 15))], [old, new])
        self.equal([(l.method, l.quantity, l.factor_id, l.emissions_kg, l.details["month_segment"], l.details.get("market_level"))
                    for l in res.lines],
                   [(m, D(500), f, kg, seg, level) for m, level in (("location", None), ("market", "grid_average"))
                    for f, kg, seg in (("grid", D(250), "2025-06-16..2025-06-30"), ("grid2", D(300), "2025-07-01..2025-07-15"))])
        # one record and one factor family: 2 % and 10 % of the whole 550 kg, not of each half
        self.equal(res.uncertainty["scope2_location"]["uncertainty_pct"], D("10.20"))
        self.equal(res.exceptions[0]["detail"][:26], "1000.0000000000 kWh: no qu")


class Summary(AccountingContract):
    def test_uncertainty_of_every_total(self):
        # F1: 1000 kWh = 500 kg (10; 50), F2: 2000 kWh = 1000 kg (20; 100). Shared 150: root of 22500 + 100 + 400 = 151.657509
        # = 10.11 % of 1500 kg. Diesel at F2 only: 270 kg, 2 % and 5 %: 5.39 %. Each site alone 10.20 %.
        facs = (FAC, acc.Facility("F2", "R", True, True, D(100)))
        fs = [factor(correlations=(("diesel", D("0.5")), ("up", D("0.2")))), factor("diesel", "diesel", "2.7", "5", correlations=(("grid", D("0.4")),))]
        res = run([act("a"), act("b", q="2000", fac="F2"), act("c", "diesel", "100", "F2")], fs, facs=facs)
        u = res.uncertainty
        self.equal(sorted(u), ["approach", "assumptions", "by_facility", "correlations", "model", "scope1", "scope2_location", "scope2_market"])
        self.equal((u["model"], u["approach"], u["assumptions"]), ("carbonos-uncertainty-2", unc.APPROACH, list(unc.ASSUMPTIONS)))
        self.equal(u["correlations"], [{"between": ["factor:diesel", "factor:grid"], "r": D("0.5")},
                                       {"between": ["factor:grid", "factor:up"], "r": D("0.2")}])
        pct = lambda part: tuple(part[k]["uncertainty_pct"] for k in ("scope1", "scope2_location", "scope2_market"))
        self.equal(pct(u), (D("5.39"), D("10.11"), D("10.11")))
        self.equal({k: pct(v) for k, v in u["by_facility"].items()},
                   {"F1": (None, D("10.20"), D("10.20")), "F2": (D("5.39"), D("10.20"), D("10.20"))})
        self.equal(u["by_facility"]["F1"]["scope1"]["status"], "NOT_APPLICABLE")
        self.equal(u["scope2_location"]["interval"], {"low_kg": D("1348.342491"), "high_kg": D("1651.657509"), "distribution": "normal"})
        self.assertIsNone(run([act("c", "diesel")], fs).uncertainty["scope2_market"])


class SmallParts(AccountingContract):
    def test_units(self):
        cases = [(acc.convert, (D(1), "x", "L"), "Unknown unit 'x'"), (acc.convert, (D(1), "L", "y"), "Unknown unit 'y'"),
                 (acc.convert, (D(1), "L", "kg"), "Cannot convert between volume (L) and mass (kg)"),
                 (acc.canonical_unit, ("coal",), "Unknown activity type 'coal'"),
                 (acc.normalize, (D(1), "x", "diesel"), "Unknown unit 'x'"),
                 (acc.normalize, (D(1), "kg", "diesel"), "Unit 'kg' cannot be converted to 'L' for diesel"),
                 (acc.normalize, (D(1), "L", "natural_gas"), "Natural gas must be entered in m3, Sm3, Nm3, or cft"),
                 (acc.normalize, (D(-1), "L", "diesel"), "Quantity must not be negative"),
                 (acc.heating_value_mj_per_m3, (D(1), "x"), "Unknown heating value unit 'x'")]
        for call, args, message in cases:
            with self.assertRaises(acc.UnitError) as error:
                call(*args)
            self.assertEqual(str(error.exception), message)
        self.equal([acc.normalize(D(1), u, "natural_gas") for u in ("m3", "Sm3")], [D(1), D(1)])
        self.equal([round(acc.normalize(D(1), u, "natural_gas"), 6) for u in ("Nm3", "cft", "ft3")], [D("1.054915"), D("0.028317"), D("0.028317")])
        self.equal((acc.normalize(D(0), "kL", "diesel"), acc.convert(D(2), "kL", "L")), (D(0), D(2000)))
        self.equal((acc.to_tonnes(D("0.5")), acc._pct(D("0.125"))), (D("0.001"), D("0.13")))

    def test_shares(self):
        joint = acc.Facility("J", "R", False, True, D(40), None, D(30))
        self.equal([acc.inclusion_share(joint, m) for m in acc.BOUNDARY_METHODS], [D(0), D("0.3"), D("0.4")])
        self.equal([acc.inclusion_share(acc.Facility("E", "R", True, True, D(p)), "equity_share") for p in (0, 100)], [D(0), D(1)])
        bad = [(acc.Facility("J", "R", True, True, D(40), None, D(p)), "financial_control",
                "Joint financial control share for facility J must be between 0 and 100") for p in (0, 100)]
        bad += [(acc.Facility("E", "R", True, True, D(p)), "equity_share", "Equity share for facility E must be 0–100") for p in (-1, 101)]
        for fac, method, message in bad + [(joint, "x", "Unknown boundary method 'x'")]:
            with self.assertRaises(ValueError) as error:
                acc.inclusion_share(fac, method)
            self.assertEqual(str(error.exception), message)
        with self.assertRaises(ValueError) as error:
            run([], [], "x")
        self.assertEqual(str(error.exception), "Unknown boundary method 'x'")

    def test_which_factor(self):
        a = act(start=JAN[0], end=JAN[1])
        pick = lambda factors, chosen=None, region="R", method="location": acc.select_factor(a, region, method, factors, chosen)
        v1, v2 = factor(id="v1"), factor(id="v2", version=2)
        off = factor(id="v3", version=3, retired=True)
        self.equal(pick([v2, v1]), (v2, None))
        self.equal(pick([v1], "v1"), (v1, None))
        cases = [([], None, "MISSING_FACTOR"), ([v1, off], None, "FACTOR_RETIRED"), ([v1, factor("other")], None, "AMBIGUOUS_FACTOR"),
                 ([off], "v3", "SELECTED_FACTOR_NOT_APPROVED"), ([v1], "x", "SELECTED_FACTOR_NOT_APPROVED"),
                 ([factor(id="d", kind="diesel")], "d", "SELECTED_FACTOR_NOT_APPLICABLE"),
                 ([factor(id="x", region="X")], "x", "SELECTED_FACTOR_OTHER_REGION"),
                 ([factor(id="m", kind="electricity", valid_from=JAN[1])], "m", "SELECTED_FACTOR_NOT_APPLICABLE"),
                 ([factor(id="m", valid_to=JAN[0])], "m", "SELECTED_FACTOR_NOT_APPLICABLE")]
        for factors, chosen, code in cases:
            self.equal(pick(factors, chosen), (None, code))
        one_day = factor(valid_from=JAN[0], valid_to=JAN[1])  # both limits belong to the period
        self.equal(pick([one_day]), (one_day, None))
        self.equal([acc.factor_kind_error(acc.replace(v1, kind=k)) for k in ("grid_combined_margin", "x", None, "residual_mix", "grid_average")],
                   ["MARGIN_FACTOR_NOT_ALLOWED", "UNKNOWN_FACTOR_KIND", "FACTOR_KIND_UNDECLARED", "FACTOR_KIND_NOT_ALLOWED", None])

    def test_months(self):
        # 100 kWh over 20 December to 10 February: 12, 31 and 10 of 53 days; the last month takes the rest
        got = acc.month_segments(act(q="100", start=dt.date(2024, 12, 20), end=dt.date(2025, 2, 10)))
        self.equal([(str(s.period_start), str(s.period_end), s.quantity) for s in got],
                   [("2024-12-20", "2024-12-31", D("22.6415094340")), ("2025-01-01", "2025-01-31", D("58.4905660377")),
                    ("2025-02-01", "2025-02-10", D("18.8679245283"))])


if __name__ == "__main__":
    unittest.main()

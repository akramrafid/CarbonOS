"""
The homepage bill-to-carbon demonstration must show what the real accounting engine computes.

tests/fixtures/marketing_bill_demo.json holds the demo inputs (act-demo-1 / fac-f-1 from the frontend demo fixtures)
and the expected line. tests/js/marketingBillDemo.test.mjs checks the browser calculation against the same file.
The factor is a demo placeholder, not a published factor.
"""
import datetime as dt
import json
import os
import sys
import unittest
from decimal import Decimal as D

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inference"))
from esg_rag.accounting import Activity, Facility, Factor, calculate, to_tonnes  # noqa: E402

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "marketing_bill_demo.json")


def load_fixture():
    with open(FIXTURE, encoding="utf-8") as handle:
        return json.load(handle)


class MarketingBillDemoMatchesEngine(unittest.TestCase):
    def setUp(self):
        self.fx = load_fixture()
        a, fac, f = self.fx["activity"], self.fx["facility"], self.fx["factor"]
        self.activity = Activity(
            id=a["id"], facility_id=a["facility_id"], activity_type=a["activity_type"], quantity=D(a["quantity"]),
            unit=a["unit"], period_start=dt.date.fromisoformat(a["period_start"]),
            period_end=dt.date.fromisoformat(a["period_end"]), data_quality="billed")
        self.facility = Facility(id=fac["id"], region=fac["region"], operational_control=fac["operational_control"],
                                 financial_control=fac["financial_control"], equity_share_pct=D(fac["equity_share_pct"]))
        self.factor = Factor(
            id=f["id"], version=f["version"], family=f["family"], activity_type=f["activity_type"], unit=f["unit"],
            kgco2e_per_unit=D(f["kgco2e_per_unit"]), region=f["region"], gwp_basis=f["gwp_basis"], method=f["method"],
            valid_from=dt.date.fromisoformat(f["valid_from"]), kind=f["kind"])

    def test_engine_produces_the_demo_lines(self):
        result = calculate([self.activity], {self.facility.id: self.facility}, [self.factor], self.fx["boundary_method"])
        expected = self.fx["expected"]
        self.assertFalse(result.blocking, result.exceptions)
        got = [{"scope": line.scope, "method": line.method, "factor_id": line.factor_id,
                "emissions_kg": str(line.emissions_kg.quantize(D("0.000001"))), "formula": line.formula,
                **({"market_level": line.details["market_level"]} if "market_level" in line.details else {})}
               for line in result.lines]
        self.assertEqual(got, expected["lines"])
        self.assertEqual(str(to_tonnes(result.scope2_location_kg)), expected["scope2_location_tonnes"])
        self.assertEqual(str(to_tonnes(result.scope2_market_kg)), expected["scope2_market_tonnes"])
        self.assertEqual([{"code": e["code"], "blocking": e["blocking"]} for e in result.exceptions],
                         expected["disclosed_exceptions"])

    def test_no_factor_means_no_number(self):
        # The demo's governance stage states the engine refuses to calculate without an approved factor.
        result = calculate([self.activity], {self.facility.id: self.facility}, [], self.fx["boundary_method"])
        self.assertEqual(result.lines, [])
        self.assertTrue(result.blocking)
        self.assertEqual(result.scope2_location_kg, D(0))


if __name__ == "__main__":
    unittest.main()

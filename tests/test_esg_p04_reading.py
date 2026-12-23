"""P04: a value that can be read in two ways is never guessed (numbers, dates, duplicates)."""
import datetime as dt
import os
import sys
import unittest
from decimal import Decimal as D

sys.path.insert(0, os.path.dirname(__file__))
from esg_harness import ESGApiTestCase, auth  # noqa: E402
from esg_rag import bill_extract as bx  # noqa: E402
from esg_rag import bill_profiles as bp  # noqa: E402
from esg_rag.bill_text import AmbiguousNumber, BillParseError, day_first_unproven, parse_date, parse_number  # noqa: E402

API = "/api/esg"
PROFILE = """
schema: carbonos.bill_profile/1
profile_key: p04-%s
issuer: SYNTHETIC %s
document_type: electricity_ht
layout_version: "1"
languages: [en, bn]
effective_from: 2025-01-01
detect: {all_of: ["SYNTHETIC %s"]}
sections: {meter: {repeat_anchor: ["Meter No"]}}
fields:
  - {key: account.number, required: true, hints: [{anchor: ["Account No"], take: value}]}
  - {key: bill.number, hints: [{anchor: ["Bill No"], take: value}]}
  - {key: period.start, required: true, hints: [{anchor: ["Period From"]}]}
  - {key: period.end, required: true, hints: [{anchor: ["Period To"]}]}
  - {key: energy.kwh.total, required: true, unit: kWh, hints: [{anchor: ["Total Energy"]}]}
  - {key: meter.serial, hints: [{anchor: ["Meter No"], take: value}]}
rulesets: [period]
"""


class Numbers(unittest.TestCase):
    def test_grouping_that_is_correct_is_read(self):
        for text, want in (("1234.5", "1234.5"), ("1,234,567.5", "1234567.5"), ("12,34,567", "1234567"), ("১,২৩,৪৫৬.৫", "123456.5"),
                           ("1,234", "1234"), ("12 345", "12345"), ("-1,200", "-1200"), ("0.75", "0.75")):
            self.assertEqual(parse_number(text), D(want), text)

    def test_grouping_that_is_not_correct_is_refused_and_never_becomes_another_number(self):
        for text in ("1.234,56", "12,40", "1,2345", "1.234.567", "12,3,456", "১২,৪০", "1,23,45", "1..2"):
            with self.assertRaises(AmbiguousNumber, msg=text):
                parse_number(text)
        for text in ("", "abc", "12kWh", "--1", "-", "."):
            with self.assertRaises(BillParseError, msg=text):
                parse_number(text)

    def test_dates(self):
        self.assertEqual(parse_date("15-JUL-2025"), dt.date(2025, 7, 15))
        for text in ("15-07-25", "31/02/2026", "2026"):
            with self.assertRaises(BillParseError, msg=text):
                parse_date(text)
        self.assertTrue(day_first_unproven(["Period From 03/04/2026", "Period To 02/05/2026"]))
        self.assertFalse(day_first_unproven(["Period From 01/05/2026", "Period To 31/05/2026"]))  # the end date proves it
        self.assertFalse(day_first_unproven(["Period From 1 May 2026"]))


class Bills(ESGApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_member(self.org_a, "admin-a", "esg_admin")
        post = lambda path, body, who="user-a": self.client.post(f"{API}/{path}", json=body, headers=auth(who)).json()
        for r in post("bill-parameters", {"yaml": (bp.PROFILE_DIR / "parameters.yaml").read_text(encoding="utf-8")}):
            post(f"bill-parameters/{r['id']}/approve", {}, "admin-a")
        for name in ("ALPHA", "BETA"):
            for r in post("bill-profiles", {"yaml": PROFILE % (name.lower(), name, name)}):
                post(f"bill-profiles/{r['id']}/approve", {}, "admin-a")
        entity = post("legal-entities", {"name": "Synthetic Co", "country": "BD"})
        self.facility = post("facilities", {"legal_entity_id": entity["id"], "name": "Plant", "country": "BD",
                                            "grid_region": "BD-NATIONAL"})["id"]
        self.post = post

    def bill(self, *lines, issuer="ALPHA"):
        out = self.post("bills", {"facility_id": self.facility, "document": {"source": "pdf_text", "pages": [
            {"lines": [f"SYNTHETIC {issuer}", *lines]}]}})
        return out, {f["code"]: f["blocking"] for f in out["findings"]}, {v["parameter_key"]: v for v in out["values"] if v["parameter_key"]}

    def test_an_ambiguous_total_blocks_and_the_next_number_is_not_taken_instead(self):
        out, codes, values = self.bill("Account No A-1", "Period From 03/04/2026", "Period To 02/05/2026",
                                       "Total Energy 12,40 kWh 77")
        self.assertIsNone(values["energy.kwh.total"]["value_text"])
        self.assertIn("12,40", values["energy.kwh.total"]["raw_text"])
        self.assertIs(codes["VALUE_NOT_READ"], True)
        self.assertIs(codes["DATE_ORDER_ASSUMED"], False)
        value = values["energy.kwh.total"]["id"]
        self.assertEqual(self.client.post(f"{API}/bill-values/{value}/confirm", json={}, headers=auth("user-a")).status_code, 422)
        self.client.post(f"{API}/bill-values/{value}/correct", json={"value": "1240", "unit": "kWh"}, headers=auth("user-a"))
        again = self.client.get(f"{API}/bills/{out['id']}", headers=auth("user-a")).json()
        self.assertNotIn("VALUE_NOT_READ", [f["code"] for f in again["findings"]])

    def test_an_ambiguous_number_outside_every_field_stays_visible(self):
        out, _, _ = self.bill("Account No A-1", "Something 9.876,5")
        self.assertIn("Something 9.876,5", [v["raw_text"] for v in out["values"] if v["status"] == "unmapped"])

    def test_the_same_bill_number_and_the_same_meter_are_found_across_documents(self):
        lines = ("Period From 1 May 2026", "Period To 31 May 2026", "Total Energy 100 kWh", "Meter No M-7")
        self.bill("Account No A-1", "Bill No B-1", *lines)
        _, codes, _ = self.bill("Account No A-2", "Bill No B-1", *lines)
        self.assertIs(codes["DUPLICATE_BILL_NUMBER"], True)
        _, codes, _ = self.bill("Account No Z-9", "Bill No B-1", *lines, issuer="BETA")  # another issuer's numbering
        self.assertNotIn("DUPLICATE_BILL_NUMBER", codes)
        self.assertIs(codes["METER_PERIOD_OVERLAP"], True)
        _, codes, _ = self.bill("Account No A-1", "Bill No B-2", "Period From 1 June 2026", "Period To 30 June 2026",
                                "Total Energy 90 kWh", "Meter No M-7")
        self.assertEqual({c for c, blocking in codes.items() if blocking}, set())


if __name__ == "__main__":
    unittest.main()

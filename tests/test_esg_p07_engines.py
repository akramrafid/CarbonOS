"""P07 calculations and readiness logic, without a database: what is accepted, and above all what is refused."""
import copy
import datetime as dt
import json
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent / "validation")]
import esg_harness  # noqa: E402,F401  (configures the environment first)
import compliance_reference as ref  # noqa: E402
from esg_rag import cbam, compliance_engine as ce, compliance_service as cs, footprint, supplier_checks as sc  # noqa: E402

FISCAL = {"id": "p", "start_date": dt.date(2025, 7, 1), "end_date": dt.date(2026, 6, 30)}


class SecondMethod(unittest.TestCase):
    def test_golden_and_random_cases_agree(self):
        self.assertEqual(ref.main(cbam.calculate, footprint.calculate, 600), [])


class Cbam(unittest.TestCase):
    def codes(self, data):
        out = cbam.calculate(data)
        self.assertEqual((out["status"], out["goods"], out["embedded_t"]), ("NOT_CALCULABLE", [], None))
        return {p["code"] for p in out["problems"]}

    def test_more_heat_sold_than_emitted_gives_zero_not_a_credit(self):  # Implementing Regulation (EU) 2025/2547, Annex III, A.2
        data = ref.installation({**ref.steel(direct=100), "heat_out_t": 150})
        out = cbam.calculate(data)
        self.assertEqual((out["status"], out["goods"][0]["own_direct"], out["embedded_t"]), ("CALCULATED", 0.0, 0.0))

    def test_scope(self):
        for code in ("6109 10 00", "5205 12 00", "6203 42 31", "7204 49 90", "7202 21 00", "3105 60 00", "7615 10 10", "3926 90 97"):
            self.assertEqual((cbam.scope(code)["valid"], cbam.scope(code)["covered"]), (True, False), code)
        for code, indirect in (("7214 20 00", False), ("2523 29 00", True), ("7601 10 00", False), ("3102 10 10", True), ("2601 12 00", True), ("7318 15 42", False), ("2804 10 00", False)):
            self.assertEqual((cbam.scope(code)["covered"], cbam.scope(code)["indirect"]), (True, indirect), code)
        for code in ("", None, "7214", "7214200", "abcdefgh", "00142000", "9999 00 00", "٧٢١٤٢٠٠٠"):
            self.assertFalse(cbam.scope(code)["valid"], code)

    def test_what_is_refused(self):
        s, i = ref.steel, ref.installation
        cases = {
            "CN_NOT_COVERED": i(s(((1000, "6109 10 00"),))), "CN_INVALID": i(s(((1000, "7214"),))), "QUANTITY_MISSING": i(s(((None, "7214 20 00"),))),
            "YEAR_NOT_SUPPORTED": i(s(), year=2025), "PERIOD_NOT_THE_YEAR": {**i(s()), "period_end": "2026-06-30"}, "PERIOD_MISSING": {**i(s()), "period_start": None},
            "INSTALLATION_TOTAL_MISSING": {**i(s()), "installation": {}}, "DOES_NOT_RECONCILE": i(s(), total=2000), "NO_PROCESS": i(total=5), "NO_GOODS": i(s(())),
            "DIRECT_MISSING": i(s(direct=None), total=1), "SOURCE_MISSING": i({**s(), "source": None}), "ELECTRICITY_MISSING": i(s(mwh=None)),
            "ELECTRICITY_FACTOR_MISSING": i(ref.cement(electricity_t_per_mwh=None)), "ELECTRICITY_EVIDENCE_MISSING": i({**s(), "electricity_kind": "purchase_agreement"}),
            "CN_TWICE": i(s(((5, "7214 20 00"), (6, "72142000")))), "MIXED_GOODS": i(s(((5, "7214 20 00"), (6, "7601 20 80")))),
            "CLINKER_SHARE_MISSING": i(ref.cement(((5, "2523 29 00", None),))), "NITROGEN_MISSING": i({**s(((5, "3102 90 00"),)), "n2o_included": True}),
            "N2O_NOT_STATED": i({**s(((5, "2808 00 00"),)), "goods": [{"cn": "28080000", "tonnes": 5, "source": "x", "nitrogen_kg_per_t": 200}]}),
            "ROUTE_MISSING": i(s(((5, "7601 10 00"),))), "UNIT_NOT_SUPPORTED": i(s(((5, "2834 21 00"),))), "ELECTRICITY_NOT_SUPPORTED": i(s(((5, "2716 00 00"),))),
            "PRECURSOR_NOT_COVERED": i(s(precursors=[{"cn": "5205 12 00", "tonnes": 5}])), "PRECURSOR_VALUE_MISSING": i(s(precursors=[ref.billets(5, basis="actual")])),
            "COUNTRY_TABLE_NOT_INCLUDED": i(s(precursors=[ref.billets(5, country="IN")])), "NO_DEFAULT_VALUE": i(ref.cement(precursors=[{"cn": "2523 10 00", "tonnes": 5, "country": "BD"}]))}
        for code, data in cases.items():
            with self.subTest(code):
                self.assertIn(code, self.codes(data))
        self.assertIn("PFC_NOT_STATED", self.codes(i({**s(), "goods": [{"cn": "76011000", "tonnes": 5, "source": "x", "route": "primary"}]})))
        self.assertIn("CO_PRODUCT_NOT_SUPPORTED", self.codes(i({**s(), "co_products": True, "goods": [{"cn": "28141000", "tonnes": 5, "source": "x", "nitrogen_kg_per_t": 820}]})))
        self.assertTrue({"YEAR_NOT_SUPPORTED", "PERIOD_MISSING", "NO_PROCESS", "INSTALLATION_TOTAL_MISSING"} <= self.codes({}))

    def test_nothing_is_counted_twice_or_lost(self):
        data = ref.installation(ref.steel(((18000, "7214 20 00"), (2000, "7216 21 00")), precursors=[ref.billets(20600)]), ref.steel(((10, "7326 90 98"),), 40, 5, name="Shop"))
        out = cbam.calculate(data)
        self.assertAlmostEqual(out["own_direct_t"], 1540)
        self.assertAlmostEqual(out["embedded_t"], 1540 + 20600 * 3.996 * 1.1)
        self.assertEqual([round(g["default_share_pct"], 3) for g in out["goods"]], [98.37, 98.37, 0])
        self.assertEqual((out["verification"], out["reconciliation"]["difference_t"]), ("NOT_VERIFIED", 0))
        # Electricity of steel is shown for information and never added.
        self.assertAlmostEqual(out["goods"][0]["indirect_for_information"], 2100 * .6 / 20000)
        self.assertEqual(out["goods"][0]["indirect"], 0)
        # A precursor from a country whose goods are exempt carries nothing into the product and is named.
        free = cbam.calculate(ref.installation(ref.steel(precursors=[ref.billets(100, country="DE")])))
        self.assertEqual((free["goods"][0]["specific"], free["notes"][0]["rows"][0]["basis"]), (0.075, "origin_exempt"))

    def test_default_values_carry_the_mark_up_of_their_year(self):
        got = lambda cn, c, y: (lambda v: v and (v["table"], v["value"], v["mark_up_pct"], round(v["with_mark_up"], 4)))(cbam.default_value(cn, c, y))
        self.assertEqual(got("2523 29 00", "BD", 2026), ("bangladesh", 1.27, 10, 1.397))
        self.assertEqual(got("7214 20 00", "BD", 2027), ("other_countries", 3.996, 20, 4.7952))
        self.assertEqual(got("7214 20 00", "UNKNOWN", 2030)[2], 30)
        self.assertIsNone(got("7214 20 00", "BD", 2025))
        self.assertIsNone(got("6109 10 00", "BD", 2026))


class Footprint(unittest.TestCase):
    gas = {**ref.GAS, "product_amount": 1000, "facility_amount": 5000}

    def test_what_is_refused(self):
        g, y, p = self.gas, ref.YARN, ref.product
        cases = {
            "OUTPUT_MISSING": p(g, y, output=None), "DECLARED_UNIT_MISSING": p(g, y, declared_unit=None), "NO_STAGE": p(), "MATERIAL_MISSING": p(g), "STAGE_TWICE": p(g, y, y),
            "COUNTED_TWICE": p(g, {**g, "name": "Gas again"}, y), "NO_FACILITY_EMISSIONS": p({**g, "facility_kg": None}, y), "NO_ALLOCATION_RULE": p({**g, "rule": None}, y),
            "REVENUE_NOT_JUSTIFIED": p({**g, "rule": "revenue"}, y), "ALLOCATION_AMOUNT_MISSING": p({**g, "facility_amount": None}, y), "SHARE_ABOVE_ALL": p({**g, "product_amount": 6000}, y),
            "PRODUCTS_DO_NOT_ADD_UP": p({**g, "other_products": [1000]}, y), "FACTOR_MISSING": p(g, {**y, "factor": None}), "UNIT_MISSING": p(g, {**y, "unit": None}),
            "UNIT_MISMATCH": p(g, {**y, "factor_unit": "kg CO2e/m"}), "SOURCE_MISSING": p(g, {**y, "factor_source": None}), "QUANTITY_MISSING": p(g, {**y, "quantity": None}),
            "ACTIVITY_NOT_COVERED": p(g, y, facility_types=["natural_gas", "electricity"]), "CUT_OFF_WITHOUT_REASON": p(g, y, cut_offs=[{"what": "Labels"}])}
        for code, data in cases.items():
            with self.subTest(code):
                out = footprint.calculate(data)
                self.assertEqual((out["status"], out["total_kg"], out["per_unit_kg"], out["rows"]), ("NOT_CALCULABLE", None, None, []))
                found = [x for x in out["problems"] if x["code"] == code]
                self.assertTrue(found and found[0]["field"], out["problems"])

    def test_products_share_the_facility_total_and_no_more(self):
        shares = [1000, 2500, 1500]
        kg = 0
        for n, mine in enumerate(shares):
            out = footprint.calculate(ref.product({**self.gas, "product_amount": mine, "other_products": [s for m, s in enumerate(shares) if m != n]}, ref.YARN))
            kg += out["reconciliation"][0]["product_kg"]
        self.assertAlmostEqual(kg, 500_000)
        self.assertEqual((out["review"], out["uncertainty"]["status"]), ("NOT_REVIEWED_BY_A_PRACTITIONER", "NOT_STATED"))
        two = footprint.calculate(ref.product({**self.gas, "uncertainty_pct": 3}, {**ref.YARN, "quantity": 100_000, "factor": 1, "uncertainty_pct": 4}))
        self.assertAlmostEqual(two["uncertainty"]["uncertainty_pct"], 2.5)

    def test_a_cut_off_needs_its_reason_and_stays_visible(self):
        out = footprint.calculate(ref.product(self.gas, ref.YARN, facility_types=["natural_gas", "diesel"], cut_offs=[{"what": "diesel", "reason": "Generator test runs only"}]))
        self.assertEqual((out["status"], out["left_out"]), ("CALCULATED", [{"activity": "diesel", "documented": True}]))


class Registry(unittest.TestCase):
    cat = ce.catalogue()

    def test_every_requirement_points_at_a_source_and_reads_in_both_languages(self):
        known = {"ledger": {"scope1", "scope2_location", "scope2_market", "scope3", "gases", "energy", "base_year", "consolidation", "methods", "approved_grid_factor"},
                 "entry": set(self.cat["fields"]), "record": {"CBAM"}, "document": {"environmental_compliance", "electricity_bill"}}
        ids = [r["id"] for r in self.cat["requirements"]]
        self.assertEqual(len(ids), len(set(ids)))
        for r in self.cat["requirements"]:
            with self.subTest(r["id"]):
                source = self.cat["sources"][r["source"]]
                self.assertRegex(r["title_bn"], "[ঀ-৿]")
                self.assertTrue(r["provision"] or not r["verified"])
                self.assertFalse(r["verified"] and source["read"] != "PRIMARY_TEXT", "a requirement cannot be verified against a text nobody read")
                for n in r["needs"]:
                    self.assertIn(n.split(":")[1], known[n.split(":")[0]])
                self.assertTrue({f for f, _, _ in r["when"]} <= set(self.cat["facts"]))

    def test_sources_carry_their_metadata_and_no_text(self):
        for s in self.cat["sources"].values():
            with self.subTest(s["id"]):
                self.assertTrue(all(s[k] for k in ("title", "publisher", "jurisdiction", "identifier", "version", "retrieved", "access", "note")))
                self.assertFalse(s["content_stored"])
                if s["read"] == "PRIMARY_TEXT" and s["access"] != "OWN":
                    self.assertTrue(len(s["sha256"]) == 64 and s["url"])
                elif s["read"] != "PRIMARY_TEXT":
                    self.assertEqual((s["state"], s["citable"]), ("DRAFT", False))
        self.assertLess(max(len(r["title"]) for r in self.cat["requirements"]), 200)  # summaries in our own words, not copied clauses

    def test_versions_are_in_force_on_their_dates_only(self):
        f = self.cat["by_framework"]
        state = lambda fid, start, end, pub=None: ce.timing(f[fid], {"start_date": start, "end_date": end}, pub)["state"]
        self.assertEqual(state("gri-climate-2016", "2025-07-01", "2026-06-30", "2026-12-31"), "IN_FORCE")
        self.assertEqual(state("gri-climate-2016", "2025-07-01", "2026-06-30", "2027-01-01"), "ENDED")
        self.assertEqual(state("gri-air-2016", "2025-07-01", "2026-06-30", "2027-01-01"), "IN_FORCE")  # GRI 102 does not replace 305-6 and 305-7
        self.assertEqual(state("gri-climate-2025", "2025-07-01", "2026-06-30", "2027-01-01"), "IN_FORCE")
        self.assertNotEqual(state("gri-climate-2025", "2025-07-01", "2026-06-30", "2026-12-31"), "IN_FORCE")
        self.assertEqual(state("gri-climate-2025", "2025-07-01", "2026-06-30"), "DATE_MISSING")
        self.assertEqual(state("ifrs-s2-2023", "2025-07-01", "2026-06-30"), "IN_FORCE")
        self.assertNotEqual(state("ifrs-s2-2025", "2026-12-31", "2027-12-30"), "IN_FORCE")
        self.assertEqual(state("ifrs-s2-2025", "2027-01-01", "2027-12-31"), "IN_FORCE")
        self.assertEqual(state("eu-cbam-2026", "2025-01-01", "2025-12-31"), "NOT_YET")

    def test_a_duty_of_a_bank_or_importer_is_never_shown_as_the_factorys(self):
        for r in self.cat["requirements"]:
            if r["id"] in ("bd-bb-06", "bd-bb-01"):
                self.assertEqual((r["addressee"], r["when"][0][0]), ("BANK", "regulated_by_bangladesh_bank"))
            if r["duty"] == "IMPORTER_DUTY":
                self.assertEqual(r["addressee"], "EU_IMPORTER")

    def test_schedule_one(self):
        got = lambda **p: (lambda b: (b["highest"], b["unlisted"]))(ce.bd_categories(p))
        self.assertEqual([got(dyeing_printing=t)[0] for t in (0, 12, 15, 15.1)], [None, "ORANGE", "ORANGE", "RED"])
        self.assertEqual(got(sewing=None), (None, ["sewing"]))  # not found in the Schedule: the Department has to say


class Readiness(unittest.TestCase):
    req = {"id": "x", "needs": ["ledger:scope1", "entry:plan"], "when": [["climate_material", "=", True]], "verified": True}

    def one(self, req=None, when="IN_FORCE", **ctx):
        base = {"facts": {"climate_material": True}, "profile_reviewed": True, "period": FISCAL, "ledger": {"scope1": {"state": "MET"}}, "documents": [], "records": {},
                "answer": {"fields": {"plan": "Our plan"}, "documents": []}, "answer_review": "REVIEWED"}
        return ce.evaluate({**self.req, **(req or {})}, {"state": when, "date": "2026-06-30", "start": None, "end": None}, {**base, **ctx})

    def test_all_eight_classes(self):
        self.assertEqual(self.one()["class"], "SUPPORTED")
        self.assertEqual(self.one(answer=None)["class"], "PARTLY_SUPPORTED")
        self.assertEqual(self.one(answer=None, ledger={})["class"], "MISSING_EVIDENCE")
        self.assertEqual(self.one(facts={})["class"], "HUMAN_INTERPRETATION")
        self.assertEqual(self.one(facts={"climate_material": False})["class"], "NOT_APPLICABLE")
        self.assertEqual(self.one({"verified": False})["class"], "SOURCE_NOT_VERIFIED")
        self.assertEqual(self.one(ledger={"scope1": {"state": "BLOCKED"}})["class"], "CALCULATION_BLOCKED")
        self.assertEqual(self.one({"outside": True})["class"], "OUTSIDE_CAPABILITY")

    def test_no_shortcut_to_supported_or_not_applicable(self):
        self.assertEqual((self.one(answer_review=None)["class"], self.one(answer_review=None)["action"]), ("PARTLY_SUPPORTED", "SECOND_PERSON"))
        self.assertEqual(self.one(profile_reviewed=False)["class"], "HUMAN_INTERPRETATION")
        self.assertEqual(self.one(profile_reviewed=False, facts={"climate_material": False})["class"], "HUMAN_INTERPRETATION")
        said = {"applicability": "NOT_APPLICABLE", "justification": "Small", "fields": {}, "documents": []}
        self.assertEqual(self.one(answer=said, answer_review="WAITING")["class"], "HUMAN_INTERPRETATION")
        self.assertEqual((self.one(answer=said)["class"], self.one(answer=said)["justification"]["text"]), ("NOT_APPLICABLE", "Small"))
        self.assertEqual(self.one({"verified": False}, answer=said)["class"], "SOURCE_NOT_VERIFIED")
        self.assertEqual(self.one(when="DATE_MISSING")["applicability"], "NOT_EVALUATED")
        self.assertEqual(self.one(period=None)["applicability"], "NOT_EVALUATED")
        for late in ("NOT_YET", "ENDED"):
            self.assertEqual(self.one(when=late)["applicability"], "NOT_APPLICABLE")

    def test_a_certificate_must_be_approved_and_still_valid(self):
        need = {"needs": ["document:environmental_compliance"]}
        doc = lambda **kw: [{"id": "d", "type": "environmental_compliance", "status": "APPROVED", "period_start": None, "period_end": dt.date(2026, 6, 30), **kw}]
        state = lambda d: self.one(need, documents=d)["needs"][0]["state"]
        self.assertEqual([state(d) for d in (doc(), doc(period_end=dt.date(2026, 6, 29)), doc(period_end=None), doc(status="NEEDS_REVIEW"), [])], ["MET", "EXPIRED", "UNDATED", "UNREVIEWED", "MISSING"])
        self.assertEqual(self.one(need, documents=doc())["valid_to"], "2026-06-30")
        self.assertEqual(self.one(answer={"fields": {"plan": "x"}, "documents": ["d"]}, documents=doc(status="SUPERSEDED"))["class"], "PARTLY_SUPPORTED")

    def test_same_facts_same_answer(self):
        self.assertEqual(json.dumps(self.one(), default=str), json.dumps(self.one(), default=str))


class SupplierChecks(unittest.TestCase):
    ask = {"period_start": "2025-07-01", "period_end": "2026-06-30", "boundary": "cradle_to_gate", "items": [{"code": "yarn", "unit": "kg"}]}
    line = {"item": "yarn", "facility": "M", "product": "P", "amount": 10, "unit": "kg", "period_start": "2025-07-01", "period_end": "2026-06-30", "boundary": "cradle_to_gate", "emissions_kg": 30, "methodology": "m",
            "factor_source": "s", "uncertainty_pct": 5, "verification": "third_party", "documents": ["d"]}
    docs = {"d": {"period_start": "2025-07-01", "period_end": "2026-06-30", "revoked": False}}

    def codes(self, *lines, docs=None, accepted=()):
        return [f["code"] for f in sc.check(self.ask, [{**self.line, **l} for l in lines], self.docs if docs is None else docs, accepted)]

    def test_findings(self):
        self.assertEqual(self.codes({}), [])
        self.assertEqual(self.codes(), ["ITEM_MISSING"])
        self.assertEqual(self.codes({}, {}), ["DUPLICATE"])
        self.assertEqual(self.codes({"period_end": "2025-12-31"}, {"period_start": "2025-12-31"}), ["PERIODS_OVERLAP"])
        self.assertEqual(self.codes({"period_end": "2025-12-31"}, {"period_start": "2026-01-01"}), [])
        self.assertEqual(self.codes({"period_start": "2025-06-30"}), ["PERIOD_OUTSIDE"])
        self.assertEqual(self.codes({"period_end": "2026-07-01"}), ["PERIOD_OUTSIDE"])
        self.assertEqual(self.codes({"amount": None}), ["AMOUNT_MISSING"])
        self.assertEqual(self.codes({"period_end": None}), ["PERIOD_INVALID"])
        self.assertEqual(self.codes({"verification": "self_declared", "uncertainty_pct": None}), ["UNCERTAINTY_NOT_STATED", "CLAIM_NOT_VERIFIED"])
        self.assertEqual(self.codes({}, docs={"d": {**self.docs["d"], "revoked": True}}), ["DOCUMENT_REVOKED", "EVIDENCE_MISSING"])
        self.assertEqual(self.codes({}, docs={"d": {"period_end": "2024-06-30"}}), ["DOCUMENT_OUTDATED"])
        self.assertEqual(self.codes({}, accepted=[{**self.line, "emissions_kg": 90}]), ["CONFLICT"])
        self.assertEqual(self.codes({}, accepted=[{**self.line, "emissions_kg": 30.2}]), [])
        self.assertEqual(self.codes({}, {"facility": "Other", "emissions_kg": 100}), ["RATES_DIFFER"])

    def test_quality_counts_lines_and_gives_no_score(self):
        lines = [{**self.line}, {**self.line, "unit": "t", "facility": "2"}, {**self.line, "facility": "3", "verification": "self_declared"}]
        q = sc.quality(sc.check(self.ask, lines, self.docs), lines)
        self.assertEqual(q, {"lines": 3, "blocked": 1, "with_remarks": 1, "clear": 1, "request_level": 0})


if __name__ == "__main__":
    unittest.main()

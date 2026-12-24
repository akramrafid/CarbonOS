"""P07 through the API: applicability, evidence, versions, sources, calculations, packages and exports of one organization, and
what none of them may ever do to the ledger or to another organization."""
import csv
import hashlib
import io
import json
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent / "validation")]
from test_esg_p05_climate import ClimateCase  # noqa: E402  (configures the environment first)
import compliance_reference as ref  # noqa: E402

from sqlalchemy import text  # noqa: E402
from sqlalchemy.exc import DBAPIError, IntegrityError  # noqa: E402
from esg_rag.compliance_tables import ComplianceRecord  # noqa: E402
from esg_rag.database import EsgBase  # noqa: E402

C = "/compliance"
OWN = ("esg_compliance_record", "esg_compliance_review", "esg_audit_event")
FACTS = {"climate_material": True, "energy_material": True, "uses_ifrs": False, "industrial_unit": True, "regulated_by_bangladesh_bank": False, "exports_cbam_goods": True}


class ComplianceCase(ClimateCase):
    def setUp(self):
        super().setUp()
        self.fill([1000] * 24)
        self.calculate()

    def do(self, method, who, path, body=None, status=200):
        res = self.call(method, who, C + path, body, status)
        return res.json() if status < 400 else res.headers.get("x-error-code")

    def review(self, rid, decision="REVIEWED", who="user-a", status=201):
        return self.do("POST", who, f"/records/{rid}/review", {"decision": decision, "comment": "Looked at it"}, status)

    def profile(self, reviewed=True, facts=FACTS, base=None, **kw):
        row = self.do("PUT", "contrib-a", "/profile", {"facts": facts, "reasons": {k: "Because" for k in facts}, "publication_date": "2026-06-30", "base_version": base, **kw}, 201)
        if reviewed:
            self.review(row["id"])
        return row

    def answer(self, rid="gri-302-3", status=201, who="contrib-a", **kw):
        body = {"period_id": self.period, "fields": {"denominator": "Tonnes of yarn"}, **kw}
        return self.do("PUT", who, f"/answers/{rid}", body, status)

    def one(self, rid, framework="gri-climate-2016", who="viewer-a"):
        m = self.do("GET", who, f"/frameworks/{framework}?period_id={self.period}")
        return next(r for r in m["requirements"] if r["id"] == rid)

    def package(self, framework="gri-climate-2016", status=201, **kw):
        return self.do("POST", "contrib-a", "/packages", {"framework": framework, "period_id": self.period, "title": "Draft", **kw}, status)

    def ledger(self):
        with self.engine.connect() as c:
            return {t: sorted(map(repr, c.execute(text(f"SELECT * FROM {t}")).all())) for t in EsgBase.metadata.tables if t.startswith("esg_") and t not in OWN}


class Readiness(ComplianceCase):
    def test_nothing_is_claimed_before_somebody_has_stated_and_reviewed_the_facts(self):
        o = self.do("GET", "viewer-a", f"/overview?period_id={self.period}")
        self.assertIsNone(o["profile"])
        self.assertIn("does not state that the organization complies", o["notice"])
        for f in o["frameworks"]:
            self.assertEqual(f["summary"]["classes"]["SUPPORTED"], 0, f["id"])
        self.profile(reviewed=False)
        self.assertEqual((self.one("gri-302-1")["class"], self.one("gri-302-1")["action"]), ("HUMAN_INTERPRETATION", "REVIEW_PROFILE"))
        self.assertEqual(self.do("GET", "viewer-a", "/overview")["period"], None)

    def test_from_missing_to_supported_needs_an_entry_and_a_second_person(self):
        self.profile()
        self.assertEqual((self.one("gri-302-3")["class"], self.one("gri-302-3")["missing"]), ("PARTLY_SUPPORTED", ["entry:denominator"]))
        row = self.answer(responsible="Energy manager")
        waiting = self.one("gri-302-3")
        self.assertEqual((waiting["class"], waiting["action"], waiting["responsible"]), ("PARTLY_SUPPORTED", "SECOND_PERSON", "Energy manager"))
        self.review(row["id"], who="contrib-a", status=403)
        self.review(row["id"])
        self.assertEqual((self.one("gri-302-3")["class"], self.one("gri-302-3")["review"]), ("SUPPORTED", "REVIEWED"))
        self.assertEqual(self.review(row["id"], "RETURNED", status=409), "ALREADY_REVIEWED")
        # A new version is a new statement: it has to be looked at again.
        self.answer(base_version=1, fields={"denominator": "Tonnes of fabric"})
        self.assertEqual(self.one("gri-302-3")["class"], "PARTLY_SUPPORTED")
        self.assertEqual(self.review(row["id"], status=409), "NOT_THE_NEWEST_VERSION")

    def test_gas_split_and_market_totals_block_instead_of_passing(self):
        self.profile()
        r = self.one("gri-305-1")
        self.assertEqual((r["class"], r["action"]), ("CALCULATION_BLOCKED", "FIX_CALCULATION"))
        self.assertIn("GAS_SPLIT_NOT_CALCULATED", [n.get("detail") for n in r["needs"]])

    def test_duties_of_others_and_unread_sources(self):
        self.profile()
        self.assertEqual(self.one("bd-bb-06", "bd-2023")["class"], "NOT_APPLICABLE")
        self.assertEqual(self.one("bd-bb-06", "bd-2023")["addressee"], "BANK")
        self.assertEqual((self.one("bd-grid", "bd-2023")["class"], self.one("bd-sreda", "bd-2023")["class"]), ("SOURCE_NOT_VERIFIED",) * 2)
        self.assertEqual(self.one("bd-lender", "bd-2023")["action"], "ANSWER_PROFILE")
        self.assertEqual(self.one("ifrs23-gov", "ifrs-s2-2023")["class"], "NOT_APPLICABLE")

    def test_refusals(self):
        self.assertEqual(self.answer(fields={"plan": "x"}, status=422), "FIELD_UNKNOWN")
        self.assertEqual(self.answer("nope", status=404), "REQUIREMENT_UNKNOWN")
        self.assertEqual(self.answer(applicability="NOT_APPLICABLE", fields={}, status=422), "JUSTIFICATION_NEEDED")
        self.answer(documents=["00000000-0000-0000-0000-000000000000"], status=404)
        self.answer(who="viewer-a", status=403)
        self.assertEqual(self.do("PUT", "contrib-a", "/profile", {"facts": {"climate_material": True}}, 422), "REASON_NEEDED")
        self.assertEqual(self.do("PUT", "contrib-a", "/profile", {"facts": {"is_compliant": True}, "reasons": {"is_compliant": "x"}}, 422), "FACT_UNKNOWN")
        self.assertEqual(self.do("GET", "viewer-a", "/frameworks/gri-2030", status=404), "FRAMEWORK_NOT_SUPPORTED")
        self.answer()
        self.assertEqual(self.answer(status=409), "RECORD_CHANGED_MEANWHILE")
        self.assertEqual(self.answer(base_version=7, status=409), "RECORD_CHANGED_MEANWHILE")


class Sources(ComplianceCase):
    def test_a_source_needs_two_people_after_its_author(self):
        new = {"title": "Energy audit regulation", "publisher": "SREDA", "identifier": "Test 1", "url": "https://example.org/x"}
        row = self.do("PUT", "contrib-a", "/sources/sreda-new", new, 201)
        self.assertEqual(self.do("PUT", "contrib-a", "/sources/other-new", {"title": "x"}, 422), "SOURCE_INCOMPLETE")
        self.do("PUT", "contrib-a", "/sources/bad-url", {**new, "url": "javascript:alert(1)"}, 422)
        self.assertEqual(self.review(row["id"], "APPROVED", status=409), "SOURCE_STEP_NOT_ALLOWED")
        self.review(row["id"], "METHODOLOGY_REVIEWED", who="contrib-a", status=403)
        self.review(row["id"], "METHODOLOGY_REVIEWED")
        self.assertEqual(self.review(row["id"], "APPROVED", status=403), "TWO_PEOPLE_NEEDED")
        self.review(row["id"], "APPROVED", who="auditor-a")
        self.review(row["id"], "ACTIVE")
        got = next(s for s in self.do("GET", "viewer-a", "/sources")["items"] if s["id"] == "sreda-new")
        self.assertEqual((got["state"], got["shipped"], got["content_stored"]), ("ACTIVE", False, False))
        # The letter about the grid factor stays inactive whatever this list says: no factor is created by it.
        self.assertEqual(self.do("GET", "viewer-a", f"/overview?period_id={self.period}")["ledger"]["approved_grid_factor"]["state"], "BLOCKED")

    def test_a_withdrawn_source_stops_counting_and_old_packages_keep_their_version(self):
        self.profile()
        self.review(self.answer()["id"])
        before = self.do("GET", "viewer-a", f"/records/{self.package()['id']}")
        source = self.one("gri-302-3")["source"]
        row = self.do("PUT", "contrib-a", f"/sources/{source}", {"note": "Replaced by the publisher"}, 201)
        self.assertEqual(self.one("gri-302-3")["class"], "SUPPORTED")  # a proposal alone changes nothing
        self.review(row["id"], "WITHDRAWN")
        self.assertEqual(self.one("gri-302-3")["class"], "SOURCE_NOT_VERIFIED")
        after = self.do("GET", "viewer-a", f"/records/{before['id']}")
        self.assertEqual((after["content"], after["content_intact"]), (before["content"], True))


class Calculations(ComplianceCase):
    def cbam(self, data, status=201, **kw):
        return self.do("POST", "contrib-a", "/cbam", {"record_key": "mill", "title": "Mill", "period_id": self.period, "inputs": data, **kw}, status)

    def footprint(self, **kw):
        base = {"product_id": "P1", "product_name": "Yarn", "facility_id": self.fac, "period_id": self.period, "boundary": "gate_to_gate", "declared_unit": "1 kg", "output_quantity": 1000, "output_source": "register",
                "stages": [{"name": "Power", "kind": "facility", "activity_types": ["electricity"], "rule": "mass", "product_amount": 1000, "facility_amount": 4000, "allocation_source": "register"}]}
        return {**base, **kw}

    def test_cbam_record_supports_the_requirement_after_review(self):
        self.profile()
        data = ref.installation(ref.steel())
        self.assertEqual(self.do("POST", "viewer-a", "/cbam/calculate", data)["goods"][0]["specific"], 0.075)
        self.assertEqual(self.one("cbam-emissions", "eu-cbam-2026")["class"], "NOT_APPLICABLE")  # the period lies before 2026
        row = self.cbam(data)
        self.review(row["id"])
        out = self.call("GET", "viewer-a", f"{C}/records/{row['id']}/export?format=json", status=200)
        self.assertIn("not a CBAM declaration", out.json()["notice"])
        self.assertEqual(out.json()["result"]["verification"], "NOT_VERIFIED")
        self.assertEqual(self.cbam(ref.installation(ref.steel(((5, "6109 10 00"),))), base_version=1)["version"], 2)
        self.assertEqual(self.do("GET", "viewer-a", "/records?kind=CBAM")["items"][0]["status"], "NOT_CALCULABLE")
        self.do("POST", "viewer-a", "/cbam/calculate", {**data, "result": 1}, 422)

    def test_a_footprint_takes_the_facility_total_from_the_ledger_only(self):
        out = self.do("POST", "viewer-a", "/footprints/calculate", self.footprint())
        with self.engine.connect() as c:
            kg = float(c.execute(text("SELECT sum(emissions_kg) FROM esg_calculation_line WHERE run_id = :r AND facility_id = :f AND method = 'location'"), {"r": out["calculation_run_id"], "f": self.fac}).scalar())
        self.assertGreater(kg, 0)
        self.assertAlmostEqual(out["per_unit_kg"], kg / 4 / 1000, places=9)
        typed = self.footprint()
        typed["stages"][0]["facility_kg"] = 1
        self.do("POST", "viewer-a", "/footprints/calculate", typed, 422)
        gap = self.footprint()
        gap["stages"][0]["activity_types"] = ["natural_gas"]
        self.assertEqual({p["code"] for p in self.do("POST", "viewer-a", "/footprints/calculate", gap)["problems"]}, {"NO_FACILITY_EMISSIONS", "ACTIVITY_NOT_COVERED"})
        self.do("POST", "user-b", "/footprints/calculate", self.footprint(), 404)

    def test_the_stored_result_is_worked_out_by_the_service(self):
        row = self.do("POST", "contrib-a", "/footprints", {"title": "Yarn", "inputs": self.footprint()}, 201)
        got = self.do("GET", "viewer-a", f"/records/{row['id']}")["content"]
        self.assertEqual(got["result"], self.do("POST", "viewer-a", "/footprints/calculate", got["inputs"]))
        self.assertEqual((got["result"]["status"], got["result"]["review"]), ("CALCULATED", "NOT_REVIEWED_BY_A_PRACTITIONER"))


class Packages(ComplianceCase):
    def test_a_package_shows_its_open_points_first_and_is_frozen(self):
        self.profile()
        row = self.package()
        res = self.call("GET", "viewer-a", f"{C}/records/{row['id']}/export?format=json", status=200)
        got = json.loads(res.text)
        self.assertEqual(list(got)[:4], ["document", "notice", "status", "unresolved"])
        self.assertEqual((got["status"], res.headers["x-content-sha256"]), ("DRAFT_WITH_OPEN_POINTS", hashlib.sha256(res.content).hexdigest()))
        self.assertIn("DRAFT-", res.headers["content-disposition"])
        want = {r["ref"] for r in got["requirements"] if r["class"] not in ("SUPPORTED", "NOT_APPLICABLE")}
        self.assertEqual({u["ref"] for u in got["unresolved"]}, want)
        run = self.call("GET", "viewer-a", f"/periods/{self.period}/calculations", status=200).json()["items"][0]
        self.assertEqual(got["emissions"]["figures_kg_co2e"]["scope2_location"], float(run["scope2_location_kg"]))
        self.assertEqual(got["emissions"]["input_sha256"], run["input_sha256"])
        self.review(self.answer()["id"])
        self.assertEqual(self.call("GET", "viewer-a", f"{C}/records/{row['id']}/export?format=json", status=200).content, res.content)
        self.assertEqual(self.package(base_version=1)["version"], 2)
        self.assertNotIn("figures_kg_co2e", self.do("GET", "viewer-a", f"/records/{self.package(base_version=2, include_emissions=False)['id']}")["content"]["emissions"])

    def test_csv_lists_the_open_points_and_defuses_formulas(self):
        self.profile()
        row = self.package(title="=HYPERLINK(1)")
        text_ = self.call("GET", "auditor-a", f"{C}/records/{row['id']}/export?format=csv", status=200).text
        rows = list(csv.reader(io.StringIO(text_)))
        self.assertLess(next(n for n, r in enumerate(rows) if r and r[0] == "OPEN POINTS"), next(n for n, r in enumerate(rows) if r and r[0] == "REQUIREMENTS"))
        self.assertFalse([c for r in rows for c in r if c.startswith("=")])

    def test_a_version_that_is_not_in_force_gives_no_package(self):
        self.assertEqual(self.package(status=409), "FRAMEWORK_DATE_MISSING")
        self.profile()
        early = self.do("GET", "viewer-a", f"/records/{self.package('ifrs-s2-2025')['id']}")["content"]
        self.assertEqual(early["timing"]["state"], "EARLY_USE")  # allowed by the standard before 2027, and said so
        self.assertEqual(self.package("eu-cbam-2026", 409), "FRAMEWORK_NOT_YET")
        row = self.answer()
        self.assertEqual(self.do("GET", "viewer-a", f"/records/{row['id']}/export", status=404), "NOT_EXPORTABLE")

    def test_no_compliance_work_touches_the_ledger_or_a_locked_report(self):
        run = self.call("GET", "viewer-a", f"/periods/{self.period}/calculations", status=200).json()["items"][0]
        self.lock(run)
        before = self.ledger()
        self.profile()
        self.review(self.answer()["id"])
        self.package()
        Calculations.cbam(self, ref.installation(ref.steel()))
        self.do("POST", "contrib-a", "/footprints", {"title": "Yarn", "inputs": Calculations.footprint(self)}, 201)
        self.assertEqual(self.ledger(), before)


class Isolation(ComplianceCase):
    def test_another_organization_sees_and_changes_nothing(self):
        row = self.profile()
        self.do("GET", "user-b", f"/records/{row['id']}", status=404)
        self.review(row["id"], who="user-b", status=404)
        self.do("GET", "user-b", f"/records/{row['id']}/export", status=404)
        self.do("GET", "user-b", f"/overview?period_id={self.period}", status=404)
        self.do("POST", "user-b", "/packages", {"framework": "gri-climate-2016", "period_id": self.period, "title": "x"}, 404)
        self.assertEqual(self.do("GET", "user-b", "/records?kind=PROFILE")["total"], 0)
        self.assertIsNone(self.do("GET", "user-b", "/overview")["profile"])
        self.assertEqual(self.do("GET", "user-b", "/history")["items"], [])
        self.do("GET", "contrib-a", "/history", status=403)
        self.assertIn("compliance_profile.review", [e["action"] for e in self.do("GET", "auditor-a", "/history")["items"]])
        self.do("GET", "user-a", "/demo-examples", status=404)

    def test_the_database_refuses_changes(self):
        row = self.profile()
        with self.engine.connect() as c:
            for t in ("esg_compliance_record", "esg_compliance_review"):
                for sql in (f"UPDATE {t} SET organization_id = organization_id", f"DELETE FROM {t}"):
                    with self.assertRaisesRegex(DBAPIError, "append-only"):
                        c.execute(text(sql))
                    c.rollback()
            with self.assertRaises(IntegrityError):  # the author as reviewer, straight into the table
                c.execute(text("INSERT INTO esg_compliance_review (id, organization_id, record_id, decision, comment, prepared_by, reviewed_by, reviewed_at) "
                               "SELECT 'x', organization_id, record_id, 'RETURNED', comment, prepared_by, prepared_by, reviewed_at FROM esg_compliance_review"))
            c.rollback()
        with self.Session() as db:
            stored = db.get(ComplianceRecord, row["id"])
            self.assertEqual((stored.version, stored.created_by), (1, "contrib-a"))


if __name__ == "__main__":
    unittest.main()

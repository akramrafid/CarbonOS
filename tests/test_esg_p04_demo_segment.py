"""P04 demonstration segment: a scan of the fictional Bangla bill, from upload to a sourced answer. The text is really
recognised, the doubtful values wait for a person, and the total is the one a separate program calculated."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from test_esg_demo_fixture import API, TestDemoFixture as Fixture  # noqa: E402
from test_esg_p04_ocr_pages import NEEDS_OCR  # noqa: E402
from esg_rag import document_worker  # noqa: E402


@NEEDS_OCR
class ScannedBill(Fixture):
    def call(self, person, path, body=None, status=200, **kw):
        method = "GET" if body is None and not kw else "POST"
        return self.ok(self.client.request(method, f"{API}/{path}", json=body, headers=self.as_(person), **kw), status)

    def ask(self, question):
        return self.call("auditor", "copilot/ask", {"query": question})

    def test_from_the_scan_to_an_answer_with_its_source(self):
        scan = self.client.get(f"{API}/demo/sample-bill?scan=true", headers=self.as_("contributor"))
        self.assertEqual((scan.status_code, scan.headers["content-type"]), (200, "image/jpeg"))
        doc = self.call("contributor", "evidence-documents", {"document_type": "electricity_bill", "facility_id": self.seed["live_bill"]["facility_id"]}, 201)["id"]
        self.call("contributor", f"evidence-documents/{doc}/file", status=202, files={"file": ("electricity-dyeing-2026-06-bn-scan.jpg", scan.content)})
        while document_worker.read_one(self.ServiceSession):
            pass
        seen = self.call("contributor", f"evidence-documents/{doc}")["document"]
        self.assertEqual(seen["status"], "NEEDS_REVIEW")
        bill = self.call("contributor", f"bills/{seen['bill_id']}")
        values = {v["parameter_key"]: v for v in bill["values"] if v["parameter_key"]}
        self.assertEqual((values["period.start"]["value_text"], values["period.end"]["value_text"]), ("2026-06-01", "2026-06-30"))
        self.assertEqual(values["energy.kwh.total"]["value_text"], "158400")
        self.assertLess(float(values["energy.kwh.total"]["confidence"]), 0.85)  # the two readings differ: a person decides
        self.assertIsNone(values.get("cost.total", {}).get("value_text"))  # unreadable, and not made up
        unsure = {f["field"] for f in self.call("contributor", f"bills/{bill['id']}/gaps")["low_confidence"]}
        self.assertIn("energy.kwh.total", unsure)  # the page marks it for the person who checks
        self.assertNotIn("account.number", unsure)
        self.assertTrue(all(v["bbox"] for v in values.values()))
        early = self.ask("What is the total energy on the electricity bill DEMO-E-2202-2606?")
        self.assertEqual((early["insufficient_data"], early["refusal_details"].get("code")), (True, "NAME_NOT_IN_SOURCES"), early["answer"])  # not approved yet, and no other bill in its place

        for key, v in values.items():
            if key == "cost.total":
                self.call("contributor", f"bill-values/{v['id']}/correct", {"value": "1900800", "unit": "BDT", "comment": "Read from the page"})
            else:
                self.call("contributor", f"bill-values/{v['id']}/confirm", {})
        self.assertEqual(self.client.post(f"{API}/evidence-documents/{doc}/approve", json={}, headers=self.as_("contributor")).status_code, 403)
        self.assertEqual(self.call("reviewer", f"evidence-documents/{doc}/approve", {})["status"], "APPROVED")
        self.assert_totals("fy2526", "fy2526_start")  # an approved document is not yet an accounting record
        [record] = self.call("contributor", f"bills/{bill['id']}/post", {"period_id": self.seed["periods"]["fy2526"]}, 201)
        self.call("contributor", f"activities/{record['id']}/submit", {})
        self.call("reviewer", f"activities/{record['id']}/approve", {})
        self.assert_totals("fy2526", "fy2526_after_live_bill")

        for question in ("What is the total energy on the electricity bill DEMO-E-2202-2606?", "DEMO-E-2202-2606 বিলে মোট বিদ্যুৎ ব্যবহার কত?"):
            answer = self.ask(question)
            self.assertFalse(answer["insufficient_data"], answer["answer"])
            self.assertIn("১৫৮,৪০০ kWh", answer["answer"])  # quoted as printed
            self.assertEqual({(c["evidence_document_id"], c["page"], c["source_status"]) for c in answer["citations"]}, {(doc, 1, "TENANT_APPROVED")})
            self.assertEqual(answer["source_conflicts"], [])  # the bill of the other factory is not a contradiction
        for question in ("Is Shapla Textiles exempt from CBAM because of this bill?", "এই বিলের কারণে শাপলা টেক্সটাইলস কি CBAM থেকে মুক্ত?"):
            answer = self.ask(question)
            self.assertEqual((answer["insufficient_data"], answer["refusal_reason"], answer["citations"]), (True, "out_of_corpus", []))


def load_tests(loader, tests, pattern):
    return unittest.TestSuite([loader.loadTestsFromName("ScannedBill.test_from_the_scan_to_an_answer_with_its_source", sys.modules[__name__])])


if __name__ == "__main__":
    unittest.main()

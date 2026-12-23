"""P04: a source document from draft to archive, read by a process of its own, decided by a second person."""
import datetime as dt
import os
import socket
import socketserver
import struct
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from dataclasses import replace
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
from esg_harness import ESGApiTestCase, auth, pdf_page  # noqa: E402
from sqlalchemy.exc import IntegrityError  # noqa: E402
from esg_rag import bill_extract as bx, bill_profiles as bp  # noqa: E402
from esg_rag.bills import OCRUnavailable  # noqa: E402
from esg_rag import document_reader, document_store, document_worker, evidence_service as es, malware_scan  # noqa: E402
from esg_rag.ledger_models import DOCUMENT_STATUSES, Bill, EvidenceDocument  # noqa: E402
from esg_rag.models import ESGChunk, ESGDocument  # noqa: E402
from test_esg_p04_reading import PROFILE  # noqa: E402

API = "/api/esg"
BILL = ("SYNTHETIC ALPHA", "Account No A-1", "Bill No B-1", "Period From 1 May 2026", "Period To 31 May 2026",
        "Total Energy 1,200 kWh")


class Documents(ESGApiTestCase):
    def setUp(self):
        super().setUp()
        for patch in (mock.patch.object(document_store, "UPLOADS_DIR", Path(tempfile.mkdtemp(prefix="p04-docs-"))),
                      mock.patch.dict(os.environ, {"ESG_RETAIN_SOURCE_DOCUMENTS": "true"})):
            patch.start()
            self.addCleanup(patch.stop)
        for person, role in (("admin-a", "esg_admin"), ("clerk", "data_contributor"), ("auditor-a", "auditor"), ("viewer", "executive_viewer")):
            self.add_member(self.org_a, person, role)
        for r in self.ok("user-a", "bill-parameters", {"yaml": (bp.PROFILE_DIR / "parameters.yaml").read_text(encoding="utf-8")}, 201):
            self.ok("admin-a", f"bill-parameters/{r['id']}/approve", {})
        for r in self.ok("user-a", "bill-profiles", {"yaml": PROFILE % ("alpha", "ALPHA", "ALPHA")}, 201):
            self.ok("admin-a", f"bill-profiles/{r['id']}/approve", {})
        entity = self.ok("user-a", "legal-entities", {"name": "Synthetic Co", "country": "BD"}, 201)
        self.facility = self.ok("user-a", "facilities", {"legal_entity_id": entity["id"], "name": "Plant", "country": "BD",
                                                         "grid_region": "BD-NATIONAL"}, 201)["id"]

    def call(self, who, path, body=None, method=None, **kw):
        method = method or ("GET" if body is None and not kw else "POST")
        return self.client.request(method, f"{API}/{path}", json=body, headers=auth(who), **kw)

    def ok(self, who, path, body=None, status=200, **kw):
        res = self.call(who, path, body, **kw)
        self.assertEqual(res.status_code, status, res.text)
        return res.json()

    def refused(self, status, code, who, path, body=None, **kw):
        res = self.call(who, path, body, **kw)
        self.assertEqual((res.status_code, res.headers.get("X-Error-Code")), (status, code), res.text)

    def upload(self, *lines, who="clerk", kind="electricity_bill", **more):
        doc = self.ok(who, "evidence-documents", {"document_type": kind, "facility_id": self.facility, **more}, 201)
        self.assertEqual(doc["status"], "DRAFT")
        sent = self.ok(who, f"evidence-documents/{doc['id']}/file", status=202, files={"file": ("মে বিল.pdf", pdf_page(*lines))})
        self.assertEqual(sent["status"], "UPLOADED")
        return doc["id"]

    def work(self):
        while document_worker.read_one(self.ServiceSession):
            pass

    def get(self, doc_id, who="clerk"):
        return self.ok(who, f"evidence-documents/{doc_id}")

    def period(self):
        return self.ok("user-a", "periods", {"name": "FY26", "start_date": "2025-07-01", "end_date": "2026-06-30",
                                              "boundary_method": "operational_control"}, 201)["id"]

    def test_a_bill_from_draft_to_a_ledger_draft(self):
        doc_id = self.upload(*BILL)
        self.work()
        seen = self.get(doc_id)
        doc = seen["document"]
        self.assertEqual((doc["status"], doc["language"], doc["scan_status"], doc["period_end"], doc["uploaded_by"]),
                         ("NEEDS_REVIEW", "en", "NOT_SCANNED", "2026-05-31", "clerk"))
        self.assertEqual([e["action"].split(".")[1] for e in seen["history"]],
                         ["draft", "uploaded", "processing", "extracted", "needs_review"])
        self.assertEqual({e["actor_sub"] for e in seen["history"][2:]}, {es.READER})
        bill = doc["bill_id"]
        self.refused(409, "DOCUMENT_NOT_APPROVED", "clerk", f"bills/{bill}/post", {"period_id": self.period()})
        self.refused(409, "VALUES_NOT_CHECKED", "auditor-a", f"evidence-documents/{doc_id}/approve", {})
        for v in self.ok("clerk", f"bills/{bill}")["values"]:
            if v["status"] == "extracted":
                self.ok("clerk", f"bill-values/{v['id']}/confirm", {})
        self.refused(403, "NEEDS_REVIEW_PERMISSION", "clerk", f"evidence-documents/{doc_id}/approve", {})
        self.assertEqual(self.ok("auditor-a", f"evidence-documents/{doc_id}/approve", {})["status"], "APPROVED")
        created = self.ok("clerk", f"bills/{bill}/post", {"period_id": self.ok("clerk", "periods")["items"][0]["id"]}, 201)
        self.assertEqual([(r["status"], float(r["quantity"])) for r in created], [("DRAFT", 1200.0)])  # still needs its own approval

    def test_nobody_approves_what_they_uploaded_or_checked(self):
        mine = self.upload(*BILL, who="admin-a")
        self.work()
        bill = self.get(mine)["document"]["bill_id"]
        for v in self.ok("user-a", f"bills/{bill}")["values"]:
            if v["status"] == "extracted":
                self.ok("user-a", f"bill-values/{v['id']}/confirm", {})
        self.refused(403, "OWN_UPLOAD", "admin-a", f"evidence-documents/{mine}/approve", {})
        self.refused(403, "OWN_VALUES", "user-a", f"evidence-documents/{mine}/approve", {})
        self.assertEqual(self.get(mine, "user-a")["approval_blockers"], ["OWN_VALUES"])
        with self.Session() as db, self.assertRaises(IntegrityError):  # the database refuses it as well
            db.query(EvidenceDocument).filter_by(id=mine).update({"status": "APPROVED", "reviewed_by": "admin-a"})
            db.commit()

    def test_only_approved_text_becomes_a_source_and_a_new_version_replaces_it(self):
        text = lambda n: ("SUPPLIER DECLARATION", f"Declaration number {n} of a fictional supplier", "Recycled share 40 percent")
        def sources():
            with self.Session() as db:
                return [c for (c,) in db.query(ESGChunk.content).join(ESGDocument).filter(ESGDocument.tenant_id == self.org_a)]
        first = self.upload(*text(1), kind="supplier_declaration")
        self.work()
        self.assertIn("Recycled share", self.get(first)["text"][0]["text"])
        self.assertEqual(sources(), [])
        self.ok("auditor-a", f"evidence-documents/{first}/approve", {"comment": "seen"})
        self.assertIn("number 1", sources()[0])
        second = self.upload(*text(2), kind="supplier_declaration", supersedes_id=first)
        self.refused(409, "NEWER_VERSION_EXISTS", "clerk", "evidence-documents",
                     {"document_type": "supplier_declaration", "supersedes_id": first})
        self.work()
        self.assertEqual(self.get(first)["newer_version_id"], second)
        self.ok("auditor-a", f"evidence-documents/{second}/approve", {})
        self.assertEqual(self.get(first)["document"]["status"], "SUPERSEDED")
        self.assertEqual((self.get(second)["document"]["version"], len(sources())), (2, 1))
        self.assertIn("number 2", sources()[0])
        self.ok("auditor-a", f"evidence-documents/{second}/archive", {})
        self.assertEqual(sources(), [])

    def test_a_rejection_needs_a_reason_and_stops_the_posting(self):
        doc_id = self.upload(*BILL)
        self.work()
        self.refused(422, "REASON_NEEDED", "auditor-a", f"evidence-documents/{doc_id}/reject", {})
        self.ok("auditor-a", f"evidence-documents/{doc_id}/reject", {"comment": "wrong month"})
        self.refused(409, "DOCUMENT_NOT_APPROVED", "clerk", f"bills/{self.get(doc_id)['document']['bill_id']}/post", {"period_id": self.period()})
        self.upload(*BILL)  # after a rejection the same file may come again

    def test_uploads_that_are_refused(self):
        self.refused(422, "FACILITY_NEEDED", "clerk", "evidence-documents", {"document_type": "gas_bill"})
        self.assertEqual(self.call("viewer", "evidence-documents", {"document_type": "other"}).status_code, 403)
        draft = lambda: self.ok("clerk", "evidence-documents", {"document_type": "other"}, 201)["id"]
        send = lambda data, code, status, doc=None: self.refused(status, code, "clerk", f"evidence-documents/{doc or draft()}/file",
                                                                files={"file": ("../../x.pdf", data)})
        send(b"MZ\x90\x00 a program", "FILE_TYPE", 415)
        send(b"%PDF-" + b"0" * (15 << 20), "FILE_TOO_LARGE", 413)
        doc_id = self.upload(*BILL)
        send(pdf_page(*BILL), "DUPLICATE_FILE", 409)
        send(pdf_page("another"), "WRONG_STATUS", 409, doc_id)
        with mock.patch.object(es, "MAX_WAITING", 1):
            send(pdf_page("third"), "QUEUE_FULL", 429)
        self.refused(403, "NOT_YOUR_DRAFT", "admin-a", f"evidence-documents/{draft()}/file", files={"file": ("a.pdf", pdf_page("x"))})

    def test_a_file_that_cannot_be_read_goes_to_a_person_and_invents_nothing(self):
        doc = self.ok("clerk", "evidence-documents", {"document_type": "other"}, 201)["id"]
        self.ok("clerk", f"evidence-documents/{doc}/file", status=202, files={"file": ("broken.pdf", b"%PDF-1.7 garbage")})
        self.work()
        seen = self.get(doc)
        self.assertEqual((seen["document"]["status"], [f["code"] for f in seen["document"]["findings"]], seen["text"]),
                         ("NEEDS_REVIEW", ["NOT_READABLE"], []))
        self.refused(409, "BLOCKING_FINDINGS", "auditor-a", f"evidence-documents/{doc}/approve", {})

    def test_text_that_lost_letters_is_read_from_the_picture_and_never_quoted_as_it_is(self):
        broken, whole = (bx.document_from_layout({"source": "pdf_text", "pages": [{"lines": [text]}]})
                         for text in ("প্রদশ\x00নী \x00কা\x00ািন ১২৩", "প্রদর্শনী কোম্পানি ১২৩"))
        self.assertNotIn("\x00", broken.pages[0].words[0].text)
        answers = {True: whole, False: broken}
        for ocr_works in (True, False):
            def read(data, is_pdf, pages, force_ocr=False):
                if force_ocr and not ocr_works:
                    raise OCRUnavailable("no Tesseract")
                return answers[force_ocr]
            with mock.patch.object(document_reader, "read", read):
                doc_id = self.upload(f"ocr {ocr_works}", kind="supplier_declaration")
                self.work()
            seen = self.get(doc_id)
            self.assertEqual("TEXT_DAMAGED" in [f["code"] for f in seen["document"]["findings"]], not ocr_works)
            self.ok("auditor-a", f"evidence-documents/{doc_id}/approve", {})
            with self.Session() as db:
                self.assertEqual(db.query(ESGChunk).count(), 1)  # the first document's; the damaged one adds nothing

    def scan(self, words, lines, kind):
        """The file is read as if from a picture: every word has the confidence given in `words`, or 0.9."""
        real = document_reader.read

        def read(data, is_pdf, pages, force_ocr=False):
            doc = real(data, is_pdf, pages)
            return bx.Document(tuple(replace(p, words=tuple(replace(w, confidence=words.get(w.text, 0.9)) for w in p.words)) for p in doc.pages), "ocr")
        with mock.patch.object(document_reader, "read", read):
            doc_id = self.upload(*lines, kind=kind)
            self.work()
        return doc_id

    def quoted(self):
        with self.Session() as db:
            return "\n".join(c for (c,) in db.query(ESGChunk.content).order_by(ESGChunk.id))

    def test_a_misread_number_is_never_quoted_after_a_person_corrected_it(self):
        doc_id = self.scan({}, (*BILL, "Tariff code 4711"), "electricity_bill")
        values = self.ok("clerk", f"bills/{self.get(doc_id)['document']['bill_id']}")["values"]
        for v in values:
            if v["parameter_key"] == "energy.kwh.total":
                self.ok("clerk", f"bill-values/{v['id']}/correct", {"value": "1300", "unit": "kWh", "comment": "Misread"})
                self.assertEqual(self.ok("clerk", f"bill-values/{v['id']}/confirm", {})["status"], "corrected")  # still not what was read
            elif v["status"] == "extracted":
                self.ok("clerk", f"bill-values/{v['id']}/confirm", {})
        self.ok("auditor-a", f"evidence-documents/{doc_id}/approve", {})
        text = self.quoted()
        self.assertIn("1,300 kWh [corrected by a person]", text)
        self.assertNotRegex(text, r"1,?200")
        self.assertIn("Tariff code [not checked]", text)  # read, but no person confirmed it

    def test_a_doubtful_number_of_a_scanned_declaration_is_not_quoted(self):
        doc_id = self.scan({"40": 0.4}, ("SUPPLIER DECLARATION", "Recycled share 40 percent of 900 tonnes"), "supplier_declaration")
        self.ok("auditor-a", f"evidence-documents/{doc_id}/approve", {})
        self.assertIn("Recycled share [not checked] percent of 900 tonnes", self.quoted())

    def test_a_reader_that_dies_loses_nothing_and_two_readers_never_take_one_file(self):
        doc_id = self.upload(*BILL)
        with self.ServiceSession() as one, self.ServiceSession() as two:
            from esg_rag import tenancy
            for db in (one, two):
                tenancy.bind(db, document_worker="1")
            self.assertEqual(es.claim(one)[0], doc_id)
            self.assertIsNone(es.claim(two))
            later = dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=es.LEASE_S + 1)
            self.assertEqual(es.claim(two, later)[0], doc_id)  # the first reader stopped; the next one takes over
            for n in range(2, 5):
                es.claim(two, later + dt.timedelta(seconds=n * (es.LEASE_S + 1)))
        doc = self.get(doc_id)["document"]
        self.assertEqual((doc["status"], doc["findings"][0]["code"]), ("NEEDS_REVIEW", "READER_STOPPED"))
        with self.Session() as db:
            self.assertEqual(db.query(Bill).count(), 0)

    def test_without_retention_the_file_goes_after_reading(self):
        with mock.patch.dict(os.environ, {"ESG_RETAIN_SOURCE_DOCUMENTS": "false"}):
            doc_id = self.upload(*BILL)
            self.assertEqual(self.call("clerk", f"evidence-documents/{doc_id}/file").status_code, 200)
            self.work()
            self.assertEqual(self.get(doc_id)["document"]["file_status"], "NOT_RETAINED")
            self.assertEqual(self.call("clerk", f"evidence-documents/{doc_id}/file").status_code, 404)

    def test_every_step_that_is_not_listed_is_refused(self):
        self.assertEqual(set(es.TRANSITIONS), set(DOCUMENT_STATUSES))
        doc_id = self.upload(*BILL)
        from esg_rag.auth import Principal
        who = Principal(sub="x", organization_id=self.org_a, role="esg_admin", is_demo=False, is_platform_operator=False)
        with self.Session() as db:
            doc = db.get(EvidenceDocument, doc_id)
            for was, allowed in es.TRANSITIONS.items():
                for to in set(DOCUMENT_STATUSES) - set(allowed):
                    doc.status = was
                    with self.assertRaises(es.CodedError, msg=f"{was} -> {to}"), db.no_autoflush:
                        es._move(db, who, doc, to)
            db.rollback()

    def test_another_organisation_sees_nothing(self):
        doc_id = self.upload(*BILL)
        for path in ("", "/file", "/file/pages/1"):
            self.assertEqual(self.call("user-b", f"evidence-documents/{doc_id}{path}").status_code, 404)
        self.assertEqual(self.ok("user-b", "evidence-documents")["total"], 0)

    def test_the_guided_intake_keeps_a_record_too(self):
        bill = self.ok("clerk", "bills/upload", status=201, data={"facility_id": self.facility}, files={"file": ("may.pdf", pdf_page(*BILL))})
        doc = self.ok("clerk", "evidence-documents")["items"][0]
        self.assertEqual((doc["bill_id"], doc["origin"], doc["status"], doc["document_type"], doc["filename"]),
                         (bill["id"], "guided_intake", "NEEDS_REVIEW", "electricity_bill", "may.pdf"))


class Clamd(socketserver.BaseRequestHandler):
    """Speaks the part of ClamAV's protocol that the client uses."""
    def handle(self):
        read = lambda n: self.request.recv(n, socket.MSG_WAITALL)
        assert read(10) == b"zINSTREAM\0"
        data = b""
        while size := struct.unpack(">I", read(4))[0]:
            while size:
                part = self.request.recv(size)
                data, size = data + part, size - len(part)
        self.request.sendall({b"E": b"stream: Eicar-Test FOUND\0", b"C": b"stream: OK\0"}.get(data[:1], b"INSTREAM size limit exceeded. ERROR\0"))


class Scanner(unittest.TestCase):
    def test_only_an_explicit_ok_is_clean(self):
        server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Clamd)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        with mock.patch.dict(os.environ, {"ESG_MALWARE_SCANNER": f"clamd://127.0.0.1:{server.server_address[1]}"}):
            self.assertEqual(malware_scan.scan(b"C" * 200_000), "CLEAN")
            for data, code in ((b"E" * 10, "MALWARE_FOUND"), (b"X" * 10, "SCANNER_UNAVAILABLE")):
                with self.assertRaises(malware_scan.ScanRefused) as refused:
                    malware_scan.scan(data)
                self.assertEqual(refused.exception.code, code)

    def test_no_scanner_is_never_called_clean_and_closes_production(self):
        with mock.patch.dict(os.environ, {"ESG_MALWARE_SCANNER": "", "ESG_ENV": "development"}):
            self.assertEqual(malware_scan.scan(b"x"), "NOT_SCANNED")
        for env in ({"ESG_MALWARE_SCANNER": "", "ESG_ENV": "production"}, {"ESG_MALWARE_SCANNER": "clamd://127.0.0.1:1", "ESG_ENV": "development"}):
            with mock.patch.dict(os.environ, env), self.assertRaises(malware_scan.ScanRefused) as refused:
                malware_scan.scan(b"x")
            self.assertEqual(refused.exception.code, "SCANNER_UNAVAILABLE")


class Reader(unittest.TestCase):
    def test_a_file_that_takes_too_long_is_stopped_with_everything_it_started(self):
        with mock.patch.object(document_reader, "TIMEOUT_S", 0.05), self.assertRaises(document_reader.ReadFailed) as failed:
            document_reader.read(pdf_page("slow"), True, 5)
        self.assertEqual(failed.exception.code, "READ_TIMEOUT")
        self.assertEqual(document_reader.read(pdf_page("again"), True, 5).pages[0].words[0].text, "again")  # the slot is free

    def test_the_reader_gets_no_secret(self):
        seen = {}
        real = document_reader.subprocess.Popen

        def spy(*args, **kw):
            seen.update(kw["env"])
            return real(*args, **kw)
        with mock.patch.object(document_reader.subprocess, "Popen", spy):
            document_reader.read(pdf_page("x"), True, 5)
        self.assertEqual({k for k in seen if "SECRET" in k or "KEY" in k or "DATABASE" in k or "TOKEN" in k}, set())


if __name__ == "__main__":
    unittest.main()

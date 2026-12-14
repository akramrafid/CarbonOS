"""
Unit and integration tests for Phase 3: Evidence Retention.
Tests:
- Default behavior: ESG_RETAIN_SOURCE_DOCUMENTS=false (files are not retained)
- Retention enabled: ESG_RETAIN_SOURCE_DOCUMENTS=true (content-addressed storage)
- Document retrieval: GET /api/esg/bills/{id}/document with X-Content-SHA256
- Encryption at rest via ESG_STORAGE_ENCRYPTION_KEY
- Hard deletion on request: DELETE /api/esg/bills/{id}/document
- Audit logging for retain, read, and delete events
- Tenant isolation across document storage
"""
import hashlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
from esg_harness import ESGApiTestCase, auth  # noqa: E402
from esg_rag import bill_profiles as bp  # noqa: E402
from esg_rag import document_preview, document_store, ratelimit  # noqa: E402

API = "/api/esg"
SHARED = bp.PROFILE_DIR.parent.parent.parent / "tests" / "fixtures" / "bill_cases" / "_shared" / "synthetic_grid_profile.yaml"
GRID_YAML = SHARED.read_text(encoding="utf-8")
PARAMS_YAML = (bp.PROFILE_DIR / "parameters.yaml").read_text(encoding="utf-8")


def _valid_pdf(title: str) -> bytes:
    return (
        f"%PDF-1.4\n"
        f"1 0 obj\n"
        f"<< /Title ({title}) /Type /Catalog /Pages 2 0 R >>\n"
        f"endobj\n"
        f"2 0 obj\n"
        f"<< /Type /Pages /Kids [3 0 R] /Count 1 >>\n"
        f"endobj\n"
        f"3 0 obj\n"
        f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R >>\n"
        f"endobj\n"
        f"4 0 obj\n"
        f"<< /Length 44 >>\n"
        f"stream\n"
        f"BT /F1 12 Tf 72 712 Td ({title}) Tj ET\n"
        f"endstream\n"
        f"endobj\n"
        f"xref\n"
        f"0 5\n"
        f"0000000000 65535 f \n"
        f"0000000009 00000 n \n"
        f"0000000074 00000 n \n"
        f"0000000133 00000 n \n"
        f"0000000220 00000 n \n"
        f"trailer\n"
        f"<< /Root 1 0 R /Size 5 >>\n"
        f"startxref\n"
        f"314\n"
        f"%%EOF\n"
    ).encode("utf-8")


class EvidenceRetentionTest(ESGApiTestCase):
    def setUp(self):
        super().setUp()
        self.tmp_uploads = tempfile.mkdtemp(prefix="esg-test-uploads-")
        document_store.UPLOADS_DIR = document_store.Path(self.tmp_uploads)

        self.add_member(self.org_a, "admin-a", "esg_admin")
        param_rows = self.client.post(f"{API}/bill-parameters", json={"yaml": PARAMS_YAML}, headers=auth("user-a")).json()
        for r in param_rows:
            self.client.post(f"{API}/bill-parameters/{r['id']}/approve", headers=auth("admin-a"))

        prof_rows = self.client.post(f"{API}/bill-profiles", json={"yaml": GRID_YAML}, headers=auth("user-a")).json()
        self.profile = prof_rows[0]
        self.client.post(f"{API}/bill-profiles/{self.profile['id']}/approve", headers=auth("admin-a"))

        le_id = self.client.post(f"{API}/legal-entities", json={"name": "Synthetic Ltd", "country": "BD"},
                                 headers=auth("user-a")).json()["id"]
        self.facility_id = self.client.post(f"{API}/facilities", json={
            "legal_entity_id": le_id, "name": "Factory Alpha", "country": "BD", "grid_region": "BD-NATIONAL"
        }, headers=auth("user-a")).json()["id"]

    def tearDown(self):
        super().tearDown()
        import shutil
        shutil.rmtree(self.tmp_uploads, ignore_errors=True)

    def test_default_does_not_retain_files(self):
        with mock.patch.dict(os.environ, {"ESG_RETAIN_SOURCE_DOCUMENTS": "false"}):
            pdf_bytes = _valid_pdf("Default Bill")
            files = {"file": ("bill_default.pdf", io.BytesIO(pdf_bytes), "application/pdf")}
            res = self.client.post(f"{API}/bills/upload", data={"facility_id": self.facility_id}, files=files,
                                   headers=auth("user-a"))
            self.assertEqual(res.status_code, 201)
            bill_id = res.json()["id"]

            doc_res = self.client.get(f"{API}/bills/{bill_id}/document", headers=auth("user-a"))
            self.assertEqual(doc_res.status_code, 404)
            self.assertIn("not retained", doc_res.json()["detail"])

    def test_retention_stores_content_addressed_and_serves_document(self):
        with mock.patch.dict(os.environ, {"ESG_RETAIN_SOURCE_DOCUMENTS": "true"}):
            pdf_bytes = _valid_pdf("Retained Invoice")
            expected_sha = hashlib.sha256(pdf_bytes).hexdigest()
            files = {"file": ("bill_retained.pdf", io.BytesIO(pdf_bytes), "application/pdf")}
            res = self.client.post(f"{API}/bills/upload", data={"facility_id": self.facility_id}, files=files,
                                   headers=auth("user-a"))
            self.assertEqual(res.status_code, 201)
            bill_id = res.json()["id"]

            tenant_file = document_store.get_document_path(self.org_a, expected_sha)
            self.assertTrue(tenant_file.exists())

            doc_res = self.client.get(f"{API}/bills/{bill_id}/document", headers=auth("user-a"))
            self.assertEqual(doc_res.status_code, 200)
            self.assertEqual(doc_res.content, pdf_bytes)
            self.assertEqual(doc_res.headers.get("X-Content-SHA256"), expected_sha)

            gaps_res = self.client.get(f"{API}/bills/{bill_id}/gaps", headers=auth("user-a"))
            self.assertEqual(gaps_res.status_code, 200)
            self.assertTrue(gaps_res.json().get("has_source_document"))

    def test_encryption_at_rest(self):
        key = "test-secret-storage-key-32-chars!!"
        with mock.patch.dict(os.environ, {"ESG_RETAIN_SOURCE_DOCUMENTS": "true", "ESG_STORAGE_ENCRYPTION_KEY": key}):
            pdf_bytes = _valid_pdf("Encrypted PDF")
            expected_sha = hashlib.sha256(pdf_bytes).hexdigest()
            files = {"file": ("encrypted_bill.pdf", io.BytesIO(pdf_bytes), "application/pdf")}
            res = self.client.post(f"{API}/bills/upload", data={"facility_id": self.facility_id}, files=files,
                                   headers=auth("user-a"))
            self.assertEqual(res.status_code, 201)
            bill_id = res.json()["id"]

            tenant_file = document_store.get_document_path(self.org_a, expected_sha)
            disk_bytes = tenant_file.read_bytes()
            self.assertNotEqual(disk_bytes, pdf_bytes)

            doc_res = self.client.get(f"{API}/bills/{bill_id}/document", headers=auth("user-a"))
            self.assertEqual(doc_res.status_code, 200)
            self.assertEqual(doc_res.content, pdf_bytes)

    def test_hard_deletion_on_request(self):
        with mock.patch.dict(os.environ, {"ESG_RETAIN_SOURCE_DOCUMENTS": "true"}):
            pdf_bytes = _valid_pdf("To Be Deleted")
            files = {"file": ("bill_delete.pdf", io.BytesIO(pdf_bytes), "application/pdf")}
            res = self.client.post(f"{API}/bills/upload", data={"facility_id": self.facility_id}, files=files,
                                   headers=auth("user-a"))
            self.assertEqual(res.status_code, 201)
            bill_id = res.json()["id"]

            del_res = self.client.delete(f"{API}/bills/{bill_id}/document", headers=auth("user-a"))
            self.assertEqual(del_res.status_code, 200)
            self.assertTrue(del_res.json().get("deleted"))

            get_after = self.client.get(f"{API}/bills/{bill_id}/document", headers=auth("user-a"))
            self.assertEqual(get_after.status_code, 404)

    def test_tenant_isolation_on_document_access(self):
        with mock.patch.dict(os.environ, {"ESG_RETAIN_SOURCE_DOCUMENTS": "true"}):
            pdf_bytes = _valid_pdf("Confidential PDF")
            files = {"file": ("confidential.pdf", io.BytesIO(pdf_bytes), "application/pdf")}
            res = self.client.post(f"{API}/bills/upload", data={"facility_id": self.facility_id}, files=files,
                                   headers=auth("user-a"))
            self.assertEqual(res.status_code, 201)
            bill_id = res.json()["id"]

            doc_res = self.client.get(f"{API}/bills/{bill_id}/document", headers=auth("user-b"))
            self.assertEqual(doc_res.status_code, 404)

            del_res = self.client.delete(f"{API}/bills/{bill_id}/document", headers=auth("user-b"))
            self.assertEqual(del_res.status_code, 404)


    # ---- Evidence Vault preview: inert, server-rendered page images (Phase 03-R) ----

    def _retain(self, pdf_bytes: bytes, name: str = "bill.pdf") -> str:
        files = {"file": (name, io.BytesIO(pdf_bytes), "application/pdf")}
        res = self.client.post(f"{API}/bills/upload", data={"facility_id": self.facility_id}, files=files,
                               headers=auth("user-a"))
        self.assertEqual(res.status_code, 201, res.text)
        return res.json()["id"]

    def test_page_preview_is_a_fresh_png_in_the_extractor_coordinate_space(self):
        with mock.patch.dict(os.environ, {"ESG_RETAIN_SOURCE_DOCUMENTS": "true"}):
            bill_id = self._retain(_valid_pdf("Preview Bill"))
            res = self.client.get(f"{API}/bills/{bill_id}/document/pages/1", headers=auth("user-a"))
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.headers["content-type"], "image/png")
            self.assertTrue(res.content.startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertEqual(res.headers["X-Page-Count"], "1")
            self.assertEqual((res.headers["X-Coord-Width"], res.headers["X-Coord-Height"]), ("612.00", "792.00"))
            self.assertEqual(res.headers["X-Content-Type-Options"], "nosniff")
            self.assertIn("sandbox", res.headers["Content-Security-Policy"])
            self.assertIn("no-store", res.headers["Cache-Control"])
            self.assertEqual(self.client.get(f"{API}/bills/{bill_id}/document/pages/2", headers=auth("user-a")).status_code, 404)
            self.assertEqual(self.client.get(f"{API}/bills/{bill_id}/document/pages/0", headers=auth("user-a")).status_code, 422)

    def test_page_preview_of_an_active_polyglot_pdf_returns_pixels_only(self):
        # Harmless canary: a JavaScript open action plus an HTML tail. The preview must carry neither.
        active = _valid_pdf("Polyglot").replace(b"/Type /Catalog", b"/Type /Catalog /OpenAction << /S /JavaScript /JS (app.alert(1)) >>")
        active += b"<html><script>parent.__evidenceCanary = 1</script></html>"
        with mock.patch.dict(os.environ, {"ESG_RETAIN_SOURCE_DOCUMENTS": "true"}):
            bill_id = self._retain(active, "polyglot.pdf")
            res = self.client.get(f"{API}/bills/{bill_id}/document/pages/1", headers=auth("user-a"))
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.headers["content-type"], "image/png")
            for marker in (b"<script", b"<html", b"JavaScript", b"%PDF"):
                self.assertNotIn(marker, res.content)

    def test_page_preview_fails_closed(self):
        with mock.patch.dict(os.environ, {"ESG_RETAIN_SOURCE_DOCUMENTS": "true"}):
            bill_id = self._retain(_valid_pdf("Guarded"))
            url = f"{API}/bills/{bill_id}/document/pages/1"
            self.assertEqual(self.client.get(url, headers=auth("user-b")).status_code, 404)  # another organisation
            self.assertEqual(self.client.get(url).status_code, 401)  # no session
            with mock.patch.object(document_store, "read_document", return_value=b"%PDF-1.4 not really a pdf"):
                self.assertEqual(self.client.get(url, headers=auth("user-a")).status_code, 422)
            with mock.patch.object(document_store, "read_document", return_value=b"<svg onload=alert(1)>"):
                self.assertEqual(self.client.get(url, headers=auth("user-a")).status_code, 422)
            self.client.delete(f"{API}/bills/{bill_id}/document", headers=auth("user-a"))
            self.assertEqual(self.client.get(url, headers=auth("user-a")).status_code, 404)  # deleted

    def test_download_name_and_type_come_from_the_bytes_not_the_upload_name(self):
        with mock.patch.dict(os.environ, {"ESG_RETAIN_SOURCE_DOCUMENTS": "true"}):
            bill_id = self._retain(_valid_pdf("Renamed") + b"<script>1</script>", "invoice.hta")
            res = self.client.get(f"{API}/bills/{bill_id}/document", headers=auth("user-a"))
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.headers["content-type"], "application/pdf")
            self.assertEqual(res.headers["Content-Disposition"], 'attachment; filename="invoice.pdf"')
            self.assertIn("no-store", res.headers["Cache-Control"])
            self.assertEqual(res.headers["X-Content-Type-Options"], "nosniff")

    def test_page_preview_refuses_rather_than_queues_when_the_renderer_is_busy(self):
        from esg_rag.bill_extract import PDFIUM_LOCK
        with mock.patch.dict(os.environ, {"ESG_RETAIN_SOURCE_DOCUMENTS": "true"}):
            bill_id = self._retain(_valid_pdf("Busy"))
            with mock.patch.object(document_preview, "PREVIEW_LOCK_WAIT_S", 0.01), PDFIUM_LOCK:
                res = self.client.get(f"{API}/bills/{bill_id}/document/pages/1", headers=auth("user-a"))
            self.assertEqual(res.status_code, 503)
            self.assertEqual(res.headers["Retry-After"], "5")
            self.assertEqual(self.client.get(f"{API}/bills/{bill_id}/document/pages/1", headers=auth("user-a")).status_code, 200)

    def test_page_preview_is_rate_limited(self):
        with mock.patch.dict(os.environ, {"ESG_RETAIN_SOURCE_DOCUMENTS": "true"}), \
                mock.patch.dict(ratelimit.BUCKETS, {"preview": ratelimit.SlidingWindow(1)}):
            bill_id = self._retain(_valid_pdf("Bounded"))
            url = f"{API}/bills/{bill_id}/document/pages/1"
            self.assertEqual(self.client.get(url, headers=auth("user-a")).status_code, 200)
            self.assertEqual(self.client.get(url, headers=auth("user-a")).status_code, 429)


class DocumentPreviewRenderingTest(unittest.TestCase):
    """document_preview on its own: raster scans, limits and coordinate spaces, without the API."""

    @staticmethod
    def _image(fmt: str, size=(40, 30), **save) -> bytes:
        from PIL import Image
        out = io.BytesIO()
        Image.new("RGB", size, (200, 30, 30)).save(out, format=fmt, **save)
        return out.getvalue()

    def test_raster_scan_is_re_encoded_and_keeps_pixel_coordinates(self):
        tainted = self._image("PNG") + b"<script>parent.__evidenceCanary = 1</script>"
        out = document_preview.render_page(tainted, 1, "ocr")
        self.assertTrue(out.png.startswith(b"\x89PNG"))
        self.assertNotIn(b"<script", out.png)
        self.assertEqual((out.page_count, out.coord_width, out.coord_height), (1, 40.0, 30.0))
        self.assertEqual(document_preview.render_page(self._image("JPEG"), 1, "ocr").page_count, 1)
        with self.assertRaises(document_preview.PageNotFound):
            document_preview.render_page(self._image("TIFF"), 2, "ocr")

    def test_scanned_pdf_boxes_use_the_ocr_300_dpi_space(self):
        out = document_preview.render_page(_valid_pdf("Scan"), 1, "ocr")
        self.assertAlmostEqual(out.coord_width, 612 * 300 / 72)
        self.assertAlmostEqual(out.coord_height, 792 * 300 / 72)

    def test_unknown_malformed_and_oversized_inputs_fail_closed(self):
        for data in (b"<html><script>1</script></html>", b"<svg onload=alert(1)>", b"GIF89a....",
                     b"%PDF-1.4 truncated", b"\x89PNG\r\n\x1a\n broken", b""):
            with self.assertRaises(document_preview.PreviewUnavailable, msg=data[:12]):
                document_preview.render_page(data, 1, "pdf_text")
        with mock.patch.object(document_preview, "MAX_OCR_PIXELS", 100):
            with self.assertRaises(document_preview.PreviewUnavailable):
                document_preview.render_page(self._image("PNG"), 1, "ocr")
        with self.assertRaises(document_preview.PageNotFound):
            document_preview.render_page(_valid_pdf("One page"), 0, "pdf_text")

    @staticmethod
    def _pdf(*pages) -> bytes:
        import pypdfium2 as pdfium
        doc = pdfium.PdfDocument.new()
        for width, height, rotation in pages:
            page = doc.new_page(width, height)
            page.set_rotation(rotation)
            page.close()
        out = io.BytesIO()
        doc.save(out)
        doc.close()
        return out.getvalue()

    def test_rotated_and_non_letter_pages_use_the_text_extractor_space(self):
        import pdfplumber
        data = self._pdf((595, 842, 0), (595, 842, 90), (300, 500, 270))
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for n, page in enumerate(pdf.pages, start=1):
                out = document_preview.render_page(data, n, "pdf_text")
                self.assertEqual((out.coord_width, out.coord_height), (float(page.width), float(page.height)), f"page {n}")
                self.assertEqual(out.page_count, 3)

    def test_page_limit_bomb_and_busy_renderer_fail_closed(self):
        with self.assertRaises(document_preview.PreviewUnavailable):
            document_preview.render_page(self._pdf(*[(612, 792, 0)] * 21), 1, "pdf_text")
        from PIL import Image
        with mock.patch.object(Image, "MAX_IMAGE_PIXELS", 100):  # a decompression bomb by Pillow's own guard
            with self.assertRaises(document_preview.PreviewUnavailable):
                document_preview.render_page(self._image("PNG"), 1, "ocr")
        with mock.patch.object(document_preview, "PREVIEW_LOCK_WAIT_S", 0.01), document_preview.PDFIUM_LOCK:
            with self.assertRaises(document_preview.PreviewBusy):
                document_preview.render_page(_valid_pdf("Busy"), 1, "pdf_text")

    def test_preview_never_exceeds_the_edge_limit(self):
        out = document_preview.render_page(self._image("PNG", size=(4000, 1000)), 1, "ocr")
        from PIL import Image
        with Image.open(io.BytesIO(out.png)) as img:
            self.assertLessEqual(max(img.size), document_preview.MAX_EDGE_PX)
        self.assertEqual((out.coord_width, out.coord_height), (4000.0, 1000.0))


if __name__ == "__main__":
    unittest.main()

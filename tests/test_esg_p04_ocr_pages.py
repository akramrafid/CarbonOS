"""P04: every page of a document is read or reported (mixed PDFs, turned scans, phone photos, multi-page TIFF)."""
import io
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import esg_harness  # noqa: E402,F401
from PIL import Image  # noqa: E402
from esg_rag import bill_extract as bx  # noqa: E402
from esg_rag import demo_seed, document_preview, ocr  # noqa: E402

BILL = (demo_seed.FIXTURE_DIR / "bills" / "electricity-dyeing-2026-06-bn.pdf").read_bytes()
NEEDS_OCR = unittest.skipUnless(ocr.is_ocr_available() or os.environ.get("ESG_REQUIRE_OCR"), "Tesseract ben+eng is not installed")


def picture(dpi=200):
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(BILL)
    try:
        return pdf[0].render(scale=dpi / 72).to_pil().convert("L")
    finally:
        pdf.close()


def encoded(image, fmt="PNG", **options):
    out = io.BytesIO()
    image.save(out, format=fmt, **options)
    return out.getvalue()


def mixed_pdf():
    """Page 1 has a text layer, page 2 is a scan of the same bill, page 3 is blank."""
    import pypdfium2 as pdfium
    scan, out = pdfium.PdfDocument(encoded(picture(), "PDF", resolution=200)), io.BytesIO()
    pdf = pdfium.PdfDocument(BILL)
    pdf.import_pages(scan)
    pdf.new_page(595, 842)
    pdf.save(out)
    return out.getvalue()


def words(page):
    return " ".join(w.text for w in page.words)


@NEEDS_OCR
class Pages(unittest.TestCase):
    def test_a_scan_inside_a_digital_pdf_is_read_and_all_boxes_use_one_space(self):
        doc = bx.document_from_pdf(mixed_pdf())
        self.assertEqual([p.state for p in doc.pages], ["read", "read", "blank"])
        self.assertEqual(doc.source, "ocr")
        for page in doc.pages[:2]:
            self.assertIn("DEMONSTRATION GRID CO", words(page))
        top = lambda p: next(w.bbox[1] for w in p.words if w.text == "DEMONSTRATION")
        self.assertAlmostEqual(top(doc.pages[0]), top(doc.pages[1]), delta=25)  # 300-DPI pixels on both pages
        self.assertIsNone(doc.pages[0].words[0].confidence)  # a text layer has no measured confidence
        self.assertIsNotNone(doc.pages[1].words[0].confidence)

    def test_turned_pages_are_read_and_shown_upright(self):
        upright = picture()
        for turn in (90, 180, 270):
            data = encoded(upright.rotate(turn, expand=True))
            page = bx.document_from_image(data).pages[0]
            self.assertEqual(page.rotation, turn)
            self.assertIn("DEMONSTRATION GRID CO", words(page))
            shown = document_preview.render_page(data, 1, "ocr", page.rotation)
            self.assertEqual((shown.coord_width, shown.coord_height), tuple(map(float, upright.size)))
        self.assertEqual(bx.document_from_image(encoded(upright)).pages[0].rotation, 0)

    def test_a_phone_photo_with_an_exif_turn(self):
        exif = Image.Exif()
        exif[0x0112] = 6  # stored lying on its left side
        data = encoded(picture().rotate(90, expand=True), "JPEG", exif=exif)
        page = bx.document_from_image(data).pages[0]
        self.assertEqual(page.rotation, 0)
        self.assertIn("DEMONSTRATION GRID CO", words(page))
        shown = document_preview.render_page(data, 1, "ocr")
        self.assertLess(shown.coord_width, shown.coord_height)

    def test_every_frame_of_a_tiff_is_a_page(self):
        data = encoded(picture(), "TIFF", save_all=True, append_images=[Image.new("L", (800, 1000), 255)])
        doc = bx.document_from_image(data)
        self.assertEqual([p.state for p in doc.pages], ["read", "not_read"])
        self.assertEqual(document_preview.render_page(data, 2, "ocr").page_count, 2)
        with self.assertRaises(ValueError):
            ocr.ocr_image_to_document(data, max_pages=1)


class WithoutOcr(unittest.TestCase):
    def test_a_scanned_page_is_reported_when_it_cannot_be_read(self):
        doc = bx.document_from_pdf(mixed_pdf(), auto_ocr=False)
        self.assertEqual([p.state for p in doc.pages], ["read", "not_read", "blank"])


if __name__ == "__main__":
    unittest.main()

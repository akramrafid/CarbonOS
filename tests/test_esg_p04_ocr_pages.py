"""P04: every page of a document is read or reported (mixed PDFs, turned scans, phone photos, multi-page TIFF)."""
import io
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import esg_harness  # noqa: E402,F401
from PIL import Image  # noqa: E402
from esg_rag import bill_extract as bx  # noqa: E402
from esg_rag import demo_seed, doc_eval_pixels as pixels, document_preview, ocr  # noqa: E402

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


@NEEDS_OCR
class DamagedPages(unittest.TestCase):
    """The defects the pixel evaluation found (esg_rag/doc_eval_pixels.py)."""
    def values(self, **wanted):
        doc = next(d for d in pixels.documents("development") if all(d[k] == v for k, v in wanted.items()))
        page = ocr.read_image_page(Image.open(io.BytesIO(pixels.render(doc)[0])), 1)
        rows = bx.extract(bx.Document((page,), "ocr"), dict(pixels.profiles())[doc["issuer"]])
        return doc["values"], {r.key: str(r.value) for r in rows if r.value is not None}

    def test_a_table_with_lines_and_a_photo_in_uneven_light_are_read(self):
        for wanted in ({"issuer": "synthetic-hill-electric", "language": "en", "quality": "clean_300"},
                       {"issuer": "synthetic-north-grid", "language": "en", "quality": "phone_photo"}):
            printed, got = self.values(**wanted)
            for key in ("account.number", "energy.kwh.total", "period.end"):
                self.assertEqual(got.get(key), printed[key], (wanted, key))


class Doubt(unittest.TestCase):
    def word(self, text, x=0, confidence=0.9):
        return bx.Word(text, (x, 0, x + 50, 20), confidence)

    def look(self, text, latin=(), bangla=()):
        return ocr.second_look([self.word(text)], [self.word(t, confidence=0.95) for t in latin], [self.word(t, confidence=0.95) for t in bangla])[0]

    def test_two_readings_that_disagree_leave_the_value_to_a_person(self):
        self.assertEqual(self.look("23,673", latin=["23,673"]).confidence, 0.9)
        self.assertEqual(self.look("২৩,৬৭৩", bangla=["২৩,৬৭৩"]).confidence, 0.9)
        for doubtful in (self.look("29,699", latin=["23,673"]), self.look("29,699"), self.look("২৯,৬৯৯", bangla=["২৩,৬৭৩"]),
                         self.look("৬২৬1৬", bangla=["৬২৬1৬"]), self.look("80", latin=["80"], bangla=["৪০"])):
            self.assertLessEqual(doubtful.confidence, ocr.UNSURE)
            self.assertLess(doubtful.confidence, min(bx.FIELD_CONFIDENCE_THRESHOLDS.values()))
        self.assertEqual(self.look("Total").confidence, 0.9)  # only words with digits are compared

    def read(self, *line):
        words, x = [], 0
        for text in line:
            words.append(bx.Word(text, (x, 0, x + 40, 20), 0.95))
            x += 50
        rows = bx.extract(bx.Document((bx.Page(1, tuple(words)),), "ocr"), dict(pixels.profiles())["synthetic-river-power"])
        return {r.key: r.value for r in rows if r.value is not None}

    def test_a_value_is_never_taken_from_the_next_label_or_from_half_a_number(self):
        got = self.read("Max", "Demand", "Total", "Energy", "142040", "kWh")
        self.assertNotIn("demand.kw.max", got)
        self.assertEqual(got["energy.kwh.total"], 142040)
        self.assertNotIn("account.number", self.read("Account", "No", "Bill", "No", "RI202506558"))
        for cut in (("208,", "198"), ("bb,", "29,000"), ("8,1b,28", "198")):
            self.assertNotIn("energy.kwh.total", self.read("Total", "Energy", *cut, "kWh"), cut)


class WithoutOcr(unittest.TestCase):
    def test_a_scanned_page_is_reported_when_it_cannot_be_read(self):
        doc = bx.document_from_pdf(mixed_pdf(), auto_ocr=False)
        self.assertEqual([p.state for p in doc.pages], ["read", "not_read", "blank"])


if __name__ == "__main__":
    unittest.main()

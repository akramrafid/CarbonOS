"""
Tesseract OCR integration (Bengali + English: ben+eng).
Handles local character recognition for scanned bill PDFs and images.
Includes startup verification, image preprocessing (deskew, denoise, Otsu binarization),
and word-level bounding box and confidence extraction.
Customer documents are processed locally in memory only; never transmitted to an external service.
"""
from typing import Dict, List, Optional, Sequence, Tuple
from dataclasses import replace
import os
import re
import time
import shutil
from PIL import Image, ImageOps

from .bills import OCRUnavailable
from .bill_extract import Document, Page, Word, OCR_FORMATS, MAX_OCR_PIXELS, OCR_TIMEOUT_S, _source
from .ocr_preprocess import preprocess_image_for_ocr, render_pdf_page_at_300_dpi


COMMON_TESSERACT_PATHS = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    r"/usr/bin/tesseract",
    r"/usr/local/bin/tesseract",
]


def resolve_tesseract_cmd() -> Optional[str]:
    """Find Tesseract executable from TESSERACT_CMD env, PATH, or standard OS paths."""
    env_cmd = os.environ.get("TESSERACT_CMD")
    if env_cmd and os.path.exists(env_cmd):
        return env_cmd

    which_cmd = shutil.which("tesseract")
    if which_cmd:
        return which_cmd

    for candidate in COMMON_TESSERACT_PATHS:
        if os.path.exists(candidate):
            return candidate

    return None


def check_tesseract_environment(required_langs: Tuple[str, ...] = ("ben", "eng")) -> Tuple[bool, str, List[str]]:
    """
    Check if Tesseract binary and required language traineddata models are available.
    Returns (is_ready, diagnostic_message, installed_languages_list).
    """
    try:
        import pytesseract
    except ImportError:
        return False, "pytesseract library is not installed", []

    cmd = resolve_tesseract_cmd()
    if not cmd:
        return (
            False,
            "Tesseract binary not found on PATH, in TESSERACT_CMD, or in standard system locations. "
            "Install Tesseract-OCR and ensure it is on PATH or set TESSERACT_CMD.",
            []
        )

    pytesseract.pytesseract.tesseract_cmd = cmd

    try:
        langs = set(pytesseract.get_languages(config=""))
    except Exception as e:
        return False, f"Tesseract binary at '{cmd}' failed to run: {type(e).__name__} ({e})", []

    required_set = set(required_langs)
    missing = required_set - langs
    if missing:
        found_str = ", ".join(sorted(langs)) or "none"
        missing_str = ", ".join(sorted(missing))
        return (
            False,
            f"Tesseract is missing required language model(s): {missing_str} (found: {found_str}). "
            f"Install the {missing_str} traineddata models (e.g. tesseract-ocr-ben, tesseract-ocr-eng).",
            sorted(langs)
        )

    return True, f"Tesseract ready with languages: {', '.join(sorted(langs))}", sorted(langs)


def is_ocr_available() -> bool:
    """Return True if Tesseract with 'ben' and 'eng' is operational."""
    ready, _, _ = check_tesseract_environment()
    return ready


def verify_tesseract_installed(required_langs: Tuple[str, ...] = ("ben", "eng")) -> None:
    """Raise OCRUnavailable with diagnostic message if Tesseract is not fully configured."""
    ready, message, _ = check_tesseract_environment(required_langs)
    if not ready:
        raise OCRUnavailable(message)


def _extract_scaled_words(data: dict, processed_size: Tuple[int, int], target_size: Tuple[int, int]) -> List[Word]:
    """Extract Word objects from Tesseract output, rescaling boxes back to target_size."""
    proc_w, proc_h = processed_size
    orig_w, orig_h = target_size
    scale_x = (orig_w / float(proc_w)) if proc_w > 0 else 1.0
    scale_y = (orig_h / float(proc_h)) if proc_h > 0 else 1.0

    words: List[Word] = []
    for i, text in enumerate(data.get("text", [])):
        cleaned = text.strip()
        if not cleaned:
            continue
        x = data["left"][i]
        y = data["top"][i]
        w = data["width"][i]
        h = data["height"][i]
        if w <= 0 or h <= 0:
            continue
        x0 = max(0.0, min(float(orig_w), float(x) * scale_x))
        y0 = max(0.0, min(float(orig_h), float(y) * scale_y))
        x1 = max(0.0, min(float(orig_w), float(x + w) * scale_x))
        y1 = max(0.0, min(float(orig_h), float(y + h) * scale_y))
        if x1 <= x0 or y1 <= y0:
            continue
        conf = float(data["conf"][i])
        conf_val = (conf / 100.0) if conf >= 0 else None
        words.append(Word(cleaned, (x0, y0, x1, y1), conf_val))
    return words


TURNS = (90, 270, 180)  # clockwise turns tried when a page does not read upright
POOR_CONFIDENCE = 0.60
MIN_CHARS = 20


def _tesseract(image, lang: str, preprocess: bool, timeout: float, again: bool = False) -> List[Word]:
    import pytesseract
    pytesseract.pytesseract.tesseract_cmd = resolve_tesseract_cmd()
    processed = preprocess_image_for_ocr(image, apply_denoise=not again, apply_binarize=not again, even_greys=again)[0] if preprocess else image
    data = pytesseract.image_to_data(processed, lang=lang, output_type=pytesseract.Output.DICT, timeout=timeout)
    return _extract_scaled_words(data, processed.size, image.size)


_BANGLA, _LATIN = re.compile(r"[\u0980-\u09FF]"), re.compile(r"[A-Za-z0-9]")
_BANGLA_DIGIT = re.compile(r"[\u09E6-\u09EF]")
UNSURE = 0.5  # below every field's threshold, so that a person is asked


def _overlap(a: Word, b: Word) -> float:
    """Share of the narrower word that lies in the other, when both stand on one line."""
    (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = a.bbox, b.bbox
    if min(ay1, by1) - max(ay0, by0) < 0.4 * min(ay1 - ay0, by1 - by0):
        return 0.0
    return max(0.0, min(ax1, bx1) - max(ax0, bx0)) / max(1.0, min(ax1 - ax0, bx1 - bx0))


def second_look(words: List[Word], latin: List[Word], bangla: List[Word]) -> List[Word]:
    """Compare every word with a digit in it with a second reading made for its script alone. Agreement keeps the word.
    On a difference the word keeps the text that was read with more confidence, but counts as unsure. So does a word that
    mixes both scripts, and a number that can be read in both: a Bangla ৪০ looks like a Latin 80."""
    out = []
    for w in words:
        if not any(ch.isdigit() for ch in w.text):
            out.append(w)
            continue
        has_bangla, has_latin = bool(_BANGLA.search(w.text)), bool(_LATIN.search(w.text))
        others = [o for o in (bangla if has_bangla else latin) if _overlap(w, o) > 0.6]
        said = "".join(o.text for o in others)
        as_bangla = "".join(o.text for o in bangla if _overlap(w, o) > 0.6)
        if has_bangla and has_latin or has_latin and w.text.strip(".,").isdigit() and _BANGLA_DIGIT.search(as_bangla):
            out.append(replace(w, confidence=min(w.confidence or 0.0, UNSURE)))
        elif _plain(said) == _plain(w.text):
            out.append(w)
        else:
            sure = min((o.confidence or 0.0 for o in others), default=0.0)
            better = len(others) == 1 and sure > (w.confidence or 0.0)
            out.append(replace(w, text=said if better else w.text, confidence=min(w.confidence or 0.0, UNSURE)))
    return out


def _plain(text: str) -> str:
    return text.strip(" .,:;|'\"")


def _readable(words: List[Word]) -> int:
    """Characters in words that were read with confidence and lie along the line. Tesseract also reads a page that lies
    on its side, but its words then stand upright one above the other and cannot be put into lines."""
    flat = lambda w: len(w.text) < 3 or w.bbox[2] - w.bbox[0] > w.bbox[3] - w.bbox[1]
    return sum(len(w.text) for w in words if (w.confidence or 0) >= POOR_CONFIDENCE and flat(w))


def read_image_page(image, number: int, lang: str = "ben+eng", preprocess: bool = True, deadline: Optional[float] = None) -> Page:
    """One page. If it reads badly as it lies, it is also read turned; the words are in the space of the turned page,
    and Page.rotation tells the preview to turn the picture the same way."""
    left = lambda: max(1.0, min(OCR_TIMEOUT_S, (deadline or float("inf")) - time.monotonic()))
    best, rotation = _tesseract(image, lang, preprocess, left()), 0
    if _readable(best) < max(MIN_CHARS, 0.5 * sum(len(w.text) for w in best)):
        for turn in TURNS:
            words = _tesseract(image.rotate(-turn, expand=True), lang, preprocess, left())
            if _readable(words) > 1.5 * _readable(best) + MIN_CHARS:
                best, rotation = words, turn
    if lang == "ben+eng" and best:
        turned = image.rotate(-rotation, expand=True) if rotation else image
        digits = [w.text for w in best if any(ch.isdigit() for ch in w.text)]
        latin = _tesseract(turned, "eng", preprocess, left(), True) if any(not _BANGLA.search(d) for d in digits) else []
        bangla = _tesseract(turned, "ben", preprocess, left(), True) if digits and any(_BANGLA.search(w.text) for w in best) else []
        best = second_look(best, latin, bangla)
    return Page(number, tuple(best), rotation, state="read" if best else "not_read")


def ocr_image_to_document(source, lang: str = "ben+eng", preprocess: bool = True, max_pages: int = 20) -> Document:
    """Local Tesseract OCR on an image, every frame of a multi-page TIFF. Word boxes and confidence are measured."""
    with Image.open(_source(source), formats=OCR_FORMATS) as image:
        frames = getattr(image, "n_frames", 1) if image.format == "TIFF" else 1
        if frames > max_pages:
            raise ValueError(f"A bill may have at most {max_pages} pages")
        pages, deadline = [], time.monotonic() + 3 * OCR_TIMEOUT_S
        for n in range(frames):
            if frames > 1:
                image.seek(n)
            if image.width * image.height > MAX_OCR_PIXELS:
                raise ValueError(f"Image larger than {MAX_OCR_PIXELS} pixels")
            if n == 0:
                verify_tesseract_installed()
            if time.monotonic() > deadline:
                raise TimeoutError("OCR exceeded its total time")
            # A phone stores the picture as the sensor saw it and notes the turn in EXIF; the preview does the same.
            upright = ImageOps.exif_transpose(image)
            pages.append(read_image_page(upright, n + 1, lang, preprocess, deadline))
    return Document(tuple(pages), "ocr")


def ocr_pdf_pages(source, numbers: Optional[Sequence[int]] = None, lang: str = "ben+eng", max_pages: Optional[int] = None,
                  preprocess: bool = True) -> Dict[int, Page]:
    """The given pages (1-based; all when None) rendered at 300 DPI and read by Tesseract."""
    verify_tesseract_installed()
    import pdfplumber
    out, deadline = {}, time.monotonic() + 3 * OCR_TIMEOUT_S
    with pdfplumber.open(_source(source)) as pdf:
        if max_pages is not None and len(pdf.pages) > max_pages:
            raise ValueError(f"A bill may have at most {max_pages} pages")
        for n, page in enumerate(pdf.pages, start=1):
            if numbers is not None and n not in numbers:
                continue
            if time.monotonic() > deadline:
                raise TimeoutError("PDF OCR exceeded its total time")
            if float(page.width or 0) * float(page.height or 0) * (300.0 / 72.0) ** 2 > MAX_OCR_PIXELS:
                raise ValueError(f"PDF page {n} rendered dimensions exceed {MAX_OCR_PIXELS} pixels")
            out[n] = read_image_page(render_pdf_page_at_300_dpi(page), n, lang, preprocess, deadline)
    return out


def ocr_pdf_to_document(source, lang: str = "ben+eng", max_pages: Optional[int] = None, preprocess: bool = True) -> Document:
    """A PDF whose pages are all scans."""
    pages = ocr_pdf_pages(source, None, lang, max_pages, preprocess)
    return Document(tuple(pages[n] for n in sorted(pages)), "ocr")

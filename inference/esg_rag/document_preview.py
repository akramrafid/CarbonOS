"""Inert page images of a retained source document, for the Evidence Vault preview.

An uploaded file is never shown to the browser as itself: a blob: URL would render it with the application's origin,
and the route's own CSP / attachment headers do not carry over to a blob. Instead one page is rendered here to a fresh
PNG (pixels only, no script, no links, no embedded content), which the workspace draws under the extractor's
source-region boxes.

PDF pages go through PDFium (pypdfium2, already installed for the OCR path) with no form or JavaScript support compiled
in and no network access; raster scans are decoded by Pillow and re-encoded. Size, page and pixel limits are enforced
before decoding. Anything else fails closed.
"""
import io
from dataclasses import dataclass

from .bill_extract import MAX_OCR_PIXELS, PDFIUM_LOCK

PREVIEW_LOCK_WAIT_S = 10      # one render at a time per process; a request that cannot start soon is refused, not queued
MAX_EDGE_PX = 1600            # longest side of a preview image
MAX_SCALE = 2.0               # never upscale a small page past 144 DPI
MAX_PDF_PAGES = 20            # bill_service.MAX_PAGES
MAX_PAGE_EDGE_PT = 14_400     # the PDF specification's own page-size limit
OCR_DPI_SCALE = 300.0 / 72.0  # scanned PDFs keep their OCR boxes in 300-DPI pixels (ocr.py)
RASTER_FORMATS = {"PNG", "JPEG", "MPO", "WEBP", "TIFF"}  # what the upload signature check admits (MPO: phone JPEGs)


class PreviewUnavailable(Exception):
    """The bytes cannot be rendered safely (unknown format, malformed, over a limit)."""


class PreviewBusy(Exception):
    """Another render holds the renderer; the caller should retry shortly."""


class PageNotFound(Exception):
    """The requested page does not exist in this document."""


@dataclass(frozen=True)
class PagePreview:
    png: bytes
    page_count: int
    coord_width: float   # the space the extractor's boxes are in, for this page
    coord_height: float


def _png(image) -> bytes:
    out = io.BytesIO()
    image.save(out, format="PNG", optimize=False)
    return out.getvalue()


def _render_pdf(data: bytes, page: int, extraction_source: str) -> PagePreview:
    import pypdfium2 as pdfium

    try:
        pdf = pdfium.PdfDocument(data)
    except pdfium.PdfiumError as e:
        raise PreviewUnavailable(f"unreadable PDF ({e})") from e
    try:
        count = len(pdf)
        if count < 1 or count > MAX_PDF_PAGES:
            raise PreviewUnavailable(f"page count {count} outside 1..{MAX_PDF_PAGES}")
        if page > count:
            raise PageNotFound(page)
        pdf_page = pdf[page - 1]
        try:
            width, height = pdf_page.get_size()
            if not (0 < width <= MAX_PAGE_EDGE_PT and 0 < height <= MAX_PAGE_EDGE_PT):
                raise PreviewUnavailable("page size outside the PDF limits")
            scale = min(MAX_EDGE_PX / max(width, height), MAX_SCALE)
            bitmap = pdf_page.render(scale=scale, may_draw_forms=False)
            image = bitmap.to_pil().convert("RGB")
        except pdfium.PdfiumError as e:
            raise PreviewUnavailable(f"page could not be rendered ({e})") from e
        finally:
            pdf_page.close()
    finally:
        pdf.close()
    factor = OCR_DPI_SCALE if extraction_source == "ocr" else 1.0
    return PagePreview(_png(image), count, width * factor, height * factor)


def _render_raster(data: bytes, page: int) -> PagePreview:
    from PIL import Image, ImageOps, UnidentifiedImageError

    try:
        image = Image.open(io.BytesIO(data))
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as e:
        raise PreviewUnavailable("unreadable image") from e
    with image:
        if image.format not in RASTER_FORMATS:
            raise PreviewUnavailable(f"image format {image.format} is not previewed")
        width, height = image.size
        if width < 1 or height < 1 or width * height > MAX_OCR_PIXELS:
            raise PreviewUnavailable("image dimensions outside the limits")
        frames = min(getattr(image, "n_frames", 1), MAX_PDF_PAGES) if image.format == "TIFF" else 1
        if page > frames:
            raise PageNotFound(page)
        try:
            image.seek(page - 1)
            width, height = image.size
            if width * height > MAX_OCR_PIXELS:
                raise PreviewUnavailable("image dimensions outside the limits")
            image.draft("RGB", (MAX_EDGE_PX, MAX_EDGE_PX))  # JPEG decodes at a reduced scale; a no-op for other formats
            image.thumbnail((MAX_EDGE_PX, MAX_EDGE_PX))      # shrink before the RGB copy, so peak memory stays small
            turned = image.getexif().get(0x0112, 1) >= 5  # the phone was held upright; ocr.py reads it upright too
            frame = ImageOps.exif_transpose(image).convert("RGB")
        except (OSError, ValueError, Image.DecompressionBombError) as e:
            raise PreviewUnavailable("image could not be decoded") from e
    return PagePreview(_png(frame), frames, float(height if turned else width), float(width if turned else height))


def _turn(preview: PagePreview, rotation: int) -> PagePreview:
    from PIL import Image
    if rotation not in (90, 180, 270):
        return preview
    with Image.open(io.BytesIO(preview.png)) as image:
        png = _png(image.rotate(-rotation, expand=True))
    w, h = preview.coord_width, preview.coord_height
    return PagePreview(png, preview.page_count, *((w, h) if rotation == 180 else (h, w)))


def render_page(data: bytes, page: int, extraction_source: str, rotation: int = 0) -> PagePreview:
    """One page as a newly encoded PNG, plus the coordinate space of that page's extracted boxes. rotation is the turn
    OCR needed to read the page (Page.rotation), so the reader sees it upright and the boxes fit."""
    if page < 1:
        raise PageNotFound(page)
    if data[:5] == b"%PDF-":
        render = _render_pdf
    elif data[:8] == b"\x89PNG\r\n\x1a\n" or data[:3] == b"\xff\xd8\xff" or data[:4] in (b"II*\x00", b"MM\x00*") or (
            data[:4] == b"RIFF" and data[8:12] == b"WEBP"):
        render = lambda d, p, _source: _render_raster(d, p)  # noqa: E731
    else:
        raise PreviewUnavailable("not a PDF or a supported image")
    # shortcut: a hostile PDF can still hold the renderer for as long as PDFium takes (no in-thread timeout); a
    # subprocess with a wall-clock and memory limit is the upgrade if previews move to a shared, multi-tenant worker.
    if not PDFIUM_LOCK.acquire(timeout=PREVIEW_LOCK_WAIT_S):
        raise PreviewBusy()
    try:
        return _turn(render(data, page, extraction_source), rotation)
    finally:
        PDFIUM_LOCK.release()

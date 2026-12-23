"""
Reads an uploaded file in a process of its own: `python -m esg_rag.document_reader <pdf|image> <max pages> <ocr>`, file on
stdin, words on stdout.

A hostile or broken file can make a PDF or image library loop, crash or use all memory. Here that ends one child process:
it has a time and a memory limit, no database address, no key and no token in its environment, and it is stopped together
with Tesseract. The service keeps running, and its own memory does not grow with the documents it has read.
"""
import json
import os
import signal
import subprocess
import sys
import threading

from . import bill_extract as bx
from .bills import OCRUnavailable

TIMEOUT_S = int(os.getenv("ESG_READER_TIMEOUT_S", "180"))
MEMORY_MB = int(os.getenv("ESG_READER_MEMORY_MB", "1536"))
WAIT_S = 20
_slots = threading.BoundedSemaphore(max(1, int(os.getenv("ESG_READER_CONCURRENCY", "2"))))
KEEP_ENV = ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "TESSDATA_PREFIX", "TESSERACT_CMD", "SYSTEMROOT", "OMP_THREAD_LIMIT")


class ReaderBusy(Exception):
    """All reading slots are taken; try again shortly."""


class ReadFailed(Exception):
    """The file could not be read. `code` is stable and safe to show; it never carries the library's own message."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _limits():
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (TIMEOUT_S, TIMEOUT_S))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    if sys.platform.startswith("linux"):  # macOS does not enforce an address-space limit
        resource.setrlimit(resource.RLIMIT_AS, (MEMORY_MB << 20, MEMORY_MB << 20))


def read(data: bytes, is_pdf: bool, max_pages: int, force_ocr: bool = False) -> bx.Document:
    """The document's words. Raises ReaderBusy, OCRUnavailable or ReadFailed."""
    if not _slots.acquire(timeout=WAIT_S):
        raise ReaderBusy()
    try:
        process = subprocess.Popen(
            [sys.executable, "-m", "esg_rag.document_reader", "pdf" if is_pdf else "image", str(max_pages), str(int(force_ocr))],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True,
            cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            env={k: os.environ[k] for k in KEEP_ENV if k in os.environ} | {"ESG_READER_TIMEOUT_S": str(TIMEOUT_S),
                                                                          "ESG_READER_MEMORY_MB": str(MEMORY_MB)})
        try:
            output, _ = process.communicate(data, timeout=TIMEOUT_S)
        except subprocess.TimeoutExpired:
            raise ReadFailed("READ_TIMEOUT") from None
        finally:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
    finally:
        _slots.release()
    try:
        answer = json.loads(output)
    except ValueError:  # killed by a limit, or crashed
        raise ReadFailed("READ_ABORTED") from None
    if answer.get("error") == "OCR_UNAVAILABLE":
        raise OCRUnavailable("Tesseract with the Bengali and English models is not installed")
    if "error" in answer:
        raise ReadFailed(answer["error"])
    if not answer["pages"]:
        raise ReadFailed("NOT_READABLE")
    return bx.document_from_layout(answer)


def _main(kind: str, max_pages: str, force_ocr: str) -> None:
    from .bill_service import _document_json
    try:  # a digital PDF is read without them
        from .ocr import ocr_image_to_document, ocr_pdf_to_document
    except ImportError:
        ocr_image_to_document = ocr_pdf_to_document = None
    _limits()
    data, pages = sys.stdin.buffer.read(), int(max_pages)
    try:
        if ocr_image_to_document is None and (kind == "image" or int(force_ocr)):
            raise OCRUnavailable()
        if kind == "image":
            doc = ocr_image_to_document(data, max_pages=pages)
        elif int(force_ocr):
            doc = ocr_pdf_to_document(data, max_pages=pages)
        else:
            doc = bx.document_from_pdf(data, max_pages=pages)
        answer = _document_json(doc)
    except (OCRUnavailable, ImportError):
        answer = {"error": "OCR_UNAVAILABLE"}
    except MemoryError:
        answer = {"error": "READ_ABORTED"}
    except ValueError as e:
        answer = {"error": "TOO_LARGE" if "pages" in str(e) or "pixels" in str(e) else "NOT_READABLE"}
    except Exception as e:  # noqa: BLE001  any parser failure: the file is reported as unreadable
        answer = {"error": "READ_TIMEOUT" if isinstance(e, (TimeoutError, RuntimeError)) and "time" in str(e).lower() else "NOT_READABLE"}
    sys.stdout.write(json.dumps(answer))


if __name__ == "__main__":
    _main(*sys.argv[1:4])

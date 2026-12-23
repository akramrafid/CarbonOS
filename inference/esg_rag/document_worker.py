"""
The reading service: a process of its own that reads uploaded documents one after another.

    cd inference && python -m esg_rag.document_worker            run until stopped
    cd inference && python -m esg_rag.document_worker --once     read what is waiting, then end

The web service never waits for OCR and never holds a document in memory after storing it. Start more of these processes
to read more documents at once: each file is taken by exactly one of them. The queue is the table itself, so nothing is
lost when a process stops.
"""
import logging
import signal
import sys
import threading
import time

from . import bill_extract as bx, document_reader, document_store, evidence_service as es, tenancy
from .auth import Principal
from .bills import OCRUnavailable
from .database import SessionLocal

log = logging.getLogger("esg.reader")
IDLE_S = 1.0
stop = threading.Event()


def read_one(session=SessionLocal) -> bool:
    """Read the longest waiting document. False when there is none."""
    with session() as db:
        tenancy.bind(db, document_worker="1")
        taken = es.claim(db)
        if taken is None:
            return False
        doc_id, org = taken
        tenancy.enter(db, org)
        reader = Principal(sub=es.READER, organization_id=org, role="data_contributor", is_demo=False, is_platform_operator=False)
        doc = es._get(db, es.EvidenceDocument, reader, doc_id)
        kind, is_pdf = doc.document_type, doc.media_type == "application/pdf"
        data = document_store.read_document(org, doc.sha256)
        db.rollback()  # no transaction stays open while the file is read
        started, code = time.perf_counter(), None
        try:
            if data is None:
                raise document_reader.ReadFailed("FILE_MISSING")
            read = document_reader.read(data, is_pdf, es.MAX_PAGES)
            if is_pdf and kind not in es.BILL_TYPES and any(map(bx.damaged, read.pages)):  # wording matters here: read the picture
                try:
                    read = document_reader.read(data, is_pdf, es.MAX_PAGES, force_ocr=True)
                except (OCRUnavailable, document_reader.ReadFailed):
                    pass  # the text layer stays, marked as damaged
        except document_reader.ReadFailed as e:
            code = e.code
        except OCRUnavailable:
            code = "OCR_UNAVAILABLE"
        ms = int((time.perf_counter() - started) * 1000)
        try:
            if code:
                es._unreadable(db, reader, es._get(db, es.EvidenceDocument, reader, doc_id), code)
            else:
                es.finish_read(db, reader, doc_id, read, ms)
            es.drop_waiting_file(db, reader, doc_id)
        except es.DomainError:  # removed or archived meanwhile
            db.rollback()
            code = "GONE"
        log.info("document_read id=%s pages=%s ms=%d result=%s", doc_id, "-" if code else len(read.pages), ms, code or "OK")
        return True


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    for name in (signal.SIGINT, signal.SIGTERM):
        signal.signal(name, lambda *_: stop.set())
    while not stop.is_set():
        try:
            busy = read_one()
        except Exception:  # noqa: BLE001  the database is away or not ready: try again, the document stays queued
            log.exception("reading service: attempt failed")
            busy = False
            stop.wait(5)
        if not busy:
            if "--once" in sys.argv:
                return
            stop.wait(IDLE_S)


if __name__ == "__main__":
    main()

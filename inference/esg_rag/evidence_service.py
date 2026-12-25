"""
Source documents from the first upload to the archive. Every status change goes through _move(), which allows only the
steps in TRANSITIONS, changes the row only if it still has the status it was read with, and writes one audit event.

The reading service (document_worker) can take a document as far as NEEDS_REVIEW and no further. APPROVED needs a person
with the review permission who neither uploaded the document nor reviewed its values; the database refuses anything else.
Nothing here writes to the ledger: an approved bill may be posted by a person, as a draft that needs its own approval.
"""
import datetime as dt
import hashlib
import os
import re
from dataclasses import replace
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError

from . import bill_extract as bx
from . import document_store
from .auth import Principal
from .config import CORPUS_TENANT_DOCS
from .ledger import DomainError, _get, _need, audit
from .ledger_models import AuditEvent, Bill, BillProfile, BillValue, DOCUMENT_TYPES, EvidenceDocument, Facility, _now
from .models import ESGChunk, ESGDocument

TRANSITIONS = {
    "DRAFT": ("UPLOADED", "ARCHIVED"),
    "UPLOADED": ("PROCESSING", "ARCHIVED"),
    "PROCESSING": ("EXTRACTED", "NEEDS_REVIEW", "UPLOADED"),  # back to UPLOADED: the reader stopped, another one tries
    "EXTRACTED": ("NEEDS_REVIEW",),
    "NEEDS_REVIEW": ("APPROVED", "REJECTED"),
    "APPROVED": ("SUPERSEDED", "ARCHIVED"),
    "REJECTED": ("SUPERSEDED", "ARCHIVED"),
    "SUPERSEDED": ("ARCHIVED",),
    "ARCHIVED": (),
}
READER = "system:document-reader"
READER_VERSION = "carbonos-reader/1"
BILL_TYPES = ("electricity_bill", "gas_bill", "fuel_record", "refrigerant_record")  # read into bill values
MAX_PAGES, MAX_WORDS = 20, 20000
MAX_WAITING = int(os.getenv("ESG_DOCUMENT_QUEUE_PER_ORG", "20"))
MAX_ATTEMPTS, LEASE_S = 3, 600
LOW_CONFIDENCE = 0.75
# Words that name a kind of document. They only suggest: a person chose the type, and the reviewer sees both.
TYPE_WORDS = {
    "electricity_bill": ("kwh", "electricity", "বিদ্যুৎ", "tariff", "peak", "desco", "dpdc", "bpdb", "breb"),
    "gas_bill": ("gas", "গ্যাস", "titas", "m3", "ঘনমিটার"),
    "fuel_record": ("diesel", "ডিজেল", "furnace", "challan", "চালান", "litre", "liter", "লিটার"),
    "refrigerant_record": ("refrigerant", "রেফ্রিজারেন্ট", "r-410a", "r-134a", "r-22"),
    "renewable_record": ("solar", "সৌর", "rec", "ppa", "inverter"),
    "meter_reading": ("reading", "রিডিং", "logbook", "log"),
    "supplier_declaration": ("supplier", "সরবরাহকারী", "declaration", "ঘোষণা"),
    "factor_source": ("factor", "ncv", "gwp", "ipcc", "defra"),
    "environmental_compliance": ("clearance", "ছাড়পত্র", "environment", "পরিবেশ", "effluent"),
}


class CodedError(DomainError):
    """A refusal with a stable code that the interface words in the reader's language."""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(status, message)
        self.code = code


def _finding(code: str, detail: str, blocking: bool = False) -> dict:
    return {"code": code, "blocking": blocking, "group_index": "", "detail": detail, "rule": code}


def _move(db, principal, doc: EvidenceDocument, to: str, data: Optional[dict] = None, **values) -> None:
    """The only way a status changes. The caller commits."""
    was = doc.status
    if to not in TRANSITIONS[was]:
        raise CodedError(409, "WRONG_STATUS", f"A document that is {was} cannot become {to}")
    changed = db.execute(update(EvidenceDocument).where(EvidenceDocument.id == doc.id, EvidenceDocument.status == was,
                                                        EvidenceDocument.organization_id == principal.organization_id)
                         .values(status=to, updated_at=_now(), **values).execution_options(synchronize_session=False)).rowcount
    if changed != 1:
        db.rollback()
        raise CodedError(409, "CHANGED_MEANWHILE", "Somebody else changed this document; load it again")
    db.expire(doc)
    audit(db, principal, f"evidence_document.{to.lower()}", "evidence_document", doc.id, {"from": was, **(data or {})})


# --- arrival --------------------------------------------------------------------------------------

def create(db, principal, data: dict) -> EvidenceDocument:
    """A DRAFT: what the document is and where it came from, before the file."""
    _need(principal, "write")
    if data.get("facility_id"):
        _get(db, Facility, principal, data["facility_id"])
    elif principal.facilities is not None:
        raise CodedError(422, "FACILITY_NEEDED", "Name the facility this document belongs to")
    if data["document_type"] in BILL_TYPES and not data.get("facility_id"):
        raise CodedError(422, "FACILITY_NEEDED", "A bill or fuel record belongs to a facility")
    if data.get("period_start") and data.get("period_end") and data["period_end"] < data["period_start"]:
        raise CodedError(422, "PERIOD_REVERSED", "The period ends before it starts")
    version = 1
    if data.get("supersedes_id"):
        old = _get(db, EvidenceDocument, principal, data["supersedes_id"])
        if old.status not in ("APPROVED", "REJECTED"):
            raise CodedError(409, "WRONG_STATUS", "Only an approved or rejected document can get a newer version")
        version = old.version + 1
    doc = EvidenceDocument(organization_id=principal.organization_id, origin="upload", status="DRAFT", version=version,
                           uploaded_by=principal.sub, findings=[], **data)
    db.add(doc)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise CodedError(409, "NEWER_VERSION_EXISTS", "A newer version of this document is already being prepared") from None
    audit(db, principal, "evidence_document.draft", "evidence_document", doc.id,
          {"document_type": doc.document_type, "version": version, "supersedes_id": doc.supersedes_id})
    db.commit()
    return doc


def attach(db, principal, doc_id: str, data: bytes, filename: str, media_type: str, scan_status: str) -> EvidenceDocument:
    """The file arrives: stored, and waiting for the reading service."""
    _need(principal, "write")
    doc = _get(db, EvidenceDocument, principal, doc_id)
    if doc.status != "DRAFT":
        raise CodedError(409, "WRONG_STATUS", "This document already has its file; upload a new version instead")
    if doc.uploaded_by != principal.sub:
        raise CodedError(403, "NOT_YOUR_DRAFT", "Only the person who started this upload can add the file")
    waiting = db.query(func.count(EvidenceDocument.id)).filter(EvidenceDocument.organization_id == principal.organization_id,
                                                              EvidenceDocument.status.in_(("UPLOADED", "PROCESSING"))).scalar()
    if waiting >= MAX_WAITING:
        raise CodedError(429, "QUEUE_FULL", f"{waiting} documents are already waiting to be read; try again later")
    sha256 = hashlib.sha256(data).hexdigest()
    same = _same_file(db, principal, sha256, doc.id)
    if same:
        raise CodedError(409, "DUPLICATE_FILE", f"This file is already registered as document {same}")
    document_store.save_document(principal.organization_id, data, sha256, waiting=True)
    try:
        _move(db, principal, doc, "UPLOADED", {"sha256": sha256, "size_bytes": len(data), "scan_status": scan_status},
              sha256=sha256, size_bytes=len(data), filename=filename[:255], media_type=media_type, scan_status=scan_status,
              file_status="RETAINED", queued_at=_now())
        db.commit()
    except IntegrityError:  # the same file arrived twice at the same moment; the other upload uses the stored copy
        db.rollback()
        raise CodedError(409, "DUPLICATE_FILE", "This file is already registered") from None
    return doc


def _same_file(db, principal, sha256: str, but: Optional[str] = None) -> Optional[str]:
    return db.query(EvidenceDocument.id).filter(
        EvidenceDocument.organization_id == principal.organization_id, EvidenceDocument.sha256 == sha256,
        EvidenceDocument.id != but, EvidenceDocument.status.notin_(("REJECTED", "SUPERSEDED", "ARCHIVED"))).limit(1).scalar()


def register_bill(db, principal, bill: Bill, doc: bx.Document, origin: str, **file) -> EvidenceDocument:
    """The guided intake reads a bill at once, with the person present. Its document gets the same record and still needs
    a second person's decision. The caller commits."""
    named = re.fullmatch(r"([0-9a-f]{64})_(.*)", bill.filename or "")
    row = EvidenceDocument(
        organization_id=bill.organization_id, facility_id=bill.facility_id, bill_id=bill.id, status="NEEDS_REVIEW", origin=origin,
        document_type=bill_type(db, bill), filename=named.group(2) if named else bill.filename,
        sha256=named.group(1) if named else bill.document_sha256, language=language_of(doc), uploaded_by=bill.created_by,
        extraction_version=READER_VERSION, findings=[], **file)
    row.period_start, row.period_end = _bill_dates(db, bill)
    db.add(row)
    db.flush()
    audit(db, principal, "evidence_document.needs_review", "evidence_document", row.id,
          {"from": None, "origin": origin, "bill_id": bill.id, "sha256": row.sha256})
    return row


def bill_type(db, bill: Bill) -> str:
    profile = db.get(BillProfile, bill.profile_id) if bill.profile_id else None
    kind = profile.document_type if profile else ""
    for prefix, name in (("electricity", "electricity_bill"), ("gas", "gas_bill"), ("fuel", "fuel_record"),
                         ("refrigerant", "refrigerant_record"), ("generator", "meter_reading")):
        if kind.startswith(prefix):
            return name
    return "other"


def _bill_dates(db, bill: Bill) -> tuple:
    rows = dict(db.query(BillValue.parameter_key, BillValue.value_text).filter(
        BillValue.bill_id == bill.id, BillValue.group_index == "", BillValue.status != "superseded",
        BillValue.parameter_key.in_(("period.start", "period.end")), BillValue.value_text.isnot(None)))
    day = lambda key: dt.date.fromisoformat(rows[key]) if key in rows else None
    return day("period.start"), day("period.end")


# --- reading (document_worker only) -----------------------------------------------------------------

def language_of(doc: bx.Document) -> str:
    text = "".join(w.text for p in doc.pages for w in p.words)
    bangla, latin = len(re.findall(r"[\u0985-\u09B9]", text)), len(re.findall(r"[A-Za-z]", text))
    if bangla + latin < 20:
        return "unknown"
    share = bangla / (bangla + latin)
    return "bn" if share > 0.8 else "en" if share < 0.05 else "mixed"


def suggest_type(doc: bx.Document) -> Optional[str]:
    words = {w.text.casefold().strip(".,:;()") for p in doc.pages for w in p.words}
    scores = sorted(((sum(w in words for w in names), kind) for kind, names in TYPE_WORDS.items()), reverse=True)
    return scores[0][1] if scores[0][0] >= 2 and scores[0][0] > scores[1][0] else None


def claim(db, now: Optional[dt.datetime] = None) -> Optional[tuple]:
    """(document id, organization id) of the longest waiting file, now marked PROCESSING for this reader. A reader that
    died leaves its lease behind; after LEASE_S the next one takes over."""
    now = now or _now()
    free = (EvidenceDocument.status == "UPLOADED") | (
        (EvidenceDocument.status == "PROCESSING") & (EvidenceDocument.lease_until < now))
    for doc_id, org in db.execute(select(EvidenceDocument.id, EvidenceDocument.organization_id).where(free)
                                  .order_by(EvidenceDocument.queued_at).limit(5)).all():
        reader = Principal(sub=READER, organization_id=org, role="data_contributor", is_demo=False, is_platform_operator=False)
        from . import tenancy
        tenancy.enter(db, org)
        doc = db.query(EvidenceDocument).filter(EvidenceDocument.id == doc_id).first()
        if doc is None:
            continue
        try:
            if doc.status == "PROCESSING":
                _move(db, reader, doc, "UPLOADED", {"reason": "READER_STOPPED"}, lease_until=None)
            if doc.attempts >= MAX_ATTEMPTS:
                _move(db, reader, doc, "PROCESSING")
                _unreadable(db, reader, doc, "READER_STOPPED")
                continue
            _move(db, reader, doc, "PROCESSING", {"attempt": doc.attempts + 1}, attempts=doc.attempts + 1,
                  lease_until=now + dt.timedelta(seconds=LEASE_S))
            db.commit()
        except DomainError:  # another reader was faster
            continue
        return doc_id, org
    db.rollback()
    return None


def _unreadable(db, reader, doc, code: str) -> None:
    """Never a silent failure and never invented values: the document goes to a person with the reason."""
    _move(db, reader, doc, "NEEDS_REVIEW", {"reason": code}, lease_until=None,
          findings=[_finding(code, "The file could not be read automatically", True)])
    db.commit()


def finish_read(db, reader, doc_id: str, read: bx.Document, read_ms: int) -> EvidenceDocument:
    """Store what was read. A bill becomes bill values that a person must confirm; other documents keep their text."""
    from . import bill_service
    doc = _get(db, EvidenceDocument, reader, doc_id)
    if doc.status != "PROCESSING":
        raise CodedError(409, "CHANGED_MEANWHILE", "The document is no longer being read")
    if len(read.pages) > MAX_PAGES or sum(len(p.words) for p in read.pages) > MAX_WORDS:
        _unreadable(db, reader, doc, "TOO_LARGE")
        return doc
    if not any(p.words for p in read.pages):
        _unreadable(db, reader, doc, "NO_TEXT_FOUND")
        return doc
    suggested, findings, values = suggest_type(read), [], {}
    if suggested and suggested != doc.document_type:
        findings.append(_finding("TYPE_DIFFERS", f"The words on the document look like {suggested}"))
    unread = [str(p.number) for p in read.pages if p.state == "not_read"]
    if any(map(bx.damaged, read.pages)):
        findings.append(_finding("TEXT_DAMAGED", "The file's own text has lost letters: it is not quoted in answers"))
    if unread:
        findings.append(_finding("PAGE_NOT_READ", f"No text could be read on page {', '.join(unread)}"))
    if doc.document_type in BILL_TYPES:
        name = f"{doc.sha256}_{doc.filename}"[:255]
        bill = bill_service.create_bill(db, reader, doc.facility_id, read, name, evidence=None, created_by=doc.uploaded_by)
        doc = _get(db, EvidenceDocument, reader, doc_id)
        start, end = _bill_dates(db, bill)
        if start and end:
            values.update(period_start=start, period_end=end)
        values["bill_id"] = bill.id
    else:
        measured = [w.confidence for p in read.pages for w in p.words if w.confidence is not None]
        weak = sum(c < LOW_CONFIDENCE for c in measured)
        if weak:
            findings.append(_finding("LOW_CONFIDENCE", f"{weak} of {len(measured)} words were read with low confidence"))
        values["pages"] = bill_service._document_json(read)
    _move(db, reader, doc, "EXTRACTED", {"pages": len(read.pages), "source": read.source, "read_ms": read_ms},
          suggested_type=suggested, language=language_of(read), extraction_version=READER_VERSION, read_ms=read_ms,
          findings=findings, lease_until=None, **values)
    _move(db, reader, doc, "NEEDS_REVIEW")
    db.commit()
    return doc


def drop_waiting_file(db, reader, doc_id: str) -> None:
    """Without document retention, the file goes as soon as it has been read."""
    doc = _get(db, EvidenceDocument, reader, doc_id)
    if document_store.is_retention_enabled() or doc.status in ("UPLOADED", "PROCESSING"):
        return
    document_store.delete_document(doc.organization_id, doc.sha256)
    doc.file_status = "NOT_RETAINED"
    db.commit()


# --- decisions (people only) ------------------------------------------------------------------------

def problems(db, principal, doc: EvidenceDocument) -> List[str]:
    """Codes of what stops an approval by this person; empty when nothing does."""
    out = []
    if not principal.can("review"):
        out.append("NEEDS_REVIEW_PERMISSION")
    if doc.uploaded_by == principal.sub:
        out.append("OWN_UPLOAD")
    if doc.bill_id:
        bill = _get(db, Bill, principal, doc.bill_id)
        states = db.query(BillValue.status, BillValue.confirmed_by).filter(BillValue.bill_id == bill.id).all()
        if any(by == principal.sub for _, by in states):
            out.append("OWN_VALUES")
        if any(s == "extracted" for s, _ in states):
            out.append("VALUES_NOT_CHECKED")
        if any(f.get("blocking") for f in bill.findings or []):
            out.append("BLOCKING_FINDINGS")
    elif any(f.get("blocking") for f in doc.findings or []):
        out.append("BLOCKING_FINDINGS")
    return out


REFUSALS = {
    "NEEDS_REVIEW_PERMISSION": (403, "Your role cannot decide about documents"),
    "OWN_UPLOAD": (403, "A document must be approved by someone other than the person who uploaded it"),
    "OWN_VALUES": (403, "A document must be approved by someone other than the person who checked its values"),
    "VALUES_NOT_CHECKED": (409, "Some values still need a person to confirm, correct or reject them"),
    "BLOCKING_FINDINGS": (409, "The document has findings that must be solved first"),
}


def decide(db, principal, doc_id: str, decision: str, comment: Optional[str]) -> EvidenceDocument:
    doc = _get(db, EvidenceDocument, principal, doc_id)
    comment = (comment or "").strip() or None
    if decision == "archive":
        if not (principal.can("review") or (doc.uploaded_by == principal.sub and doc.status in ("DRAFT", "UPLOADED"))):
            raise CodedError(403, "NEEDS_REVIEW_PERMISSION", "Your role cannot archive this document")
        _move(db, principal, doc, "ARCHIVED", {"comment": comment})
        _forget(db, doc)
        db.commit()
        return doc
    if doc.status != "NEEDS_REVIEW":
        raise CodedError(409, "WRONG_STATUS", f"A document that is {doc.status} is not waiting for a decision")
    found = problems(db, principal, doc)
    if decision == "reject":
        found = [c for c in found if c == "NEEDS_REVIEW_PERMISSION"]
        if not comment:
            raise CodedError(422, "REASON_NEEDED", "Say why the document is rejected")
        if doc.bill_id and _get(db, Bill, principal, doc.bill_id).status == "POSTED":
            raise CodedError(409, "ALREADY_POSTED", "Its values are in the ledger as records; reject or correct those records first")
    if found:
        raise CodedError(REFUSALS[found[0]][0], found[0], REFUSALS[found[0]][1])
    dates = dict(zip(("period_start", "period_end"), _bill_dates(db, _get(db, Bill, principal, doc.bill_id)))) if doc.bill_id else {}
    _move(db, principal, doc, "APPROVED" if decision == "approve" else "REJECTED", {"comment": comment},
          reviewed_by=principal.sub, reviewed_at=_now(), review_comment=comment, **dates)
    if decision == "approve":
        if doc.supersedes_id:
            old = _get(db, EvidenceDocument, principal, doc.supersedes_id)
            if old.status in ("APPROVED", "REJECTED"):
                _move(db, principal, old, "SUPERSEDED", {"superseded_by": doc.id})
                _forget(db, old)
        _remember(db, doc)
    db.commit()
    return doc


def may_post(db, principal, bill: Bill) -> None:
    """Before a bill's values go to the ledger as drafts. A bill that the reading service read needs its document
    approved. In the guided intake a person checked every value in front of the document, and the draft that follows
    needs the second person; there, only a document that was turned down stops the posting."""
    doc = db.query(EvidenceDocument).filter(EvidenceDocument.bill_id == bill.id,
                                            EvidenceDocument.organization_id == principal.organization_id).first()
    if doc is None:
        return
    if doc.status in ("REJECTED", "SUPERSEDED", "ARCHIVED") or (doc.origin == "upload" and doc.status != "APPROVED"):
        raise CodedError(409, "DOCUMENT_NOT_APPROVED", f"The source document is {doc.status}: a second person must approve it first")


# --- the Copilot's sources --------------------------------------------------------------------------

def _as_checked(db, doc: EvidenceDocument, read: bx.Document) -> bx.Document:
    """What may be quoted of a page that was read from a picture: a number counts only as a person left it. On a bill that
    is a confirmed or corrected value; elsewhere the reviewer had the whole text, and only doubtful numbers are left out."""
    if read.source != "ocr":
        return read
    rows = db.query(BillValue).filter(BillValue.organization_id == doc.organization_id, BillValue.bill_id == doc.bill_id, BillValue.bbox.isnot(None),
                                      BillValue.status.in_(("confirmed", "corrected", "rejected"))).order_by(BillValue.id).all() if doc.bill_id else []
    written = set()

    def quote(page: int, w: bx.Word) -> Optional[bx.Word]:
        x, y = (w.bbox[0] + w.bbox[2]) / 2, (w.bbox[1] + w.bbox[3]) / 2
        value = next((v for v in rows if v.page == page and v.bbox[0] <= x <= v.bbox[2] and v.bbox[1] <= y <= v.bbox[3]), None)
        if value is None:
            doubtful = w.confidence is not None and (bool(doc.bill_id) or w.confidence < bx.DEFAULT_OCR_CONFIDENCE_THRESHOLD)
            return replace(w, text="[not checked]") if doubtful and any(c.isdigit() for c in w.text) else w
        if value.status == "confirmed":
            return w
        if value.status == "rejected" or value.id in written:
            return None
        written.add(value.id)
        number = re.fullmatch(r"-?\d+(\.\d+)?", value.value_text or "") and value.unit
        return replace(w, text=f"{Decimal(value.value_text):,} {value.unit} [corrected by a person]" if number else f"{value.value_text} [corrected by a person]")
    return replace(read, pages=tuple(replace(p, words=tuple(q for q in (quote(p.number, w) for w in p.words) if q)) for p in read.pages))


def _pages(db, doc: EvidenceDocument, to_quote: bool = False) -> List[dict]:
    stored = doc.pages or (db.query(Bill.document).filter(Bill.id == doc.bill_id).scalar() if doc.bill_id else None) or {}
    if not stored.get("pages"):
        return []
    read = bx.document_from_layout(stored)
    if to_quote:
        read = _as_checked(db, doc, read)
    lines = bx._lines(read)
    return [{"page": p.number, "state": p.state, "damaged": bx.damaged(p),
             "text": "\n".join(l.text for l in lines if l.page == p.number)} for p in read.pages]


def _remember(db, doc: EvidenceDocument) -> None:
    """Only an approved document becomes a source for answers, and only inside its own organization."""
    from .ingest import chunk_text
    chunks = chunk_text([p for p in _pages(db, doc, to_quote=True) if p["text"].strip() and not p["damaged"]])
    row = ESGDocument(tenant_id=doc.organization_id, corpus=CORPUS_TENANT_DOCS, filename=doc.filename or "document",
                      file_type="evidence", file_size=doc.size_bytes or 0, checksum=doc.sha256, chunk_count=len(chunks),
                      meta_info={"evidence_document_id": doc.id, "source_status": "TENANT_APPROVED", "version": doc.version, "document_type": doc.document_type,
                                 "facility_id": doc.facility_id, "period_start": str(doc.period_start or ""), "period_end": str(doc.period_end or "")})
    db.add(row)
    db.flush()
    db.add_all(ESGChunk(document_id=row.id, chunk_index=c["chunk_index"], content=c["content"], token_count=c["token_count"],
                        page_number=c["page_number"], section_title=doc.document_type) for c in chunks)
    db.flush()


def _forget(db, doc: EvidenceDocument) -> None:
    for row in db.query(ESGDocument).filter(ESGDocument.tenant_id == doc.organization_id, ESGDocument.checksum == doc.sha256,
                                            ESGDocument.file_type == "evidence"):
        if (row.meta_info or {}).get("evidence_document_id") == doc.id:
            db.delete(row)


# --- reading the register ---------------------------------------------------------------------------

def detail(db, principal, doc_id: str) -> dict:
    _need(principal, "read")
    doc = _get(db, EvidenceDocument, principal, doc_id)
    newer = db.query(EvidenceDocument.id).filter(EvidenceDocument.supersedes_id == doc.id,
                                                 EvidenceDocument.organization_id == principal.organization_id,
                                                 EvidenceDocument.status.notin_(("REJECTED", "ARCHIVED"))).scalar()
    events = db.query(AuditEvent).filter(AuditEvent.organization_id == principal.organization_id,
                                         AuditEvent.entity_type == "evidence_document", AuditEvent.entity_id == doc.id,
                                         AuditEvent.action != "evidence_document.read") \
        .order_by(AuditEvent.id).limit(100).all()
    return {"document": doc, "text": [] if doc.bill_id and doc.status != "APPROVED" else _pages(db, doc), "newer_version_id": newer,
            "approval_blockers": problems(db, principal, doc) if doc.status == "NEEDS_REVIEW" else [],
            "history": [{"id": e.id, "action": e.action, "actor_sub": e.actor_sub, "created_at": e.created_at,
                         "comment": (e.data or {}).get("comment"), "reason": (e.data or {}).get("reason")} for e in events]}


assert set(TYPE_WORDS) | {"other"} == set(DOCUMENT_TYPES)
